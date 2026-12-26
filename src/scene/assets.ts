import {
  BufferAttribute,
  BufferGeometry,
  DataTexture,
  type InstancedMesh,
  LinearMipmapLinearFilter,
  LinearFilter,
  Matrix4,
  Mesh,
  MeshStandardMaterial,
  type Object3D,
  Quaternion,
  RepeatWrapping,
  RGBAFormat,
  SRGBColorSpace,
  Vector3,
} from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import initWasm, { type Mesh as RustMesh, surface } from "../wasm/pkg/cell_wasm.js";

const model = (name: string): string => `${import.meta.env.BASE_URL}models/${name}.glb`;

export interface Assets {
  surface: Map<string, Mesh>;
  mito: Map<string, Object3D>;
  plaster: DataTexture;
  formwork: DataTexture;
}

function texture(formwork: boolean, color: boolean): DataTexture {
  const size = 256;
  const grey = surface(formwork, size);
  const data = new Uint8Array(size * size * 4);
  grey.forEach((v, i) => data.set([v, v, v, 255], i * 4));
  const t = new DataTexture(data, size, size, RGBAFormat);
  t.wrapS = t.wrapT = RepeatWrapping;
  t.magFilter = LinearFilter;
  t.minFilter = LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  t.anisotropy = 4;
  if (color) t.colorSpace = SRGBColorSpace;
  t.needsUpdate = true;
  return t;
}

/** รวมชิ้นย่อยที่แยกตามวัสดุให้เหลือผิวเดียว สีของวัสดุย้ายไปอยู่ที่สีรายจุด วาดซ้ำหลายตัวได้ในคำสั่งเดียว */
function flatten(node: Object3D): Mesh {
  const parts: BufferGeometry[] = [];
  let rough = 0;
  let count = 0;
  node.traverse((o) => {
    if (!(o instanceof Mesh)) return;
    const m = o.material as MeshStandardMaterial;
    const src = o.geometry as BufferGeometry;
    const g = new BufferGeometry();
    g.setIndex(src.index);
    g.setAttribute("position", src.getAttribute("position"));
    g.setAttribute("normal", src.getAttribute("normal"));
    const shade = src.getAttribute("color");
    const n = src.getAttribute("position").count;
    const color = new Float32Array(n * 3);
    // ส่วนที่เป็นลูกแก้ว ตัววาดใช้แยกจากขาไขมัน
    g.setAttribute("bead", new BufferAttribute(new Float32Array(n).fill(m.name === "marble" ? 1 : 0), 1));
    for (let i = 0; i < n; i++) {
      const k = shade ? shade.getX(i) : 1;
      color.set([m.color.r * k, m.color.g * k, m.color.b * k], i * 3);
    }
    g.setAttribute("color", new BufferAttribute(color, 3));
    parts.push(g);
    rough += m.roughness;
    count++;
  });
  const merged = mergeGeometries(parts);
  const mat = new MeshStandardMaterial({ vertexColors: true, roughness: rough / Math.max(1, count), metalness: 0.05 });
  return new Mesh(merged, mat);
}

export async function loadAssets(): Promise<Assets> {
  const loader = new GLTFLoader();
  const [, s, w, m] = await Promise.all([
    initWasm(),
    loader.loadAsync(model("surface")),
    loader.loadAsync(model("structure")),
    loader.loadAsync(model("mito")),
  ]);
  const pieces = new Map<string, Mesh>();
  for (const node of [...s.scene.children, ...w.scene.children]) pieces.set(node.name, flatten(node));
  const mito = new Map<string, Object3D>();
  for (const node of [...m.scene.children]) mito.set(node.name, /^Synthase/.test(node.name) ? flatten(node) : node);
  return { surface: pieces, mito, plaster: texture(false, false), formwork: texture(true, true) };
}

export function toGeometry(m: RustMesh): BufferGeometry {
  const g = new BufferGeometry();
  g.setAttribute("position", new BufferAttribute(m.positions(), 3));
  g.setAttribute("normal", new BufferAttribute(m.normals(), 3));
  g.setAttribute("uv", new BufferAttribute(m.uvs(), 2));
  g.setIndex(new BufferAttribute(m.indices(), 1));
  m.free();
  return g;
}

const UP = new Vector3(0, 1, 0);
const pos = new Vector3();
const out = new Vector3();
const size = new Vector3();
const spin = new Quaternion();
const turn = new Quaternion();
const mat = new Matrix4();

/** วางชิ้นที่ i ให้ยืนบน (x,y,z) ชี้ไปตาม (nx,ny,nz) */
export function stand(mesh: InstancedMesh, i: number, a: ArrayLike<number>, at: number, scale: number, yaw = 0): void {
  pos.set(a[at]!, a[at + 1]!, a[at + 2]!);
  out.set(a[at + 3]!, a[at + 4]!, a[at + 5]!);
  spin.setFromUnitVectors(UP, out);
  if (yaw) spin.multiply(turn.setFromAxisAngle(UP, yaw));
  mesh.setMatrixAt(i, mat.compose(pos, spin, size.setScalar(scale)));
}

/** วางท่อนยาวหนึ่งหน่วยให้พาดจากจุดหนึ่งถึงอีกจุด */
export function span(mesh: InstancedMesh, i: number, a: ArrayLike<number>, at: number, radius: number): void {
  pos.set(a[at]!, a[at + 1]!, a[at + 2]!);
  out.set(a[at + 3]!, a[at + 4]!, a[at + 5]!).sub(pos);
  const len = out.length();
  spin.setFromUnitVectors(UP, out.divideScalar(len || 1));
  mesh.setMatrixAt(i, mat.compose(pos, spin, size.set(radius, len, radius)));
}

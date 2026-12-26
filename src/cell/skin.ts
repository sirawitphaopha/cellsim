import { Box3, BufferAttribute, BufferGeometry, Mesh, type MeshStandardMaterial, type Object3D, Vector3 } from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";

/** ผิวทึบกับเยื่อโปร่งของชิ้นหนึ่งแบบ */
export interface Skin {
  solid: BufferGeometry | null;
  film: BufferGeometry | null;
  /** รัศมีที่คลุมทั้งชิ้นนับจากจุดวาง */
  reach: number;
  /** ขนาดเฉลี่ยสามด้าน ชิ้นยาวบางจึงไม่ถูกนับว่าใหญ่ */
  bulk: number;
}

/** 1 หนัง 2 ไม้ 3 ผ้า 4 เหล็กปัดเงา 5 ทองเหลืองกับทองแดง 6 เคลือบ 7 ยาง */
const STUFF: Record<string, number> = {
  leather: 1,
  leather_dark: 1,
  wood: 2,
  wood_dark: 2,
  canvas: 3,
  steel: 4,
  steel_light: 4,
  iron: 4,
  chrome: 4,
  brass: 5,
  copper: 5,
  enamel: 6,
  lining: 6,
  rubber: 7,
  ink: 7,
};

const loader = new GLTFLoader();

/** โหลดชิ้นหนึ่งแบบจากไฟล์ของมันเอง */
export async function loadSkin(name: string): Promise<Skin> {
  const gltf = await loader.loadAsync(`${import.meta.env.BASE_URL}models/parts/${name}.glb`);
  return skin(gltf.scene);
}

/** รวมชิ้นย่อยตามวัสดุให้เหลือผิวทึบหนึ่งกับเยื่อหนึ่ง สี เนื้อวัสดุ การเคลื่อนไหว และรหัสชิ้นส่วนย้ายไปอยู่รายจุด */
export function skin(node: Object3D): Skin {
  const parts: { solid: BufferGeometry[]; film: BufferGeometry[] } = { solid: [], film: [] };
  let reach = 0;
  node.traverse((o) => {
    if (!(o instanceof Mesh)) return;
    const m = o.material as MeshStandardMaterial;
    const src = o.geometry as BufferGeometry;
    const at = src.getAttribute("position");
    const n = at.count;
    const color = new Uint8Array(n * 4);
    const surf = new Uint8Array(n * 4);
    const grain = new Uint8Array(n * 4);
    const gear = new Float32Array(n * 3);
    const move = new Float32Array(n * 3);
    const [axle, sway, part] = ["_gear", "_move", "_part"].map((k) => src.getAttribute(k));
    const glow = m.name.startsWith("kit_arc") ? 1 : 0;
    const c = [m.color.r, m.color.g, m.color.b, m.opacity].map((v) => Math.round(Math.min(1, v) * 255));
    // ช่องสี่คือเนื้อวัสดุ ผิวของยานใช้วาดลายหนัง ไม้ ผ้า
    const s = [m.roughness, m.metalness, glow, ((STUFF[m.name.replace(/^kit_/, "")] ?? 0) * 20) / 255].map((v) =>
      Math.round(v * 255),
    );
    for (let i = 0; i < n; i++) {
      color.set(c, i * 4);
      surf.set(s, i * 4);
      if (sway) move.set([sway.getX(i), sway.getY(i), sway.getZ(i)], i * 3);
      // แกน y ของ Blender คือแกน z กลับทิศของเว็บ ส่วนชิ้นที่แกว่งเก็บจุดหมุนเป็นแกน x กับ z ของ Blender
      if (axle) gear.set([axle.getX(i), move[i * 3] ? axle.getY(i) : -axle.getY(i), axle.getZ(i)], i * 3);
      reach = Math.max(reach, Math.hypot(at.getX(i), at.getY(i), at.getZ(i)));
    }
    const g = new BufferGeometry();
    g.setIndex(src.index);
    g.setAttribute("position", at);
    g.setAttribute("normal", src.getAttribute("normal"));
    g.setAttribute("color", new BufferAttribute(color, 4, true));
    g.setAttribute("surf", new BufferAttribute(surf, 4, true));
    g.setAttribute("gear", new BufferAttribute(gear, 3));
    g.setAttribute("move", new BufferAttribute(move, 3));
    g.setAttribute("grain", new BufferAttribute(grain, 4, true));
    const ids = new Float32Array(n);
    if (part) for (let i = 0; i < n; i++) ids[i] = Math.round(part.getX(i));
    g.setAttribute("part", new BufferAttribute(ids, 1));
    parts[m.transparent ? "film" : "solid"].push(g);
  });
  const merge = (list: BufferGeometry[]): BufferGeometry | null => (list.length ? mergeGeometries(list) : null);
  const box = new Box3().setFromObject(node);
  const span = box.getSize(new Vector3());
  // ตำแหน่งในกล่องของชิ้น 0 ถึง 1 กับระยะตามด้านยาวสุด กระแสไฟวิ่งตามค่านี้
  const long = span.x > span.y ? (span.x > span.z ? 0 : 2) : span.y > span.z ? 1 : 2;
  for (const g of [...parts.solid, ...parts.film]) {
    const [at, grain] = [g.getAttribute("position"), g.getAttribute("grain")];
    for (let i = 0; i < at.count; i++) {
      const f = [0, 1, 2].map((k) => (at.getComponent(i, k) - box.min.getComponent(k)) / (span.getComponent(k) || 1));
      grain.setXYZW(i, f[0]!, f[1]!, f[2]!, f[long]!);
    }
  }
  return {
    solid: merge(parts.solid),
    film: merge(parts.film),
    reach,
    bulk: Math.cbrt(span.x * span.y * span.z) || reach,
  };
}

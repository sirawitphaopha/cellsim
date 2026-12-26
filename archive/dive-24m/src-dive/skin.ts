import { BufferAttribute, BufferGeometry, Mesh, type MeshStandardMaterial, type Object3D } from "three";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";

/** ผิวทึบกับเยื่อโปร่งของชิ้นหนึ่งแบบ */
export interface Skin {
  solid: BufferGeometry | null;
  film: BufferGeometry | null;
  /** รัศมีที่คลุมทั้งชิ้นนับจากจุดวาง */
  reach: number;
}

/** รวมชิ้นย่อยตามวัสดุให้เหลือผิวทึบหนึ่งกับเยื่อหนึ่ง สี เนื้อวัสดุ และเพลาของเฟืองย้ายไปอยู่รายจุด */
export function skin(node: Object3D): Skin {
  const parts: { solid: BufferGeometry[]; film: BufferGeometry[] } = {
    solid: [],
    film: [],
  };
  let reach = 0;
  node.traverse((o) => {
    if (!(o instanceof Mesh)) return;
    const m = o.material as MeshStandardMaterial;
    const src = o.geometry as BufferGeometry;
    const at = src.getAttribute("position");
    const n = at.count;
    const color = new Uint8Array(n * 4);
    const surf = new Uint8Array(n * 3);
    const gear = new Float32Array(n * 3);
    const axle = src.getAttribute("_gear");
    const glow = m.name.startsWith("kit_arc") ? 1 : 0;
    const c = [m.color.r, m.color.g, m.color.b, m.opacity].map((v) => Math.round(Math.min(1, v) * 255));
    const s = [m.roughness, m.metalness, glow].map((v) => Math.round(v * 255));
    for (let i = 0; i < n; i++) {
      color.set(c, i * 4);
      surf.set(s, i * 3);
      // แกน y ของ Blender คือแกน z กลับทิศของเว็บ
      if (axle) gear.set([axle.getX(i), -axle.getY(i), axle.getZ(i)], i * 3);
      reach = Math.max(reach, Math.hypot(at.getX(i), at.getY(i), at.getZ(i)));
    }
    const g = new BufferGeometry();
    g.setIndex(src.index);
    g.setAttribute("position", at);
    g.setAttribute("normal", src.getAttribute("normal"));
    g.setAttribute("color", new BufferAttribute(color, 4, true));
    g.setAttribute("surf", new BufferAttribute(surf, 3, true));
    g.setAttribute("gear", new BufferAttribute(gear, 3));
    parts[m.transparent ? "film" : "solid"].push(g);
  });
  const merge = (list: BufferGeometry[]): BufferGeometry | null => (list.length ? mergeGeometries(list) : null);
  return { solid: merge(parts.solid), film: merge(parts.film), reach };
}

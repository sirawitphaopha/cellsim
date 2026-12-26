"""ส่งออกโลกขับยาน
public/models/parts/<ชื่อ>.glb   โมเดลทีละแบบ หน้าแยกชิ้นโหลดเฉพาะตัวที่เปิด
public/models/dive.json          ผัง ชื่อชิ้นส่วนย่อย และสิ่งกีดขวาง
public/models/dive.bin           ที่วางของทุกชิ้น
รัน: node scripts/blender.mjs dive          ปั้นใหม่ทั้งหมด
     SHIP=1 node scripts/blender.mjs dive   ปั้นเฉพาะตัวยานดำน้ำ
     ONLY=Ribosome,Trna node scripts/blender.mjs dive   ส่งออกโมเดลเฉพาะตัวที่แก้"""
import array
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import memory  # noqa: E402

memory.guard(1300, 400)
from dive_kit import *  # noqa: E402,F403
import dive_world as world  # noqa: E402
from dive_sub import build_sub  # noqa: E402

OUT = os.path.join(ROOT, "public", "models")
STRIDE = 12


def row(m, spin, run):
    """จุดสามค่า การหมุนสี่ค่า สเกลขวาง สเกลตามยาว อัตราหมุน ความเร็วสายพาน ระยะสายพาน"""
    p, q, s = m.decompose()
    return (*world.web(p, GROW), q.x, q.z, -q.y, q.w, s.x * GROW, s.z * GROW, spin, run[0] * GROW, run[1] * GROW)


def pack_names(k):
    """ชื่อชิ้นส่วนย่อย เก็บชื่อไม่ซ้ำครั้งเดียว แล้วอ้างเลข"""
    words, index = {}, []
    for pair in KINDS.names[k]:
        index.append(words.setdefault(tuple(pair), len(words)))
    return {"words": [list(w) for w in words], "index": index}


def layout():
    raw, kinds, scopes, names = array.array("f"), {}, {}, {}

    def block(rows):
        first = len(raw) // STRIDE
        for r in rows:
            raw.extend(row(r[0], r[1], r[2]))
        return [first, len(raw) // STRIDE - first]
    for k, meta in KINDS.meta.items():
        by, first = {}, len(raw) // STRIDE
        for r in KINDS.places[k]:
            by.setdefault(r[3], []).append(r)
        for scope, rows in by.items():
            b = block(rows)
            if scope:
                scopes.setdefault(scope, {})[k] = b
        far = {x: round(meta[x] * GROW, 2) for x in ("far", "lowFar", "near") if meta[x]}
        kinds[k] = {**far, **{x: meta[x] for x in ("low", "tint") if meta.get(x)}, "at": [first, len(raw) // STRIDE - first]}
        names[k] = pack_names(k)
    groups = []
    for ident, parts, spots in KINDS.groups:
        by = {}
        for r in parts:
            by.setdefault(r[0], []).append(r[1:])
        g = {"parts": {k: block(v) for k, v in by.items()}, "at": block([(m, 0, (0, 0)) for m in spots])}
        # ชิ้นย่อยอยู่ในพิกัดของลำ ซึ่งลำขยายอยู่แล้ว จึงต้องไม่ขยายซ้ำ
        for first, count in g["parts"].values():
            for i in range(first, first + count):
                for j in (0, 1, 2, 7, 8, 10, 11):
                    raw[i * STRIDE + j] /= GROW
        groups.append({"id": ident, **g})
    return raw, kinds, scopes, names, groups


def write(path, data):
    with open(os.path.join(OUT, path), "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, separators=(",", ":"))


def main():
    start()
    bpy.context.preferences.edit.use_global_undo = False
    ship = os.environ.get("SHIP")
    if not ship:
        world.place_all(memory.note)
    plan = build_sub()
    write("ship.json", plan)
    if ship:
        # ปั้นเฉพาะยาน ไม่แตะผังโลก เติมชื่อชิ้นของยานเข้าสมุดเดิม
        with open(os.path.join(OUT, "names.json"), encoding="utf-8") as fh:
            names = json.load(fh)
        write("names.json", {**names, **{k: pack_names(k) for k in KINDS.mesh}})
        os.environ["ONLY"] = ",".join(KINDS.mesh)
        return export()
    raw, kinds, scopes, names, groups = layout()
    memory.note("ผัง")
    v = world.web
    write("dive.json", {
        "wall": world.WALL * GROW, "edge": world.EDGE * GROW, "start": v(world.START, GROW), "look": v(world.NUC, GROW), "nucleus": [*v(world.NUC, GROW), 11.2 * GROW], "kinds": kinds, "groups": groups, "scopes": scopes,
        "crowd": world.crowd_table(), "skin": world.lipid_table(), "solids": world.solid_rows(), "sights": world.SIGHTS, "tally": KINDS.tally, "grow": GROW})
    write("names.json", names)
    with open(os.path.join(OUT, "dive.bin"), "wb") as fh:
        raw.tofile(fh)
    print("ส่งออก วาง", len(raw) // STRIDE, "จุด จาก", len(KINDS.mesh), "แบบ")
    for k, n in KINDS.tally.items():
        print("ส่งออก ชิ้นส่วน", k, f"{n:,}")
    export()


def export():
    os.makedirs(os.path.join(OUT, "parts"), exist_ok=True)
    only = [x for x in os.environ.get("ONLY", "").split(",") if x]
    total = 0
    for k, ob in KINDS.mesh.items():
        tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
        total += tris
        if os.environ.get("LIST"):
            print("ส่งออก  ", k, tris, "x", len(KINDS.places[k]), "ชิ้นย่อย", KINDS.pieces[k])
        if only and k not in only:
            continue
        for o in bpy.context.selected_objects:
            o.select_set(False)
        ob.select_set(True)
        # เขียนลงที่พักก่อนแล้วสลับ โดนหยุดกลางคันจึงไม่มีไฟล์ขาดค้าง
        done, half = os.path.join(OUT, "parts", f"{k}.glb"), os.path.join(OUT, f"half-{k}.glb")
        bpy.ops.export_scene.gltf(filepath=half, export_format="GLB", use_selection=True, export_yup=True, export_animations=False, export_texcoords=False, export_attributes=True, export_cameras=False, export_lights=False)
        os.replace(half, done)
    print("ส่งออก รวม", f"{total:,}", "สามเหลี่ยม")
    if not only:
        save("dive.blend")
    memory.note("เสร็จ")


main()

"""ประกอบโลกขับยาน ส่งออก public/models/dive.glb โมเดล dive.json ผัง และ dive.bin ที่วางของทุกชิ้น
รัน: node scripts/blender.mjs dive"""
import array
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import memory  # noqa: E402

memory.guard(800, 400)
from dive_kit import *  # noqa: E402,F403
import dive_membranes as dm  # noqa: E402
import dive_nucleus as dn  # noqa: E402
import dive_detail2 as d2  # noqa: E402
from dive_detail import build_mito_detail  # noqa: E402
from dive_mito import GAP, HALF, R as MITO_R, TOP, around, build_mito  # noqa: E402
from dive_small import SEG, build_small  # noqa: E402
from dive_sub import build_sub  # noqa: E402
from dive_train import build_crowd, build_movements  # noqa: E402

WALL = 34.0
NUC = Vector((-8.5, 1.0, 0.5))
HUB = Vector((13.5, -2.0, 7.0))
GOLGI = Vector((14.5, -7.0, -6.0))
SER = Vector((-13.0, -14.5, -13.5))
START = Vector((6.5, -24.0, -3.0))
MITOS = (((7.0, -17.5, -9.0), (0.12, -0.45, 0.88), 0.3), ((-13.0, -11.0, 16.0), (0.2, -0.6, 0.77), -0.35), ((22.0, 4.0, 14.5), (-0.3, -0.7, 0.65), 0.9),
         ((23.5, -1.0, -13.0), (-0.2, -0.6, 0.77), 2.4), ((4.0, 5.0, 21.0), (0, -0.7, 0.7), 0.1), ((-3.0, -2.0, -20.0), (0, -0.5, 0.86), -0.2), ((9.0, 20.0, 1.0), (0.1, -0.8, 0.6), 1.2))
LYSOS = ((17.5, -15.0, 6.5), (11.0, -14.5, 1.5), (24.5, -8.5, 2.0), (-7.0, -15.5, -13.0), (24.0, -10.0, -5.5), (5.0, -14.0, 12.0))
PEROXS = ((21.0, -11.5, 9.0), (4.5, -13.5, 7.0), (-21.0, -14.0, 9.0), (19.0, -14.5, -8.0), (12.0, 4.0, -17.0))


def web(v):
    return [round(v.x, 4), round(v.z, 4), round(-v.y, 4)]


def record(m, spin):
    p, q, s = m.decompose()
    return [*web(p), round(q.x, 4), round(q.z, 4), round(-q.y, 4), round(q.w, 4), round(s.x, 4), round(spin, 3)]


SOLIDS, SIGHTS = [], []


def solid(kind, a, b=None, r=0.0, r2=0.0, n=(0, 0, 1), k=0.0):
    """สิ่งกีดขวาง ชนิด 0 แคปซูลมีรอยตัด 1 เปลือกทรงกลมมีช่องเปิด 2 เปลือกเฉพาะด้าน 3 ผนังเซลล์"""
    b = a if b is None else b
    SOLIDS.append([kind, *web(Vector(a)), *web(Vector(b)), r, r2, *web(Vector(n).normalized()), k])


def sight(name, size, at, reach):
    SIGHTS.append({"name": name, "size": size, "at": web(Vector(at)), "reach": reach})


def place_all():
    global CROWD
    build_movements()
    CROWD = build_crowd()
    KINDS.scope = "นิวเคลียส"
    dn.build_nucleus(NUC)
    solid(1, NUC, r=dn.LAMINA - 0.1, r2=dn.R + 0.25, n=dn.OPEN, k=dn.OPEN_COS)
    solid(0, NUC + Vector((0.2, 0.2, -0.4)), r=4.5, k=99)
    sight("นิวเคลียส", "กว้าง 24 m ของจริง 6 µm", NUC, 12.5)
    sight("นิวคลีโอลัส", "กว้าง 8.7 m ของจริง 2.2 µm", NUC + Vector((0.2, 0.2, -0.4)), 4.5)
    memory.note("นิวเคลียส")
    KINDS.scope = "ร่างแหเอนโดพลาซึมแบบขรุขระ"
    dm.build_rough_er(NUC)
    mid = dm.ray((dm.AZ[0] + dm.AZ[1]) / 2, math.pi / 2)
    solid(2, NUC, r=dm.ER_IN - 0.2, r2=dm.ER_IN + dm.ER_STEP * 5 + 0.5, n=mid, k=math.cos(math.radians(50)))
    sight("ร่างแหเอนโดพลาซึมแบบขรุขระ", "หกชั้น สูง 20 m ของจริง 5 µm", NUC + mid * 15, 6)
    KINDS.scope = "ร่างแหเอนโดพลาซึมแบบเรียบ"
    dm.build_smooth_er(SER)
    solid(0, SER - Vector((2.4, 0, 0)), SER + Vector((2.4, 0, 0)), 2.6, k=99)
    sight("ร่างแหเอนโดพลาซึมแบบเรียบ", "กว้าง 10 m ของจริง 2.5 µm", SER, 4)
    g = Vector((0.86, -0.36, 0.36)).normalized()
    KINDS.scope = "กอลจิคอมเพล็กซ์"
    dm.build_golgi(GOLGI, g)
    solid(0, GOLGI - g * 0.6, GOLGI + g * 0.6, 3.9, k=99)
    sight("กอลจิคอมเพล็กซ์", "กว้าง 9 m ของจริง 2.3 µm", GOLGI, 4.6)
    memory.note("ER กับกอลจิ")
    rnd = random.Random(2)
    mito = build_mito()
    build_mito_detail(mito)
    # แผงเฟืองจิ๋วบนตัวถัง ระหว่างซี่โครงกับคานยาว
    for k in range(12):
        x = -3.245 + 0.59 * k
        for j in range(10):
            an = GAP + (TAU - 2 * GAP) * (j + 0.5) / 10
            p = around(x, MITO_R + 0.05, an)
            mito.use(f"Movement{(k + j) % 4}", basis(p, (1, 0, 0), (0, p.y, p.z)))
    KINDS.tally["ไมโทคอนเดรียหนึ่งลำ"] = mito.total()
    spots = [pose(at, n, spin) for at, n, spin in MITOS]
    for m in spots:
        add_mito(m)
    while len(spots) < 17:
        at = Vector([rnd.uniform(-29, 29) for _ in range(3)])
        n = Vector((rnd.uniform(-0.5, 0.5), -0.7, rnd.uniform(0.2, 0.9)))
        m = pose(at, n, rnd.uniform(0, 3))
        ax = m.to_3x3() @ Vector((1, 0, 0))
        if clear([at + ax * k for k in (-3.6, -1.8, 0, 1.8, 3.6)], 2.4):
            spots.append(m)
            add_mito(m)
    KINDS.groups.append((mito.parts, spots))
    build_small()
    d2.bag_kinds()
    KINDS.scope = "ไลโซโซม"
    bags = [Vector(p) for p in LYSOS]
    scatter(bags, 17, 1.9, rnd)
    for at in bags:
        m = face(at, rnd.uniform(-0.4, 0.4))
        KINDS.put("Lysosome", m)
        d2.dress_lysosome(m, rnd)
        for s in (-1, 1):
            KINDS.put("LysoRoller", m @ Matrix.Translation((0.445 * s, -0.05, 0.1)) @ Matrix.Rotation(math.pi / 2, 4, "X") @ Matrix.Rotation(0.24 if s > 0 else 0, 4, "Z"), 0.7 * s)
        solid(0, at, r=1.3, k=99)
        sight("ไลโซโซม", "กว้าง 2.4 m ของจริง 0.6 µm", at, 1.3)
    KINDS.tally["ไลโซโซม"] //= len(bags)
    KINDS.scope = "เพอร์ออกซิโซม"
    bags = [Vector(p) for p in PEROXS]
    scatter(bags, 15, 1.7, rnd)
    for at in bags:
        m = face(at, 0)
        KINDS.put("Peroxisome", m)
        d2.dress_peroxisome(m, rnd)
        solid(0, at, r=1.1, k=99)
        sight("เพอร์ออกซิโซม", "กว้าง 2 m ของจริง 0.5 µm", at, 1.1)
    KINDS.tally["เพอร์ออกซิโซม"] //= len(bags)
    KINDS.scope = "เซนโทรโซม"
    for m in (Matrix.Translation(HUB) @ Matrix.Rotation(0.4, 4, "X"), Matrix.Translation(HUB + Vector((1.6, 0, 0.4))) @ Matrix.Rotation(math.pi / 2, 4, "Y")):
        KINDS.put("Barrel", m)
    solid(0, HUB, HUB + Vector((1.6, 0, 0.3)), 1.0, k=99)
    sight("เซนทริโอล", "ยาว 2 m ของจริง 0.5 µm", HUB, 1.6)
    for i in range(34):
        d = Vector([rnd.gauss(0, 1) for _ in range(3)]).normalized()
        KINDS.put("SatelliteCog", pose(HUB + Vector((0.7, 0, 0.2)) + d * rnd.uniform(1.75, 2.2), d, i), rnd.choice((-1, 1)) * 0.8)
    memory.note("ชิ้นเล็ก")
    d2.build_detail(NUC, pose(GOLGI, g) @ Matrix.Translation((0, 0, -dm.GAPZ * 2.5)), HUB, rnd)
    memory.note("ชิ้นละเอียด")
    KINDS.scope = "โครงร่างเซลล์"
    rails(rnd)
    cables(rnd)
    for i in range(70):
        t = i / 69
        KINDS.put("Vesicle", pose(Vector((4.5, -9.5, -4.0)).lerp(Vector((11.0, -8.0, -5.0)), t) + Vector([rnd.uniform(-1.6, 1.6) for _ in range(3)]), (0, 0, 1), i, rnd.uniform(0.7, 1.1)))
    _, edges, _ = geodesic(WALL - 1.1, 4)
    for a, b in edges:
        d = b - a
        q = basis(a, a, d)
        KINDS.put("WallBay", q @ Matrix.Diagonal((1, 1, d.length, 1)))
    solid(3, (0, 0, 0), r=WALL - 1.5)


def add_mito(m):
    at, ax, up = m.to_translation(), (m.to_3x3() @ Vector((1, 0, 0))), (m.to_3x3() @ Vector((0, 0, 1)))
    solid(0, at - ax * HALF, at + ax * HALF, MITO_R + 0.12, 0, up, TOP + 0.12)
    sight("ไมโทคอนเดรีย", "ยาว 10 m ของจริง 2.5 µm", at, 4.6)


def face(at, roll):
    """หันด้านที่ผ่าไว้เข้าหาจุดเริ่มของยาน"""
    back = (at - START).normalized()
    side = back.cross(Vector((0, 0, 1))).normalized()
    return Matrix.Translation(at) @ Matrix((side, back, side.cross(back))).transposed().to_4x4() @ Matrix.Rotation(roll, 4, "Y")


def clear(points, r):
    """ที่ตรงนี้ว่างพอไหม ไม่ชนของเดิม ไม่ทะลุผนัง ไม่บังจุดเริ่ม"""
    if any(p.length > WALL - 2.2 - r or (p - START).length < 6 + r for p in points):
        return False
    # เว้นทางหน้านิวเคลียสกับหน้ากอลจิ ให้ยานเห็นและเข้าได้
    for c, d in ((NUC, dn.OPEN), (GOLGI, Vector((-0.1, -0.95, 0.3)))):
        if any(0 < (p - c).dot(d) < 27 and ((p - c) - d * (p - c).dot(d)).length < 6.5 + r for p in points):
            return False
    return not any(blocked(p, r) for p in points)


def scatter(found, count, r, rnd):
    """หาที่ว่างเพิ่มจนครบ"""
    for _ in range(4000):
        if len(found) >= count:
            return
        p = Vector([rnd.uniform(-31, 31) for _ in range(3)])
        if clear([p], r) and all((p - q).length > r * 2 for q in found):
            found.append(p)


def cables(rnd):
    """สายเคเบิลกับเชือกเส้นใยขนาดกลาง พาดข้ามเซลล์ หลบออร์แกเนลล์ มีปลอกรัดเป็นช่วง"""
    parts, clamps, made = [], Frame("brass"), 0
    for _ in range(1500):
        if made >= 95:
            break
        a, b = (Vector([rnd.gauss(0, 1) for _ in range(3)]).normalized() * rnd.uniform(12, WALL - 1.4) for _ in range(2))
        if not 9 < (a - b).length < 34:
            continue
        w = [Vector([rnd.uniform(-1.6, 1.6) for _ in range(3)]) for _ in range(3)]
        n = 34
        path = [a.lerp(b, i / n) + sum((w[k] * math.sin(math.pi * (k + 1) * i / n) for k in range(3)), Vector()) for i in range(n + 1)]
        if any(p.length > WALL - 1.0 or (p - START).length < 4 or blocked(p, 0.1) for p in path):
            continue
        made += 1
        r = rnd.choice((0.015, 0.022, 0.032))
        parts.append(tube("cable", path, r, rnd.choice(("steel", "teal", "rose", "ochre", "copper")), 5))
        for i in range(3, n, 5):
            clamps.disc(path[i], path[i + 1] - path[i - 1], r * 1.7, r * 2, 0, 7)
    KINDS.add("Cables", join("Cables", [clamps.done(), *parts]))
    KINDS.put("Cables", Matrix.Identity(4))
    print("ส่งออก สายเคเบิล", made, "เส้น")


def blocked(p, more=0.0):
    for kind, *v in SOLIDS:
        a, b = Vector(v[0:3]), Vector(v[3:6])
        q = Vector(web(p))
        if kind == 0:
            t = max(0, min(1, (q - a).dot(b - a) / max(1e-6, (b - a).length_squared)))
            if (q - a.lerp(b, t)).length < v[6] + 0.35 + more:
                return True
        elif kind in (1, 2) and v[6] - more < (q - a).length < v[7] + 0.4 + more or kind == 1 and (q - a).length < v[7] + 0.4 + more:
            side = (q - a).normalized().dot(Vector(v[8:11])) - v[11]
            if kind == 1 or side > -0.12 - more / 14:
                return True
    return False


def rails(rnd):
    """รางแผ่จากเซนทริโอลไปถึงผนังเซลล์ หลบทุกออร์แกเนลล์"""
    keep = [s for s in SOLIDS if (Vector(s[1:4]) - Vector(web(HUB))).length > 0.1]
    all_solids, SOLIDS[:] = SOLIDS[:], keep
    n, tracks = 150, 0
    for i in range(n):
        z = 1 - 2 * (i + 0.5) / n
        a, r = i * 2.399963229728653, math.sqrt(1 - z * z)
        d = Vector((r * math.cos(a), r * math.sin(a), z))
        length = 1.4
        while (HUB + d * length).length < WALL - 1.6 and not blocked(HUB + d * length):
            length += 0.3
        if length < 9:
            continue
        tracks += 1
        q = d.orthogonal()
        KINDS.put("GammaRing", basis(HUB + d * 1.4, q, d))
        for k in range(int((length - 1.4) / SEG)):
            KINDS.put("Rail", basis(HUB + d * (1.4 + k * SEG), q, d))
        for t in (0.25, 0.55, 0.85):
            s = 1.4 + (length - 1.8) * (t + rnd.uniform(-0.1, 0.1))
            up = Vector([rnd.gauss(0, 1) for _ in range(3)])
            KINDS.put("Walker", basis(HUB + d * s, d * rnd.choice((-1, 1)), up))
    SOLIDS[:] = all_solids
    print("ส่งออก ราง", tracks, "เส้น")


def main():
    start()
    bpy.context.preferences.edit.use_global_undo = False
    place_all()
    rig = build_sub()
    memory.note("ยานดำน้ำ")
    out = os.path.join(ROOT, "public", "models")
    raw, kinds = array.array("f"), {}

    def block(rows):
        first = len(raw) // 10
        for m, spin in rows:
            raw.extend(record_scaled(m, spin))
        return [first, len(raw) // 10 - first]
    for k, v in KINDS.meta.items():
        kinds[k] = {**{x: y for x, y in v.items() if y}, "at": block(KINDS.places[k])}
    groups = []
    for parts, spots in KINDS.groups:
        by = {}
        for k, m, spin in parts:
            by.setdefault(k, []).append((m, spin))
        groups.append({"parts": {k: block(v) for k, v in by.items()}, "at": block([(m, 0) for m in spots])})
    data = {"wall": WALL, "start": web(START), "kinds": kinds, "groups": groups, "crowd": CROWD, "solids": [x for s in SOLIDS for x in s], "sights": SIGHTS,
            "rig": [{"kind": k, "at": web(Vector(p)), "axis": web(Vector(a)), "rate": round(w, 3)} for k, p, a, w in rig]}
    with open(os.path.join(out, "dive.json"), "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(out, "dive.bin"), "wb") as fh:
        raw.tofile(fh)
    print("ส่งออก วาง", len(raw) // 10, "จุด จาก", len(KINDS.mesh), "แบบ")
    for k, n in KINDS.tally.items():
        print("ส่งออก ชิ้นส่วน", k, f"{n:,}")
    for k, ob in KINDS.mesh.items():
        print("ส่งออก  ", k, sum(len(p.vertices) - 2 for p in ob.data.polygons), "x", len(KINDS.places[k]), "ชิ้นย่อย", KINDS.pieces[k])
    export("dive.glb", list(KINDS.mesh.values()), uv=False)
    save("dive.blend")
    memory.note("เสร็จ")


def record_scaled(m, spin):
    """คานผนังยืดตามแกนเดียว เก็บสเกลแกน z แยก"""
    r = record(m, spin)
    s = m.to_scale()
    return [*r[:7], round(s.x, 4), round(s.z, 4), r[8]]


main()

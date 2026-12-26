"""ชิ้นเล็กของเซลล์เครื่องจักร ไมโทคอนเดรีย ไลโซโซม เพอร์ออกซิโซม เซนทริโอล ราง และตัวขนส่ง"""
from machine import *  # noqa: F403


def capsule_ring(x, r, half, a0, a1, n=26):
    k = r if abs(x) <= half else math.sqrt(max(0.0, r * r - (abs(x) - half) ** 2))
    return [Vector((x, k * math.sin(a0 + (a1 - a0) * i / n), k * math.cos(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def mitochondrion():
    """ไมโทคอนเดรีย เครื่องปั่นไฟ คริสตีเป็นแผ่นสเตเตอร์พันขดลวด เครื่องสร้าง ATP เป็นโรเตอร์ มีไฟแล่นระหว่างแผ่น"""
    half, r, gap = 0.78, 0.42, math.radians(62)
    parts = []

    def skin(rr, mat, thick):
        def f(u, v):
            x = (half + rr) * (2 * v - 1)
            k = rr if abs(x) <= half else math.sqrt(max(0.0, rr * rr - (abs(x) - half) ** 2))
            a = gap + (TAU - 2 * gap) * u
            return Vector((x, k * math.sin(a), k * math.cos(a))), (u, v)
        ob = grid("skin", 40, 40, f, mat)
        clean(ob, 1e-4)
        return modify(ob, "SOLIDIFY", thickness=thick, offset=0)
    parts += [skin(r, "film_orange", 0.012), skin(r - 0.06, "film_orange", 0.01)]
    for k in range(13):
        x = -half - 0.27 + (2 * half + 0.54) * k / 12
        parts.append(tube("rib", capsule_ring(x, r + 0.012, half, gap, TAU - gap), 0.014, "steel_light", 7))
    for a in (gap, TAU - gap, math.radians(110), math.pi, TAU - math.radians(110)):
        line = []
        for i in range(31):
            x = (half + r * 0.97) * (2 * i / 30 - 1)
            k = r + 0.014 if abs(x) <= half else math.sqrt(max(0.0, (r + 0.014) ** 2 - (abs(x) - half) ** 2))
            line.append(Vector((x, k * math.sin(a), k * math.cos(a))))
        parts.append(tube("spar", line, 0.022 if a in (gap, TAU - gap) else 0.012, "brass" if a in (gap, TAU - gap) else "steel", 7))
    turbine = hide(join("Turbine", [
        ring_gear(0.034, 10, 0.014, 0.022, "steel"), tube("sh", [(0, 0, 0), (0, 0, 0.06)], 0.007, "steel_light", 6),
        *[ball("lobe", 0.017, (0.02 * math.cos(TAU * i / 6), 0.02 * math.sin(TAU * i / 6), 0.074), "brass" if i % 2 else "teal", 2) for i in range(6)],
        ball("spark", 0.0085, (0, 0, 0.096), "arc_warm", 1)]))
    spots, plates_x = [], []
    for i in range(9):
        d = 1 if i % 2 else -1
        x = -half - 0.12 + (2 * half + 0.24) * i / 8
        plates_x.append(x)

        def f(u, v, x=x, d=d):
            a, k = u * TAU, 0.345 * v
            y, z = k * math.sin(a), k * math.cos(a)
            y = min(y, 0.12) if d > 0 else max(y, -0.12)
            return Vector((x + 0.012 * math.sin(z * 14 + i), y, min(z, 0.2))), (u, v)
        parts.append(modify(grid("crista", 30, 5, f, "orange", wrap_u=True), "SOLIDIFY", thickness=0.034, offset=0))
        edge = 0.125 * d
        parts.append(coil((x, edge, -0.27), (x, edge, 0.19), 0.034, 11, 0.0075))
        parts.append(tube("lip", [(x, -0.27 * d, 0.205), (x, 0.0, 0.215), (x, edge, 0.2)], 0.016, "copper", 7))
        for j in range(3):
            for lean in (-1, 1):
                spots.append((Vector((x + lean * 0.03, edge - d * 0.12 * j, 0.215)), Vector((lean * 0.55, 0.1 * d, 1))))
        for j in range(3):
            for lean in (-1, 1):
                spots.append((Vector((x + lean * 0.03, edge + d * 0.02, 0.1 - 0.13 * j)), Vector((lean * 0.7, d, 0.15))))
    parts.append(tube("bus", [(-half - 0.3, 0, -0.33), (half + 0.3, 0, -0.33)], 0.03, "copper", 10))
    for s in (-1, 1):
        parts.append(moved(gear(0.2, 20, 0.04, "brass"), (s * (half + r + 0.015), 0, 0), (s, 0, 0)))
        parts.append(moved(ring_gear(0.3, 30, 0.25, 0.035, "steel"), (s * (half + 0.29), 0, 0), (s, 0, 0)))
    body = hide(join("Mito", parts))
    arcs = hide(join("MitoArcs", [bolt((plates_x[i], 0.1 * (-1) ** i, 0.23), (plates_x[i + 1], -0.1 * (-1) ** i, 0.31), "arc", 0.0085, 0.22, 7, seed=i) for i in range(8)]))
    return body, arcs, turbine, spots


def put_mito(kit_parts, at, normal, spin=0.0, scale=1.0):
    body, arcs, turbine, spots = kit_parts
    m = Matrix.Translation(Vector(at)) @ Vector(normal).to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(spin, 4, "Z") @ Matrix.Scale(scale, 4)
    for src in (body, arcs):
        stamp(src, m)
    for p, n in spots:
        stamp(turbine, m @ Matrix.Translation(p) @ n.to_track_quat("Z", "Y").to_matrix().to_4x4())


def cage(r, level, film, frame, joint, skip=None):
    """ถุงเยื่อในกรงโครงเหล็ก"""
    pts, edges, _ = geodesic(r, level)
    if skip:
        # ด้านหน้าเปิดให้เห็นเครื่องข้างใน เหลือโครงรอบขอบ
        edges = [e for e in edges if not (skip(e[0]) and skip(e[1]))]
        pts = [p for p in pts if any((p - q).length < 1e-4 for e in edges for q in e)]
    skip = skip or (lambda p: False)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=r * 0.965)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if skip(f.calc_center_median())], context="FACES")
    parts = [new_object("film", bm, film), beams("frame", edges, r * 0.032, frame, 7)]
    parts += [ball("j", r * 0.06, p, joint, 1) for p in pts]
    return parts


def lysosome():
    """ไลโซโซม ถังย่อยมีเฟืองบดสองตัวขบกัน"""
    r = 0.34
    parts = cage(r, 2, "film_green", "steel_light", "brass", lambda p: -p.normalized().y > 0.3)
    for x, spin in ((-0.128, 0.0), (0.128, 0.22)):
        parts.append(moved(gear(0.137, 14, 0.09, "steel_light" if x < 0 else "brass", "copper", 4), (x, -0.1, 0.02), (0, -1, 0), spin=spin))
    rnd = random.Random(3)
    for i in range(16):
        p = Vector((rnd.uniform(-0.12, 0.12), rnd.uniform(-0.2, 0.02), (0.2 if i % 2 else -0.2) + rnd.uniform(-0.04, 0.04)))
        parts.append(ball("bit", rnd.uniform(0.018, 0.04), p, ("arc_green", "rose", "ochre", "green")[i % 4], 1))
    parts.append(ball("acid", 0.2, (0, 0.02, -0.21), "arc_green", 3, (1, 0.8, 0.3)))
    parts.append(moved(ring_gear(r * 1.06, 44, r * 0.99, 0.035, "green"), (0, 0, 0), (0, 1, 0)))
    return hide(join("Lysosome", parts))


def peroxisome():
    """เพอร์ออกซิโซม แกนผลึกเป็นตับตัวเก็บประจุ มีไฟแล่น"""
    r = 0.27
    parts = cage(r, 2, "film_gold", "brass", "steel_light", lambda p: -p.normalized().y > 0.3)
    for k in range(6):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        bmesh.ops.transform(bm, matrix=Matrix.Translation((-0.1 + 0.04 * k, 0, 0)) @ Matrix.Diagonal((0.018, 0.2, 0.22, 1)), verts=bm.verts)
        parts.append(new_object("plate", bm, "steel" if k % 2 else "copper", smooth=False))
    parts += [bolt((-0.1 + 0.04 * k, -0.11, 0.1), (-0.06 + 0.04 * k, -0.11, -0.06), "arc", 0.005, 0.25, 6, seed=k, branch=False) for k in range(5)]
    return hide(join("Peroxisome", parts))


def centrosome():
    """เซนทริโอลคู่ตั้งฉาก ผนังท่อสามเก้าชุด รัดด้วยเฟือง เป็นดุมที่รางทุกเส้นแผ่ออกมา"""
    def barrel():
        parts = []
        for k in range(9):
            a = TAU * k / 9
            for m in range(3):
                b, rr = a + m * 0.2, 0.125 + m * 0.032
                parts.append(tube("t", [(rr * math.cos(b), rr * math.sin(b), -0.26), (rr * math.cos(b), rr * math.sin(b), 0.26)], 0.021, ("steel_light", "blue", "steel_light")[m], 7))
            parts.append(tube("spoke", [(0, 0, 0), (0.12 * math.cos(a), 0.12 * math.sin(a), 0)], 0.009, "copper", 5))
        parts += [moved(ring_gear(0.24, 27, 0.2, 0.04, "brass"), (0, 0, z)) for z in (-0.17, 0.17)]
        parts.append(ball("hub", 0.045, (0, 0, 0), "arc", 2))
        return parts
    a = join("a", barrel())
    b = moved(join("b", barrel()), (0.36, 0, 0.12), (1, 0, 0.15))
    parts = [a, b]
    rnd = random.Random(7)
    for i in range(30):
        d = Vector([rnd.gauss(0, 1) for _ in range(3)]).normalized()
        parts.append(moved(ring_gear(0.05, 9, 0.025, 0.02, "ochre"), d * rnd.uniform(0.42, 0.52) + Vector((0.16, 0, 0.05)), d))
    return hide(join("Centrosome", parts))


def rail_segment(length=0.64):
    """ไมโครทิวบูล โปรโตฟิลาเมนต์สิบสามแถวเป็นท่อเฟือง"""
    parts = []
    for k in range(13):
        a = TAU * k / 13
        parts.append(tube("p", [(0.034 * math.cos(a), 0.034 * math.sin(a), length * i / 8) for i in range(9)], 0.0092, "steel_light" if k % 2 else "blue", 5, radii=[1.12 if i % 2 else 0.86 for i in range(9)]))
    parts.append(moved(ring_gear(0.058, 13, 0.043, 0.02, "brass"), (0, 0, length / 2)))
    ob = join("Rail", parts)
    for p in ob.data.polygons:
        if len(p.vertices) > 4:
            p.use_smooth = False  # หน้าตัดปลายท่อ ถ้าเกลี่ยรวมจะเห็นรอยต่อดำ
    return hide(ob)


def vesicle():
    """เวสิเคิลลอยระหว่าง ER กับกอลจิ ถุงเยื่อในกรงโครงเหล็ก"""
    rnd = random.Random(8)
    return hide(join("Vesicle", cage(0.13, 2, "film_peach", "steel_light", "brass") + [ball("cargo", 0.032, [rnd.uniform(-0.06, 0.06) for _ in range(3)], "teal", 1) for _ in range(6)]))


def walker():
    """ไคนีซิน ขากลสองข้างมีข้อพับ เท้าหนีบราง ก้านเกลียวลากถุงในกรง · ราง อยู่ตามแกน x ที่ z ศูนย์"""
    parts = []
    for foot, knee, hip in (((-0.075, 0.0, 0.058), (-0.075, 0.02, 0.13), (-0.01, 0, 0.17)), ((0.075, 0.0, 0.058), (0.06, -0.02, 0.135), (0.01, 0, 0.17))):
        parts.append(moved(ring_gear(0.026, 9, 0.011, 0.022, "copper"), foot))
        parts += [tube("shin", [foot, knee], 0.009, "steel_light", 7), tube("thigh", [knee, hip], 0.0105, "rose", 7), ball("knee", 0.016, knee, "brass", 2)]
    parts.append(moved(gear(0.034, 12, 0.02, "brass"), (0, -0.012, 0.172), (0, -1, 0)))
    parts += [coil((0, 0, 0.18), (0, 0, 0.3), 0.012, 5, 0.006, "rose"), ball("lamp", 0.014, (0, -0.03, 0.172), "arc_warm", 1)]
    bag = cage(0.13, 2, "film_peach", "steel_light", "brass")
    rnd = random.Random(5)
    bag += [ball("cargo", 0.03, [rnd.uniform(-0.06, 0.06) for _ in range(3)], "teal", 1) for _ in range(7)]
    parts += [moved(o, (0, 0, 0.425)) for o in bag]
    return hide(join("Walker", parts))

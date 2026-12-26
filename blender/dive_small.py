"""ไลโซโซม เพอร์ออกซิโซม เซนทริโอล รางไมโครทิวบูล ไคนีซิน เวสิเคิล และโครงผนังเซลล์"""
from dive_kit import *  # noqa: F403
from dive_train import swing


def cage(r, level, film, bar, mat, joint, cut=0.42):
    """ถุงเยื่อในโครงทรงกลม ผ่าด้านหน้า (-y) มีวงแหวนรัดขอบรอยผ่า"""
    pts, edges, _ = geodesic(r, level)
    front = lambda p: -p.normalized().y > cut  # noqa: E731
    f, nuts = Frame(mat), Frame(joint)
    for a, b in edges:
        if not (front(a) or front(b)):
            f.ibeam(a, b, bar, bar * 1.3, a)
    for p in pts:
        if not front(p):
            nuts.disc(p * 1.01, p, bar * 1.5, bar * 0.6, 0, 8)
    ring_r, y = r * math.sqrt(1 - cut * cut), -r * cut
    for q in (0.0, bar * 2):
        f.disc((0, y - q, 0), (0, 1, 0), ring_r + bar, bar, ring_r - bar * 0.6, 40)
    nuts.ring((0, y - bar * 2.5, 0), (0, -1, 0), ring_r + bar * 0.3, 28, bar * 0.28)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=r * 0.965)
    bmesh.ops.delete(bm, geom=[q for q in bm.faces if front(q.calc_center_median())], context="FACES")
    return [f.done(), nuts.done(), new_object("film", bm, film)]


def lysosome():
    """ไลโซโซมกว้าง 2.4 เมตร (ของจริง 0.6 ไมโครเมตร) เครื่องบดสองเพลา"""
    r = 1.2
    parts = cage(r, 2, "film_green", 0.055, "steel_light", "brass")
    f, nuts = Frame("steel"), Frame("brass")
    for y in (-0.52, 0.42):
        f.girder((-1.0, y, 0.1), (1.0, y, 0.1), 0.12, 12).girder((0, y, -0.95), (0, y, 0.95), 0.12, 10, (0, 1, 0))
        for x in (-0.47, 0.47):
            f.disc((x, y, 0.1), (0, 1, 0), 0.16, 0.1, 0.06, 14)
            nuts.ring((x, y - 0.05, 0.1), (0, -1, 0), 0.12, 8, 0.016)
    for x in (-0.55, 0.55):
        f.path([(x * 1.35, 0, 1.0), (x, 0, 0.62)], 0.8, 0.03)
    parts += [f.done(), nuts.done(), ball("acid", 0.72, (0, 0.02, -0.78), "arc_green", 3, (1, 0.9, 0.26))]
    rnd = random.Random(3)
    for i in range(18):
        z = 0.72 + rnd.uniform(-0.1, 0.12) if i % 2 else -0.68
        parts.append(ball("bit", rnd.uniform(0.04, 0.1), (rnd.uniform(-0.35, 0.35), rnd.uniform(-0.3, 0.3), z), ("rose", "ochre", "green")[i % 3], 1))
    return join("Lysosome", parts)


def roller():
    """ลูกบด แผ่นฟันซ้อนเหลื่อมเจ็ดแผ่นบนเพลาเดียว"""
    parts = [tube("shaft", [(0, 0, -0.52), (0, 0, 0.52)], 0.07, "steel_light", 10)]
    for k in range(7):
        parts.append(moved(ring_gear(0.47, 13, 0.07, 0.075, "steel_light" if k % 2 else "brass", 0.09, bevel=False), (0, 0, -0.36 + 0.12 * k), spin=k * 0.14))
    return join("LysoRoller", parts)


def peroxisome():
    """เพอร์ออกซิโซมกว้าง 2 เมตร (ของจริง 0.5 ไมโครเมตร) แกนผลึกเอนไซม์เป็นตับตัวเก็บประจุ"""
    parts = cage(1.0, 2, "film_gold", 0.048, "brass", "steel_light")
    f, cu, pot = Frame("steel"), Frame("copper"), Frame("enamel")
    for k in range(9):
        x = -0.4 + 0.1 * k
        (cu if k % 2 else f).box((x, -0.3, 0), (x, 0.3, 0), 0.035, 0.8)
    for y in (-0.33, 0.33):
        for z in (-0.42, 0.42):
            f.box((-0.52, y, z), (0.52, y, z), 0.05, 0.05)
            for k in range(9):
                pot.disc((-0.4 + 0.1 * k, y, z), (1, 0, 0), 0.045, 0.05, 0, 8)
    for s in (-1, 1):
        f.box((0.5 * s, 0, -0.42), (0.75 * s, 0, -0.55), 0.06, 0.06).box((0.5 * s, 0, 0.42), (0.75 * s, 0, 0.55), 0.06, 0.06)
    parts += [f.done(), cu.done(), pot.done()]
    rnd = random.Random(6)
    for k in range(8):
        x = -0.4 + 0.1 * k
        parts.append(tube("arc", [(x + 0.1 * i / 7, -0.32 + rnd.uniform(-0.03, 0.03), 0.3 - 0.08 * i + rnd.uniform(-0.04, 0.04)) for i in range(8)], 0.007, "arc", 4))
    return join("Peroxisome", parts)


def barrel():
    """เซนทริโอลยาว 2 เมตร กว้าง 90 เซนติเมตร ท่อสามเก้าชุด ล้อเกวียนข้างใน"""
    f, cu, nuts, parts = Frame("steel_light"), Frame("copper"), Frame("brass"), []
    for k in range(9):
        a = TAU * k / 9
        for m in range(3):
            b, rr = a + m * 0.2, 0.3 + m * 0.055
            parts.append(tube("t", [(rr * math.cos(b), rr * math.sin(b), -1.0), (rr * math.cos(b), rr * math.sin(b), 1.0)], 0.05, ("steel_light", "blue", "steel_light")[m], 8))
        for z in [-0.9 + 0.2 * i for i in range(10)]:
            cu.box((0, 0, z), (0.26 * math.cos(a), 0.26 * math.sin(a), z), 0.018, 0.03)
    for z in (-0.7, -0.05, 0.6):
        f.disc((0, 0, z), (0, 0, 1), 0.52, 0.07, 0.46, 36)
        nuts.ring((0, 0, z + 0.035), (0, 0, 1), 0.49, 18, 0.014)
    parts += [f.done(), cu.done(), nuts.done(), tube("hub", [(0, 0, -1.0), (0, 0, 1.0)], 0.06, "arc", 8)]
    return join("Barrel", parts)


SEG = 2.56


def rail():
    """ไมโครทิวบูลหนา 10 เซนติเมตร (ของจริง 25 นาโนเมตร) สิบสามแถว มีบั้งทุก 8 นาโนเมตรให้ขากลเกาะ"""
    n, parts = 24, []
    for k in range(13):
        a = TAU * k / 13
        parts.append(tube("p", [(0.041 * math.cos(a), 0.041 * math.sin(a), SEG * i / n) for i in range(n + 1)], 0.0112, "steel_light" if k % 2 else "blue", 3, radii=[1.1 if i % 2 else 0.8 for i in range(n + 1)]))
    parts.append(moved(ring_gear(0.075, 16, 0.052, 0.04, "brass", bevel=False), (0, 0, SEG / 2)))
    ob = join("Rail", parts)
    return ob


def vesicle_parts(r=0.18):
    _, edges, _ = geodesic(r, 2)
    pts, _, _ = geodesic(r, 2)
    f, nuts = Frame("steel_light"), Frame("brass")
    for a, b in edges:
        f.box(a, b, r * 0.035, r * 0.05, a)
    for p in pts:
        nuts.disc(p, p, r * 0.05, r * 0.03, 0, 6)
    return [f.done(), nuts.done(), ball("film", r * 0.95, mat="film_peach", detail=3)]


def walker():
    """ไคนีซิน ก้าวละ 3.2 เซนติเมตร เท้าหนีบราง ก้านเกลียวยาว 32 เซนติเมตรลากถุง · ราง อยู่แกน x"""
    parts = []
    for leg, (foot, knee, hip) in enumerate((((-0.032, 0, 0.066), (-0.03, 0.008, 0.095), (-0.004, 0, 0.118)), ((0.032, 0, 0.066), (0.024, -0.008, 0.097), (0.004, 0, 0.118)))):
        f, nuts = Frame("steel_light", "ขา"), Frame("brass", "ขา")
        f.box(foot, knee, 0.009, 0.007).box(knee, hip, 0.008, 0.007).disc(foot, (0, 1, 0), 0.013, 0.02, 0.004, 10)
        nuts.disc(knee, (0, 1, 0), 0.007, 0.016, 0, 8)
        for s in (-1, 1):
            f.box((foot[0], 0.009 * s, 0.064), (foot[0], 0.02 * s, 0.046), 0.008, 0.005)
        parts.append(swing(piece(join("leg", [f.done(), nuts.done()]), f"ขาข้างที่ {leg + 1}", "steel_light"), -0.118, 0.0, 8.0, 0.5, math.pi * leg))
    parts.append(moved(ring_gear(0.015, 12, 0.004, 0.008, "brass", bevel=False), (0, 0, 0.118), (0, 1, 0)))
    n = 90
    parts += [tube("stalk", [(0.006 * math.cos(TAU * 11 * i / n), 0.006 * math.sin(TAU * 11 * i / n), 0.122 + 0.3 * i / n) for i in range(n + 1)], 0.0032, "rose", 4), ball("lamp", 0.005, (0, -0.012, 0.118), "arc_warm", 1)]
    parts += [moved(o, (0, 0, 0.6)) for o in vesicle_parts()]
    ob = join("Walker", parts)
    ob.data.transform(Matrix.Rotation(-math.pi / 2, 4, "Y"))
    return ob


def wall_bay():
    """โครงแอกทินใต้เยื่อหุ้มเซลล์ คานถักยาวหนึ่งหน่วย ยืดตามช่วง"""
    f = Frame("rose")
    f.girder((0, 0, 0), (0, 0, 1), 0.24, 12, (1, 0, 0), 0.16)
    return f.done()


def build_small():
    KINDS.add("Lysosome", lysosome(), 40)
    KINDS.add("LysoRoller", roller(), 26)
    KINDS.add("Peroxisome", peroxisome(), 40)
    KINDS.add("Barrel", barrel())
    KINDS.add("SatelliteCog", cog(0.16, 16, 0.05, "ochre", 4), 20)
    KINDS.add("Rail", rail(), 6, "RailLow", 60)
    low = Frame("blue")
    low.disc((0, 0, SEG / 2), (0, 0, 1), 0.052, SEG, 0, 7)
    KINDS.add("RailLow", low.done())
    KINDS.add("Walker", walker(), 7, "VesicleLow", 34)
    lowv = ball("v", 0.18, (-0.6, 0, 0), "film_peach", 1)
    KINDS.add("VesicleLow", lowv)
    KINDS.add("Vesicle", join("Vesicle", vesicle_parts()), 10, "BubbleLow", 34)
    KINDS.add("BubbleLow", ball("b", 0.18, mat="film_peach", detail=1))
    KINDS.add("WallBay", wall_bay(), 11, "WallBayLow", 46)
    low = Frame("rose")
    for k in range(3):
        o = Vector((math.cos(TAU * k / 3), math.sin(TAU * k / 3), 0)) * 0.12
        low.box(o, o + Vector((0, 0, 1)), 0.045, 0.045, o)
    KINDS.add("WallBayLow", low.done())

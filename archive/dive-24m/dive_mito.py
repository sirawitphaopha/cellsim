"""ไมโทคอนเดรีย เครื่องปั่นไฟยาว 10 เมตร เส้นผ่านศูนย์กลาง 3.2 เมตร (ของจริง 2.5 และ 0.8 ไมโครเมตร)"""
from dive_kit import *  # noqa: F403

R, HALF = 1.6, 3.4
GAP = math.radians(60)
CRISTAE, STEP = 20, 0.33


def around(x, r, a):
    """จุดบนผิวแคปซูลที่ตำแหน่ง x มุม a นับจากด้านบน"""
    k = r if abs(x) <= HALF else math.sqrt(max(0.0, r * r - (abs(x) - HALF) ** 2))
    return Vector((x, k * math.sin(a), k * math.cos(a)))


def arc(x, r, a0, a1, n):
    return [around(x, r, a0 + (a1 - a0) * i / n) for i in range(n + 1)]


def along(r, a, n=44):
    top = HALF + r * 0.985
    return [around(top * math.sin(math.pi / 2 * (2 * i / n - 1)), r, a) for i in range(n + 1)]


def hull_low():
    """ตัวถังมองจากไกล เหลือซี่หลักกับผิว"""
    f = Frame("steel_light")
    for k in range(9):
        x = -4.6 + 9.2 * k / 8
        f.path(arc(x, R, GAP, TAU - GAP, 10), 0.06, 0.12)
    for k in (0, 5, 10):
        f.path(along(R, GAP + (TAU - 2 * GAP) * k / 10, 14), 0.12, 0.14)

    def skin(u, v):
        a = GAP + (TAU - 2 * GAP) * u
        return around((HALF + R * 0.97) * math.sin(math.pi / 2 * (2 * v - 1)), R - 0.05, a), (u, v)
    return join("MitoHullLow", [f.done(), grid("skin", 14, 16, skin, "film_orange")])


def hull():
    parts = []
    ribs, thin, nuts = Frame("steel_light"), Frame("steel"), Frame("brass")
    for k in range(17):
        x = -4.72 + 9.44 * k / 16
        far = 1.0 if abs(x) <= HALF else around(x, R, 1).yz.length / R
        if far < 0.3:
            continue
        n = max(8, round(22 * far))
        ribs.lattice(arc(x, R, GAP, TAU - GAP, n), arc(x, R - 0.13, GAP, TAU - GAP, n), 0.034)
        for p, q in zip(arc(x, R + 0.02, GAP, TAU - GAP, n)[::2], arc(x, 1.0, GAP, TAU - GAP, n)[::2]):
            nuts.bolt(p, p - q, 0.02)
    # คานตามยาวตัวไอ กับโครงผนังชั้นในที่ค้ำห่างจากชั้นนอก
    for k in range(11):
        a = GAP + (TAU - 2 * GAP) * k / 10
        edge = k in (0, 10)
        pts, inner = along(R - 0.02, a), along(R - 0.27, a)
        for i in range(len(pts) - 1):
            up = Vector((0, pts[i].y, pts[i].z))
            (ribs if edge else thin).ibeam(pts[i], pts[i + 1], 0.11 if edge else 0.07, 0.15 if edge else 0.09, up)
            thin.box(inner[i], inner[i + 1], 0.03, 0.045, up)
            if i % 4 == 0:
                thin.box(pts[i], inner[i], 0.025, 0.025)
    parts += [ribs.done(), thin.done(), nuts.done()]
    for r, mat in ((R - 0.02, "film_orange"), (R - 0.28, "film_orange")):
        def f(u, v, r=r):
            a = GAP + (TAU - 2 * GAP) * u
            return around((HALF + r * 0.985) * math.sin(math.pi / 2 * (2 * v - 1)), r, a), (u, v)
        parts.append(grid("skin", 34, 44, f, mat))
    # บัสบาร์ทองแดงตามท้องเรือ บนลูกถ้วยฉนวน
    for y in (-0.35, 0.35):
        parts.append(tube("bus", [(-3.5, y, -1.22), (3.5, y, -1.22)], 0.035, "copper", 8))
        for i in range(8):
            parts.append(lathe("pot", [(0.02, -1.33), (0.06, -1.31), (0.035, -1.29), (0.06, -1.27), (0.035, -1.255)], "enamel", 8, (-3.3 + 6.6 * i / 7, y, 0)))
    return join("MitoHull", parts)


TOP, SIDE = 0.34, 0.52


def crista():
    """คริสตี แผ่นเยื่อสองชั้นห่าง 12 เซนติเมตร ขึงบนกรอบ มีขดลวดสเตเตอร์กับบัสบาร์ตามขอบ แกนหนาอยู่ตาม x"""
    r = R - 0.3
    left = -math.sqrt(r * r - TOP * TOP)
    outline = [Vector((0, left, TOP)), Vector((0, SIDE, TOP)), Vector((0, SIDE, -math.sqrt(r * r - SIDE * SIDE)))]
    a0, a1 = math.atan2(outline[2].z, outline[2].y), math.atan2(TOP, left) - TAU
    outline += [Vector((0, r * math.cos(a0 + (a1 - a0) * i / 18), r * math.sin(a0 + (a1 - a0) * i / 18))) for i in range(1, 18)]
    parts, rim, thin, nuts = [], Frame("copper"), Frame("steel"), Frame("brass")
    for s in (-1, 1):
        o = Vector((s * 0.055, 0, 0))
        bm = bmesh.new()
        bm.faces.new([bm.verts.new(p + o) for p in outline])
        bmesh.ops.triangulate(bm, faces=bm.faces)
        parts.append(new_object("sheet", bm, "orange", smooth=False))
        rim.path([p + o for p in outline], 0.028, 0.045, None, True)
    for i, p in enumerate(outline):
        thin.box(p - Vector((0.05, 0, 0)), p + Vector((0.05, 0, 0)), 0.02, 0.02)
        nuts.bolt(p + Vector((0.07, 0, 0)), (1, 0, 0), 0.014)
    # โครงค้ำข้างในแผ่น แบบซี่ปีกเครื่องบิน
    for y in (-0.8, -0.35, 0.1):
        z = -math.sqrt(r * r - y * y)
        n = 7
        for i in range(n):
            a, b = Vector((0, y, z + (TOP - z) * i / n)), Vector((0, y, z + (TOP - z) * (i + 1) / n))
            thin.box(a + Vector((0.05, 0, 0)), b - Vector((0.05, 0, 0)), 0.018, 0.018).box(a - Vector((0.05, 0, 0)), b - Vector((0.05, 0, 0)), 0.018, 0.024)
            thin.box(a + Vector((0.05, 0, 0)), b + Vector((0.05, 0, 0)), 0.018, 0.024)
    for z in (-0.75, -0.2):
        thin.box((0.055, -math.sqrt(r * r - z * z), z), (0.055, SIDE, z), 0.02, 0.03).box((-0.055, -math.sqrt(r * r - z * z), z), (-0.055, SIDE, z), 0.02, 0.03)
    parts += [rim.done(), thin.done(), nuts.done()]
    # ขดลวดพันรอบขอบอิสระ
    n = 190
    parts.append(tube("coil", [(0.075 * math.cos(TAU * 19 * i / n), SIDE + 0.055 * math.sin(TAU * 19 * i / n), TOP - 0.12 - 1.2 * i / n) for i in range(n + 1)], 0.011, "copper", 4))
    parts.append(tube("arc", [(0, left + 0.12 + (SIDE - left - 0.24) * i / 24, TOP + 0.012 + 0.012 * (i % 2)) for i in range(25)], 0.007, "arc", 4))
    return join("Crista", parts)


def atp_stator():
    """ฐานกับแขนยึดของเครื่องสร้าง ATP สูง 8 เซนติเมตรในเกม (ของจริง 20 นาโนเมตร)"""
    base, arm = Frame("steel"), Frame("steel_light")
    base.disc((0, 0, 0.002), (0, 0, 1), 0.026, 0.006, 0.017, 12).ring((0, 0, 0.005), (0, 0, 1), 0.022, 6, 0.0026)
    arm.box((0.026, 0, 0.004), (0.03, 0, 0.05), 0.006, 0.006).box((0.03, 0, 0.05), (0.02, 0, 0.086), 0.005, 0.006).box((0.02, 0, 0.086), (0, 0, 0.088), 0.005, 0.005)
    parts = [base.done(), arm.done()]
    for k in range(6):
        a = TAU * k / 6 + 0.3
        parts.append(ball("lobe", 0.0125, (0.0165 * math.cos(a), 0.0165 * math.sin(a), 0.066), "brass" if k % 2 else "teal", 1, (1, 1, 1.35)))
    return join("AtpStator", parts)


def atp_rotor():
    """วงแหวนซีสิบฟันกับเพลาแกมมา หมุนด้วยโปรตอน"""
    return join("AtpRotor", [ring_gear(0.0165, 10, 0.006, 0.013, "copper", bevel=False), tube("shaft", [(0.0, 0, 0), (0.002, 0, 0.03), (-0.002, 0, 0.06), (0, 0, 0.082)], 0.0042, "steel_light", 6), ball("spark", 0.0045, (0.012, 0, 0.012), "arc_warm", 1)])


def atp_low():
    return join("AtpLow", [ball("lobe", 0.027, (0, 0, 0.064), "brass", 1, (1, 1, 0.8)), tube("s", [(0, 0, 0), (0, 0, 0.05)], 0.012, "steel", 4)])


def drive_frame():
    """แท่นเพลาตามขอบเรือ กับแบริ่ง"""
    f, nuts = Frame("steel_light"), Frame("brass")
    for x in (-0.3, 0.3):
        f.box((x, -0.1, -0.12), (x, 0.0, 0.0), 0.05, 0.06).disc((x, 0, 0), (1, 0, 0), 0.06, 0.07, 0.03, 12)
        nuts.ring((x + 0.035, 0, 0), (1, 0, 0), 0.046, 5, 0.008)
    return join("MitoBearing", [f.done(), nuts.done(), tube("shaft", [(-0.34, 0, 0), (0.34, 0, 0)], 0.026, "steel", 10)])


def build_mito():
    KINDS.add("MitoHull", hull(), 17, "MitoHullLow", 90)
    KINDS.add("MitoHullLow", hull_low())
    KINDS.add("Crista", crista(), 14, "CristaLow", 60)
    low = Frame("orange")
    low.disc((0, -0.25, -0.35), (1, 0, 0), 0.95, 0.1, 0, 12)
    KINDS.add("CristaLow", low.done())
    KINDS.add("AtpStator", atp_stator(), 4, "AtpLow", 15)
    KINDS.add("AtpRotor", atp_rotor(), 4)
    KINDS.add("AtpLow", atp_low())
    KINDS.add("MitoBearing", drive_frame(), 14)
    pitch = 0.075
    KINDS.add("CogS", cog(0.17, teeth_for(0.17, pitch), 0.05, "brass", 5), 16)
    KINDS.add("CogT", cog(0.11, teeth_for(0.11, pitch), 0.05, "steel_light", 4), 16)
    KINDS.add("CogBull", cog(0.95, teeth_for(0.95, pitch), 0.1, "brass", 8, "copper", 12), 45)

    m = Machine()
    m.use("MitoHull")
    for i in range(CRISTAE):
        x = -STEP * (CRISTAE - 1) / 2 + STEP * i
        t = Matrix.Translation((x, 0, 0)) @ (Matrix.Rotation(math.pi, 4, "Z") if i % 2 else Matrix.Identity(4))
        m.use("Crista", t)
        left = -math.sqrt((R - 0.3) ** 2 - TOP * TOP)
        spots = [((0, left + 0.16 + 0.14 * j, TOP + 0.025), (s * 0.62, 0, 1)) for j in range(12) for s in (-1, 1)]
        spots += [((0, SIDE + 0.03, TOP - 0.16 - 0.16 * j), (s * 0.75, 1, 0)) for j in range(6) for s in (-1, 1)]
        for k, (p, n) in enumerate(spots):
            p = Vector(p) + Vector((n[0] * 0.05, 0, 0))
            here = t @ pose(p, n, k * 1.7)
            m.use("AtpStator", here)
            m.use("AtpRotor", here, 5.5 + (k % 5) * 0.4)
    # ชุดเพลาขับสองข้างของช่องเปิด เฟืองใหญ่ เฟืองสะพาน แล้วส่งไปเฟืองท้ายเรือ
    for s in (-1, 1):
        edge = around(0, R + 0.16, GAP * s)
        for i in range(9):
            x = -3.0 + 0.75 * i
            place = Matrix.Translation((x, edge.y, edge.z)) @ (Matrix.Identity(4) if s > 0 else Matrix.Rotation(math.pi, 4, "Z"))
            m.use("MitoBearing", place)
            m.use("CogS", Matrix.Translation((x, edge.y, edge.z)) @ Matrix.Rotation(math.pi / 2, 4, "Y"), 1.2 * s)
            m.use("CogT", Matrix.Translation((x, edge.y + 0.09 * s, edge.z + 0.255)) @ Matrix.Rotation(math.pi / 2, 4, "Y"), -1.2 * s * 0.17 / 0.11)
        m.use("CogBull", Matrix.Translation((s * (HALF + R + 0.02), 0, -0.25)) @ Matrix.Rotation(math.pi / 2, 4, "Y"), 0.21 * s)
        for q in (-1, 1):
            m.use("CogS", Matrix.Translation((s * (HALF + R + 0.02), q * 0.78, -0.25 + math.sqrt(1.105 ** 2 - 0.78 ** 2))) @ Matrix.Rotation(math.pi / 2, 4, "Y"), -0.21 * s * 0.95 / 0.17)
    return m

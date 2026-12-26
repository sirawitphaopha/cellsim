"""ยานดำน้ำสี่ที่นั่ง ยาว 5 เมตร แนวเรือสำรวจทะเลลึกยุคเก่า หัวเรือชี้ไปทาง +x กราบซ้ายคือ +y
จากหัวไปท้าย โดมกระจก แผงบังคับ ที่นั่งสองแถว ชุดดำน้ำ ห้องปรับแรงดัน ห้องเครื่อง ใบพัด ถังเชื้อเพลิงอยู่สองข้างนอกตัวถัง"""
from dive_kit import *  # noqa: F403

KIT.update({"leather": ("#8f2f2a", 0.42, 0.0, 1, 0), "wood": ("#8a5530", 0.4, 0.0, 1, 0), "canvas": ("#c8a56a", 0.8, 0.0, 1, 0), "ink": ("#2c2a2e", 0.5, 0.2, 1, 0), "ivory_dial": ("#fbf3dc", 0.35, 0.0, 1, 0)})

TAIL, NOSE = -2.35, 1.3
CAB, LOCK, BAY = (-0.5, 1.3), (-1.22, -0.5), (-1.95, -1.3)  # ช่วงของห้องโดยสาร ห้องปรับแรงดัน ห้องเครื่อง
WINDOW, HOOD = math.radians(74), math.radians(52)  # ครึ่งมุมของช่องกระจกนับจากด้านบน
FLOOR = -0.5


def hull_r(x):
    if x < 0.1:
        return 0.12 + 0.85 * math.sin(math.pi / 2 * max(0.0, (x - TAIL) / (0.1 - TAIL))) ** 0.85
    return 0.97 - 0.11 * ((x - 0.1) / 1.2) ** 2


def rim(x, a, more=0.0):
    """จุดบนผิวตัวถัง มุมนับจากด้านบน บวกคือกราบซ้าย"""
    r = hull_r(x) + more
    return Vector((x, r * math.sin(a), r * math.cos(a)))


def along_x(ob, at=(0, 0, 0)):
    """ชิ้นที่ปั้นตามแกน z หันมาตามแกน x"""
    ob.data.transform(Matrix.Translation(Vector(at)) @ Matrix.Rotation(math.pi / 2, 4, "Y"))
    return ob


def lathe_x(name, prof, mat, sides, at=(0, 0, 0)):
    """กลึงตามแกน x รับเป็น (x, รัศมี)"""
    return along_x(lathe(name, [(r, x) for x, r in prof], mat, sides), at)


def panel(x0, x1, a0, a1, mat, more=0.0, nu=22, nv=10):
    """แผ่นผิวตัวถังช่วงหนึ่ง"""
    def f(u, v):
        return rim(x0 + (x1 - x0) * v, a0 + (a1 - a0) * u, more), (u, v)
    return grid("skin", nu, nv, f, mat)


def pipe(pts, r, mat="copper", name="ท่อ"):
    return piece(tube("p", pts, r, mat, 8), name, mat)


def dial(at, normal, r, name, mat="ivory_dial", hand=0.6):
    """มาตรวัดหน้าปัดขาว ขอบทองเหลือง มีขีดกับเข็ม"""
    at, n = Vector(at), Vector(normal).normalized()
    u = n.orthogonal().normalized()
    v = n.cross(u)
    b, w, k = Frame("brass", ""), Frame(mat, ""), Frame("ink", "")
    b.disc(at, n, r * 1.18, r * 0.5, r * 0.96, 22)
    w.disc(at, n, r, r * 0.3, 0, 20)
    top = at + n * r * 0.17
    k.held = True
    for i in range(9):
        a = math.radians(-120 + 30 * i)
        d = u * math.sin(a) + v * math.cos(a)
        k.box(top + d * r * 0.7, top + d * r * 0.88, r * 0.05, r * 0.03, n)
    a = math.radians(-120 + 240 * hand)
    d = u * math.sin(a) + v * math.cos(a)
    k.box(top - d * r * 0.15, top + d * r * 0.72, r * 0.07, r * 0.05, n)
    k.disc(top, n, r * 0.1, r * 0.08, 0, 8)
    return piece(join("dial", [b.done(), w.done(), k.done()]), name, "brass")


def handwheel(at, normal, r, name, mat="brass", spokes=5):
    """วงล้อหมุนวาล์วหรือพวงมาลัย"""
    at, n = Vector(at), Vector(normal).normalized()
    u = n.orthogonal().normalized()
    v = n.cross(u)
    ring = tube("w", [at + (u * math.cos(TAU * k / 28) + v * math.sin(TAU * k / 28)) * r for k in range(28)], r * 0.085, mat, 7, closed=True)
    f = Frame("brass", "")
    for k in range(spokes):
        a = TAU * k / spokes
        d = u * math.cos(a) + v * math.sin(a)
        f.box(at + d * r * 0.1, at + d * r, r * 0.09, r * 0.09, n)
    f.disc(at, n, r * 0.2, r * 0.26, 0, 12)
    return piece(join("w", [ring, f.done()]), name, mat)


def hatch(at, normal, r, name):
    """ประตูกลมทนแรงดัน บานนูน ขอบน็อต กลอนรัศมีหกตัว วงล้อหมุนล็อก"""
    at, n = Vector(at), Vector(normal).normalized()
    u = n.orthogonal().normalized()
    v = n.cross(u)
    door = moved(lathe("skin", [(r * 0.9, -0.01), (r * 0.9, 0.02), (r * 0.6, 0.06), (0, 0.075)], "enamel", 28), at, n)
    b, st = Frame("brass", name), Frame("steel", name)
    b.disc(at, n, r * 1.12, 0.05, r * 0.88, 32).ring(at + n * 0.025, n, r, 20, 0.014)
    for k in range(6):
        a = TAU * k / 6 + 0.26
        d = u * math.cos(a) + v * math.sin(a)
        st.box(at + d * r * 0.3 + n * 0.085, at + d * r * 0.98 + n * 0.045, 0.03, 0.018, n, "กลอน")
    b.disc(at + n * 0.09, n, r * 0.14, 0.06, 0, 14)
    return [piece(door, f"บาน{name}", "enamel"), b.done(), st.done(), handwheel(at + n * 0.14, n, r * 0.42, f"วงล้อล็อก{name}", "copper")]


def porthole(x, a, r):
    """หน้าต่างกลมข้างลำ"""
    at = rim(x, a, 0.012)
    n = Vector((0, math.sin(a), math.cos(a)))
    b = Frame("brass", "หน้าต่างกลม")
    b.disc(at, n, r * 1.3, 0.04, r, 26).ring(at + n * 0.02, n, r * 1.15, 10, 0.011)
    b.box(at - Vector((r, 0, 0)), at + Vector((r, 0, 0)), 0.012, 0.012, n)
    lamp = Frame("arc_warm", "หน้าต่างกลม")
    lamp.disc(at - n * 0.004, n, r * 0.99, 0.01, 0, 22)
    return [b.done(), lamp.done()]


def hull():
    parts = []
    # ผิวตัวถัง เว้นช่องกระจกด้านบนสามช่วง
    parts.append(panel(TAIL, BAY[0], -math.pi, math.pi, "enamel", 0, 40, 8))
    parts.append(panel(*BAY, HOOD, TAU - HOOD, "enamel", 0, 34, 8))
    parts.append(panel(BAY[1], LOCK[0], -math.pi, math.pi, "enamel", 0, 40, 2))
    parts.append(panel(LOCK[0], CAB[1], WINDOW, TAU - WINDOW, "enamel", 0, 34, 18))
    # คาดสีแดงตลอดแนวน้ำ กับแถบทองเหลืองขนาบ
    for s in (-1, 1):
        a = s * math.radians(97)
        parts.append(piece(panel(-2.0, 1.29, a - 0.1, a + 0.1, "leather", 0.006, 3, 26), f"คาดสีแดงกราบ{'ซ้าย' if s > 0 else 'ขวา'}", "leather"))
    br, st, dk = Frame("brass", "ตัวถัง"), Frame("steel_light", "ตัวถัง"), Frame("steel", "ตัวถัง")
    for s in (-1, 1):
        for off in (-0.115, 0.115):
            a = s * math.radians(97) + off
            br.path([rim(-2.0 + 3.29 * i / 26, a, 0.01) for i in range(27)], 0.016, 0.012)
    # วงกงทองเหลืองย้ำหมุด
    for x in (-2.1, -1.95, -1.3, -1.22, -0.5, 1.27):
        r = hull_r(x)
        br.disc((x, 0, 0), (1, 0, 0), r + 0.026, 0.045, r - 0.02, 48)
        br.ring((x + 0.022, 0, 0), (1, 0, 0), r + 0.004, 40, 0.009)
    for x in (-0.14, 0.22, 0.58, 0.94):
        ps = [rim(x, WINDOW + (TAU - 2 * WINDOW) * i / 30, 0.01) for i in range(31)]
        st.path(ps, 0.04, 0.02)
        for p in ps[1:-1:2]:
            st.bolt(p + Vector((0, p.y, p.z)).normalized() * 0.01, (0, p.y, p.z), 0.009)
    # โครงเรือนกระจก ซี่โค้งขวาง ซี่ตามยาว ลายพัดที่ปลาย
    for x in [LOCK[0] + 0.24 * k for k in range(1, 3)] + [-0.5 + 0.3 * k for k in range(1, 6)]:
        br.path([rim(x, -WINDOW + 2 * WINDOW * i / 24, 0.008) for i in range(25)], 0.022, 0.026)
    for a in (-WINDOW, -WINDOW * 0.5, 0, WINDOW * 0.5, WINDOW):
        w = 0.05 if abs(a) == WINDOW else 0.022
        br.path([rim(LOCK[0] + (CAB[1] - LOCK[0]) * i / 20, a, 0.008) for i in range(21)], w, 0.028)
    for a in (-HOOD, 0, HOOD):
        br.path([rim(BAY[0] + (BAY[1] - BAY[0]) * i / 8, a, 0.008) for i in range(9)], 0.026, 0.026)
    br.path([rim(-1.62, -HOOD + 2 * HOOD * i / 14, 0.008) for i in range(15)], 0.022, 0.024)
    # โดมหัวเรือ ซี่แปดแฉกกับดวงอาทิตย์กลางโดม
    r = hull_r(NOSE)
    dome = lambda a, t, k=1.012: Vector((NOSE + r * k * math.sin(t), r * k * math.cos(t) * math.sin(a), r * k * math.cos(t) * math.cos(a)))  # noqa: E731
    for k in range(8):
        br.path([dome(TAU * k / 8, 1.22 * i / 14) for i in range(15)], 0.02, 0.024)
    for t in (0.62, 1.22):
        br.path([dome(TAU * i / 48, t) for i in range(48)], 0.02, 0.024, None, True)
    for k in range(16):
        a = TAU * k / 16
        br.path([dome(a, 1.24), dome(a, 1.4)], 0.012, 0.02)
    br.disc((NOSE + r * 1.0, 0, 0), (1, 0, 0), 0.13, 0.03, 0, 24)
    br.disc((NOSE + 0.01, 0, 0), (1, 0, 0), r + 0.06, 0.09, r - 0.03, 56).ring((NOSE + 0.056, 0, 0), (1, 0, 0), r + 0.025, 44, 0.014)
    # หน้าต่างกลมข้างลำ
    for s in (-1, 1):
        for x in (-0.22, 0.2, 0.62, 1.02):
            parts += porthole(x, s * math.radians(122), 0.075)
        parts += porthole(-1.7, s * math.radians(78), 0.07)
    # ครีบหางโค้งแบบยุคเก่า หุ้มขอบทองเหลือง
    for a in (0, math.pi / 2, math.pi, -math.pi / 2):
        u = Vector((0, math.sin(a), math.cos(a)))
        edge = [Vector((-1.75, 0, 0)) + u * 0.6, Vector((-2.05, 0, 0)) + u * 0.82, Vector((-2.4, 0, 0)) + u * 0.9, Vector((-2.62, 0, 0)) + u * 0.8, Vector((-2.6, 0, 0)) + u * 0.55]
        side = Vector((1, 0, 0)).cross(u)
        bm = bmesh.new()
        ins = [Vector((-1.8 - 0.13 * i, 0, 0)) + u * max(0.14, hull_r(max(TAIL, -1.8 - 0.13 * i)) - 0.05) for i in range(5)]
        for q in (-1, 1):
            vs = [bm.verts.new(p + side * 0.014 * q) for p in [*edge, *ins[::-1]]]
            bm.faces.new(vs if q > 0 else vs[::-1])
        bmesh.ops.triangulate(bm, faces=bm.faces)
        parts.append(piece(new_object("fin", bm, "enamel", smooth=False), "ครีบหาง", "enamel"))
        br.path(edge, 0.036, 0.036)
        for p in edge[1:4]:
            br.bolt(p + side * 0.018, side, 0.012)
    # ท่อครอบใบพัดหลัก
    st.disc((-2.66, 0, 0), (1, 0, 0), 0.6, 0.24, 0.565, 48)
    br.disc((-2.55, 0, 0), (1, 0, 0), 0.625, 0.035, 0.57, 48).disc((-2.77, 0, 0), (1, 0, 0), 0.615, 0.03, 0.57, 48)
    # โครงขาตั้งเป็นลานสกีโค้งขึ้นหัวท้าย
    for s in (-1, 1):
        y = 0.62 * s
        ski = [Vector((-1.6, y, -1.12)), Vector((-1.45, y, -1.24)), Vector((1.1, y, -1.24)), Vector((1.42, y, -1.17)), Vector((1.6, y, -1.0))]
        dk.path(ski, 0.09, 0.05)
        br.path([p + Vector((0, 0, 0.035)) for p in ski], 0.04, 0.02)
        for x in (-1.2, -0.35, 0.5, 1.0):
            a = rim(x, s * math.radians(148))
            dk.girder((x, y, -1.22), a, 0.07, 5)
    # หัวเรือล่าง โคมใหญ่สองดวง กับไฟเรียงใต้โดม
    for s in (-1, 1):
        at = Vector((1.42, 0.62 * s, 0.78))
        dk.box(rim(1.2, s * 0.62), at - Vector((0.05, 0, 0.0)), 0.04, 0.05)
        parts.append(piece(lathe_x("lamp", [(-0.16, 0), (-0.14, 0.06), (-0.04, 0.125), (0.07, 0.14), (0.09, 0.15), (0.1, 0.135), (0.02, 0.1)], "brass", 24, at), f"โคมหน้า{'ซ้าย' if s > 0 else 'ขวา'}", "brass"))
        parts.append(ball("bulb", 0.11, at + Vector((0.05, 0, 0)), "arc_warm", 2, (0.35, 1, 1)))
    for k in range(5):
        a = math.pi + (k - 2) * 0.3
        p = Vector((1.36, (r + 0.055) * math.sin(a), (r + 0.055) * math.cos(a)))
        br.disc(p, (1, 0, 0), 0.05, 0.05, 0.034, 14)
        parts.append(ball("bulb", 0.033, p, "arc_warm", 1))
    # แขนกลสองข้าง พับอยู่ใต้หัวเรือ มีกระบอกไฮดรอลิก
    for s in (-1, 1):
        a, b, c = Vector((1.05, 0.42 * s, -0.86)), Vector((1.75, 0.5 * s, -1.0)), Vector((2.2, 0.26 * s, -0.66))
        st.girder(a, b, 0.1, 8).girder(b, c, 0.08, 7)
        dk.box(a + Vector((0.1, 0, 0.09)), a.lerp(b, 0.55) + Vector((0, 0, 0.08)), 0.045, 0.045)
        br.box(a.lerp(b, 0.5) + Vector((0, 0, 0.08)), b + Vector((-0.06, 0, 0.05)), 0.024, 0.024)
        for p in (a, b, c):
            br.disc(p, (0, 1, 0), 0.065, 0.12, 0, 16)
        for q in (-1, 1):
            dk.box(c, c + Vector((0.13, 0.08 * q, 0.03)), 0.028, 0.04).box(c + Vector((0.13, 0.08 * q, 0.03)), c + Vector((0.24, 0.02 * q, 0.05)), 0.024, 0.034)
    # ราวจับบนหลังคากับเสากล้องส่อง
    for s in (-1, 1):
        rail = [rim(-1.2 + 0.3 * i, s * WINDOW * 0.86, 0.09) for i in range(8)]
        br.path(rail, 0.018, 0.018)
        for p in rail[::2]:
            br.box(p, p - Vector((0, p.y, p.z)).normalized() * 0.09, 0.014, 0.014)
    p = rim(-1.26, 0)
    br.box(p, p + Vector((0, 0, 0.62)), 0.06, 0.06).box(p + Vector((0, 0, 0.6)), p + Vector((0.2, 0, 0.6)), 0.085, 0.085)
    br.disc(p + Vector((0.21, 0, 0.6)), (1, 0, 0), 0.055, 0.03, 0.036, 16)
    parts += [br.done(), st.done(), dk.done()]
    return join("Sub", parts)


def seat(x, y):
    """เบาะหนังแดงดึงกระดุม โครงทองเหลืองโค้ง"""
    parts, br, bt = [], Frame("brass", "ที่นั่ง"), Frame("brass", "ที่นั่ง")
    who = f"ที่นั่ง{'หน้า' if x > 0.3 else 'หลัง'}{'ซ้าย' if y > 0 else 'ขวา'}"
    z = FLOOR + 0.27
    # เบาะร่องยาวแบบยุคเก่า ม้วนหนังเรียงชิดกันหกม้วน มีกุ๊นกับหมุดทอง
    roll = lambda pts, r: tube("t", pts, r, "leather", 12, radii=[0.55, 0.95, *[1.0] * (len(pts) - 4), 0.95, 0.55])  # noqa: E731
    ys = [y + (-0.175 + 0.07 * j) for j in range(6)]
    pad = Frame("leather", "")
    pad.box((x - 0.2, y, z - 0.012), (x + 0.21, y, z - 0.012), 0.42, 0.06)
    parts.append(piece(join("cushion", [pad.done(), *[roll([(x - 0.2, q, z + 0.012), (x - 0.17, q, z + 0.026), (x - 0.04, q, z + 0.024), (x + 0.1, q, z + 0.032), (x + 0.2, q, z + 0.022), (x + 0.23, q, z - 0.012)], 0.043) for q in ys]]), f"เบาะ{who}", "leather"))
    pad = Frame("leather", "")
    pad.box((x - 0.235, y, z + 0.04), (x - 0.295, y, z + 0.6), 0.42, 0.05, (1, 0, 0))
    tops = [0.6, 0.655, 0.685, 0.685, 0.655, 0.6]
    parts.append(piece(join("back", [pad.done(), *[roll([(x - 0.2 - 0.1 * h, q, z + h) for h in (0.05, 0.1, t * 0.4, t * 0.7, t - 0.04, t)], 0.043) for q, t in zip(ys, tops)]]), f"พนัก{who}", "leather"))
    for j in range(5):
        bt.bolt((x - 0.19, y - 0.14 + 0.07 * j, z + 0.17), (1, 0, 0.1), 0.009).bolt((x - 0.215, y - 0.14 + 0.07 * j, z + 0.42), (1, 0, 0.1), 0.009)
        bt.bolt((x + 0.03, y - 0.14 + 0.07 * j, z + 0.045), (0, 0, 1), 0.009)
    back = [Vector((x - 0.24 - 0.1 * 0.6 * k, y + q * 0.235, z + 0.62 * k)) for q, k in ((-1, 0), (-1, 0.5), (-0.9, 0.9), (0, 1.12), (0.9, 0.9), (1, 0.5), (1, 0))]
    br.path(back, 0.022, 0.022)
    for s in (-1, 1):
        arm = [Vector((x - 0.25, y + 0.25 * s, z + 0.2)), Vector((x + 0.1, y + 0.25 * s, z + 0.21)), Vector((x + 0.2, y + 0.25 * s, z + 0.15)), Vector((x + 0.2, y + 0.24 * s, z - 0.02))]
        br.path(arm, 0.02, 0.02)
        f = Frame("wood", "")
        f.box(arm[0] + Vector((0.03, 0, 0.018)), arm[1] + Vector((0.02, 0, 0.018)), 0.055, 0.022)
        parts.append(piece(f.done(), f"ที่วางแขน{who}", "wood"))
        leg = [Vector((x + 0.16, y + 0.19 * s, z - 0.05)), Vector((x + 0.1, y + 0.2 * s, z - 0.16)), Vector((x + 0.2, y + 0.22 * s, FLOOR + 0.01))]
        br.path(leg, 0.02, 0.02).path([Vector((2 * x - p.x - 0.04, p.y, p.z)) for p in leg], 0.02, 0.02)
        # เข็มขัดนิรภัยหนัง
        parts.append(piece(tube("belt", [(x - 0.2, y + 0.13 * s, z + 0.5), (x - 0.1, y + 0.11 * s, z + 0.3), (x - 0.08, y + 0.07 * s, z + 0.07), (x - 0.02, y + 0.02 * s, z + 0.055)], 0.013, "canvas", 5), f"เข็มขัด{who}", "canvas"))
    br.box((x - 0.05, y, z + 0.05), (x + 0.01, y, z + 0.06), 0.06, 0.02)
    return [*parts, br.done(), bt.done()]


def cabin():
    """ห้องโดยสาร พื้นไม้ แผงบังคับโค้ง พวงมาลัยสองวง คันเร่ง โต๊ะเดินเรือของแถวหลัง"""
    parts, br, wd, ink = [], Frame("brass", "แผงบังคับ"), Frame("wood", "แผงบังคับ"), Frame("ink", "แผงบังคับ")
    half = math.sqrt(hull_r(0.4) ** 2 - FLOOR ** 2) - 0.03
    for k in range(13):
        y = -half + 2 * half * (k + 0.5) / 13
        f = Frame("wood", "")
        f.box((-0.48, y, FLOOR - 0.012), (1.26, y, FLOOR - 0.012), 2 * half / 13 * 0.93, 0.024)
        parts.append(piece(f.done(), f"ไม้พื้นแผ่นที่ {k + 1}", "wood"))
    for x, y in ((0.62, 0.36), (0.62, -0.36), (-0.12, 0.36), (-0.12, -0.36)):
        parts += seat(x, y)
    # แผงบังคับโค้งรอบคนขับ แผ่นไม้ขอบทองเหลือง เอียงเข้าหาคนนั่ง
    arc = [(1.12 + 0.12 * math.cos(a), 0.74 * math.sin(a)) for a in [math.radians(-80 + 160 * i / 16) for i in range(17)]]
    lean = Vector((0.16, 0, 0.27))
    for (x, y), (x2, y2) in zip(arc, arc[1:]):
        p, q = Vector((x, y, FLOOR + 0.36)), Vector((x2, y2, FLOOR + 0.36))
        wd.held = True
        wd.box(p - Vector((0, 0, 0.36)), q - Vector((0, 0, 0.36)), 0.03, 0.05)
    board = grid("board", 16, 1, lambda u, v: (Vector((arc[round(u * 16)][0], arc[round(u * 16)][1], FLOOR + 0.36)) + lean * v, (u, v)), "wood")
    parts.append(piece(modify(board, "SOLIDIFY", thickness=0.03, offset=0), "แผ่นไม้แผงบังคับ", "wood"))
    br.path([Vector((x, y, FLOOR + 0.36)) + lean for x, y in arc], 0.035, 0.035).path([Vector((x, y, FLOOR + 0.35)) for x, y in arc], 0.035, 0.035)
    for x, y in arc[::4]:
        br.box((x, y, FLOOR), (x, y, FLOOR + 0.35), 0.035, 0.035)
    face = Vector((-0.27, 0, 0.16)).normalized()
    at = lambda y, t: Vector((1.105 + 0.12 * math.sqrt(max(0, 1 - (y / 0.76) ** 2)), y, FLOOR + 0.36)) + lean * t + face * 0.012  # noqa: E731
    for y, t, r, name, h in ((0.36, 0.68, 0.052, "มาตรความลึก", 0.4), (0.24, 0.72, 0.034, "มาตรความเร็ว", 0.55), (0.48, 0.72, 0.034, "เข็มทิศ", 0.1), (0.25, 0.42, 0.028, "มาตรอุณหภูมิน้ำ", 0.5), (0.47, 0.42, 0.028, "มาตรออกซิเจน", 0.85),
                             (-0.36, 0.68, 0.052, "มาตรแรงดันน้ำ", 0.62), (-0.24, 0.72, 0.034, "มาตรเชื้อเพลิงถังซ้าย", 0.8), (-0.48, 0.72, 0.034, "มาตรเชื้อเพลิงถังขวา", 0.76), (-0.25, 0.42, 0.028, "มาตรไฟฟ้า", 0.45), (-0.47, 0.42, 0.028, "มาตรรอบเครื่อง", 0.35)):
        parts.append(dial(at(y, t), face, r, name, hand=h))
    # จอเรดาร์กลมกลางแผง
    p = at(0, 0.66)
    br.disc(p, face, 0.098, 0.04, 0.08, 30).ring(p + face * 0.02, face, 0.089, 12, 0.006)
    ink.disc(p, face, 0.081, 0.012, 0, 26)
    g = Frame("arc_green", "จอโซนาร์")
    u = Vector((0, 1, 0))
    v = face.cross(u)
    for rr in (0.025, 0.05, 0.074):
        g.path([p + face * 0.008 + (u * math.cos(TAU * k / 24) + v * math.sin(TAU * k / 24)) * rr for k in range(24)], 0.003, 0.003, None, True)
    g.box(p + face * 0.008, p + face * 0.008 + (u * 0.6 + v * 0.8) * 0.074, 0.004, 0.004, face, "เข็มกวาด")
    for q, w in ((0.35, -0.5), (-0.55, 0.2), (-0.2, -0.65)):
        g.disc(p + face * 0.008 + (u * q + v * w) * 0.08, face, 0.005, 0.004, 0, 8)
    parts.append(g.done())
    # แถวปุ่มกดหลายสี กับสวิตช์โยก
    names = ("ไฟหน้า", "ไฟในห้อง", "โซนาร์", "ปั๊มอับเฉา", "ปรับแรงดัน", "เปิดห้องปรับแรงดัน", "แขนกลซ้าย", "แขนกลขวา", "สัญญาณเสียง", "จุดเครื่องยนต์", "ปล่อยอับเฉา", "ฉุกเฉิน")
    for k, name in enumerate(names):
        q = at(-0.14 + 0.056 * (k % 6), 0.3 - 0.17 * (k // 6))
        f, c = Frame("brass", ""), ("ochre", "teal", "green", "blue", "enamel", "rose")[k % 6]
        f.disc(q, face, 0.019, 0.012, 0, 12)
        b = Frame(c, "")
        b.disc(q + face * 0.011, face, 0.0135, 0.014, 0, 12)
        parts.append(piece(join("button", [f.done(), b.done()]), f"ปุ่ม{name}", c))
    for s in (-1, 1):
        for k in range(5):
            q = at(s * (0.28 + 0.04 * k), 0.17)
            f = Frame("steel_light", "")
            f.disc(q, face, 0.011, 0.012, 0, 8).box(q, q + face * 0.03 + Vector((0, 0, 0.012 * (-1) ** k)), 0.007, 0.007)
            parts.append(piece(f.done(), f"สวิตช์โยก{'ซ้าย' if s > 0 else 'ขวา'}ตัวที่ {k + 1}", "steel_light"))
    # พวงมาลัยเรือสองวง มีด้ามจับ
    for y in (0.36, -0.36):
        c, n = Vector((1.0, y, FLOOR + 0.44)), Vector((-0.9, 0, 0.42)).normalized()
        side = "ซ้าย" if y > 0 else "ขวา"
        w = [handwheel(c, n, 0.125, "", "wood", 8)]
        a = n.orthogonal().normalized()
        b2 = n.cross(a)
        f = Frame("wood", "")
        for k in range(8):
            d = a * math.cos(TAU * k / 8) + b2 * math.sin(TAU * k / 8)
            f.box(c + d * 0.125, c + d * 0.178, 0.018, 0.018, n)
        parts.append(piece(join("helm", [*w, f.done()]), f"พวงมาลัย{side}", "wood"))
        br.box(c, c - n * 0.16, 0.026, 0.026)
        for k in (-1, 1):
            ink.box((1.12, y + 0.08 * k, FLOOR + 0.03), (1.05, y + 0.08 * k, FLOOR + 0.1), 0.07, 0.018, (1, 0, 0.6))
    # แท่นกลาง คันเร่งสี่คัน เครื่องสั่งจักรหน้าปัดคู่
    wd.held = False
    wd.box((0.72, 0, FLOOR), (0.72, 0, FLOOR + 0.24), 0.14, 0.42, (1, 0, 0), "แท่น")
    br.box((0.52, 0, FLOOR + 0.245), (0.92, 0, FLOOR + 0.245), 0.15, 0.012)
    for k, name in enumerate(("คันเร่งใบพัดหลัก", "คันเร่งใบพัดข้าง", "คันปล่อยอับเฉา", "คันเงยหัว")):
        q = Vector((0.6 + 0.02 * k, -0.045 + 0.03 * k, FLOOR + 0.25))
        f = Frame("steel_light", "")
        t = q + Vector((0.05 - 0.03 * k, 0, 0.13))
        f.box(q, t, 0.01, 0.01)
        parts.append(piece(join("lever", [f.done(), ball("knob", 0.019, t, ("rose", "ink", "ochre", "ink")[k], 2)]), name, "steel_light"))
    br.box((0.84, 0, FLOOR + 0.25), (0.84, 0, FLOOR + 0.4), 0.03, 0.03)
    for s in (-1, 1):
        parts.append(dial((0.84 + 0.0, 0.03 * s, FLOOR + 0.43), (0, s, 0), 0.058, f"เครื่องสั่งจักร{'ซ้าย' if s > 0 else 'ขวา'}", hand=0.3))
    # แถวหลัง โต๊ะเดินเรือพับได้กับแผงวาล์วอากาศสองข้าง
    for s in (-1, 1):
        y, side = 0.74 * s, "ซ้าย" if s > 0 else "ขวา"
        wd.box((-0.2, y, FLOOR + 0.4), (0.22, y, FLOOR + 0.4), 0.16, 0.02, None, "โต๊ะ")
        br.box((-0.1, y + 0.05 * s, FLOOR + 0.2), (-0.1, y - 0.04 * s, FLOOR + 0.39), 0.02, 0.02)
        for k in range(3):
            parts.append(handwheel((-0.12 + 0.13 * k, 0.83 * s, FLOOR + 0.58), (0, -s, 0.2), 0.042, f"วาล์วอากาศ{side}ตัวที่ {k + 1}", ("rose", "teal", "ochre")[k], 4))
            parts.append(pipe([(-0.12 + 0.13 * k, 0.86 * s, FLOOR + 0.58), (-0.12 + 0.13 * k, 0.87 * s, FLOOR + 0.42), (-0.12 + 0.13 * k, 0.83 * s, FLOOR + 0.3)], 0.012, "copper", f"ท่ออากาศ{side}เส้นที่ {k + 1}"))
        # โคมอ่านแผนที่
        br.path([Vector((0.2, 0.8 * s, FLOOR + 0.4)), Vector((0.2, 0.8 * s, FLOOR + 0.62)), Vector((0.14, 0.74 * s, FLOOR + 0.68))], 0.012, 0.012)
        parts.append(ball("bulb", 0.026, (0.13, 0.73 * s, FLOOR + 0.655), "arc_warm", 2))
    chart = Frame("ivory_dial", "")
    chart.box((-0.16, 0.74, FLOOR + 0.413), (0.12, 0.74, FLOOR + 0.413), 0.12, 0.003)
    parts.append(piece(chart.done(), "แผนที่เซลล์", "ivory_dial"))
    # โคมเพดานสองดวงกับถังดับเพลิง
    for x in (0.3, 0.9):
        br.disc((x, 0, hull_r(x) - 0.05), (0, 0, 1), 0.06, 0.02, 0, 18)
        parts.append(ball("bulb", 0.045, (x, 0, hull_r(x) - 0.08), "arc_warm", 2, (1, 1, 0.7)))
    return join("SubCabin", [*parts, br.done(), wd.done(), ink.done()])


def airlock():
    """ห้องปรับแรงดัน ผนังกั้นทนแรงดันสองด้าน ประตูกลมสามบาน เครื่องอัดอากาศ มาตรแรงดันกับวาล์ว"""
    parts, st, br = [], Frame("steel", "ห้องปรับแรงดัน"), Frame("brass", "ห้องปรับแรงดัน")
    for x, s in ((LOCK[1], 1), (LOCK[0], -1)):
        r = hull_r(x) - 0.03
        st.disc((x, 0, 0), (1, 0, 0), r, 0.03, 0.27, 48)
        for k in range(12):
            a = TAU * k / 12
            d = Vector((0, math.sin(a), math.cos(a)))
            st.box(Vector((x + 0.025 * s, 0, 0)) + d * 0.32, Vector((x + 0.025 * s, 0, 0)) + d * (r - 0.02), 0.024, 0.03, (1, 0, 0), "ซี่กันโก่ง")
        parts += hatch((x + 0.02 * s, 0, -0.06), (s, 0, 0), 0.27, "ประตูในห้องแรงดัน" if s > 0 else "ประตูห้องเครื่อง")
    for s in (-1, 1):
        a = s * math.radians(100)
        x = (LOCK[0] + LOCK[1]) / 2
        parts += hatch(rim(x, a, 0.01), (0, math.sin(a), math.cos(a)), 0.25, f"ประตูออกน้ำกราบ{'ซ้าย' if s > 0 else 'ขวา'}")
    # แท่นม้านั่งกับตะแกรงพื้นระบายน้ำ
    for k in range(9):
        x = LOCK[0] + 0.06 + 0.072 * k
        st.box((x, -0.62, FLOOR - 0.02), (x, 0.62, FLOOR - 0.02), 0.03, 0.02, None, "ตะแกรงพื้น")
    # แผงปรับแรงดันบนผนัง วงล้อใหญ่ มาตรสามตัว ท่อเรียง
    wall = LOCK[0] + 0.05
    parts.append(dial((wall + 0.03, 0.46, 0.3), (1, 0, 0), 0.09, "มาตรแรงดันในห้อง", hand=0.7))
    parts.append(dial((wall + 0.03, -0.46, 0.3), (1, 0, 0), 0.09, "มาตรแรงดันน้ำข้างนอก", hand=0.75))
    for s in (-1, 1):
        parts.append(handwheel((wall + 0.07, 0.52 * s, 0.02), (1, 0, 0), 0.1, "วงล้อเพิ่มแรงดัน" if s > 0 else "วงล้อลดแรงดัน", "rose" if s > 0 else "blue"))
        br.box((wall, 0.52 * s, 0.02), (wall + 0.07, 0.52 * s, 0.02), 0.03, 0.03)
        for k in range(3):
            y = (0.38 + 0.12 * k) * s
            parts.append(pipe([(wall + 0.01, y, 0.2), (wall + 0.02, y, -0.1), (wall + 0.05, y, -0.34), (wall + 0.12, y * 0.95, FLOOR + 0.04)], 0.018, "copper" if k % 2 else "brass", f"ท่อแรงดัน{'ซ้าย' if s > 0 else 'ขวา'}เส้นที่ {k + 1}"))
        # ถังอากาศอัดตั้งพื้น
        for k in range(2):
            at = (LOCK[1] - 0.12 - 0.17 * k, 0.6 * s, FLOOR)
            parts.append(piece(lathe("tank", [(0, 0), (0.07, 0.01), (0.072, 0.4), (0.05, 0.47), (0.02, 0.5), (0.02, 0.54), (0, 0.54)], "teal" if k else "ochre", 16, at), f"ถังอากาศอัด{'ซ้าย' if s > 0 else 'ขวา'}ใบที่ {k + 1}", "teal"))
            br.disc(Vector(at) + Vector((0, 0, 0.12)), (0, 0, 1), 0.08, 0.02, 0.07, 16).disc(Vector(at) + Vector((0, 0, 0.36)), (0, 0, 1), 0.08, 0.02, 0.07, 16)
    # ไฟบอกสถานะ เขียวคือแรงดันเท่ากัน แดงคือห้ามเปิด
    for y, mat, name in ((0.07, "arc_green", "ไฟเขียว แรงดันเท่ากันแล้ว"), (-0.07, "arc_warm", "ไฟส้ม กำลังปรับแรงดัน")):
        br.disc((LOCK[1] + 0.03, y, 0.36), (1, 0, 0), 0.034, 0.03, 0.022, 14)
        parts.append(piece(ball("bulb", 0.022, (LOCK[1] + 0.045, y, 0.36), mat, 1), name, mat))
    # ช่องขึ้นลงบนหลังคา
    top = hull_r(-0.86)
    parts.append(piece(lathe("tower", [(0.24, top - 0.06), (0.24, top + 0.09), (0.265, top + 0.1), (0.265, top + 0.13), (0.24, top + 0.14)], "enamel", 32, (-0.86, 0, 0)), "หอช่องขึ้นลง", "enamel"))
    parts += hatch((-0.86, 0, top + 0.14), (0, 0, 1), 0.23, "ฝาช่องขึ้นลง")
    return join("SubLock", [*parts, st.done(), br.done()])


def suit():
    """ชุดดำน้ำหมวกทองแดง สูง 1.15 เมตร ยืนแขวนบนราว หันหน้าไปทาง +x"""
    parts, br, dk = [], Frame("brass", "ชุดดำน้ำ"), Frame("ink", "ชุดดำน้ำ")
    head = Vector((0, 0, 0.98))
    parts.append(piece(ball("dome", 0.135, head, "copper", 3, (1, 1, 1.05)), "หมวกทองแดง", "copper"))
    for d, r, name in (((1, 0, 0), 0.07, "หน้า"), ((0.25, 1, 0.05), 0.05, "ซ้าย"), ((0.25, -1, 0.05), 0.05, "ขวา"), ((0.75, 0, 0.75), 0.04, "บน")):
        n = Vector(d).normalized()
        p = head + n * 0.128
        br.disc(p, n, r * 1.25, 0.03, r * 0.92, 20).ring(p + n * 0.015, n, r * 1.08, 8, 0.006)
        g = Frame("blue", "")
        g.disc(p, n, r * 0.94, 0.008, 0, 18)
        parts.append(piece(g.done(), f"กระจกหมวกช่อง{name}", "blue"))
        u = n.orthogonal().normalized()
        for q in (-0.35, 0.35):
            br.box(p + n * 0.016 + u * r * q - n.cross(u) * r * 0.85, p + n * 0.016 + u * r * q + n.cross(u) * r * 0.85, 0.005, 0.005)
    parts.append(piece(lathe("collar", [(0.115, 0.85), (0.13, 0.84), (0.2, 0.78), (0.215, 0.74), (0.2, 0.735)], "copper", 28), "เกราะคอ", "copper"))
    br.disc((0, 0, 0.855), (0, 0, 1), 0.135, 0.022, 0.1, 28).ring((0, 0, 0.756), (0, 0, 1), 0.2, 12, 0.012)
    parts.append(piece(lathe("body", [(0.1, 0.78), (0.17, 0.74), (0.185, 0.64), (0.17, 0.52), (0.185, 0.42), (0.16, 0.36), (0, 0.34)], "canvas", 22), "ตัวเสื้อผ้าใบ", "canvas"))
    for s in (-1, 1):
        side = "ซ้าย" if s > 0 else "ขวา"
        parts.append(piece(tube("arm", [(0, 0.15 * s, 0.7), (0.0, 0.22 * s, 0.62), (0.02, 0.245 * s, 0.5), (0.05, 0.235 * s, 0.39), (0.075, 0.22 * s, 0.34)], 0.055, "canvas", 12, radii=[1.1, 1.05, 0.92, 0.85, 0.7]), f"แขนเสื้อ{side}", "canvas"))
        br.disc((0.075, 0.22 * s, 0.335), (0.45, -0.15 * s, -1), 0.05, 0.02, 0.03, 16)
        parts.append(piece(join("glove", [ball("palm", 0.045, (0.09, 0.215 * s, 0.29), "leather", 2, (0.8, 0.7, 1.1)), *[ball("f", 0.017, (0.09 + 0.018 * k, (0.205 + 0.004 * k) * s, 0.235), "leather", 1, (0.8, 0.8, 1.7)) for k in (-1, 0, 1)]]), f"ถุงมือ{side}", "leather"))
        parts.append(piece(tube("leg", [(0, 0.08 * s, 0.4), (0.01, 0.095 * s, 0.28), (0.0, 0.1 * s, 0.16), (0, 0.1 * s, 0.08)], 0.078, "canvas", 14, radii=[1.1, 1, 0.92, 0.8]), f"ขากางเกง{side}", "canvas"))
        boot = Frame("ink", "")
        boot.box((-0.06, 0.1 * s, 0.045), (0.13, 0.1 * s, 0.04), 0.105, 0.07).box((-0.07, 0.1 * s, 0.012), (0.145, 0.1 * s, 0.012), 0.12, 0.024)
        parts.append(piece(join("boot", [boot.done(), ball("toe", 0.055, (0.12, 0.1 * s, 0.05), "brass", 2, (0.8, 0.95, 0.7))]), f"รองเท้าตะกั่ว{side}", "ink"))
        dk.box((-0.01, 0.1 * s, 0.085), (0.04, 0.1 * s, 0.085), 0.12, 0.018)
    # เข็มขัดตะกั่ว มีดพก ตุ้มอก
    br.disc((0, 0, 0.46), (0, 0, 1), 0.192, 0.034, 0.172, 28)
    for k in range(7):
        a = math.radians(-75 + 25 * k)
        dk.box((0.19 * math.cos(a), 0.19 * math.sin(a), 0.425), (0.19 * math.cos(a), 0.19 * math.sin(a), 0.495), 0.05, 0.03, (math.cos(a), math.sin(a), 0), "ตุ้มถ่วง")
    parts.append(piece(lathe("heart", [(0, 0), (0.06, 0.004), (0.065, 0.02), (0.05, 0.032), (0, 0.036)], "brass", 20), "ตุ้มอก", "brass"))
    parts[-1].data.transform(Matrix.Translation((0.165, 0, 0.64)) @ Matrix.Rotation(math.pi / 2, 4, "Y"))
    # สายอากาศขดจากท้ายหมวกลงราว
    parts.append(piece(tube("hose", [(-0.12, 0, 1.0), (-0.19, 0.02, 0.97), (-0.21, 0.06, 0.85), *[(-0.21 + 0.03 * math.cos(i * 0.7), 0.1 + 0.06 * math.sin(i * 0.7), 0.8 - 0.012 * i) for i in range(28)]], 0.013, "ink", 7), "สายอากาศ", "ink"))
    # ราวแขวน
    br.box((-0.2, 0, 0.0), (-0.2, 0, 1.2), 0.024, 0.024).box((-0.2, 0, 1.2), (-0.02, 0, 1.18), 0.02, 0.02).box((-0.2, -0.2, 0.72), (-0.2, 0.2, 0.72), 0.02, 0.02).disc((-0.18, 0, 0.012), (0, 0, 1), 0.13, 0.02, 0, 20)
    return join("SubSuit", [*parts, br.done(), dk.done()])


def fuel_tank():
    """ถังเชื้อเพลิงทองแดง ยาว 2.5 เมตร มีหลอดแก้วดูระดับ วาล์ว ฝาเติม และท่อส่ง วางตามแกน x"""
    L, R = 1.25, 0.25
    prof = [(-L, 0)] + [(-L + 0.26 * (1 - math.cos(math.pi / 2 * i / 6)), R * math.sin(math.pi / 2 * i / 6)) for i in range(1, 7)] + [(L - 0.34 * (1 - math.sin(math.pi / 2 * i / 7)) * 1.0, R * math.cos(math.pi / 2 * i / 7)) for i in range(0, 7)] + [(L, 0)]
    prof.sort(key=lambda p: p[0])
    parts, br, st = [piece(lathe_x("tank", prof, "copper", 32), "ถังทองแดง", "copper")], Frame("brass", "ถังเชื้อเพลิง"), Frame("steel", "ถังเชื้อเพลิง")
    for x in (-0.95, -0.45, 0.05, 0.55, 0.88):
        br.disc((x, 0, 0), (1, 0, 0), R + 0.016, 0.05, R - 0.01, 36).ring((x + 0.025, 0, 0), (1, 0, 0), R + 0.002, 18, 0.009)
    for k in range(6):
        a = TAU * k / 6 + 0.3
        br.path([(-0.95 + 0.183 * i, (R + 0.004) * math.sin(a), (R + 0.004) * math.cos(a)) for i in range(11)], 0.012, 0.01)
    # หัวถังลายพัดแบบยุคเก่า
    for k in range(12):
        a = TAU * k / 12
        d = Vector((0, math.sin(a), math.cos(a)))
        br.box(Vector((L - 0.02, 0, 0)) + d * 0.04, Vector((0.95, 0, 0)) + d * (R * 0.93), 0.012, 0.014, d)
    parts.append(piece(ball("cap", 0.05, (L, 0, 0), "brass", 2), "ปลายหัวถัง", "brass"))
    # หลอดแก้วดูระดับ เชื้อเพลิงเรืองส้ม
    f = Frame("arc_warm", "")
    f.disc((0.3, 0, R + 0.06), (1, 0, 0), 0.02, 0.72, 0, 10)
    parts.append(piece(f.done(), "หลอดดูระดับเชื้อเพลิง", "arc_warm"))
    for x in (-0.08, 0.68):
        br.box((x, 0, R - 0.01), (x, 0, R + 0.085), 0.05, 0.05)
    for k in range(7):
        br.disc((-0.02 + 0.107 * k, 0, R + 0.06), (1, 0, 0), 0.028, 0.008, 0.022, 12)
    # ฝาเติม วาล์วปิด มาตรระดับ
    br.disc((-0.25, 0, R + 0.02), (0, 0, 1), 0.075, 0.06, 0, 20).ring((-0.25, 0, R + 0.05), (0, 0, 1), 0.06, 8, 0.008)
    parts.append(handwheel((-0.25, 0, R + 0.09), (0, 0, 1), 0.06, "ฝาเติมเชื้อเพลิง", "rose", 4))
    parts.append(dial((-0.62, 0, R + 0.055), (0.2, 0, 1), 0.07, "มาตรระดับเชื้อเพลิง", hand=0.8))
    br.box((-0.62, 0, R - 0.02), (-0.62, 0, R + 0.05), 0.05, 0.05)
    parts.append(pipe([(-0.98, 0, R * 0.8), (-1.08, 0, R + 0.08), (-1.25, 0, R + 0.1), (-1.36, 0, R + 0.02)], 0.028, "brass", "ท่อส่งเชื้อเพลิง"))
    parts.append(handwheel((-1.12, 0, R + 0.19), (0, 0, 1), 0.055, "วาล์วปิดเชื้อเพลิง", "ochre", 4))
    br.box((-1.12, 0, R + 0.08), (-1.12, 0, R + 0.19), 0.016, 0.016)
    return join("SubTank", [*parts, br.done(), st.done()])


def struts():
    """ขายึดถังกับใบพัดข้างเข้าตัวถัง และท่อเชื้อเพลิงเข้าห้องเครื่อง"""
    st, br, parts = Frame("steel", "ขายึด"), Frame("brass", "ขายึด"), []
    for s in (-1, 1):
        side = "ซ้าย" if s > 0 else "ขวา"
        for x in (-0.85, 0.15, 0.95):
            c = Vector((x, 1.17 * s, -0.42))
            for a in (math.radians(104), math.radians(128)):
                st.ibeam(rim(x, a * s, -0.02), c + Vector((0, -0.2 * s, 0.1 if a < 2 else -0.12)), 0.05, 0.06, (1, 0, 0))
            br.disc(c, (1, 0, 0), 0.29, 0.06, 0.255, 32)
        st.ibeam(rim(-1.62, s * math.radians(80), -0.03), (-1.62, 1.16 * s, 0.28), 0.14, 0.05, (0, 0, 1))
        st.disc((-1.62, 1.42 * s, 0.3), (1, 0, 0), 0.29, 0.26, 0.262, 36)
        br.disc((-1.5, 1.42 * s, 0.3), (1, 0, 0), 0.305, 0.03, 0.262, 36).disc((-1.74, 1.42 * s, 0.3), (1, 0, 0), 0.3, 0.025, 0.262, 36)
        for k in range(4):
            a = TAU * k / 4 + 0.6
            st.box((-1.7, 1.42 * s, 0.3), (-1.7, 1.42 * s + 0.265 * math.cos(a), 0.3 + 0.265 * math.sin(a)), 0.05, 0.016)
        parts.append(pipe([(-1.41, 1.17 * s, -0.15), (-1.52, 1.1 * s, -0.1), (-1.56, 0.95 * s, -0.12), rim(-1.56, s * math.radians(98), -0.03)], 0.028, "brass", f"ท่อเชื้อเพลิงเข้าเครื่อง{side}"))
    return join("SubStruts", [*parts, st.done(), br.done()])


def engine():
    """เครื่องยนต์สามสูบ เสื้อสูบทองแดง ท่อไอเสีย แท่นเฟือง มองเห็นผ่านฝากระจกห้องเครื่อง"""
    parts, st, br, dk = [], Frame("steel_light", "เครื่องยนต์"), Frame("brass", "เครื่องยนต์"), Frame("iron", "เครื่องยนต์")
    dk.box((-1.92, 0, -0.2), (-1.33, 0, -0.2), 0.62, 0.05)
    for y in (-0.24, 0.24):
        dk.ibeam((-1.92, y, -0.12), (-1.33, y, -0.12), 0.08, 0.12)
    dk.box((-1.86, 0.13, -0.02), (-1.38, 0.13, -0.02), 0.2, 0.16)
    for k in range(3):
        x = -1.76 + 0.16 * k
        parts.append(piece(lathe("cyl", [(0.065, 0.05), (0.065, 0.3), (0.075, 0.31), (0.06, 0.36), (0, 0.38)], "copper", 18, (x, 0.13, 0)), f"เสื้อสูบที่ {k + 1}", "copper"))
        for z in (0.1, 0.15, 0.2, 0.25):
            br.disc((x, 0.13, z), (0, 0, 1), 0.082, 0.012, 0.062, 18)
        br.ring((x, 0.13, 0.33), (0, 0, 1), 0.05, 6, 0.008)
        parts.append(pipe([(x, 0.2, 0.28), (x, 0.28, 0.26), (x - 0.02, 0.31, 0.12), (x - 0.06, 0.31, -0.02)], 0.018, "brass", f"ท่อไอเสียสูบที่ {k + 1}"))
        parts.append(piece(ball("spark", 0.016, (x, 0.13, 0.4), "arc", 1), f"หัวเทียนสูบที่ {k + 1}", "arc"))
    parts.append(pipe([(-1.4, 0.31, -0.03), (-1.7, 0.31, -0.03), (-1.9, 0.28, -0.05)], 0.035, "copper", "ท่อรวมไอเสีย"))
    # แท่นรับเพลาเฟืองสองข้าง
    for y in (-0.02, -0.25):
        for x in (-1.76, -1.5):
            dk.box((x, y, -0.16), (x, y, 0.16), 0.05, 0.03)
            br.disc((x, y, 0.16), (0, 1, 0), 0.05, 0.036, 0.022, 16)
    # เพลาหลักไปใบพัด
    st.disc((-2.2, 0, 0), (1, 0, 0), 0.035, 0.8, 0, 14)
    parts.append(dial((-1.36, -0.02, 0.3), (1, 0, 0.1), 0.06, "มาตรน้ำมันเครื่อง", hand=0.5))
    return join("SubEngine", [*parts, st.done(), br.done(), dk.done()])


def sub_glass():
    r = hull_r(NOSE)

    def bow(u, v):
        a, t = u * TAU, v * math.pi / 2
        return Vector((NOSE + r * math.sin(t), r * math.cos(t) * math.sin(a), r * math.cos(t) * math.cos(a))), (u, v)
    return join("SubGlass", [piece(grid("g", 40, 14, bow, "film_glass", wrap_u=True), "โดมหัวเรือ", "film_glass"), piece(panel(LOCK[0], CAB[1], -WINDOW, WINDOW, "film_glass", 0, 28, 18), "หลังคากระจก", "film_glass"),
                             piece(panel(*BAY, -HOOD, HOOD, "film_glass", 0, 18, 8), "ฝากระจกห้องเครื่อง", "film_glass")])


def propeller(r, blades, name="SubProp"):
    """ใบพัดบิด หมุนรอบแกน z"""
    parts = [lathe("boss", [(0, -0.09), (r * 0.2, -0.07), (r * 0.2, 0.04), (r * 0.12, 0.1), (0, 0.13)], "brass", 16)]
    for k in range(blades):
        a = TAU * k / blades
        bm, rows = bmesh.new(), []
        for i in range(9):
            t = i / 8
            q, tw = r * (0.15 + 0.85 * t), 1.05 - 0.65 * t
            w = r * (0.2 + 0.24 * math.sin(math.pi * min(1, t * 0.95 + 0.1)))
            pts = []
            for s in (-1, 0, 1):
                x, y, z = q, s * w * math.cos(tw) + 0.12 * r * t * t, s * w * math.sin(tw)
                pts.append(bm.verts.new((x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), z)))
            rows.append(pts)
        for p, q in zip(rows, rows[1:]):
            for j in range(2):
                bm.faces.new((p[j], p[j + 1], q[j + 1], q[j]))
        parts.append(modify(new_object("blade", bm, "copper"), "SOLIDIFY", thickness=0.014, offset=0))
    return join(name, parts)


GEARS = (("SubCogA", 0.17, 28, "brass"), ("SubCogB", 0.095, 16, "copper"))


def build_sub():
    KINDS.add("Sub", hull())
    KINDS.add("SubCabin", cabin())
    KINDS.add("SubLock", airlock())
    KINDS.add("SubSuit", suit())
    KINDS.add("SubTank", fuel_tank())
    KINDS.add("SubStruts", struts())
    KINDS.add("SubEngine", engine())
    KINDS.add("SubGlass", sub_glass())
    KINDS.add("SubProp", propeller(0.55, 5))
    KINDS.add("SubFan", propeller(0.25, 6, "SubFan"))
    for name, r, n, mat in GEARS:
        KINDS.add(name, cog(r, n, 0.045, mat, 5))
    still = (0, 0, 1)
    a, b = GEARS[0][1], GEARS[1][1]
    # ชิ้น จุดในพิกัดของยาน แกนหมุน อัตราหมุนเทียบใบพัดหลัก ศูนย์คือไม่หมุน
    rig = [("SubCabin", (0, 0, 0), still, 0), ("SubLock", (0, 0, 0), still, 0), ("SubStruts", (0, 0, 0), still, 0), ("SubEngine", (0, 0, 0), still, 0), ("SubTank", (0.03, 1.17, -0.42), still, 0), ("SubTank", (0.03, -1.17, -0.42), still, 0)]
    rig += [("SubSuit", (x, y, FLOOR), still, 0) for x, y in ((-0.3, 0.52), (-0.3, -0.52), (-0.95, 0.3), (-0.95, -0.3))]
    rig += [("SubProp", (-2.66, 0, 0), (1, 0, 0), 1.0), ("SubFan", (-1.62, 1.42, 0.3), (1, 0, 0), 1.6), ("SubFan", (-1.62, -1.42, 0.3), (1, 0, 0), -1.6),
            ("SubCogA", (-1.76, -0.135, 0.16), (0, 1, 0), 0.6), ("SubCogB", (-1.76 + a + b, -0.135, 0.16), (0, 1, 0), -0.6 * a / b)]
    return rig

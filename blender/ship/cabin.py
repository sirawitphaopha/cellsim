"""ห้องโดยสารและห้องคนขับ สี่ที่นั่งห่างกัน ทางเดินกลางกว้าง 80 เซนติเมตร คนสูง 1.75 เมตรยืนได้"""
from ship.kit import *  # noqa: F403

DASH = [-1.12 + 2.24 * i / 32 for i in range(33)]
LEAN = Vector((0.21, 0, 0.345))
LOW = F + 0.66


def dash_x(y):
    return 2.66 - 0.3 * (abs(y) / 1.12) ** 2.2


def on_dash(y, t, lift=0.0):
    """ที่วางบนแผง y ซ้ายขวา t จากขอบล่าง 0 ถึงขอบบน 1"""
    e = 0.01
    along = Vector((dash_x(y - e) - dash_x(y + e), -2 * e, 0)).normalized()
    n = along.cross(LEAN).normalized()
    if n.x > 0:
        n = -n
    p = Vector((dash_x(y), y, LOW)) + LEAN * t + n * (0.018 + lift)
    return facing(p, n, LEAN)


def lining():
    """ผนังใน บัวไม้ แผงบุ ท่อกับรางสายไฟ พื้นไม้สัก"""
    parts, br, wd = [], Frame("brass", "ผนังห้องโดยสาร"), Frame("wood", "ผนังห้องโดยสาร")
    x0, x1 = CAB[0] + 0.02, NOSE - 0.06
    parts.append(piece(panel(x0, x1, math.radians(97), TAU - math.radians(97), "wood", RI - R, 48, 6), "แผงไม้ผนังล่าง", "wood"))
    for s in (-1, 1):
        side = "ซ้าย" if s > 0 else "ขวา"
        lo, hi = sorted((s * WINDOW, s * math.radians(97)))
        parts.append(piece(panel(x0, x1, lo, hi, "lining", RI - R, 10, 6), f"ผนังบุกราบ{side}", "lining"))
        spar(wd, x0, x1, s * math.radians(97), 0.05, 0.03, RI - R - 0.01, 6)
        spar(br, x0, x1, s * math.radians(93.8), 0.012, 0.012, RI - R - 0.008, 6)
        for k in range(9):
            x = x0 + 0.2 + 0.4 * k
            rib(wd, x, s * math.radians(98), s * math.radians(126), 0.05, 0.02, RI - R - 0.008, 6)
        for k, (r, mat, name) in enumerate(((0.016, "copper", "ท่อน้ำ"), (0.02, "brass", "ท่ออากาศ"), (0.012, "ink", "สายไฟ"))):
            a = s * math.radians(70 + 4.2 * k)
            parts.append(piece(tube("p", [rim(x0 + (x1 - x0) * i / 6, a, RI - R - 0.03) for i in range(7)], r, mat, 12), f"{name}กราบ{side}", mat))
        for k in range(8):
            rib(br, x0 + 0.25 + 0.44 * k, s * math.radians(68.5), s * math.radians(80), 0.016, 0.006, RI - R - 0.05, 4)
        # ราวจับยาวใต้ขอบกระจก
        rail = [rim(x, s * math.radians(66), RI - R - 0.1) for x in (0.0, 0.7, 1.4, 2.1)]
        br.path(rail, 0.026, 0.026)
        for p in rail:
            br.box(p, p + Vector((0, p.y, p.z)).normalized() * 0.09, 0.018, 0.018)
    half = 1.075
    for k in range(15):
        y = -half + 2 * half * (k + 0.5) / 15
        end = min(3.42, NOSE + math.sqrt(max(0, RI ** 2 - y * y - F * F)) - 0.02)
        parts.append(rbox(((x0 + end) / 2, y, F - 0.016), (end - x0, 2 * half / 15 - 0.004, 0.032), "wood" if k % 3 else "wood_dark", 0.003, f"ไม้พื้นแผ่นที่ {k + 1}", None, 1))
        for i in range(9):
            br.disc((x0 + 0.12 + 0.36 * i, y, F + 0.0005), Z, 0.006, 0.002, 0, 8)
    # พรมทางเดินกับขอบทอง
    parts.append(rbox((0.75, 0, F + 0.006), (2.4, 0.62, 0.012), "leather", 0.004, "พรมทางเดิน", None, 1))
    for y in (-0.27, 0.27):
        br.box((-0.4, y, F + 0.0125), (1.9, y, F + 0.0125), 0.012, 0.002)
    return join("Cabin", [*parts, br.done(), wd.done()])


def seat():
    """เก้าอี้เบาะหนังกว้าง 56 เซนติเมตร หันหน้า +x จุดศูนย์อยู่กลางฐานบนพื้น"""
    parts, br = [], Frame("brass", "เก้าอี้")
    h = 0.45
    parts.append(rbox((0.02, 0, h - 0.075), (0.52, 0.54, 0.07), "leather_dark", 0.025, "ฐานเบาะ"))
    rolls = []
    for j in range(8):
        y = -0.231 + 0.066 * j
        pts = [(-0.24, y, h - 0.03), (-0.21, y, h + 0.0), (-0.05, y, h - 0.006), (0.13, y, h + 0.004), (0.25, y, h - 0.01), (0.285, y, h - 0.06), (0.275, y, h - 0.1)]
        rolls.append(tube("roll", curve_pts(pts, 3), 0.038, "leather", 14))
        rolls += [ball("roll", 0.038, pts[0], "leather", 2), ball("roll", 0.038, pts[-1], "leather", 2)]
    parts.append(piece(join("cushion", rolls), "เบาะรองนั่ง", "leather"))
    tilt = Matrix.Rotation(-0.2, 3, "Y")
    base = Vector((-0.25, 0, h - 0.02))
    parts.append(rbox(base + tilt @ Vector((-0.035, 0, 0.36)), (0.07, 0.54, 0.74), "leather_dark", 0.03, "โครงพนัก", tilt))
    rolls = []
    for j in range(8):
        y = -0.231 + 0.066 * j
        top = 0.74 - 0.05 * (abs(j - 3.5) / 3.5) ** 2
        pts = [base + tilt @ Vector((x, y, z)) for x, z in ((0.03, 0.03), (0.055, 0.12), (0.062, 0.24), (0.04, 0.42), (0.034, 0.6), (0.02, top), (-0.02, top + 0.03))]
        rolls.append(tube("roll", curve_pts(pts, 3), 0.037, "leather", 14))
        rolls += [ball("roll", 0.037, pts[0], "leather", 2), ball("roll", 0.037, pts[-1], "leather", 2)]
    parts.append(piece(join("back", rolls), "พนักพิง", "leather"))
    parts.append(rbox(base + tilt @ Vector((0.02, 0, 0.88)), (0.09, 0.3, 0.17), "leather", 0.042, "ที่พิงศีรษะ", tilt, 4))
    for s in (-1, 1):
        br.box(base + tilt @ Vector((-0.03, 0.09 * s, 0.7)), base + tilt @ Vector((-0.01, 0.09 * s, 0.86)), 0.014, 0.014)
        side = "ซ้าย" if s > 0 else "ขวา"
        parts.append(rbox((0.03, 0.305 * s, h + 0.215), (0.4, 0.075, 0.045), "leather", 0.02, f"ที่วางแขน{side}", None, 3))
        parts.append(rbox((0.03, 0.305 * s, h + 0.186), (0.42, 0.06, 0.018), "wood", 0.006, f"ไม้รองแขน{side}"))
        br.path([Vector((0.2, 0.305 * s, h + 0.18)), Vector((0.23, 0.3 * s, h + 0.05)), Vector((0.18, 0.285 * s, h - 0.08))], 0.022, 0.022).path([Vector((-0.17, 0.305 * s, h + 0.18)), Vector((-0.2, 0.3 * s, h + 0.05)), Vector((-0.17, 0.285 * s, h - 0.08))], 0.022, 0.022)
        # เข็มขัดนิรภัยพาดบ่า หัวเข็มขัดกลาง
        strap = [base + tilt @ Vector((0.0, 0.1 * s, 0.78)), base + tilt @ Vector((0.1, 0.1 * s, 0.6)), base + tilt @ Vector((0.105, 0.09 * s, 0.25)), Vector((-0.1, 0.05 * s, h + 0.05)), Vector((0.0, 0.02 * s, h + 0.042))]
        f = Frame("canvas", "")
        f.path(curve_pts(strap, 4), 0.045, 0.004, None)
        parts.append(piece(f.done(), f"สายเข็มขัด{side}", "canvas"))
    parts.append(rbox((0.02, 0, h + 0.046), (0.05, 0.06, 0.016), "chrome", 0.005, "หัวเข็มขัด"))
    # ขาเสาเดี่ยวหมุนได้ บนรางเลื่อน
    parts.append(piece(lathe("post", [(0.2, 0.0), (0.2, 0.018), (0.12, 0.035), (0.055, 0.07), (0.045, 0.28), (0.1, 0.33), (0.1, 0.345)], "brass", 36), "ขาเก้าอี้", "brass"))
    br.ring((0, 0, 0.018), Z, 0.175, 8, 0.01)
    for y in (-0.2, 0.2):
        br.box((-0.22, y, h - 0.12), (0.25, y, h - 0.12), 0.03, 0.025)
    return join("Seat", [*parts, br.done()])


def dashboard():
    """แผงบังคับไม้มะฮอกกานี โค้งรับคนขับสองคน แท่นกลาง คานเหนือศีรษะ"""
    parts, br, wd = [], Frame("brass", "แผงบังคับ"), Frame("wood_dark", "แผงบังคับ")

    def face(u, v):
        y = 1.12 - 2.24 * u
        return Vector((dash_x(y), y, LOW)) + LEAN * v, (u, v)

    def front(u, v):
        y = 1.12 - 2.24 * u
        return Vector((dash_x(y) + 0.12 * (1 - v), y, F + 0.02 + (LOW - F - 0.02) * v)), (u, v)

    def cap(u, v):
        y = 1.12 - 2.24 * u
        p = Vector((dash_x(y), y, LOW)) + LEAN
        return p + Vector((0.26 * v, 0, 0.03 * math.sin(math.pi * v))), (u, v)
    parts.append(piece(modify(grid("board", 40, 4, face, "wood"), "SOLIDIFY", thickness=0.03, offset=0), "หน้าแผงไม้", "wood"))
    parts.append(piece(modify(grid("board", 40, 3, front, "wood_dark"), "SOLIDIFY", thickness=0.024, offset=0), "แผงล่าง", "wood_dark"))
    parts.append(piece(modify(grid("board", 40, 6, cap, "leather_dark"), "SOLIDIFY", thickness=0.03, offset=0), "หลังแผงหุ้มหนัง", "leather_dark"))
    edge = [Vector((dash_x(y), y, LOW)) for y in DASH]
    parts.append(piece(tube("p", edge, 0.016, "brass", 12), "ขอบล่างทองเหลือง", "brass"))
    parts.append(piece(tube("p", [p + LEAN for p in edge], 0.02, "leather", 12), "ขอบบนหุ้มหนัง", "leather"))
    # แผ่นทองเหลืองใต้กลุ่มหน้าปัด
    for y0, w in ((0.68, 0.62), (-0.68, 0.62)):
        for q in range(-3, 4):
            m = on_dash(y0 + q * w / 7.2, 0.52, -0.001)
            br.bolt(m.to_translation() + LEAN * 0.44, m.col[2].xyz, 0.005)
            br.bolt(m.to_translation() - LEAN * 0.44, m.col[2].xyz, 0.005)
    # คอพวงมาลัย
    for y in (0.70, -0.70):
        c, n = helm_at(y)
        br.box(c - n * 0.02, c - n * 0.34, 0.05, 0.05)
        br.disc(c - n * 0.05, n, 0.05, 0.06, 0, 24).disc(c - n * 0.3, n, 0.075, 0.03, 0, 24)
        # แป้นเหยียบ รางกับฐาน
        for q in (-1, 1):
            br.box((2.66, y + 0.11 * q, F + 0.02), (2.6, y + 0.11 * q, F + 0.2), 0.03, 0.02)
    # แท่นกลาง
    parts.append(rbox((2.36, 0, F + 0.3), (0.5, 0.32, 0.6), "wood", 0.02, "แท่นกลาง"))
    parts.append(rbox((2.36, 0, F + 0.606), (0.46, 0.28, 0.014), "brass", 0.005, "หน้าแท่นทองเหลือง"))
    for k in range(4):
        parts.append(rbox((2.36, 0.09 - 0.06 * k, F + 0.6145), (0.24, 0.02, 0.004), "ink", 0.002, f"ร่องคันโยกที่ {k + 1}", None, 1))
    parts.append(piece(lathe("cup", [(0.034, F + 0.614), (0.044, F + 0.622), (0.044, F + 0.614)], "brass", 24, (2.18, 0.0, 0)), "ที่วางแก้ว", "brass"))
    # แผงเหนือศีรษะ แขวนจากสันหลังคา
    m = overhead(0, 0)
    turn = m.to_3x3()
    parts.append(rbox(m.to_translation() - turn @ Vector((0, 0, 0.035)), (0.5, 0.2, 0.06), "wood", 0.015, "แผงเหนือศีรษะ", turn))
    for q in (-0.2, 0.2):
        br.box(m.to_translation() + turn @ Vector((q, 0, -0.06)), Vector((2.2, -q, RI - 0.03)), 0.02, 0.02)
    return join("Dashboard", [*parts, br.done(), wd.done()])


def overhead(u, v):
    """แผงเหนือศีรษะ u ซ้ายขวา v ขึ้นลง"""
    n, up = Vector((-0.62, 0, -0.78)).normalized(), Vector((-0.78, 0, 0.62)).normalized()
    m = facing((2.25, 0, 1.12), n, up)
    return m @ Matrix.Translation((u, v, 0))


def helm_at(y):
    return Vector((dash_x(y) - 0.2, y, F + 0.72)), Vector((-0.86, 0, 0.5)).normalized()


def helm():
    """พวงมาลัยเรือหกด้าม เส้นผ่านศูนย์กลาง 42 เซนติเมตร"""
    parts = [piece(tube("w", [(0.155 * math.cos(TAU * k / 48), 0.155 * math.sin(TAU * k / 48), 0) for k in range(48)], 0.016, "wood", 14, closed=True), "วงพวงมาลัย", "wood")]
    f = Frame("brass", "พวงมาลัย")
    for r in (0.139, 0.171):
        f.path([(r * math.cos(TAU * k / 48), r * math.sin(TAU * k / 48), 0.012) for k in range(48)], 0.006, 0.003, None, True)
    for k in range(6):
        a = TAU * k / 6 + math.pi / 2
        d = Vector((math.cos(a), math.sin(a), 0))
        f.box(d * 0.03, d * 0.14, 0.016, 0.012)
        h = lathe("grip", [(0.007, 0), (0.0125, 0.012), (0.014, 0.035), (0.01, 0.058), (0, 0.062)], "wood", 16)
        parts.append(piece(moved(h, d * 0.168, d), f"ด้ามพวงมาลัยที่ {k + 1}", "wood"))
    parts.append(piece(lathe("hub", [(0.042, -0.02), (0.045, 0.01), (0.03, 0.022), (0, 0.026)], "brass", 28), "ดุมพวงมาลัย", "brass"))
    return join("HelmWheel", [*parts, f.done()])


def furniture():
    """โต๊ะแผนที่ ตู้เก็บของ ถังดับเพลิง กล่องยา กระติกน้ำ หลังแถวที่สอง"""
    parts, br = [], Frame("brass", "ของในห้อง")
    # โต๊ะแผนที่กราบซ้าย พับจากผนัง
    parts.append(rbox((1.08, 1.08, F + 0.74), (0.62, 0.34, 0.024), "wood", 0.006, "โต๊ะแผนที่"))
    for x in (0.82, 1.34):
        br.box((x, 1.24, F + 0.5), (x, 0.98, F + 0.725), 0.018, 0.018)
    parts.append(rbox((1.08, 1.06, F + 0.7535), (0.5, 0.26, 0.002), "lining", 0.0008, "แผนที่เซลล์", None, 1))
    # ตู้สองข้างหน้าผนังกั้น
    for s in (-1, 1):
        side = "ซ้าย" if s > 0 else "ขวา"
        parts.append(rbox((-0.32, 0.93 * s, F + 0.44), (0.4, 0.5, 0.88), "wood", 0.015, f"ตู้{side}"))
        for k in range(3):
            z = F + 0.17 + 0.27 * k
            parts.append(rbox((-0.112, 0.93 * s, z), (0.02, 0.44, 0.23), "wood_dark", 0.008, f"ลิ้นชัก{side}ที่ {k + 1}"))
            br.path(curve_pts([(-0.1, 0.93 * s - 0.05, z + 0.03), (-0.07, 0.93 * s - 0.05, z + 0.03), (-0.07, 0.93 * s + 0.05, z + 0.03), (-0.1, 0.93 * s + 0.05, z + 0.03)], 2), 0.01, 0.01)
        parts.append(rbox((-0.32, 0.93 * s, F + 0.895), (0.42, 0.52, 0.025), "brass", 0.006, f"หน้าตู้{side}"))
    at = (-0.38, -0.78, F + 0.91)
    parts.append(piece(lathe("bottle", [(0, 0), (0.055, 0.002), (0.057, 0.2), (0.045, 0.235), (0.02, 0.25), (0.02, 0.28), (0.026, 0.285), (0.026, 0.31), (0, 0.312)], "chrome", 28, at), "กระติกน้ำ", "chrome"))
    for k in range(2):
        parts.append(piece(lathe("cup", [(0, 0.002), (0.03, 0.002), (0.036, 0.075), (0.033, 0.075), (0.028, 0.008), (0, 0.008)], "enamel", 24, (-0.26, -0.8 - 0.1 * k, F + 0.908)), f"แก้วใบที่ {k + 1}", "enamel"))
    parts.append(rbox((-0.34, 0.86, F + 0.98), (0.2, 0.3, 0.15), "enamel", 0.02, "กล่องปฐมพยาบาล"))
    cross = Frame("red", "")
    cross.box((-0.238, 0.83, F + 0.98), (-0.238, 0.89, F + 0.98), 0.004, 0.02, Z).box((-0.238, 0.86, F + 0.95), (-0.238, 0.86, F + 1.01), 0.02, 0.004, (1, 0, 0))
    parts.append(piece(cross.done(), "กากบาทแดง", "red"))
    ext = (1.0, -1.1, F)
    parts.append(piece(lathe("ext", [(0, 0), (0.07, 0.005), (0.072, 0.38), (0.05, 0.43), (0.02, 0.45), (0.02, 0.49), (0, 0.49)], "red", 28, ext), "ถังดับเพลิง", "red"))
    br.disc(Vector(ext) + Vector((0, 0, 0.25)), Z, 0.08, 0.03, 0.07, 28).box(Vector(ext) + Vector((0, 0.02, 0.5)), Vector(ext) + Vector((0, 0.11, 0.53)), 0.018, 0.012)
    parts.append(pipe([Vector(ext) + Vector((0.02, 0, 0.47)), Vector(ext) + Vector((0.1, 0, 0.46)), Vector(ext) + Vector((0.11, 0, 0.2))], 0.011, "rubber", "สายถังดับเพลิง"))
    return join("CabinGoods", [*parts, br.done()])


def read_lamp():
    f = Frame("brass", "โคมอ่านแผนที่")
    f.path(curve_pts([(0, 0, 0), (0, 0.0, 0.16), (0, -0.12, 0.24)], 4), 0.012, 0.012).disc((0, 0, 0.004), Z, 0.035, 0.012, 0, 24)
    shade = moved(lathe("shade", [(0.018, 0.02), (0.05, -0.045), (0.052, -0.045), (0.02, 0.026), (0, 0.026)], "green", 28), (0, -0.135, 0.225))
    return join("ReadLamp", [f.done(), piece(shade, "โป๊ะโคม", "green")])


def build():
    KINDS.add("Cabin", lining())
    KINDS.add("Seat", seat())
    KINDS.add("Dashboard", dashboard())
    KINDS.add("HelmWheel", helm())
    KINDS.add("CabinGoods", furniture())
    KINDS.add("ReadLamp", read_lamp())
    KINDS.add("ReadBulb", piece(ball("bulb", 0.024, (0, -0.135, 0.195), "arc_warm", 2), "หลอดโคมอ่าน", "arc_warm"))
    KINDS.add("Pedal", rbox((0, 0, 0), (0.02, 0.1, 0.17), "rubber", 0.008, "แป้นเหยียบ"))
    strip = Frame("arc_warm", "")
    strip.box((-1.7, 0, 0), (1.7, 0, 0), 0.012, 0.01)
    KINDS.add("FloorGlow", piece(strip.done(), "เส้นไฟพื้น", "arc_warm"))
    one = Matrix.Identity(4)
    for k in ("Cabin", "Dashboard", "CabinGoods"):
        fit(k, one)
    for i, (x, y) in enumerate(SEATS):
        fit("Seat", Matrix.Translation((x, y, F)), seat=i)
        BLOCKS.append([x - 0.34, -y - 0.32, x + 0.3, -y + 0.32])
    BLOCKS.append([2.08, -0.17, 2.7, 0.17])
    for s in (-1, 1):
        BLOCKS.append(sorted_rect(-0.55, 0.66 * s, -0.1, 1.2 * s))
        fit("FloorGlow", Matrix.Translation((1.25, 1.06 * s, F + 0.02)), lit="CabinLight")
    for y in (0.70, -0.70):
        c, n = helm_at(y)
        fit("HelmWheel", facing(c, n), helm=True, move=move("helm", "turn", "z", 1.6, -1.6))
        for q in (-1, 1):
            fit("Pedal", basis((2.58, y + 0.11 * q, F + 0.24), (0.9, 0, -0.42), (0.42, 0, 0.9)), move=move("pitch", "turn", "y", -0.3 * q, 0.3 * q))
    # หน้าปัด กลุ่มซ้ายเรื่องการเดินเรือ กลุ่มขวาเรื่องเครื่อง
    y = 0.70
    dial("depth", "ความลึก", "m", 0, 400, 100, on_dash(y, 0.62), 0.082)
    dial("speed", "ความเร็ว", "m/s", 0, 32, 8, on_dash(y + 0.2, 0.7), 0.052)
    dial("heading", "ทิศหัวเรือ", "°", 0, 360, 45, on_dash(y - 0.2, 0.7), 0.052)
    dial("pitch", "มุมเงย", "°", -80, 80, 40, on_dash(y + 0.2, 0.28), 0.045)
    dial("water_temp", "อุณหภูมิน้ำ", "°C", 0, 60, 10, on_dash(y - 0.2, 0.28), 0.045)
    y = -0.70
    dial("rpm", "รอบเครื่อง", "rpm", 0, 1800, 300, on_dash(y, 0.62), 0.082, [1500, 1800])
    dial("fuel_left", "เชื้อเพลิงซ้าย", "%", 0, 100, 20, on_dash(y + 0.2, 0.7), 0.052, [0, 15])
    dial("fuel_right", "เชื้อเพลิงขวา", "%", 0, 100, 20, on_dash(y - 0.2, 0.7), 0.052, [0, 15])
    dial("battery", "แบตเตอรี่", "%", 0, 100, 20, on_dash(y + 0.2, 0.28), 0.045, [0, 15])
    dial("ballast", "น้ำอับเฉา", "%", 0, 100, 20, on_dash(y - 0.2, 0.28), 0.045)
    m = on_dash(0, 0.66)
    f = Frame("brass", "จอโซนาร์")
    f.disc((0, 0, 0.0), Z, 0.135, 0.03, 0.112, 56).ring((0, 0, 0.015), Z, 0.124, 12, 0.005)
    KINDS.add("SonarCase", f.done())
    fit("SonarCase", m)
    FIX.append({"kind": "", "at": spot(m.to_translation()), "turn": quat(m), "sonar": 0.112})
    row = (("Engine", "เครื่องยนต์", "green"), ("Sonar", "โซนาร์", "teal"), ("BallastPump", "ปั๊มอับเฉา", "blue"), ("ArmLeft", "แขนกลซ้าย", "amber"), ("ArmRight", "แขนกลขวา", "amber"), ("Horn", "แตร", "white"),
           ("HeadLamp", "ไฟหน้า", "white"), ("InnerDoor", "ประตูใน", "teal"), ("EngineDoor", "ห้องเครื่อง", "teal"), ("Equalize", "ปรับแรงดัน", "blue"), ("BlowBallast", "ปล่อยอับเฉา", "red"), ("Emergency", "ฉุกเฉิน", "red"))
    for k, (c, text, color) in enumerate(row):
        button(c, text, on_dash(0.1925 - 0.077 * (k % 6), 0.255 - 0.17 * (k // 6)), color)
    for k, (c, text) in enumerate((("CabinLight", "ไฟห้อง"), ("RedLight", "ไฟแดง"), ("ReadingLamp", "ไฟอ่าน"), ("Fan", "พัดลม"), ("HeadLamp", "ไฟหน้า"))):
        switch(c, text, overhead(-0.18 + 0.09 * k, 0.012))
    # คันโยกแท่นกลาง ดันไปข้างหน้าคือเพิ่ม
    for k, (c, text) in enumerate((("Throttle", "คันเร่ง"), ("SideFan", "ใบพัดข้าง"), ("Ballast", "จม ลอย"), ("Trim", "เงยหัว"))):
        m = facing((2.36, 0.09 - 0.06 * k, F + 0.612), Z, (1, 0, 0))
        fit(f"Lever{c}", m, control=c, lever=True, move=move(f"control:{c}", "turn", "x", 0.55, -0.55))
        label(text, m, 0.0085, 0.145)
    # แผงอากาศข้างที่นั่งหลังกราบขวา
    wall = lambda x, z: facing((x, -math.sqrt(RI ** 2 - z * z) + 0.05, z), (0, 1, -0.0))  # noqa: E731
    parts = [rbox((0.3, -1.29, F + 0.72), (0.86, 0.03, 0.34), "wood_dark", 0.01, "แผงอากาศ")]
    KINDS.add("AirBoard", join("AirBoard", parts))
    fit("AirBoard", one)
    air = lambda x, z: facing((x, -1.273, F + z), (0, 1, 0))  # noqa: E731
    dial("oxygen", "ออกซิเจน", "%", 14, 24, 2, air(0.62, 0.77), 0.062, [14, 18])
    dial("carbon", "CO2", "%", 0, 3, 0.5, air(0.44, 0.77), 0.062, [1.5, 3])
    dial("cabin", "ความดันห้อง", "atm", 0, 2, 0.5, air(0.26, 0.77), 0.062)
    valve("Oxygen", "วาล์วออกซิเจน", air(0.06, 0.76), "green")
    button("Fan", "พัดลมฟอก", air(-0.06, 0.8), "blue")
    del wall
    # โคมเพดานอยู่หลังแถวหน้าเท่านั้น เหนือแผงบังคับไม่มีไฟ คนขับจะได้ไม่แสบตา
    for x in (-0.1, 0.82):
        lamp(facing((x, 0, RI - 0.045), (0, 0, -1), (1, 0, 0)))
    for x in (0.36, 1.27):
        fit("LampRed", facing((x, 0, RI - 0.05), (0, 0, -1), (1, 0, 0)), lit="RedLight")
    m = Matrix.Translation((1.34, 1.18, F + 0.752))
    fit("ReadLamp", m, control="ReadingLamp")
    fit("ReadBulb", m, lit="ReadingLamp")
    # ปุ่มประตูข้างผนังกั้น
    button("InnerDoor", "เปิดประตู", facing((CAB[0] + 0.035, 0.52, F + 1.12), (1, 0, 0)), "teal")
    dial("lock", "ความดันห้องออกน้ำ", "atm", 0, 50, 10, facing((CAB[0] + 0.04, 0.55, F + 1.34), (1, 0, 0)), 0.065)


def sorted_rect(x0, y0, x1, y1):
    """แปลงเป็นพิกัดเว็บ แกน z คือลบ y"""
    z = sorted((-y0, -y1))
    return [x0, z[0], x1, z[1]]

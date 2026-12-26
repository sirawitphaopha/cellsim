"""ห้องเครื่อง เครื่องยนต์สามสูบกราบซ้าย แบตเตอรี่กับแผงไฟกราบขวา ชุดเฟืองส่งกำลังไปเพลาใบพัดท้ายห้อง"""
from ship.cabin import sorted_rect
from ship.kit import *  # noqa: F403

CYL = (-3.5, -3.8, -4.1)
EY = 0.74


def room():
    parts, st, br = [], Frame("steel", "ห้องเครื่อง"), Frame("brass", "ห้องเครื่อง")
    x0, x1 = BAY
    parts.append(piece(panel(x0 + 0.02, x1 - 0.02, SKY, TAU - SKY, "lining", RI - R, 40, 8), "ผนังห้องเครื่อง", "lining"))
    for x in (-3.55, -4.0, -4.45):
        rib(st, x, SKY, TAU - SKY, 0.045, 0.05, RI - R - 0.025, 36)
    n = 22
    for k in range(n):
        # พื้นเหล็กลายกันลื่น กว้างตามท้องเรือที่สอบเข้า
        x = x1 - 0.045 - (x1 - x0 - 0.06) * k / n
        half = math.sqrt(max(0.05, (hull_r(x - 0.04) - 0.08) ** 2 - F * F)) - 0.01
        parts.append(rbox((x, 0, F - 0.012), (0.078, 2 * half, 0.024), "steel", 0.003, f"แผ่นพื้นเหล็กที่ {k + 1}", None, 1))
        for i in range(9):
            y = -0.36 + 0.09 * i
            st.box((x - 0.018, y - 0.014 * (-1) ** i, F + 0.001), (x + 0.018, y + 0.014 * (-1) ** i, F + 0.001), 0.006, 0.004)
    # ท่อเดินรอบห้อง น้ำมัน น้ำหล่อเย็น ลมอัด พร้อมรัดท่อกับวาล์วเหลี่ยม
    for s in (-1, 1):
        side = "ซ้าย" if s > 0 else "ขวา"
        for k, (deg, r, mat, name) in enumerate(((48, 0.028, "copper", "ท่อน้ำหล่อเย็น"), (54, 0.02, "brass", "ท่อน้ำมัน"), (59, 0.024, "steel_light", "ท่อลมอัด"), (64, 0.014, "rubber", "สายไฟ"), (67, 0.014, "rubber", "สายไฟ")) if s > 0 else ((40.5, 0.024, "copper", "ท่อน้ำหล่อเย็น"), (44.5, 0.018, "brass", "ท่อน้ำมัน"), (48, 0.02, "steel_light", "ท่อลมอัด"))):
            pts = [rim(x0 + 0.08 + (x1 - x0 - 0.12) * i / 10, s * math.radians(deg), RI - R - 0.05) for i in range(11)]
            parts.append(piece(tube("p", pts, r, mat, 14), f"{name}{side}เส้นที่ {k + 1}", mat))
            if k < 3:
                for x in (-3.3, -4.2):
                    c = rim(x - 0.06 * k, s * math.radians(deg), RI - R - 0.05)
                    br.disc(c, (1, 0, 0), r * 1.9, 0.05, 0, 6)
                    br.disc(c + Vector((0.05, 0, 0)), (1, 0, 0), r * 1.5, 0.03, 0, 16).disc(c - Vector((0.05, 0, 0)), (1, 0, 0), r * 1.5, 0.03, 0, 16)
        for x in (-3.22, -3.8, -4.7):
            rib(br, x, s * math.radians(45 if s > 0 else 39), s * math.radians(70 if s > 0 else 50), 0.03, 0.008, RI - R - 0.085, 6)
    # ถังขยายน้ำ เครื่องอัดลม ชั้นเครื่องมือ ผ้าเช็ดมือ
    parts.append(piece(lathe_x("tank", [(-0.3, 0), (-0.27, 0.08), (-0.2, 0.12), (0.2, 0.12), (0.27, 0.08), (0.3, 0)], "copper", 36, (-3.8, 0.98, F + 1.5)), "ถังพักน้ำหล่อเย็น", "copper"))
    for x in (-3.98, -3.62):
        br.disc((x, 0.98, F + 1.5), (1, 0, 0), 0.128, 0.03, 0.118, 36)
        br.box((x, 1.0, F + 1.6), (x, 1.02, F + 1.74), 0.03, 0.01)
    board = rbox((-4.52, -0.86, F + 1.1), (0.03, 0.5, 0.62), "wood", 0.008, "แผงเครื่องมือ")
    parts.append(board)
    ch = Frame("chrome", "เครื่องมือ")
    for k in range(5):
        y, h = -0.66 - 0.095 * k, 0.2 + 0.05 * k
        ch.box((-4.495, y, F + 1.36), (-4.495, y, F + 1.36 - h), 0.016, 0.008, (1, 0, 0), "ประแจ")
        ch.disc((-4.495, y, F + 1.36), (1, 0, 0), 0.02, 0.01, 0.01, 14).disc((-4.495, y, F + 1.36 - h), (1, 0, 0), 0.018, 0.01, 0.009, 14)
    parts.append(ch.done())
    parts.append(rbox((-3.18, -0.62, F + 0.09), (0.18, 0.34, 0.17), "red", 0.012, "กล่องเครื่องมือ"))
    parts.append(pipe([(-3.18, -0.72, F + 0.175), (-3.18, -0.72, F + 0.22), (-3.18, -0.52, F + 0.22), (-3.18, -0.52, F + 0.175)], 0.008, "chrome", "หูกล่องเครื่องมือ"))
    r = hull_r(x0) - 0.06
    for k in range(3):
        for i in range(24 + 8 * k):
            a = TAU * i / (24 + 8 * k)
            rr = 0.42 + 0.3 * k
            if rr < r:
                st.bolt((x0 + 0.05, rr * math.cos(a), rr * math.sin(a)), (1, 0, 0), 0.009)
    st.disc((x0 + 0.03, 0, 0), (1, 0, 0), r, 0.04, 0.1, 64)
    for k in range(12):
        d = out(TAU * k / 12)
        st.ibeam(Vector((x0 + 0.06, 0, 0)) + d * 0.2, Vector((x0 + 0.06, 0, 0)) + d * (r - 0.03), 0.04, 0.035, (1, 0, 0))
    return join("EngineRoom", [*parts, st.done(), br.done()])


def engine():
    """แท่นเครื่อง ห้องข้อเหวี่ยง เสื้อสูบทองแดงครีบระบายร้อน ฝาสูบ ท่อไอดีไอเสีย"""
    parts, br, dk, ch = [], Frame("brass", "เครื่องยนต์"), Frame("iron", "เครื่องยนต์"), Frame("chrome", "เครื่องยนต์")
    cx = (CYL[0] + CYL[-1]) / 2
    for q in (-0.2, 0.2):
        dk.ibeam((-4.4, EY + q, F + 0.07), (-3.2, EY + q, F + 0.07), 0.09, 0.14)
    parts.append(rbox((cx, EY, F + 0.32), (1.06, 0.42, 0.36), "iron", 0.04, "ห้องข้อเหวี่ยง", None, 3))
    parts.append(rbox((cx, EY, F + 0.52), (1.0, 0.34, 0.06), "enamel", 0.015, "ฝาห้องข้อเหวี่ยง"))
    for x in CYL:
        i = CYL.index(x) + 1
        parts.append(piece(lathe("cyl", [(0.105, F + 0.54), (0.105, F + 0.88), (0.125, F + 0.885), (0.125, F + 0.92), (0.1, F + 0.94)], "copper", 36, (x, EY, 0)), f"เสื้อสูบที่ {i}", "copper"))
        for k in range(9):
            br.disc((x, EY, F + 0.58 + 0.033 * k), Z, 0.138, 0.012, 0.1, 36)
        br.ring((x, EY, F + 0.92), Z, 0.108, 8, 0.01)
        parts.append(rbox((x, EY, F + 0.965), (0.17, 0.13, 0.05), "brass", 0.015, f"ฝาสูบที่ {i}"))
        # เสากระเดื่องกับหัวเทียน
        for q in (-0.05, 0.05):
            ch.disc((x + q, EY, F + 1.02), Z, 0.009, 0.07, 0, 12)
        parts.append(pipe([(x, EY + 0.1, F + 0.9), (x, EY + 0.22, F + 0.88), (x - 0.02, EY + 0.27, F + 0.72), (x - 0.06, EY + 0.27, F + 0.55)], 0.026, "copper", f"ท่อไอเสียสูบที่ {i}"))
        parts.append(pipe([(x, EY - 0.1, F + 0.86), (x, EY - 0.19, F + 0.86), (x, EY - 0.21, F + 0.74)], 0.022, "brass", f"ท่อไอดีสูบที่ {i}"))
        parts.append(piece(tube("wire", curve_pts([(x + 0.06, EY, F + 1.0), (x + 0.1, EY + 0.04, F + 1.1), (x + 0.14, EY + 0.16, F + 1.12), (cx, EY + 0.3, F + 1.06)], 4), 0.006, "rubber", 8), f"สายหัวเทียนสูบที่ {i}", "rubber"))
    parts.append(pipe([(-3.35, EY - 0.21, F + 0.72), (-4.25, EY - 0.21, F + 0.72)], 0.034, "brass", "ท่อรวมไอดี"))
    parts.append(pipe([(-3.4, EY + 0.27, F + 0.53), (-4.1, EY + 0.27, F + 0.53), (-4.4, EY + 0.16, F + 0.5), (-4.6, 0.55, F + 0.6), (-4.9, 0.45, F + 0.8)], 0.045, "copper", "ท่อรวมไอเสีย"))
    dk.ring((-3.265, EY, F + 0.32), (1, 0, 0), 0.15, 8, 0.012)
    # กรองเชื้อเพลิงแก้ว
    parts.append(piece(lathe("bowl", [(0.045, 0), (0.05, 0.02), (0.05, 0.11), (0.056, 0.115), (0.056, 0.14), (0, 0.145)], "ochre", 26, (-3.3, EY - 0.3, F + 0.55)), "กรองเชื้อเพลิง", "ochre"))
    return join("Engine", [*parts, br.done(), dk.done(), ch.done()])


def battery():
    """แบตเตอรี่แปดลูก ชั้นวาง เครื่องปั่นไฟ แผงคัตเอาต์ กล่องเครื่องมือ"""
    parts, br, dk = [], Frame("brass", "ระบบไฟฟ้า"), Frame("iron", "ระบบไฟฟ้า")
    y = -0.78
    for z in (0.08, 0.5):
        parts.append(rbox((-3.75, y, F + z), (1.2, 0.44, 0.03), "wood_dark", 0.006, "ชั้นแบตเตอรี่"))
        for k in range(4):
            x = -3.32 - 0.29 * k
            parts.append(rbox((x, y, F + z + 0.155), (0.25, 0.34, 0.27), "ink", 0.015, "หม้อแบตเตอรี่"))
            parts.append(rbox((x, y, F + z + 0.297), (0.24, 0.33, 0.018), "wood", 0.004, "ฝาหม้อแบตเตอรี่"))
            for q in (-1, 1):
                parts.append(piece(lathe("post", [(0.016, F + z + 0.3), (0.016, F + z + 0.335), (0, F + z + 0.34)], "brass" if q > 0 else "steel", 14, (x + 0.07 * q, y + 0.09, 0)), "ขั้วแบตเตอรี่", "brass"))
            if k:
                br.box((x + 0.22, y + 0.09, F + z + 0.342), (x + 0.07, y + 0.09, F + z + 0.342), 0.024, 0.008)
    for x in (-3.16, -4.34):
        for q in (-0.2, 0.2):
            dk.box((x, y + q, F), (x, y + q, F + 0.92), 0.03, 0.03)
    parts.append(rbox((-3.72, -1.0, F + 1.24), (1.0, 0.05, 0.6), "ink", 0.012, "แผงไฟฟ้า"))
    for k in range(4):
        x = -3.42 - 0.21 * k
        br.box((x, -0.97, F + 1.0), (x, -0.97, F + 1.11), 0.05, 0.014, (0, 1, 0)).box((x, -0.96, F + 1.11), (x, -0.9, F + 1.19), 0.02, 0.014)
        parts.append(piece(lathe("grip", [(0.01, 0), (0.013, 0.02), (0.011, 0.06), (0, 0.063)], "red", 14, (x, -0.895, F + 1.185)), f"คัตเอาต์ที่ {k + 1}", "red"))
    # เครื่องปั่นไฟ
    parts.append(piece(lathe_x("gen", [(-0.2, 0), (-0.2, 0.1), (-0.17, 0.15), (0.17, 0.15), (0.2, 0.1), (0.2, 0)], "iron", 36, (-4.6, -0.42, F + 0.24)), "เครื่องปั่นไฟ", "iron"))
    for k in range(9):
        br.disc((-4.75 + 0.037 * k, -0.42, F + 0.24), (1, 0, 0), 0.158, 0.012, 0.145, 36)
    return join("Battery", [*parts, br.done(), dk.done()])


def rocker():
    f, g = Frame("chrome", "กระเดื่องวาล์ว"), Frame("brass", "กระเดื่องวาล์ว")
    f.box((-0.07, 0, 0), (0.07, 0, 0), 0.022, 0.018)
    g.disc((0, 0, 0), (0, 1, 0), 0.02, 0.06, 0, 18).disc((-0.065, 0, -0.012), Z, 0.012, 0.02, 0, 12).disc((0.065, 0, -0.012), Z, 0.012, 0.02, 0, 12)
    return join("Rocker", [f.done(), g.done()])


GEARS = ((0.30, 48), (0.17, 27))


def build():
    KINDS.add("EngineRoom", room())
    KINDS.add("Engine", engine())
    KINDS.add("Battery", battery())
    KINDS.add("Rocker", rocker())
    KINDS.add("GearBig", cog(GEARS[0][0], GEARS[0][1], 0.07, "brass", 6))
    KINDS.add("GearSmall", cog(GEARS[1][0], GEARS[1][1], 0.07, "copper", 5))
    fly = Frame("steel_light", "ล้อช่วยแรง")
    fly.disc((0, 0, 0), Z, 0.25, 0.08, 0.2, 64)
    for k in range(5):
        a = TAU * k / 5
        fly.box((0.03 * math.cos(a), 0.03 * math.sin(a), 0), (0.21 * math.cos(a), 0.21 * math.sin(a), 0), 0.045, 0.04)
    fly.disc((0, 0, 0), Z, 0.05, 0.11, 0, 24)
    KINDS.add("Flywheel", fly.done())
    s = Frame("chrome", "เพลาใบพัด")
    s.disc((0, 0, -0.9), Z, 0.045, 2.1, 0, 24)
    for z in (0.02, -0.12):
        s.disc((0, 0, z), Z, 0.09, 0.03, 0, 24).ring((0, 0, z + 0.015), Z, 0.07, 8, 0.01)
    KINDS.add("DriveLine", s.done())
    arc = Frame("arc", "")
    arc.disc((0, 0, 0), Z, 0.012, 0.02, 0, 10)
    KINDS.add("Spark", piece(arc.done(), "ประกายหัวเทียน", "arc"))
    one = Matrix.Identity(4)
    for k in ("EngineRoom", "Engine", "Battery"):
        fit(k, one)
    BLOCKS.append(sorted_rect(-4.45, 0.46, -3.1, 1.3))
    BLOCKS.append(sorted_rect(-4.45, -0.5, -3.1, -1.3))
    BLOCKS.append(sorted_rect(-5.0, -1.2, -4.45, 1.2))
    for i, x in enumerate(CYL):
        fit("Rocker", Matrix.Translation((x, EY, F + 1.06)), rock=[0.22, 2.0944 * i])
        fit("Spark", Matrix.Translation((x + 0.02, EY - 0.05, F + 1.0)), lit="Engine")
    # แรงจากข้อเหวี่ยงผ่านล้อช่วยแรง เฟืองเล็ก เฟืองใหญ่ ไปเพลาใบพัด อัตราทดตามจำนวนฟัน
    a, b = GEARS[0][0], GEARS[1][0]
    zc = F + 0.32
    ratio = GEARS[1][1] / GEARS[0][1]
    fit("Flywheel", facing((-4.5, EY, zc), (1, 0, 0)), crank=1.0)
    y = math.sqrt((a + b) ** 2 - zc ** 2) if abs(zc) < a + b else a + b
    hub = Vector((-4.72, 0, 0))
    small = hub + Vector((0, y, zc)).normalized() * (a + b)
    fit("GearSmall", facing(small, (1, 0, 0)), crank=1.0)
    fit("GearBig", facing(hub, (1, 0, 0)) @ Matrix.Rotation(math.pi / GEARS[0][1], 4, "Z"), crank=-ratio)
    fit("DriveLine", facing(hub, (1, 0, 0)), crank=-ratio)
    at = lambda x, z: facing((x, -0.972, F + z - 0.03), (0, 1, 0))  # noqa: E731
    dial("oil", "น้ำมันเครื่อง", "°C", 20, 140, 40, at(-3.4, 1.42), 0.075, [115, 140])
    dial("rpm", "รอบเครื่อง", "rpm", 0, 1800, 300, at(-3.6, 1.42), 0.075, [1500, 1800])
    dial("battery", "แบตเตอรี่", "%", 0, 100, 20, at(-3.8, 1.42), 0.075, [0, 15])
    button("Engine", "ติดเครื่อง", at(-3.99, 1.46), "green")
    button("Refuel", "เติมเชื้อเพลิง", at(-4.1, 1.46), "amber")
    button("EngineDoor", "ประตู", facing((BAY[1] - 0.045, -0.52, F + 1.15), (-1, 0, 0)), "teal")
    # วาล์วถังสองข้างบนผนังกั้นด้านหน้าห้อง
    for s, side, c, color in ((1, "ซ้าย", "TankLeft", "amber"), (-1, "ขวา", "TankRight", "amber")):
        m = facing((BAY[1] - 0.05, 0.62 * s, F + 0.95 if s > 0 else F + 1.42), (-1, 0, 0))
        valve(c, f"วาล์วถัง{side}", m, color, 1.1)
    lamp(facing((-3.35, 0, RI - 0.03), (0, 0, -1), (1, 0, 0)))
    lamp(facing((-4.2, 0, RI - 0.14), (0, 0, -1), (1, 0, 0)))

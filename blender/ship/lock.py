"""ห้องปรับแรงดัน ผนังกั้นทนแรงดัน ประตูเลื่อน ประตูออกน้ำ ชุดดำน้ำสี่ชุด แผงแรงดัน ช่องขึ้นลงบนหลังคา"""
from ship.cabin import sorted_rect
from ship.kit import *  # noqa: F403

HW, HH = 0.36, 0.87
DOOR_Z = F + 0.10 + HH
OUT_X = -1.825


def oval(a, k=1.0, hw=HW, hh=HH):
    c, s = math.cos(a), math.sin(a)
    return hw * k * math.copysign(abs(c) ** 0.55, c), hh * k * math.copysign(abs(s) ** 0.55, s)


def bulkhead(x, r, mat):
    """ผนังกั้นกลมเจาะช่องประตูรี ซี่กันโก่งรัศมี วงยาง น็อตรอบ"""
    n = 72

    def f(u, v):
        a = TAU * u
        y, z = oval(a, 1.02)
        p, q = Vector((0, y, z + DOOR_Z)), Vector((0, r * math.cos(a), r * math.sin(a)))
        return Vector((x, 0, 0)) + p.lerp(q, v), (u, v)
    parts = [piece(modify(grid("wall", n, 6, f, mat, wrap_u=True), "SOLIDIFY", thickness=0.04, offset=0), "ผนังกั้น", mat)]
    st, br, ru = Frame("steel", "ผนังกั้น"), Frame("brass", "ผนังกั้น"), Frame("rubber", "ผนังกั้น")
    ring = [oval(TAU * i / n, 1.05) for i in range(n)]
    for s in (-1, 1):
        br.path([Vector((x + 0.03 * s, y, z + DOOR_Z)) for y, z in ring], 0.05, 0.024, None, True)
        for i in range(0, n, 4):
            y, z = oval(TAU * i / n, 1.055)
            br.bolt((x + 0.042 * s, y, z + DOOR_Z), (s, 0, 0), 0.007)
    ru.path([Vector((x, y, z + DOOR_Z)) for y, z in [oval(TAU * i / n, 1.0) for i in range(n)]], 0.014, 0.05, None, True)
    for k in range(14):
        a = TAU * (k + 0.5) / 14
        y, z = oval(a, 1.16)
        p, q = Vector((x - 0.035, y, z + DOOR_Z)), Vector((x - 0.035, (r - 0.02) * math.cos(a), (r - 0.02) * math.sin(a)))
        if (q - p).length > 0.12:
            st.ibeam(p, q, 0.04, 0.035, (1, 0, 0))
    return [*parts, st.done(), br.done(), ru.done()]


def leaf():
    """บานประตูรีสูง 1.74 เมตร โป่งทนแรงดัน มีช่องกระจก กลอนแปดตัว วงล้อล็อก หันหน้า +z ของชิ้น ด้านบนคือ +y"""
    parts, br, st, n = [], Frame("brass", "บานประตู"), Frame("steel", "บานประตู"), 64

    def f(u, v):
        y, z = oval(TAU * u, 0.03 + 1.03 * v)
        return Vector((y, z, 0.015 + 0.045 * (1 - v ** 3))), (u, v)
    parts.append(piece(modify(grid("skin", n, 8, f, "enamel", wrap_u=True), "SOLIDIFY", thickness=0.025, offset=0), "บานประตู", "enamel"))
    br.path([Vector((*oval(TAU * i / n, 1.05), 0.012)) for i in range(n)], 0.034, 0.04, [Z] * n, True)
    for i in range(0, n, 2):
        br.bolt(Vector((*oval(TAU * i / n, 1.05), 0.032)), Z, 0.006)
    br.disc((0, 0.42, 0.07), Z, 0.16, 0.04, 0.115, 40).ring((0, 0.42, 0.09), Z, 0.138, 10, 0.007)
    for k in range(8):
        a = TAU * k / 8 + TAU / 16
        y, z = oval(a, 0.98)
        d = Vector((y, z + 0.18, 0)).normalized()
        st.box(Vector((0, -0.18, 0.09)) + d * 0.09, Vector((y, z, 0.045)), 0.03, 0.016, Z, "กลอน")
        br.box(Vector((y, z, 0.05)) - d * 0.12, Vector((y, z, 0.05)) - d * 0.07, 0.055, 0.03, Z, "ปลอกกลอน")
    parts.append(moved(wheel(0.13, "brass", 6, 0.09, "วงล้อล็อกประตู"), (0, -0.18, 0.13)))
    br.disc((0, -0.18, 0.09), Z, 0.04, 0.08, 0, 20)
    # มือจับด้านหลัง
    br.path(curve_pts([(0.2, -0.28, -0.01), (0.2, -0.28, -0.05), (0.2, -0.05, -0.05), (0.2, -0.05, -0.01)], 3), 0.02, 0.02)
    g = Frame("film_glass", "")
    g.disc((0, 0.42, 0.075), Z, 0.115, 0.012, 0, 32)
    return join("DoorLeaf", [*parts, br.done(), st.done(), piece(g.done(), "กระจกบานประตู", "film_glass")])


def suit():
    """ชุดดำน้ำหมวกทองแดง สูง 1.8 เมตร หันหน้า +x จุดศูนย์ที่พื้น"""
    parts, br, dk, K = [], Frame("brass", "ชุดดำน้ำ"), Frame("ink", "ชุดดำน้ำ"), 1.5
    head = Vector((0, 0, 0.98))
    parts.append(piece(ball("dome", 0.125, head, "copper", 4, (1, 1, 1.06)), "หมวกทองแดง", "copper"))
    for d, r, name in (((1, 0, 0), 0.066, "หน้า"), ((0.25, 1, 0.05), 0.048, "ซ้าย"), ((0.25, -1, 0.05), 0.048, "ขวา"), ((0.72, 0, 0.8), 0.04, "บน")):
        n = Vector(d).normalized()
        p = head + n * 0.119
        br.disc(p, n, r * 1.28, 0.03, r * 0.94, 36).ring(p + n * 0.015, n, r * 1.1, 10, 0.0045)
        g = Frame("blue", "")
        g.disc(p + n * 0.002, n, r * 0.95, 0.006, 0, 30)
        parts.append(piece(g.done(), f"กระจกหมวกช่อง{name}", "blue"))
        u = n.orthogonal().normalized()
        v = n.cross(u)
        for q in (-0.5, 0, 0.5):
            for a, b in ((u, v), (v, u)):
                br.box(p + n * 0.017 + a * r * q - b * r * 0.86, p + n * 0.017 + a * r * q + b * r * 0.86, 0.0035, 0.0035)
    parts.append(piece(lathe("collar", [(0.108, 0.862), (0.122, 0.85), (0.16, 0.82), (0.195, 0.775), (0.205, 0.742), (0.195, 0.735), (0.1, 0.735)], "copper", 48), "เกราะคอ", "copper"))
    br.disc((0, 0, 0.864), Z, 0.128, 0.02, 0.1, 44).ring((0, 0, 0.874), Z, 0.118, 12, 0.005).ring((0, 0, 0.752), Z, 0.19, 12, 0.008)
    parts.append(piece(lathe("body", [(0.1, 0.78), (0.15, 0.75), (0.172, 0.66), (0.162, 0.58), (0.168, 0.53), (0.158, 0.49), (0.172, 0.43), (0.16, 0.37), (0.1, 0.345), (0, 0.34)], "canvas", 36), "ตัวเสื้อผ้าใบ", "canvas"))
    for s in (-1, 1):
        side = "ซ้าย" if s > 0 else "ขวา"
        arm = curve_pts([(0, 0.14 * s, 0.7), (0.0, 0.205 * s, 0.63), (0.015, 0.225 * s, 0.5), (0.05, 0.215 * s, 0.39), (0.085, 0.2 * s, 0.335)], 4)
        parts.append(piece(tube("arm", arm, 0.05, "canvas", 18, radii=[1.1 - 0.4 * i / (len(arm) - 1) + 0.07 * (i % 2) for i in range(len(arm))]), f"แขนเสื้อ{side}", "canvas"))
        br.disc((0.085, 0.2 * s, 0.332), (0.45, -0.15 * s, -1), 0.043, 0.02, 0.028, 26)
        parts.append(piece(join("glove", [ball("palm", 0.04, (0.1, 0.195 * s, 0.29), "leather_dark", 3, (0.75, 0.62, 1.1)), *[ball("f", 0.0125, (0.085 + 0.017 * k, (0.187 + 0.004 * abs(k - 1.5)) * s, 0.238 + 0.004 * abs(k - 1.5)), "leather_dark", 2, (0.85, 0.85, 2.0)) for k in range(4)], ball("f", 0.0135, (0.125, 0.172 * s, 0.285), "leather_dark", 2, (0.9, 0.9, 1.7))]), f"ถุงมือ{side}", "leather_dark"))
        leg = curve_pts([(0, 0.07 * s, 0.4), (0.008, 0.088 * s, 0.28), (-0.004, 0.092 * s, 0.17), (0, 0.092 * s, 0.075)], 5)
        parts.append(piece(tube("leg", leg, 0.072, "canvas", 22, radii=[1.12 - 0.36 * i / (len(leg) - 1) + 0.06 * (i % 2) for i in range(len(leg))]), f"ขากางเกง{side}", "canvas"))
        parts.append(rbox((0.025, 0.092 * s, 0.052), (0.2, 0.1, 0.07), "leather_dark", 0.03, f"รองเท้า{side}", None, 4))
        parts.append(rbox((0.028, 0.092 * s, 0.013), (0.215, 0.112, 0.026), "ink", 0.01, f"พื้นตะกั่ว{side}"))
        parts.append(piece(ball("toe", 0.05, (0.095, 0.092 * s, 0.055), "brass", 3, (0.75, 0.98, 0.72)), f"หัวรองเท้าทองเหลือง{side}", "brass"))
        for k in range(2):
            dk.box((-0.03 + 0.05 * k, 0.092 * s, 0.09), (0.0 + 0.05 * k, 0.092 * s, 0.09), 0.108, 0.01)
        # สายเอี๊ยมพาดบ่า
        f = Frame("leather", "")
        f.path([Vector((0.16, 0.07 * s, 0.47)), Vector((0.172, 0.075 * s, 0.64)), Vector((0.14, 0.08 * s, 0.76))], 0.03, 0.006, [(1, 0, 0)] * 2)
        parts.append(piece(f.done(), f"สายเอี๊ยม{side}", "leather"))
    parts.append(piece(lathe("belt", [(0.166, 0.445), (0.178, 0.445), (0.178, 0.485), (0.166, 0.485)], "leather", 40), "เข็มขัด", "leather"))
    for k in range(9):
        a = math.radians(-100 + 25 * k)
        d = Vector((math.cos(a), math.sin(a), 0))
        parts.append(rbox(d * 0.187 + Vector((0, 0, 0.465)), (0.028, 0.05, 0.062), "ink", 0.006, f"ตุ้มถ่วงที่ {k + 1}", Matrix.Rotation(a, 3, "Z")))
    parts.append(rbox((0.178, 0, 0.64), (0.024, 0.11, 0.13), "ink", 0.01, "ตุ้มอก"))
    br.ring((0.19, 0, 0.64), (1, 0, 0), 0.04, 6, 0.005)
    # มีดที่เข็มขัด วาล์วข้างหมวก สายอากาศ
    parts.append(piece(lathe("knife", [(0, 0), (0.012, 0.02), (0.014, 0.12), (0.018, 0.125), (0.012, 0.135), (0.012, 0.19), (0, 0.195)], "brass", 16, (0.05, -0.19, 0.3)), "มีดดำน้ำ", "brass"))
    br.disc((-0.05, -0.115, 0.99), (-0.4, -1, 0), 0.022, 0.05, 0, 18)
    hose = [(-0.115, 0, 1.0), (-0.17, 0.02, 0.98), (-0.185, 0.05, 0.86)] + [(-0.18 + 0.022 * math.cos(i * 0.6), 0.09 + 0.05 * math.sin(i * 0.6), 0.8 - 0.009 * i) for i in range(44)]
    parts.append(piece(tube("hose", hose, 0.0105, "rubber", 10), "สายอากาศ", "rubber"))
    br.box((-0.17, 0, 0.0), (-0.17, 0, 1.18), 0.02, 0.02).box((-0.17, 0, 1.18), (0, 0, 1.17), 0.016, 0.016).box((0, 0, 1.17), (0, 0, 1.11), 0.012, 0.012).box((-0.17, -0.17, 0.7), (-0.17, 0.17, 0.7), 0.018, 0.018).disc((-0.02, 0, 0.004), Z, 0.17, 0.008, 0, 40)
    ob = join("DiveSuit", [*parts, br.done(), dk.done()])
    ob.data.transform(Matrix.Scale(K, 4))
    return ob


def room():
    """ผนังห้อง พื้นตะแกรงระบายน้ำ ท่อแรงดัน ถังอากาศ บันไดกับฝาบนหลังคา"""
    parts, st, br = [], Frame("steel", "ห้องปรับแรงดัน"), Frame("brass", "ห้องปรับแรงดัน")
    x0, x1 = LOCK
    door = math.atan2(1.0, 0.18)
    cut0, cut1 = math.radians(52), math.radians(128)
    # ผนังบุเว้นช่องประตูออกน้ำกราบซ้าย
    parts.append(piece(panel(x0 + 0.02, x1 - 0.02, cut1, TAU + cut0, "lining", RI - R, 44, 8), "ผนังห้องปรับแรงดัน", "lining"))
    for a, b in ((x0 + 0.02, OUT_X - 0.42), (OUT_X + 0.42, x1 - 0.02)):
        parts.append(piece(panel(a, b, cut0, cut1, "lining", RI - R, 14, 4), "ผนังข้างประตูออกน้ำ", "lining"))
    del door
    for x in (-0.98, -1.36, -2.29, -2.67):
        rib(st, x, cut1, TAU + cut0, 0.045, 0.05, RI - R - 0.025, 40)
    for k in range(26):
        y = -1.0 + 0.08 * k
        st.box((x0 + 0.03, y, F - 0.012), (x1 - 0.03, y, F - 0.012), 0.012, 0.024, Z, "ตะแกรงพื้น")
    for k in range(13):
        x = x0 + 0.1 + 0.187 * k
        st.box((x, -1.04, F - 0.02), (x, 1.04, F - 0.02), 0.012, 0.016, Z, "ตะแกรงพื้น")
    for s in (-1, 1):
        for k in range(2):
            a = s * math.radians(30 + 6 * k)
            parts.append(piece(tube("p", [rim(x0 + 0.05 + (x1 - x0 - 0.1) * i / 6, a, RI - R - 0.08) for i in range(7)], 0.022, "copper" if k else "brass", 14), f"ท่อแรงดันเพดาน {k + 1}", "copper"))
    # แผงแรงดันกราบขวา ท่อขึ้นเพดาน ถังอากาศสี่ใบใต้แผง
    parts.append(rbox((OUT_X, -1.13, F + 1.07), (0.78, 0.04, 0.74), "wood_dark", 0.012, "แผงแรงดัน"))
    for k, x in enumerate((OUT_X - 0.27, OUT_X - 0.09, OUT_X + 0.09, OUT_X + 0.27)):
        parts.append(pipe([(x, -1.1, F + 1.4), (x, -1.06, F + 1.56), (x, -0.93, F + 1.7), (x, -0.76, F + 1.83)], 0.018, "copper" if k % 2 else "brass", f"ท่อขึ้นเพดานที่ {k + 1}"))
        at = (x, -1.08, F)
        parts.append(piece(lathe("tank", [(0, 0), (0.075, 0.01), (0.08, 0.05), (0.08, 0.44), (0.055, 0.51), (0.022, 0.53), (0.022, 0.58), (0.03, 0.585), (0.03, 0.61), (0, 0.612)], ("teal", "ochre")[k % 2], 32, at), f"ถังอากาศอัดใบที่ {k + 1}", "teal"))
        for z in (0.12, 0.38):
            br.disc(Vector(at) + Vector((0, 0, z)), Z, 0.087, 0.026, 0.079, 32)
    # ม้านั่งพับข้างแผง
    # ช่องขึ้นลงบนหลังคา บันไดพับ
    c = Vector((OUT_X, 0, 0))
    parts.append(piece(lathe("tower", [(0.36, R - 0.1), (0.36, R + 0.22), (0.4, R + 0.23), (0.4, R + 0.27), (0.36, R + 0.28), (0.32, R + 0.28), (0.32, R - 0.12)], "enamel", 56, c), "หอช่องขึ้นลง", "enamel"))
    parts.append(piece(lathe("lid", [(0.37, R + 0.285), (0.37, R + 0.31), (0.25, R + 0.36), (0, R + 0.38)], "enamel", 48, c), "ฝาช่องขึ้นลง", "enamel"))
    parts.append(moved(wheel(0.16, "copper", 6, 0.09, "วงล้อฝาหลังคา"), (OUT_X, 0, R + 0.46)))
    parts.append(moved(wheel(0.14, "copper", 6, 0.09, "วงล้อฝาด้านใน"), (OUT_X, 0, R + 0.12)))
    br.ring(c + Vector((0, 0, R + 0.28)), Z, 0.385, 24, 0.009)
    for s in (-1, 1):
        br.box((OUT_X + 0.17 * s, 0.3, RI - 0.02), (OUT_X + 0.17 * s, 0.62, RI - 0.24), 0.022, 0.022)
    for k in range(3):
        t = k / 2.6
        br.box((OUT_X - 0.17, 0.3 + 0.32 * t, RI - 0.03 - 0.22 * t), (OUT_X + 0.17, 0.3 + 0.32 * t, RI - 0.03 - 0.22 * t), 0.02, 0.02)
    # ราวจับข้างประตูออกน้ำ
    for q in (-1, 1):
        x = OUT_X + 0.47 * q
        br.path(curve_pts([(x, 1.27, F + 0.8), (x, 1.19, F + 0.8), (x, 1.19, F + 1.3), (x, 1.24, F + 1.3)], 3), 0.024, 0.024)
    return join("LockRoom", [*parts, st.done(), br.done()])


def outer_frame():
    """วงกบประตูออกน้ำบนผิวโค้งของตัวถัง"""
    br, n = Frame("brass", "วงกบประตูออกน้ำ"), 64
    for more, w in ((0.02, 0.07), (RI - R + 0.0, 0.06)):
        pts, ups = [], []
        for i in range(n):
            x, z = oval(TAU * i / n, 1.04, 0.38, 0.8)
            a = math.pi / 2 - (z + 0.02) / R
            pts.append(rim(OUT_X + x, a, more))
            ups.append(out(a))
        br.path(pts, w, 0.05, ups, True)
        for i in range(0, n, 2):
            br.bolt(pts[i] + ups[i] * (0.026 if more > 0 else -0.026), ups[i] * (1 if more > 0 else -1), 0.009)
    return br.done()


def outer_leaf():
    """บานประตูออกน้ำ โค้งตามตัวถัง จุดศูนย์อยู่ที่บานพับด้านหัวเรือ"""
    parts, br, n = [], Frame("brass", "ประตูออกน้ำ"), 56
    hinge = Vector((OUT_X + 0.4, R, 0))

    def at(u, k, more):
        x, z = oval(TAU * u, k, 0.38, 0.8)
        a = math.pi / 2 - (z + 0.02) / R
        return rim(OUT_X + x, a, more) - hinge
    parts.append(piece(grid("skin", n, 8, lambda u, v: (at(u, 0.02 + 0.98 * v, 0.004), (u, v)), "enamel", wrap_u=True), "ผิวนอกประตู", "enamel"))
    parts.append(piece(grid("skin", n, 8, lambda u, v: (at(u, 0.02 + 0.98 * v, RI - R), (u, v)), "lining", wrap_u=True), "ผิวในประตู", "lining"))
    parts.append(piece(grid("skin", n, 1, lambda u, v: (at(u, 1.0, (RI - R) * v), (u, v)), "rubber", wrap_u=True), "ขอบยางประตู", "rubber"))
    for more, s in ((0.02, 1), (RI - R - 0.02, -1)):
        c = at(0, 0.0, more)
        br.disc(c + Vector((0, 0, 0.38)), (0, 1, 0), 0.17, 0.05, 0.12, 40).ring(c + Vector((0, 0.025 * s, 0.38)), (0, s, 0), 0.145, 12, 0.008)
        parts.append(moved(wheel(0.14, "copper", 6, 0.09, "วงล้อล็อกประตูออกน้ำ"), c + Vector((0, 0.09 * s, -0.15)), (0, s, 0)))
        br.box(c + Vector((0, -0.03 * s, -0.15)), c + Vector((0, 0.09 * s, -0.15)), 0.04, 0.04)
    for z in (-0.45, 0.45):
        br.disc(Vector((0, 0.03, z)), Z, 0.035, 0.16, 0, 20).box((0, 0.03, z), (-0.2, 0.02, z), 0.05, 0.02)
    g = Frame("film_glass", "")
    g.disc(at(0, 0.0, 0.01) + Vector((0, 0, 0.38)), (0, 1, 0), 0.12, 0.012, 0, 32)
    return join("OuterDoorLeaf", [*parts, br.done(), piece(g.done(), "กระจกประตูออกน้ำ", "film_glass")])


def water():
    """ผิวน้ำในห้อง กว้างหนึ่งเมตร เว็บยืดและยกตามระดับจริง"""
    return piece(grid("w", 12, 12, lambda u, v: (Vector((u - 0.5, v - 0.5, 0)), (u, v)), "film_blue"), "ผิวน้ำในห้อง", "film_blue")


def build():
    KINDS.add("LockRoom", room())
    KINDS.add("Bulkhead", join("Bulkhead", bulkhead(0, RI + 0.03, "lining")))
    KINDS.add("DoorLeaf", leaf())
    KINDS.add("DiveSuit", suit())
    KINDS.add("OuterFrame", outer_frame())
    KINDS.add("OuterDoorLeaf", outer_leaf())
    KINDS.add("LockWater", water())
    one = Matrix.Identity(4)
    fit("LockRoom", one)
    fit("OuterFrame", one)
    # ผนังกั้นสองบาน ประตูเลื่อนไปทางกราบขวา
    for x, name, gauge in (((CAB[0] + LOCK[1]) / 2, "InnerDoor", "inner_door"), ((LOCK[0] + BAY[1]) / 2, "EngineDoor", "engine_door")):
        fit("Bulkhead", Matrix.Translation((x, 0, 0)))
        m = facing((x - 0.075, 0, DOOR_Z), (-1, 0, 0))
        fit("DoorLeaf", m, control=name, move=move(f"gauge:{gauge}", "slide", "x", 0, 0.8))
        DOORS.append([x - 0.06, -0.4, x + 0.06, 0.4])
        for s in (-1, 1):
            BLOCKS.append(sorted_rect(x - 0.05, 0.36 * s, x + 0.05, 1.3 * s))
    fit("OuterDoorLeaf", Matrix.Translation((OUT_X + 0.4, R, 0)), control="OuterDoor", move=move("gauge:outer_door", "turn", "z", 0, -1.75))
    fit("LockWater", Matrix.Translation(((LOCK[0] + LOCK[1]) / 2, 0, F)), water=[LOCK[1] - LOCK[0] - 0.06, F, RI * 0.97])
    for i, (x, s) in enumerate(((-1.0, 1), (-2.64, 1), (-1.0, -1), (-2.64, -1))):
        fit("DiveSuit", Matrix.Translation((x, 0.93 * s, F)) @ Matrix.Rotation(-math.pi / 2 * s, 4, "Z"), suit=i)
        BLOCKS.append(sorted_rect(x - 0.33, 0.66 * s, x + 0.33, 1.3 * s))
    BLOCKS.append(sorted_rect(OUT_X - 0.4, -0.96, OUT_X + 0.4, -1.3))
    at = lambda x, z: facing((OUT_X + x, -1.107, F + z - 0.05), (0, 1, 0))  # noqa: E731
    dial("lock", "ความดันในห้อง", "atm", 0, 50, 10, at(0.22, 1.32), 0.1)
    dial("outside", "ความดันน้ำข้างนอก", "atm", 0, 50, 10, at(-0.03, 1.32), 0.1)
    dial("lock_water", "ระดับน้ำ", "%", 0, 100, 20, at(-0.25, 1.32), 0.08)
    valve("RaisePressure", "เพิ่มแรงดัน", at(0.27, 1.05), "red", 1.15)
    valve("LowerPressure", "ลดแรงดัน", at(0.09, 1.05), "blue", 1.15)
    for k, (c, text, color) in enumerate((("Equalize", "ปรับอัตโนมัติ", "blue"), ("InnerDoor", "ประตูใน", "teal"), ("OuterDoor", "ประตูออกน้ำ", "red"), ("EngineDoor", "ห้องเครื่อง", "teal"))):
        button(c, text, at(-0.05 - 0.085 * k, 1.07), color)
    for x in (-1.2, -2.45):
        lamp(facing((x, 0, RI - 0.02), (0, 0, -1), (1, 0, 0)))
    fit("LampRed", facing((OUT_X + 0.45, 0, RI - 0.02), (0, 0, -1), (1, 0, 0)), lit="RedLight")

"""ตัวถังนอก กระจก ถังเชื้อเพลิง ใบพัด แขนกล"""
from ship.kit import *  # noqa: F403


def dome(a, t, k=1.0):
    """จุดบนโดมหัวเรือ a รอบแกน x นับจากด้านบน t จากขอบไปปลาย"""
    r = R * k
    return Vector((NOSE + r * math.sin(t), r * math.cos(t) * math.sin(a), r * math.cos(t) * math.cos(a)))


def shell():
    """เปลือกเหล็กเคลือบครีม ย้ำหมุดเป็นแผ่น คาดแดงตามแนวน้ำ"""
    parts = [panel(TAIL + 0.08, BAY[0], -math.pi, math.pi, "enamel", 0, 48, 14), panel(BAY[0], BAY[1], SKY, TAU - SKY, "enamel", 0, 48, 12), panel(BAY[1], CAB[0], -math.pi, math.pi, "enamel", 0, 56, 10),
             panel(*CAB, WINDOW, TAU - WINDOW, "enamel", 0, 48, 14)]
    br, st = Frame("brass", "ตัวถัง"), Frame("steel_light", "ตัวถัง")
    for s in (-1, 1):
        a, side = s * math.radians(100), "ซ้าย" if s > 0 else "ขวา"
        for x0, x1 in ((-5.2, -2.24), (-1.41, 3.08)) if s > 0 else ((-5.2, 3.08),):
            parts.append(piece(panel(x0, x1, a - 0.075, a + 0.075, "leather", 0.006, 3, 26), f"คาดแดงกราบ{side}", "leather"))
            for off in (-0.085, 0.085):
                spar(br, x0, x1, a + off, 0.018, 0.014, 0.008, 22)
    for x in (-5.9, -5.4, BAY[0], -4.3, -3.7, BAY[1], -2.45, -1.2, CAB[0], 0.36, 1.27, 2.18):
        r, clear = hull_r(x), WINDOW if x > CAB[0] + 0.01 else (SKY if BAY[0] < x < BAY[1] else 0)
        n = 60
        if clear:
            rib(st, x, clear, TAU - clear, 0.05, 0.02, 0.01, n)
        else:
            st.disc((x, 0, 0), (1, 0, 0), r + 0.02, 0.05, r - 0.01, 72)
        for k in range(n):
            a = clear + (TAU - 2 * clear) * (k + 0.5) / n
            if s_door(x, a):
                continue
            for q in (-0.015, 0.015):
                st.bolt(rim(x + q, a, 0.018), out(a), 0.0055)
    # ตะเข็บตามยาว
    for a in (math.radians(128), math.radians(156), -math.radians(128), -math.radians(156), math.pi):
        spar(st, -5.0, 3.05, a, 0.035, 0.012, 0.006, 26)
        for k in range(88):
            st.bolt(rim(-4.95 + 0.0905 * k, a, 0.012), out(a), 0.005)
    return join("Ship", [*parts, br.done(), st.done()])


def s_door(x, a):
    return -2.3 < x < -1.35 and 0.75 < a < 2.3


def frames():
    """โครงกระจกทองเหลืองหนาแปดเซนติเมตร ปะเก็นยาง ซี่โดม ช่องแสงห้องเครื่อง"""
    br, ru, parts = Frame("brass", "โครงกระจก"), Frame("rubber", "ปะเก็นกระจก"), []
    for x in (CAB[0] + 0.03, 0.36, 1.27, 2.18):
        rib(br, x, -WINDOW, WINDOW, 0.055, 0.085, -0.035, 30)
        for q in (-1, 1):
            rib(ru, x + 0.034 * q, -WINDOW, WINDOW, 0.014, 0.02, 0.004, 30)
        for k in range(17):
            a = -WINDOW * 0.96 + 2 * WINDOW * 0.96 * k / 16
            br.bolt(rim(x, a, 0.007), out(a), 0.008)
            br.bolt(rim(x, a, -0.078), -out(a), 0.006)
    for a in (-WINDOW, -WINDOW * 0.5, 0, WINDOW * 0.5, WINDOW):
        edge = abs(a) == WINDOW
        spar(br, CAB[0], NOSE, a, 0.1 if edge else 0.045, 0.1 if edge else 0.08, -0.035, 6)
        for q in (-1, 1):
            spar(ru, CAB[0], NOSE, a + q * (0.043 if edge else 0.024), 0.014, 0.02, 0.004, 6)
    # วงหัวเรือกับซี่โดม ลายดวงอาทิตย์
    br.disc((NOSE, 0, 0), (1, 0, 0), R + 0.05, 0.11, RI - 0.01, 96).ring((NOSE + 0.055, 0, 0), (1, 0, 0), R + 0.02, 60, 0.012).ring((NOSE - 0.055, 0, 0), (-1, 0, 0), RI + 0.03, 48, 0.009)
    top = 1.18
    for k in range(8):
        a = TAU * k / 8 + TAU / 16
        ts = [top * i / 20 for i in range(21)]
        br.path([dome(a, t, 0.975) for t in ts], 0.036, 0.075, [(dome(a, (p + q) / 2) - Vector((NOSE, 0, 0))).normalized() for p, q in zip(ts, ts[1:])])
    for t in (0.6, top):
        ring = [dome(TAU * i / 72, t, 0.975) for i in range(72)]
        br.path(ring, 0.034, 0.07, [(p - Vector((NOSE, 0, 0))).normalized() for p in ring], True)
    for k in range(20):
        a = TAU * k / 20
        br.path([dome(a, top, 0.98), dome(a, 1.42, 0.98)], 0.014, 0.03)
    tip = NOSE + R * 0.985
    br.disc((tip, 0, 0), (1, 0, 0), 0.2, 0.05, 0.05, 40).ring((tip + 0.025, 0, 0), (1, 0, 0), 0.17, 16, 0.009)
    # ช่องแสงห้องเครื่อง
    for x in (BAY[0] + 0.02, -4.33, -3.7, BAY[1] - 0.02):
        rib(br, x, -SKY, SKY, 0.05, 0.07, -0.025, 16)
    for a in (-SKY, 0, SKY):
        spar(br, BAY[0], BAY[1], a, 0.05, 0.07, -0.025, 8)
    return join("ShipFrames", [br.done(), ru.done()])


def glass():
    def bow(u, v):
        p = dome(u * TAU, v * math.pi / 2)
        return p, (u, v)
    return join("ShipGlass", [piece(grid("g", 64, 24, bow, "film_glass", wrap_u=True), "โดมหัวเรือ", "film_glass"), piece(panel(*CAB, -WINDOW, WINDOW, "film_glass", 0, 48, 12), "หลังคากระจก", "film_glass"),
                              piece(panel(*BAY, -SKY, SKY, "film_glass", 0, 20, 8), "ช่องแสงห้องเครื่อง", "film_glass")])


def fittings():
    """ของติดตัวถังนอก โคม ลานสกี ครีบ ท่อครอบใบพัด ราวจับ กล้องส่อง ขายึดถัง"""
    br, st, dk, parts = Frame("brass", "ของติดตัวถัง"), Frame("steel_light", "ของติดตัวถัง"), Frame("steel", "ของติดตัวถัง"), []
    for s in (-1, 1):
        side = "ซ้าย" if s > 0 else "ขวา"
        # โคมใหญ่หัวเรือ กระจกพารามิดกับจานสะท้อน
        at = Vector((3.42, 1.12 * s, 1.12))
        dk.box(rim(2.95, s * 0.72, 0.0), at - Vector((0.1, 0, 0)), 0.05, 0.07)
        parts.append(piece(lathe_x("lamp", [(-0.24, 0), (-0.22, 0.07), (-0.1, 0.15), (0.05, 0.185), (0.1, 0.2), (0.12, 0.2), (0.12, 0.18), (0.02, 0.14), (-0.06, 0.05)], "brass", 40, at), f"โคมหน้า{side}", "brass"))
        br.ring(at + Vector((0.12, 0, 0)), (1, 0, 0), 0.19, 12, 0.007)
        for q in (-0.06, 0, 0.06):
            br.box(at + Vector((0.125, q, -0.17)), at + Vector((0.125, q, 0.17)), 0.006, 0.006)
        # ลานสกี
        y = 0.82 * s
        ski = [Vector((x, y, z)) for x, z in ((-3.9, -1.72), (-3.6, -1.9), (2.3, -1.9), (2.9, -1.8), (3.2, -1.55))]
        dk.path(ski, 0.14, 0.07)
        br.path([p + Vector((0, 0, 0.05)) for p in ski], 0.06, 0.03)
        for x in (-3.1, -1.6, 0.0, 1.6):
            dk.girder((x, y, -1.88), rim(x, s * math.radians(149)), 0.1, 6)
            dk.box((x + 0.35, y, -1.88), rim(x, s * math.radians(149)), 0.04, 0.04)
        # ขายึดถัง
        for x in (-2.55, -0.55, 1.35):
            c = Vector((x, 1.93 * s, -0.72))
            for a, dz in ((math.radians(98), 0.2), (math.radians(125), -0.2)):
                st.ibeam(rim(x, a * s, -0.02), c + Vector((0, -0.34 * s, dz)), 0.08, 0.1, (1, 0, 0))
            br.disc(c, (1, 0, 0), 0.43, 0.09, 0.385, 48).ring(c + Vector((0.045, 0, 0)), (1, 0, 0), 0.41, 20, 0.008)
        # แขนใบพัดข้างกับท่อครอบ
        st.ibeam(rim(-3.85, s * math.radians(78), -0.03), (-3.85, 1.72 * s, 0.42), 0.22, 0.08, Z)
        c = Vector((-3.85, 2.1 * s, 0.45))
        st.disc(c, (1, 0, 0), 0.43, 0.36, 0.395, 56)
        br.disc(c + Vector((0.17, 0, 0)), (1, 0, 0), 0.45, 0.04, 0.395, 56).disc(c - Vector((0.17, 0, 0)), (1, 0, 0), 0.445, 0.035, 0.395, 56)
        for k in range(5):
            a = TAU * k / 5 + 0.6
            st.box(c - Vector((0.12, 0, 0)), c + Vector((-0.12, 0.4 * math.cos(a), 0.4 * math.sin(a))), 0.07, 0.02)
        parts.append(piece(lathe_x("nac", [(-0.28, 0), (-0.24, 0.06), (0.0, 0.085), (0.06, 0.07)], "enamel", 24, c - Vector((0.06, 0, 0))), f"กระเปาะใบพัดข้าง{side}", "enamel"))
        parts.append(pipe([(-3.0, 1.93 * s, -0.36), (-3.3, 1.9 * s, -0.3), (-3.5, 1.6 * s, -0.25), rim(-3.5, s * math.radians(100), -0.03)], 0.035, "copper", f"ท่อเชื้อเพลิงเข้าเครื่อง{side}"))
        # ราวจับกันตกบนหลังคา กับบันไดข้างลำ
        rail = [rim(x, s * WINDOW * 0.93, 0.13) for x in (-3.0, -2.0, -1.0, 0.0, 1.0, 2.0, 3.0)]
        br.path(rail, 0.028, 0.028)
        for p in rail:
            br.box(p, p - Vector((0, p.y, p.z)).normalized() * 0.13, 0.022, 0.022)
    for k in range(5):
        a = math.radians(52 + 13 * k)
        for q in (-1, 1):
            br.box(rim(-0.95 + 0.17 * q, a, 0.0), rim(-0.95 + 0.17 * q, a, 0.1), 0.018, 0.018)
        br.box(rim(-1.12, a, 0.1), rim(-0.78, a, 0.1), 0.026, 0.026)
    # โคมเล็กเรียงใต้โดม
    for k in range(5):
        a = math.pi + (k - 2) * 0.28
        p = Vector((NOSE + 0.1, (R + 0.08) * math.sin(a), (R + 0.08) * math.cos(a)))
        br.disc(p, (1, 0, 0), 0.07, 0.09, 0.05, 24)
    # ครีบหางโค้ง
    for k in range(4):
        a = TAU * k / 4
        u, side = out(a), Vector((1, 0, 0)).cross(out(a))
        edge = [Vector((x, 0, 0)) + u * h for x, h in ((-4.9, 0.98), (-5.3, 1.22), (-5.8, 1.38), (-6.35, 1.36), (-6.62, 1.16), (-6.6, 0.86))]
        ins = [Vector((x, 0, 0)) + u * max(0.28, hull_r(x) - 0.05) for x in (-4.95, -5.3, -5.7, -6.1, -6.25)]
        bm = bmesh.new()
        for q in (-1, 1):
            vs = [bm.verts.new(p + side * 0.022 * q) for p in [*edge, *ins[::-1]]]
            bm.faces.new(vs if q > 0 else vs[::-1])
        bmesh.ops.triangulate(bm, faces=bm.faces)
        parts.append(piece(new_object("fin", bm, "enamel", smooth=False), f"ครีบหางใบที่ {k + 1}", "enamel"))
        br.path(edge, 0.056, 0.056)
        for i in range(4):
            br.box(ins[i], edge[i + 1], 0.02, 0.052, side)
    # ท่อครอบใบพัดหลัก
    st.disc((-6.72, 0, 0), (1, 0, 0), 0.92, 0.36, 0.87, 80)
    br.disc((-6.55, 0, 0), (1, 0, 0), 0.95, 0.05, 0.87, 80).disc((-6.89, 0, 0), (1, 0, 0), 0.94, 0.045, 0.87, 80).ring((-6.52, 0, 0), (1, 0, 0), 0.91, 40, 0.01)
    parts.append(piece(lathe_x("cone", [(-6.45, 0.13), (-6.2, 0.2), (TAIL + 0.08, hull_r(TAIL + 0.08))], "brass", 48), "ปลอกเพลาท้าย", "brass"))
    # กล้องส่อง
    p = rim(-3.05, 0)
    parts.append(piece(lathe("scope", [(0.09, -0.06), (0.09, 0.05), (0.06, 0.08), (0.05, 0.85), (0.075, 0.87), (0.075, 1.06), (0.05, 1.1), (0, 1.11)], "brass", 28, p), "กล้องส่อง", "brass"))
    br.disc(p + Vector((0.08, 0, 0.965)), (1, 0, 0), 0.055, 0.06, 0.036, 24)
    # หน้าต่างกลมข้างลำ
    for x, a in PORTHOLES:
        c, n = rim(x, a, 0.0), out(a)
        br.disc(c, n, 0.205, 0.1, 0.15, 44).ring(c + n * 0.05, n, 0.178, 12, 0.009).ring(c - n * 0.075, -n, 0.178, 12, 0.007)
        br.disc(c - n * 0.06, n, 0.195, 0.03, 0.15, 44)
    return join("ShipFittings", [*parts, br.done(), st.done(), dk.done()])


PORTHOLES = tuple((x, s * math.radians(66)) for s in (-1, 1) for x in (-1.0, -2.65)) + tuple((x, math.radians(70)) for x in (-3.4, -4.6))


def port_glass():
    parts = []
    for i, (x, a) in enumerate(PORTHOLES):
        c, n = rim(x, a, 0.02), out(a)
        g = Frame("film_glass", "")
        g.disc(c, n, 0.15, 0.012, 0, 36)
        parts.append(piece(g.done(), f"กระจกหน้าต่างกลมที่ {i + 1}", "film_glass"))
    return join("ShipPorts", parts)


def fuel_tank():
    """ถังเชื้อเพลิงทองแดงยาว 5 เมตร รัศมี 38 เซนติเมตร มีหลอดแก้วดูระดับ วาล์ว ฝาเติม"""
    L, r = 2.5, 0.38
    prof = [(-L, 0)] + [(-L + 0.4 * (1 - math.cos(math.pi / 2 * i / 10)), r * math.sin(math.pi / 2 * i / 10)) for i in range(1, 11)] + [(L - 0.6 + 0.6 * math.sin(math.pi / 2 * i / 12), r * math.cos(math.pi / 2 * i / 12)) for i in range(13)]
    parts, br = [piece(lathe_x("tank", prof, "copper", 64), "ถังทองแดง", "copper")], Frame("brass", "ถังเชื้อเพลิง")
    for x in (-1.95, -1.1, -0.2, 0.7, 1.55):
        br.disc((x, 0, 0), (1, 0, 0), r + 0.014, 0.06, r - 0.01, 64).ring((x + 0.03, 0, 0), (1, 0, 0), r + 0.002, 32, 0.008).ring((x - 0.03, 0, 0), (-1, 0, 0), r + 0.002, 32, 0.008)
    for k in range(8):
        a = TAU * k / 8 + 0.2
        br.path([(-1.95 + 0.35 * i, (r + 0.004) * math.sin(a), (r + 0.004) * math.cos(a)) for i in range(11)], 0.016, 0.01)
        for i in range(26):
            br.bolt((-1.9 + 0.13 * i, (r + 0.006) * math.sin(a + 0.05), (r + 0.006) * math.cos(a + 0.05)), out(a + 0.05), 0.004)
    for k in range(16):
        d = out(TAU * k / 16)
        br.path([Vector((L - 0.6 + 0.6 * math.sin(t), 0, 0)) + d * (r * math.cos(t) + 0.004) for t in [math.pi / 2 * i / 10 for i in range(10)]], 0.014, 0.014)
    parts.append(piece(ball("cap", 0.07, (L, 0, 0), "brass", 3), "ปลายหัวถัง", "brass"))
    for x in (0.0, 1.25):
        parts.append(rbox((x, 0, r + 0.055), (0.07, 0.07, 0.15), "brass", 0.012, "ข้อต่อหลอดดูระดับ"))
    for k in range(9):
        br.disc((0.12 + 0.126 * k, 0, r + 0.1), (1, 0, 0), 0.036, 0.008, 0.026, 20)
    br.disc((-0.65, 0, r + 0.03), Z, 0.12, 0.09, 0, 36).ring((-0.65, 0, r + 0.075), Z, 0.1, 10, 0.01)
    parts.append(moved(wheel(0.09, "red", 5, 0.1, "ฝาเติมเชื้อเพลิง"), (-0.65, 0, r + 0.13)))
    parts.append(pipe([(-2.05, 0, r * 0.9), (-2.05, 0, r + 0.12), (-2.45, 0, r + 0.12), (-2.75, 0, r * 0.9)], 0.04, "brass", "ท่อส่งเชื้อเพลิง"))
    return join("ShipTank", [*parts, br.done()])


def sight():
    """เชื้อเพลิงในหลอดแก้ว ยาวหนึ่งเมตร หดตามระดับจริง"""
    f = Frame("arc_warm", "")
    f.disc((0.5, 0, 0), (1, 0, 0), 0.024, 1.0, 0, 16)
    return piece(f.done(), "เชื้อเพลิงในหลอด", "arc_warm")


def propeller(r, blades, name):
    """ใบพัดบิด หมุนรอบแกน z"""
    parts = [piece(lathe("boss", [(0, -r * 0.2), (r * 0.17, -r * 0.16), (r * 0.18, r * 0.06), (r * 0.1, r * 0.2), (0, r * 0.26)], "brass", 32), "ดุมใบพัด", "brass")]
    for k in range(blades):
        a = TAU * k / blades
        bm, rows = bmesh.new(), []
        for i in range(17):
            t = i / 16
            q, tw = r * (0.13 + 0.87 * t), 1.05 - 0.65 * t
            w = r * (0.13 + 0.3 * math.sin(math.pi * min(1, t * 0.93 + 0.07)) ** 0.8)
            pts = []
            for j in range(7):
                s = j / 3 - 1
                x, y, z = q, s * w * math.cos(tw) + 0.2 * r * t * t, s * w * math.sin(tw) + 0.03 * r * (1 - s * s)
                pts.append(bm.verts.new((x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), z)))
            rows.append(pts)
        for p, q in zip(rows, rows[1:]):
            for j in range(6):
                bm.faces.new((p[j], p[j + 1], q[j + 1], q[j]))
        parts.append(piece(modify(new_object("blade", bm, "copper"), "SOLIDIFY", thickness=r * 0.018, offset=0), f"ใบพัดใบที่ {k + 1}", "copper"))
    return join(name, parts)


def arms():
    """แขนกลสามท่อน หมุนที่ไหล่กับศอก พับเก็บใต้หัวเรือ ยื่นออกเมื่อสั่ง"""
    for name, length, size in (("ArmUpper", 1.15, 0.15), ("ArmFore", 1.0, 0.12)):
        st, br, dk = Frame("steel_light", "แขนกล"), Frame("brass", "แขนกล"), Frame("ink", "แขนกล")
        st.girder((0.06, 0, 0), (length - 0.06, 0, 0), size, 9)
        for x in (0, length):
            br.disc((x, 0, 0), (0, 1, 0), size * 0.62, size * 1.05, 0, 28).ring((x, size * 0.53, 0), (0, 1, 0), size * 0.42, 6, 0.008).ring((x, -size * 0.53, 0), (0, -1, 0), size * 0.42, 6, 0.008)
        dk.disc((length * 0.36, 0, size * 0.75), (1, 0, 0), 0.034, length * 0.44, 0, 18)
        br.disc((length * 0.7, 0, size * 0.72), (1, 0, 0), 0.016, length * 0.34, 0, 14)
        KINDS.add(name, join(name, [st.done(), br.done(), dk.done(), pipe([(0.05, 0.05, -size * 0.6), (length * 0.5, 0.06, -size * 0.75), (length - 0.05, 0.05, -size * 0.6)], 0.012, "rubber", "สายไฮดรอลิก")]))
    f, g = Frame("steel", "มือจับ"), Frame("brass", "มือจับ")
    g.disc((0.05, 0, 0), (1, 0, 0), 0.06, 0.1, 0, 22)
    for k in range(3):
        d = out(TAU * k / 3)
        f.path([Vector((0.09, 0, 0)) + d * 0.045, Vector((0.17, 0, 0)) + d * 0.11, Vector((0.27, 0, 0)) + d * 0.1, Vector((0.36, 0, 0)) + d * 0.025], 0.034, 0.024, [d] * 3)
        g.disc(Vector((0.17, 0, 0)) + d * 0.11, Vector((1, 0, 0)).cross(d), 0.022, 0.044, 0, 14)
    KINDS.add("ArmClaw", join("ArmClaw", [f.done(), g.done()]))
    for s, side in ((1, "left"), (-1, "right")):
        c = f"Arm{side.capitalize()}"
        # ไหล่ ศอก และมืออยู่ต่อกัน เว็บคิดตำแหน่งต่อข้อเอง
        FIX.append({"kind": "ArmUpper", "at": spot((2.75, 0.62 * s, -1.42)), "turn": quat(Matrix.Identity(4)), "control": c, "chain": f"arm_{side}", "link": 0, "length": 1.15, "move": move(f"gauge:arm_{side}", "turn", "y", 0.02, -0.12)})
        FIX.append({"kind": "ArmFore", "at": spot((0, 0, 0)), "turn": quat(Matrix.Identity(4)), "control": c, "chain": f"arm_{side}", "link": 1, "length": 1.0, "move": move(f"gauge:arm_{side}", "turn", "y", 2.95, 0.35)})
        FIX.append({"kind": "ArmClaw", "at": spot((0, 0, 0)), "turn": quat(Matrix.Identity(4)), "control": c, "chain": f"arm_{side}", "link": 2, "length": 0.3, "move": move(f"gauge:arm_{side}", "turn", "y", -0.4, -0.2)})


def build():
    KINDS.add("Ship", shell())
    KINDS.add("ShipFrames", frames())
    KINDS.add("ShipGlass", glass())
    KINDS.add("ShipFittings", fittings())
    KINDS.add("ShipPorts", port_glass())
    KINDS.add("ShipTank", fuel_tank())
    KINDS.add("ShipSight", sight())
    KINDS.add("ShipProp", propeller(0.84, 5, "ShipProp"))
    KINDS.add("ShipFan", propeller(0.375, 6, "ShipFan"))
    f = Frame("arc_warm", "")
    f.disc((0, 0, 0), (1, 0, 0), 0.15, 0.02, 0, 32)
    KINDS.add("HeadBulb", piece(f.done(), "ไฟหน้า", "arc_warm"))
    arms()
    one = Matrix.Identity(4)
    for k in ("Ship", "ShipFrames", "ShipFittings", "ShipGlass", "ShipPorts"):
        fit(k, one)
    for s, side in ((1, "left"), (-1, "right")):
        fit("ShipTank", Matrix.Translation((-0.6, 1.93 * s, -0.72)))
        fit("ShipSight", Matrix.Translation((-0.6 + 0.12, 1.93 * s, -0.72 + 0.48)), move=move(f"gauge:fuel_{side}", "stretch", "x", 0.02, 1.02))
        fit("HeadBulb", Matrix.Translation((3.48, 1.12 * s, 1.12)), lit="HeadLamp")
        fit("ShipFan", facing((-3.85, 2.1 * s, 0.45), (1, 0, 0)), spin=2.4 * s)
    for k in range(5):
        a = math.pi + (k - 2) * 0.28
        fit("HeadBulb", Matrix.Translation((NOSE + 0.12, (R + 0.08) * math.sin(a), (R + 0.08) * math.cos(a))), lit="HeadLamp", scale=0.33)
    fit("ShipProp", facing((-6.72, 0, 0), (1, 0, 0)), spin=1.0)

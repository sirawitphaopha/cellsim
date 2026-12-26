"""ยานดำน้ำหนึ่งที่นั่ง ยาว 2.4 เมตร หัวเรือชี้ไปทาง +x"""
from dive_kit import *  # noqa: F403

HULL = ((-0.98, 0.13), (-0.86, 0.26), (-0.62, 0.4), (-0.3, 0.475), (0.05, 0.49), (0.36, 0.48))


def hull_r(x):
    for (a, ra), (b, rb) in zip(HULL, HULL[1:]):
        if a <= x <= b:
            return ra + (rb - ra) * (x - a) / (b - a)
    return HULL[-1][1]


def along_x(ob, at):
    """ชิ้นที่ปั้นตามแกน z หันมาตามแกน x"""
    ob.data.transform(Matrix.Translation(Vector(at)) @ Matrix.Rotation(math.pi / 2, 4, "Y"))
    return ob


def sub_body():
    st, brass, iron, dark = Frame("steel_light"), Frame("brass"), Frame("iron"), Frame("steel")
    parts = [along_x(lathe("skin", [(0, -0.98), *[(r, x) for x, r in HULL]], "enamel", 32), (0, 0, 0))]
    for x in (-0.8, -0.55, -0.3, -0.05, 0.2):
        r = hull_r(x)
        st.disc((x, 0, 0), (1, 0, 0), r + 0.028, 0.035, r - 0.01, 32)
        brass.ring((x + 0.018, 0, 0), (1, 0, 0), r + 0.014, 24, 0.009)
    for k in range(8):
        a = TAU * k / 8 + TAU / 16
        for (x0, _), (x1, _) in zip(HULL[1:], HULL[2:]):
            u = Vector((0, math.cos(a), math.sin(a)))
            st.box(Vector((x0, 0, 0)) + u * (hull_r(x0) + 0.012), Vector((x1, 0, 0)) + u * (hull_r(x1) + 0.012), 0.03, 0.03, u)
    # วงแหวนหน้าต่างหัวเรือกับซี่กรอบโดม
    for x, w in ((0.36, 0.05), (0.42, 0.024)):
        brass.disc((x, 0, 0), (1, 0, 0), 0.53, w, 0.44, 40)
    iron.ring((0.436, 0, 0), (1, 0, 0), 0.49, 28, 0.016)
    dome = lambda a, t: Vector((0.42 + 0.47 * math.sin(t), 0.47 * math.cos(t) * math.cos(a), 0.47 * math.cos(t) * math.sin(a)))  # noqa: E731
    for k in range(6):
        a = TAU * k / 6 + TAU / 12
        brass.path([dome(a, 0.95 * i / 9) for i in range(10)], 0.01, 0.012)
    brass.disc((0.42 + 0.47 * math.sin(0.95), 0, 0), (1, 0, 0), 0.47 * math.cos(0.95) + 0.007, 0.012, 0.47 * math.cos(0.95) - 0.007, 28)
    # ถังอับเฉาสองข้าง ยึดด้วยขาโครง
    for s in (-1, 1):
        y = 0.62 * s
        parts.append(along_x(lathe("tank", [(0, -0.62), (0.1, -0.58), (0.15, -0.48), (0.15, 0.42), (0.1, 0.52), (0, 0.56)], "orange", 18), (-0.1, y, -0.2)))
        for x in (-0.5, -0.1, 0.25):
            st.disc((x, y, -0.2), (1, 0, 0), 0.17, 0.04, 0.148, 18)
            st.box((x, y - 0.14 * s, -0.16), (x, hull_r(x) * 0.93 * s, -0.12), 0.04, 0.05)
        # ขาตั้งโครงถัก
        st.girder((-0.75, 0.42 * s, -0.66), (0.5, 0.42 * s, -0.66), 0.07, 14)
        for x in (-0.55, 0.0, 0.35):
            st.box((x, 0.42 * s, -0.63), (x, 0.3 * s, -0.36), 0.035, 0.035).box((x, 0.42 * s, -0.63), (x + 0.12, 0.3 * s, -0.36), 0.022, 0.022)
        # โคมหน้า
        dark.box((0.3, 0.3 * s, 0.5), (0.52, 0.34 * s, 0.56), 0.03, 0.03)
        parts.append(along_x(lathe("lamp", [(0, -0.07), (0.05, -0.06), (0.075, 0.03), (0.075, 0.05), (0.06, 0.05)], "steel", 14), (0.56, 0.34 * s, 0.57)))
        parts.append(ball("bulb", 0.058, (0.6, 0.34 * s, 0.57), "arc_warm", 2, (0.4, 1, 1)))
        # แขนยึดใบพัดข้าง ท่อครอบ กับหางเสือ
        st.box((-0.62, 0.38 * s, 0.05), (-0.62, 0.58 * s, 0.12), 0.09, 0.05)
        st.disc((-0.62, 0.74 * s, 0.14), (1, 0, 0), 0.2, 0.2, 0.175, 28)
        for k in range(4):
            a = TAU * k / 4 + 0.78
            st.box((-0.68, 0.74 * s, 0.14), (-0.68, 0.74 * s + 0.18 * math.cos(a), 0.14 + 0.18 * math.sin(a)), 0.02, 0.02)
        st.box((-1.02, 0.12 * s, 0), (-1.02, 0.46 * s, 0), 0.24, 0.025)
    st.box((-1.02, 0, 0.12), (-1.02, 0, 0.5), 0.24, 0.025, (0, 1, 0)).box((-1.02, 0, -0.12), (-1.02, 0, -0.4), 0.24, 0.025, (0, 1, 0))
    st.disc((-1.18, 0, 0), (1, 0, 0), 0.3, 0.14, 0.275, 32)
    for k in range(4):
        a = TAU * k / 4
        st.box((-1.1, 0.1 * math.cos(a), 0.1 * math.sin(a)), (-1.16, 0.28 * math.cos(a), 0.28 * math.sin(a)), 0.02, 0.02)
    # หอบน ช่องขึ้นลงกับวงล้อหมุนปิด และแท่นเครื่องเปิดให้เห็นเฟือง
    parts.append(lathe("tower", [(0.22, 0.4), (0.22, 0.56), (0.24, 0.58), (0.24, 0.61), (0, 0.63)], "enamel", 24, (-0.05, 0, 0)))
    brass.disc((-0.05, 0, 0.6), (0, 0, 1), 0.26, 0.03, 0.2, 28).disc((-0.05, 0, 0.68), (0, 0, 1), 0.1, 0.016, 0.085, 18)
    for k in range(3):
        a = TAU * k / 3
        brass.box((-0.05, 0, 0.68), (-0.05 + 0.09 * math.cos(a), 0.09 * math.sin(a), 0.68), 0.012, 0.012)
    brass.box((-0.05, 0, 0.62), (-0.05, 0, 0.68), 0.02, 0.02)
    dark.box((-0.72, 0, 0.36), (-0.36, 0, 0.45), 0.3, 0.03)
    for y in (-0.14, 0.14):
        dark.box((-0.62, y, 0.4), (-0.62, y, 0.6), 0.05, 0.025).box((-0.42, y, 0.44), (-0.42, y, 0.6), 0.05, 0.025)
    # แขนกลหน้าเรือ พับเก็บ
    for a, b in (((0.36, 0.2, -0.46), (0.72, 0.24, -0.6)), ((0.72, 0.24, -0.6), (0.95, 0.16, -0.42))):
        st.girder(a, b, 0.06, 6)
    brass.disc((0.72, 0.24, -0.6), (0, 1, 0), 0.05, 0.07, 0, 14)
    for s in (-1, 1):
        iron.box((0.95, 0.16, -0.42), (1.02, 0.16 + 0.05 * s, -0.4), 0.02, 0.03).box((1.02, 0.16 + 0.05 * s, -0.4), (1.09, 0.16 + 0.015 * s, -0.38), 0.018, 0.024)
    # ห้องคนขับ เบาะ แผงมาตรวัด คันบังคับ
    iron.box((0.05, 0, -0.26), (0.3, 0, -0.24), 0.34, 0.06).box((0.03, 0, -0.24), (-0.04, 0, 0.22), 0.34, 0.06, (1, 0, 0))
    dark.box((0.5, -0.24, -0.24), (0.5, 0.24, -0.24), 0.1, 0.14)
    for k in range(5):
        brass.disc((0.445, -0.18 + 0.09 * k, -0.2), (-1, 0, 0.3), 0.034, 0.012, 0, 14)
    for s in (-1, 1):
        iron.box((0.42, 0.12 * s, -0.26), (0.36, 0.12 * s, -0.12), 0.02, 0.02)
    parts += [st.done(), brass.done(), iron.done(), dark.done()]
    return join("Sub", parts)


def sub_glass():
    def f(u, v):
        a, t = u * TAU, v * math.pi / 2
        return Vector((0.42 + 0.462 * math.sin(t), 0.462 * math.cos(t) * math.cos(a), 0.462 * math.cos(t) * math.sin(a))), (u, v)
    return grid("SubGlass", 32, 12, f, "film_glass", wrap_u=True)


def propeller(r, blades):
    """ใบพัดบิด หมุนรอบแกน z"""
    parts = [lathe("boss", [(0, -0.05), (r * 0.2, -0.04), (r * 0.2, 0.03), (0, 0.07)], "brass", 12)]
    for k in range(blades):
        a = TAU * k / blades
        bm, rows = bmesh.new(), []
        for i in range(6):
            t = i / 5
            q, tw = r * (0.15 + 0.85 * t), 1.05 - 0.65 * t
            w = r * (0.2 + 0.22 * math.sin(math.pi * min(1, t * 0.95 + 0.1)))
            pts = []
            for s in (-1, 1):
                x, y, z = q, s * w * math.cos(tw), s * w * math.sin(tw)
                pts.append(bm.verts.new((x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), z)))
            rows.append(pts)
        for p, q in zip(rows, rows[1:]):
            bm.faces.new((p[0], p[1], q[1], q[0]))
        parts.append(modify(new_object("blade", bm, "copper"), "SOLIDIFY", thickness=0.012, offset=0))
    return join("SubProp", parts)


def build_sub():
    KINDS.add("Sub", sub_body())
    KINDS.add("SubGlass", sub_glass())
    KINDS.add("SubProp", propeller(0.26, 4))
    KINDS.add("SubFan", propeller(0.165, 5))
    KINDS.add("SubCogA", cog(0.13, 22, 0.035, "brass", 5))
    KINDS.add("SubCogB", cog(0.075, 13, 0.035, "copper", 4))
    # ตำแหน่งในพิกัดของยาน (ชิ้น จุด แกนหมุน อัตราหมุนเทียบใบพัดหลัก)
    return [("SubProp", (-1.18, 0, 0), (1, 0, 0), 1.0), ("SubFan", (-0.62, 0.74, 0.14), (1, 0, 0), 1.6), ("SubFan", (-0.62, -0.74, 0.14), (1, 0, 0), -1.6),
            ("SubCogA", (-0.6, 0, 0.56), (0, 1, 0), 0.6), ("SubCogB", (-0.4, 0, 0.56), (0, 1, 0), -0.6 * 0.13 / 0.075)]

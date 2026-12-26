"""เครื่องจิ๋วในไมโทคอนเดรีย ตามโปรตีนที่มีจริง ขนาดคูณเลขเดียวกับทั้งโลก (1 นาโนเมตรเท่ากับ 4 มิลลิเมตร)"""
from dive_kit import *  # noqa: F403
from dive_mito import GAP, HALF, R, SIDE, TOP, around


def respirasome():
    """ห่วงโซ่ขนส่งอิเล็กตรอน คอมเพล็กซ์ 1 3 4 เกาะกันเป็นชุด นอนบนแผ่นคริสตี แกน z ชี้ออกจากแผ่น"""
    st, cu, br, tl, ro = Frame("steel_light"), Frame("copper"), Frame("brass"), Frame("teal"), Frame("rose")
    parts = []
    # คอมเพล็กซ์ 1 รูปตัวแอล แขนนอนมีปั๊มโปรตอนสี่สูบ ก้านสูบร่วมหนึ่งก้าน แขนตั้งมีทางเดินอิเล็กตรอน
    st.box((-0.045, 0, 0.004), (0.035, 0, 0.004), 0.026, 0.008)
    for k in range(4):
        x = -0.038 + 0.019 * k
        tl.disc((x, 0, 0.014), (0, 0, 1), 0.0085, 0.014, 0, 10)
        st.disc((x, 0, 0.0225), (0, 0, 1), 0.0095, 0.003, 0.004, 10)
        cu.box((x, 0, 0.02), (x, 0, 0.031), 0.0035, 0.0035)
    br.box((-0.043, 0, 0.032), (0.03, 0, 0.032), 0.005, 0.004)
    st.girder((0.03, 0, 0.006), (0.044, 0, 0.058), 0.02, 5, (1, 0, 0), 0.2)
    ro.box((0.032, 0, 0.012), (0.044, 0, 0.054), 0.012, 0.01)
    br.disc((0.046, 0, 0.06), (0.26, 0, 1), 0.012, 0.007, 0.004, 12)
    for k in range(6):
        parts.append(ball("fes", 0.0026, (0.0245 + 0.0025 * k, 0.0085, 0.012 + 0.0085 * k), "arc", 1))
    # คอมเพล็กซ์ 3 คู่แฝด มีแขนแกว่งรับส่งอิเล็กตรอน
    for s in (-1, 1):
        y = 0.034 + 0.009 * s
        tl.disc((0.0, y, 0.01), (0, 0, 1), 0.0082, 0.02, 0, 9)
        st.disc((0.0, y, 0.021), (0, 0, 1), 0.0095, 0.003, 0, 9)
        cu.box((0, y, 0.022), (0.009 * s, y + 0.002, 0.036), 0.003, 0.003)
        br.disc((0.009 * s, y + 0.002, 0.037), (0, 1, 0), 0.0045, 0.004, 0, 8)
    # คอมเพล็กซ์ 4 ช่องรับออกซิเจนกับขั้วทองแดง
    st.box((-0.034, 0.034, 0.009), (-0.012, 0.034, 0.009), 0.02, 0.018)
    ro.disc((-0.023, 0.034, 0.02), (0, 0, 1), 0.0085, 0.005, 0.004, 12)
    for x in (-0.03, -0.016):
        cu.disc((x, 0.034, 0.024), (0, 0, 1), 0.003, 0.012, 0, 7)
    br.ring((-0.023, 0.034, 0.0225), (0, 0, 1), 0.0068, 6, 0.0011)
    parts.append(tube("wire", [(0.028, 0.0, 0.02), (0.02, 0.018, 0.026), (0.004, 0.03, 0.03), (-0.01, 0.034, 0.028), (-0.018, 0.034, 0.024)], 0.0012, "arc", 4))
    return join("Respirasome", [st.done(), cu.done(), br.done(), tl.done(), ro.done(), *parts])


def respirasome_low():
    f = Frame("teal")
    f.box((-0.045, 0, 0.012), (0.045, 0, 0.012), 0.022, 0.024).box((-0.03, 0.035, 0.012), (0.008, 0.035, 0.012), 0.018, 0.024)
    return f.done()


def cyt_c():
    """ไซโทโครมซี ตัววิ่งส่งอิเล็กตรอนระหว่างคอมเพล็กซ์ 3 กับ 4 วิ่งวนรอบแกน"""
    f = Frame("brass")
    f.disc((0.011, 0, 0), (0, 0, 1), 0.0045, 0.004, 0.002, 8)
    return join("CytC", [f.done(), ball("heme", 0.0032, (0.011, 0, 0), "arc_warm", 1)])


def porin():
    """พอริน ถังเปิดบนเยื่อชั้นนอก สิบเก้าแผ่นล้อมรูให้ของเล็กผ่าน"""
    f, g = Frame("steel_light"), Frame("ochre")
    n = 19
    for k in range(n):
        a, b = TAU * k / n, TAU * (k + 1.2) / n
        g.box((0.0085 * math.cos(a), 0.0085 * math.sin(a), -0.009), (0.0085 * math.cos(b), 0.0085 * math.sin(b), 0.009), 0.0028, 0.0012, (math.cos(a), math.sin(a), 0))
    for z in (-0.009, 0.009):
        f.disc((0, 0, z), (0, 0, 1), 0.0115, 0.0025, 0.0072, 14)
    return join("Porin", [f.done(), g.done()])


def tom_tim():
    """ทอมทิม เครื่องนำเข้าโปรตีน ช่องบนเยื่อนอกต่อท่อไปเยื่อใน มีมอเตอร์เฟืองดึงสายโปรตีน แกน z ชี้เข้าข้างใน"""
    st, br, tl = Frame("steel_light"), Frame("brass"), Frame("teal")
    for z, r in ((0, 0.028), (0.26, 0.03)):
        st.disc((0, 0, z), (0, 0, 1), r, 0.012, 0.012, 16)
        br.ring((0, 0, z + 0.006), (0, 0, 1), r * 0.8, 8, 0.0028)
    for k in range(3):
        a = TAU * k / 3
        tl.box((0.022 * math.cos(a), 0.022 * math.sin(a), 0), (0.022 * math.cos(a + 0.9), 0.022 * math.sin(a + 0.9), 0.26), 0.005, 0.005)
        st.box((0.03 * math.cos(a), 0.03 * math.sin(a), -0.002), (0.045 * math.cos(a), 0.045 * math.sin(a), -0.04), 0.006, 0.006)
        br.disc((0.045 * math.cos(a), 0.045 * math.sin(a), -0.044), (math.cos(a), math.sin(a), -1), 0.009, 0.005, 0.004, 9)
    for s in (-1, 1):
        st.box((0.026 * s, 0, 0.262), (0.026 * s, 0, 0.31), 0.008, 0.02)
    chain = tube("chain", [(0.004 * math.sin(i * 1.3), 0.004 * math.cos(i * 1.7), -0.12 + 0.0125 * i) for i in range(38)], 0.0024, "ochre", 5, radii=[1.3 if i % 2 else 0.75 for i in range(38)])
    return join("TomTim", [st.done(), br.done(), tl.done(), chain])


def tom_cog():
    """ล้อเฟืองดึงของทอมทิม แกนหมุนตั้งฉากกับท่อ"""
    return join("TomCog", [ring_gear(0.0155, 11, 0.005, 0.009, "copper", bevel=False), tube("pin", [(0, 0, -0.012), (0, 0, 0.012)], 0.0035, "steel", 6)])


def micos():
    """ไมคอส ปากคีบเหล็กยึดโคนคริสตีกับเยื่อใน"""
    st, br = Frame("steel_light"), Frame("brass")
    for s in (-1, 1):
        st.path([(0.085 * s, 0, 0.0), (0.08 * s, 0, 0.05), (0.062 * s, 0, 0.085)], 0.04, 0.012)
        for y in (-0.012, 0.012):
            br.bolt((0.087 * s, y, 0.02), (s, 0, 0), 0.005)
    st.box((-0.09, 0, 0), (0.09, 0, 0), 0.05, 0.012)
    for x in (-0.06, 0, 0.06):
        br.bolt((x, 0, 0.006), (0, 0, 1), 0.006)
    return join("Micos", [st.done(), br.done()])


def gusset():
    """แผ่นเสริมจุดตัดของซี่โครงกับคานยาว"""
    st, br = Frame("steel_light"), Frame("brass")
    st.box((-0.075, 0, 0.004), (0.075, 0, 0.004), 0.03, 0.01).box((0, -0.075, 0.004), (0, 0.075, 0.004), 0.03, 0.01)
    st.disc((0, 0, 0.006), (0, 0, 1), 0.034, 0.014, 0, 8)
    for x, y in ((-0.062, 0), (-0.045, 0), (0.045, 0), (0.062, 0), (0, -0.062), (0, -0.045), (0, 0.045), (0, 0.062)):
        br.bolt((x, y, 0.009), (0, 0, 1), 0.0062)
    return join("Gusset", [st.done(), br.done()])


KREBS = 8


def krebs_base():
    """โต๊ะวัฏจักรเครบส์ เอนไซม์แปดตัวเป็นแปดสถานีรอบเฟืองกลาง ส่งโมเลกุลคาร์บอนต่อกันเป็นวง"""
    st, br, tl, ro = Frame("steel"), Frame("brass"), Frame("teal"), Frame("rose")
    st.disc((0, 0, -0.012), (0, 0, 1), 0.105, 0.01, 0.075, 32)
    for k in range(4):
        a = TAU * k / 4 + 0.39
        st.box((0, 0, -0.012), (0.09 * math.cos(a), 0.09 * math.sin(a), -0.012), 0.01, 0.008)
        st.box((0.1 * math.cos(a), 0.1 * math.sin(a), -0.016), (0.115 * math.cos(a), 0.115 * math.sin(a), -0.075), 0.008, 0.008)
    br.ring((0, 0, -0.007), (0, 0, 1), 0.098, 24, 0.003)
    parts = []
    for k in range(KREBS):
        a = TAU * k / KREBS + TAU / 16
        c, s = math.cos(a), math.sin(a)
        (tl if k % 2 else ro).box((0.1 * c, 0.1 * s, -0.004), (0.1 * c, 0.1 * s, 0.026), 0.017, 0.013, (c, s, 0))
        br.box((0.1 * c, 0.1 * s, 0.026), (0.075 * c, 0.075 * s, 0.03), 0.005, 0.005)
        br.box((0.075 * c, 0.075 * s, 0.03), (0.07 * c, 0.07 * s, 0.016), 0.004, 0.004)
        # โมเลกุลบนสายพาน จำนวนคาร์บอนลดลงเมื่อปล่อย CO2
        for m in range((6, 6, 5, 4, 4, 4, 4, 4)[k]):
            t = a + 0.2 + m * 0.075
            parts.append(ball("c", 0.0028, (0.088 * math.cos(t), 0.088 * math.sin(t), 0.0), "iron", 1))
        if k in (2, 3, 5, 7):
            parts.append(ball("nadh", 0.004, (0.112 * c, 0.112 * s, 0.03), "arc_warm", 1))
    return join("KrebsBase", [st.done(), br.done(), tl.done(), ro.done(), *parts])


def nucleoid():
    """ดีเอ็นเอของไมโทคอนเดรียเอง วงแหวนเกลียวคู่ม้วนอยู่ในตะกร้าโปรตีน"""
    parts = []
    for ph, mat in ((0, "blue"), (math.pi, "rose")):
        pts = []
        for i in range(420):
            t = TAU * i / 420
            rr = 0.05 + 0.02 * math.cos(9 * t)
            tw = 60 * t + ph
            pts.append((rr * math.cos(2 * t) + 0.0042 * math.cos(tw), rr * math.sin(2 * t) + 0.0042 * math.sin(tw), 0.022 * math.sin(9 * t)))
        parts.append(tube("dna", pts, 0.0014, mat, 3, closed=True))
    f = Frame("brass")
    for k in range(6):
        a = TAU * k / 6
        f.path([(0.082 * math.cos(a) * math.cos(p), 0.082 * math.sin(a) * math.cos(p), 0.06 * math.sin(p)) for p in [-1.5 + 0.5 * i for i in range(7)]], 0.004, 0.004)
    f.disc((0, 0, 0), (0, 0, 1), 0.085, 0.004, 0.079, 24)
    return join("Nucleoid", [f.done(), *parts])


def inverter():
    """ตัวแลก ATP กับ ADP บนเยื่อใน แขนโยกเปิดได้ทีละด้าน"""
    st, br, cu = Frame("steel_light"), Frame("brass"), Frame("copper")
    st.disc((0, 0, 0), (0, 0, 1), 0.012, 0.006, 0.006, 12)
    for s in (-1, 1):
        cu.box((0.008 * s, 0, -0.012), (0.003 * s, 0, 0.012), 0.008, 0.004)
        br.disc((0.0085 * s, 0, 0), (0, 1, 0), 0.0035, 0.014, 0, 8)
    return join("Carrier", [st.done(), br.done(), cu.done(), ball("atp", 0.004, (0, 0, -0.014), "arc_warm", 1)])


def build_mito_detail(m):
    """เติมเครื่องลงไมโทคอนเดรียแบบ m คืนจำนวนชิ้นต่อหนึ่งลำ"""
    KINDS.add("Respirasome", respirasome(), 2.4, "RespirasomeLow", 10)
    KINDS.add("RespirasomeLow", respirasome_low())
    KINDS.add("CytC", cyt_c(), 2)
    KINDS.add("Porin", porin(), 3.2)
    KINDS.add("TomTim", tom_tim(), 6)
    KINDS.add("TomCog", tom_cog(), 5)
    KINDS.add("Micos", micos(), 6)
    KINDS.add("Gusset", gusset(), 9)
    KINDS.add("KrebsBase", krebs_base(), 7)
    KINDS.add("KrebsSun", cog(0.052, 24, 0.014, "brass", 5), 7)
    KINDS.add("KrebsCog", cog(0.0225, 10, 0.012, "copper", 3), 6)
    KINDS.add("Nucleoid", nucleoid(), 7)
    KINDS.add("Carrier", inverter(), 3)
    rnd = random.Random(5)
    ri = R - 0.3
    for i in range(20):
        x = -0.33 * 9.5 + 0.33 * i
        t = Matrix.Translation((x, 0, 0)) @ (Matrix.Rotation(math.pi, 4, "Z") if i % 2 else Matrix.Identity(4))
        for s in (-1, 1):
            for y in (-1.02, -0.66, -0.5, -0.2, -0.04, 0.24, 0.4):
                for z in (0.14, -0.04, -0.34, -0.55, -0.9):
                    if y * y + z * z > 1.13 ** 2 or (z == -0.04 and y in (-0.5, -0.04, 0.4)):
                        continue
                    here = t @ pose((0.058 * s, y, z), (s, 0, 0), rnd.choice((0, math.pi)) + math.pi / 2)
                    m.use("Respirasome", here)
                    m.use("CytC", here @ Matrix.Translation((-0.012, 0.034, 0.04)), 3.0 + rnd.random())
        # ปากคีบโคนคริสตีรอบขอบโค้ง
        for k in range(9):
            a = math.radians(-62) - math.radians(19) * k
            p = Vector((0, ri * math.cos(a), ri * math.sin(a)))
            if p.y < SIDE - 0.02 and p.z < TOP - 0.05:
                m.use("Micos", t @ basis(p * 1.004, (1, 0, 0), -p))
        # ช่องเมทริกซ์ข้างขอบอิสระ มีโต๊ะเครบส์กับดีเอ็นเอสลับกัน
        spot = t @ Matrix.Translation((0, 0.86, 0.12 - 0.3 * (i % 3)))
        if i % 3 == 2:
            m.use("Nucleoid", spot @ Matrix.Rotation(rnd.uniform(0, 3), 4, "Z"))
        else:
            m.use("KrebsBase", spot)
            m.use("KrebsSun", spot, 0.9)
            for k in range(KREBS):
                a = TAU * k / KREBS + TAU / 16
                m.use("KrebsCog", spot @ Matrix.Translation((0.0725 * math.cos(a), 0.0725 * math.sin(a), 0)), -0.9 * 0.052 / 0.0225)
    span = TAU - 2 * GAP
    for i in range(420):
        x, a = -HALF + 2 * HALF * ((i * 0.6180339) % 1), GAP + span * (0.03 + 0.94 * ((i + 0.5) / 420))
        p = around(x, R - 0.012, a)
        m.use("Porin", pose(p, (0, p.y, p.z), i))
    for i in range(330):
        x, a = -HALF + 2 * HALF * ((i * 0.7548776) % 1), GAP + span * (0.04 + 0.92 * ((i + 0.5) / 330))
        p = around(x, R - 0.28, a)
        m.use("Carrier", pose(p, (0, p.y, p.z), i))
    for i in range(60):
        x, a = -HALF * 0.97 + 2 * HALF * 0.97 * ((i * 0.6180339 + 0.31) % 1), GAP + span * (0.06 + 0.88 * ((i + 0.5) / 60))
        p = around(x, R - 0.01, a)
        here = pose(p, (0, -p.y, -p.z), i)
        m.use("TomTim", here)
        for s in (-1, 1):
            m.use("TomCog", here @ Matrix.Translation((0.0165 * s, 0, 0.292)) @ Matrix.Rotation(math.pi / 2, 4, "X"), 1.8 * s)
    for k in range(17):
        x = -4.72 + 9.44 * k / 16
        if abs(x) > HALF + 0.3:
            continue
        for j in range(11):
            a = GAP + span * j / 10
            p = around(x, R + 0.045, a)
            m.use("Gusset", basis(p, (1, 0, 0), (0, p.y, p.z)))
    return len(m.parts)

"""เครื่องละเอียดของออร์แกเนลล์อื่น จำนวนชิ้นโตตามพื้นที่ผิว"""
from dive_kit import *  # noqa: F403
import dive_membranes as dm
import dive_nucleus as dn
from dive_train import Train, tag, tiny


def spread(n):
    for i in range(n):
        z = 1 - 2 * (i + 0.5) / n
        a, r = i * 2.399963229728653, math.sqrt(1 - z * z)
        yield Vector((r * math.cos(a), r * math.sin(a), z))


def lamina_node():
    """ปมลามินา แผ่นหน้าแปลนหกแฉก มีเฟืองล็อกปรับความตึงโครง"""
    st, br = Frame("steel_light"), Frame("brass")
    st.disc((0, 0, 0), (0, 0, 1), 0.13, 0.03, 0.03, 12)
    for k in range(6):
        a = TAU * k / 6
        c, s = math.cos(a), math.sin(a)
        st.ibeam((0.1 * c, 0.1 * s, 0), (0.3 * c, 0.3 * s, 0), 0.05, 0.045)
        for q in (0.17, 0.22, 0.27):
            for w in (-1, 1):
                br.bolt((q * c - 0.014 * w * s, q * s + 0.014 * w * c, 0.022), (0, 0, 1), 0.008)
    t = Train(0.016, 0.014)
    i = t.add(0, 0, 0, 22, 0.5, 0, "brass")
    for k in range(3):
        t.mesh(i, TAU * k / 3, 9, "copper")
    parts = [moved(p, (0, 0, 0.032)) for p in t.parts]
    return join("LaminaNode", [st.done(), br.done(), *parts])


def importin():
    """อิมพอร์ติน ตัวพาผ่านรูนิวเคลียส แขนโค้งหนีบสินค้า"""
    st, br = Frame("steel_light"), Frame("brass")
    for k in range(10):
        a, b = -1.9 + 0.38 * k, -1.9 + 0.38 * (k + 0.8)
        st.box((0.022 * math.cos(a), 0.022 * math.sin(a), 0.002 * k), (0.022 * math.cos(b), 0.022 * math.sin(b), 0.002 * k + 0.002), 0.013, 0.007)
        br.bolt((0.026 * math.cos(a), 0.026 * math.sin(a), 0.002 * k), (math.cos(a), math.sin(a), 0), 0.0025)
    return join("Importin", [st.done(), br.done(), ball("cargo", 0.0145, (0, 0, 0.01), "teal", 1)])


def spliceosome():
    """สไปลซิโอโซมกว้าง 10 เซนติเมตร (ของจริง 25 นาโนเมตร) เฟืองห้าหน่วยตัดต่อ RNA"""
    t = Train(0.0105, 0.012)
    i = t.add(0, 0, 0, 20, 0.8, 0, "rose")
    for k, n in enumerate((12, 10, 14, 9, 11)):
        j = t.mesh(i, TAU * k / 5, n, ("teal", "brass", "ochre", "copper", "steel_light")[k])
        t.add(t.wheels[j][0], t.wheels[j][1], 1, 8, t.wheels[j][5], 0.2, "steel_light")
    st = Frame("steel")
    st.disc((0, 0, -0.013), (0, 0, 1), 0.052, 0.006, 0.03, 18)
    rna = tube("rna", [(-0.09 + 0.009 * i, 0.012 * math.sin(i * 0.9), 0.022 + 0.004 * math.cos(i)) for i in range(21)], 0.0018, "ochre", 4)
    return join("Spliceosome", [st.done(), rna, *t.parts])


def v_stator():
    """วีเอทีเพส ปั๊มกรดหมุนสูง 10 เซนติเมตร (ของจริง 25 นาโนเมตร) หัวหกกลีบ แขนยึดสามแขน แกน z ชี้ออก"""
    st, parts = Frame("steel_light"), []
    st.disc((0, 0, 0.004), (0, 0, 1), 0.034, 0.008, 0.022, 14)
    for k in range(3):
        a = TAU * k / 3
        st.path([(0.031 * math.cos(a), 0.031 * math.sin(a), 0.006), (0.036 * math.cos(a), 0.036 * math.sin(a), 0.05), (0.027 * math.cos(a), 0.027 * math.sin(a), 0.1)], 0.005, 0.005)
    for k in range(6):
        a = TAU * k / 6 + 0.3
        parts.append(ball("lobe", 0.0145, (0.019 * math.cos(a), 0.019 * math.sin(a), 0.076), "ochre" if k % 2 else "green", 1, (1, 1, 1.4)))
    return join("VStator", [st.done(), *parts, tag(tiny(0.02, 12, 0.014, "copper", (0, 0, 0.012), 0, 3), 0, 0, 6.0), tag(tube("shaft", [(0.0, 0, 0.01), (0.002, 0, 0.05), (0, 0, 0.1)], 0.005, "steel", 5), 0, 0, 6.0)])


def pex_gate():
    """เพ็กซ์ ช่องรับเอนไซม์ของเพอร์ออกซิโซม ม่านห้ากลีบกับเฟืองขยายรู"""
    st, br, t = Frame("steel_light"), Frame("brass"), Train(0.011, 0.01)
    i = t.add(0, 0, 0, 34, 0.7, 0, "brass")
    for k in range(5):
        t.mesh(i, TAU * k / 5, 9, "copper")
        a = TAU * k / 5 + 0.5
        st.box((0.05 * math.cos(a), 0.05 * math.sin(a), 0.014), (0.018 * math.cos(a + 0.8), 0.018 * math.sin(a + 0.8), 0.014), 0.022, 0.003)
    st.disc((0, 0, -0.012), (0, 0, 1), 0.09, 0.008, 0.045, 20)
    br.ring((0, 0, -0.008), (0, 0, 1), 0.084, 15, 0.004)
    return join("PexGate", [st.done(), br.done(), *t.parts])


def glyco_arm():
    """แขนเติมน้ำตาลของกอลจิ แขนกลสามข้อ ปลายเป็นหัวจับ มีเฟืองที่ทุกข้อ ยื่นไปทาง +x"""
    st, cu, parts = Frame("steel_light"), Frame("copper"), []
    joints = [(0, 0, 0), (0.3, 0.12, 0.02), (0.58, -0.04, 0.0), (0.78, 0.04, -0.01)]
    for k, (a, b) in enumerate(zip(joints, joints[1:])):
        st.girder(a, b, 0.05 - 0.01 * k, 7)
    for k, p in enumerate(joints[:3]):
        parts.append(tag(tiny(0.05 - 0.008 * k, 18 - 2 * k, 0.016, "brass", (p[0], p[1], p[2] + 0.04)), p[0], p[1], 0.8 * (-1) ** k))
        cu.disc(p, (0, 0, 1), 0.03, 0.07, 0, 10)
    for s in (-1, 1):
        cu.box(joints[3], (0.84, 0.04 + 0.03 * s, -0.01), 0.01, 0.014).box((0.84, 0.04 + 0.03 * s, -0.01), (0.88, 0.04 + 0.008 * s, -0.01), 0.008, 0.012)
    for k in range(6):
        a = TAU * k / 6
        parts.append(ball("sugar", 0.008, (0.9 + 0.013 * math.cos(a), 0.04 + 0.013 * math.sin(a), -0.01), "enamel", 1))
    return join("GlycoArm", [st.done(), cu.done(), *parts])


def golgi_studs():
    """หัวกดเอนไซม์บนหน้าจานกอลจิ สำหรับจานรัศมี 3.5 เมตร หมุนไปกับจาน"""
    st, br, tl, ro = Frame("steel_light"), Frame("brass"), Frame("teal"), Frame("rose")
    for ring in range(6):
        q = 0.9 + 0.4 * ring
        n = round(q * 9)
        for k in range(n):
            a = TAU * (k + 0.5 * (ring % 2)) / n
            x, y, z = q * math.cos(a), q * math.sin(a), -0.22 * (q / 4) ** 2 + 0.085
            st.disc((x, y, z), (0, 0, 1), 0.06, 0.02, 0.03, 9)
            (tl if k % 2 else ro).box((x, y, z), (x, y, z + 0.055), 0.036, 0.036, (math.cos(a), math.sin(a), 0))
            br.disc((x, y, z + 0.062), (0, 0, 1), 0.028, 0.012, 0, 7)
            br.ring((x, y, z + 0.01), (0, 0, 1), 0.047, 4, 0.006)
    return join("GolgiStuds", [st.done(), br.done(), tl.done(), ro.done()])


def lipid_press():
    """เครื่องอัดไขมันบน ER เรียบ สูบสองกระบอกประกบ ปล่อยลูกไขมันสองขา"""
    st, br, parts = Frame("steel_light"), Frame("brass"), []
    st.disc((0, 0, 0.008), (0, 0, 1), 0.06, 0.016, 0.02, 14)
    br.ring((0, 0, 0.016), (0, 0, 1), 0.05, 8, 0.006)
    for s in (-1, 1):
        st.disc((0.03 * s, 0, 0.05), (0, 0, 1), 0.02, 0.07, 0, 10)
        br.box((0.03 * s, 0, 0.085), (0.03 * s, 0, 0.12), 0.01, 0.01)
    br.box((-0.045, 0, 0.122), (0.045, 0, 0.122), 0.02, 0.012)
    parts.append(tag(tiny(0.028, 14, 0.012, "copper", (0, 0.045, 0.03)), 0, 0.045, 1.4))
    parts.append(tag(tiny(0.018, 9, 0.012, "teal", (0.046, 0.045, 0.03), 0.2), 0.046, 0.045, -2.18))
    parts.append(ball("head", 0.012, (0, -0.05, 0.06), "lipid", 2))
    for s in (-1, 1):
        parts.append(tube("tail", [(0.004 * s, -0.05, 0.05), (0.006 * s, -0.048, 0.034), (0.004 * s, -0.052, 0.018)], 0.0024, "ochre", 4))
    return join("LipidPress", [st.done(), br.done(), *parts])


def gamma_ring():
    """วงแกมมาทูบูลิน ฐานตั้งต้นราง สิบสามเดือยเรียงเป็นเกลียว"""
    st, br = Frame("teal"), Frame("brass")
    for k in range(13):
        a = TAU * k / 13
        st.disc((0.044 * math.cos(a), 0.044 * math.sin(a), 0.002 * k), (0, 0, 1), 0.0115, 0.034, 0, 7)
    br.disc((0, 0, -0.02), (0, 0, 1), 0.062, 0.016, 0.03, 18).ring((0, 0, -0.028), (0, 0, -1), 0.054, 10, 0.004)
    return join("GammaRing", [st.done(), br.done(), tag(tiny(0.075, 24, 0.012, "ochre", (0, 0, -0.045), 0, 0, True), 0, 0, 0.6)])


def build_detail(nuc, golgi_m, hub, rnd):
    """เติมนิวเคลียส กอลจิ ER เรียบ และเซนโทรโซม"""
    c = Matrix.Translation(nuc)
    KINDS.scope = "นิวเคลียส"
    KINDS.add("LaminaNode", lamina_node(), 7)
    KINDS.add("Importin", importin(), 4.5)
    KINDS.add("Spliceosome", spliceosome(), 5)
    pts, _, _ = geodesic(dn.LAMINA - 0.05, 4)
    for p in pts:
        if not dn.is_open(p, -0.02):
            KINDS.put("LaminaNode", c @ pose(p * 0.994, -p, 0))
    pores = [m.to_translation() - nuc for m, _ in KINDS.places["Pore"]]
    count = 0
    for r, sign, n in ((dn.R + 0.03, 1, 2300), (dn.LAMINA - 0.09, -1, 2100)):
        for d in spread(n):
            p = d * r
            if dn.is_open(d, -0.04) or any((p - q * (r / dn.R)).length_squared < 0.19 for q in pores):
                continue
            count += 1
            KINDS.put(f"Movement{count % 4}", c @ pose(p + d * 0.03 * sign, d * sign, count))
    for q in pores:
        d = q.normalized()
        for k in range(3):
            KINDS.put("Importin", c @ pose(q + d * rnd.uniform(-0.7, 0.8) + Vector([rnd.gauss(0, 0.1) for _ in range(3)]), d, k), rnd.uniform(-0.6, 0.6))
    for m, _ in list(KINDS.places["Transcription"]):
        for k in range(4):
            KINDS.put("Spliceosome", m @ Matrix.Translation((rnd.uniform(-0.5, 0.5), rnd.uniform(-0.3, 0.3), rnd.uniform(0.15, 0.5))) @ Matrix.Rotation(rnd.uniform(0, 3), 4, "X"))
    # ไรโบโซมที่กำลังประกอบ ออกจากนิวคลีโอลัสเป็นชั้น ๆ
    core = nuc + Vector((0.2, 0.2, -0.4))
    for d in spread(900):
        KINDS.put("FreeRibosome" if rnd.random() < 0.6 else "Twin", pose(core + d * rnd.uniform(4.55, 5.8), d, rnd.uniform(0, 6)), rnd.uniform(-0.4, 0.4))

    KINDS.scope = "กอลจิคอมเพล็กซ์"
    KINDS.add("GlycoArm", glyco_arm(), 11)
    KINDS.add("GolgiStuds", golgi_studs(), 13)
    for k, (r, _, _) in enumerate(dm.GOLGI):
        z = dm.GAPZ * k
        spin = KINDS.places[f"GolgiDisc{k}"][0][1]
        for flip in (0, 1):
            m = golgi_m @ Matrix.Translation((0, 0, z)) @ (Matrix.Rotation(math.pi, 4, "X") @ Matrix.Translation((0, 0, 0.0)) if flip else Matrix.Identity(4)) @ Matrix.Diagonal((r / 3.5, r / 3.5, 1, 1))
            KINDS.put("GolgiStuds", m, -spin if flip else spin)
        for j in range(24):
            a = TAU * j / 24 + 0.13
            if min(abs((a - TAU * q / 3 + math.pi) % TAU - math.pi) for q in range(3)) < 0.32:
                continue
            out = Vector((math.cos(a), math.sin(a), 0))
            KINDS.put("CopCage", golgi_m @ pose(out * (r + 0.26) + Vector((0, 0, z - 0.2)), out, j))
        for q in range(3):
            for w in (-0.42, 0.42):
                a = TAU * q / 3 + w
                base = Vector((dm.SPAN * math.cos(TAU * q / 3), dm.SPAN * math.sin(TAU * q / 3), z + 0.27))
                KINDS.put("GlycoArm", golgi_m @ basis(base + Vector((-0.1 * math.cos(a), -0.1 * math.sin(a), 0)), (-math.cos(a), -math.sin(a), 0), (0, 0, 1)))
    for z, up in ((-0.8, -1), (dm.GAPZ * 5 + 0.7, 1)):
        for q in range(3):
            a = TAU * q / 3
            for j in range(9):
                p = Vector(((0.95 + 0.42 * j) * math.cos(a), (0.95 + 0.42 * j) * math.sin(a), z + 0.19 * up))
                KINDS.put(f"Movement{j % 4}", golgi_m @ pose(p, (0, 0, up), a))

    KINDS.scope = "ร่างแหเอนโดพลาซึมแบบเรียบ"
    KINDS.add("LipidPress", lipid_press(), 6)
    for i, (p, d, o) in enumerate(dm.SER_SPOTS):
        if i % 3 == 0:
            KINDS.put(f"Movement{2 + i % 2}", basis(p + o * 0.06, d, o))
        else:
            KINDS.put("LipidPress", pose(p, o, i))

    KINDS.scope = "เซนโทรโซม"
    KINDS.add("GammaRing", gamma_ring(), 6)
    for m, _ in list(KINDS.places["Barrel"]):
        for k in range(9):
            a = TAU * k / 9
            out = Vector((math.cos(a), math.sin(a), 0))
            for z in (-0.38, 0.28):
                KINDS.put(f"Movement{2 + k % 2}", m @ basis(out * 0.5 + Vector((0, 0, z)), (0, 0, 1), out))


def bag_kinds():
    KINDS.add("VStator", v_stator(), 6)
    KINDS.add("PexGate", pex_gate(), 7)


def dress_lysosome(m, rnd):
    """ปั๊มกรดกับแผงเฟืองรอบไลโซโซม"""
    for i, d in enumerate(spread(120)):
        if -d.y > 0.36:
            continue
        KINDS.put("VStator" if i % 3 else f"Movement{2 + i % 2}", m @ pose(d * 1.2, d, i))


def dress_peroxisome(m, rnd):
    for i, d in enumerate(spread(90)):
        if -d.y > 0.36:
            continue
        KINDS.put("PexGate" if i % 2 else f"Movement{2 + i % 4 // 2}", m @ pose(d * 1.01, d, i))
    for i in range(36):
        KINDS.put("Twin", m @ pose((rnd.uniform(-0.6, 0.6), rnd.choice((-0.55, 0.5)) + rnd.uniform(-0.1, 0.1), rnd.uniform(-0.5, 0.5)), (rnd.gauss(0, 1), rnd.gauss(0, 1), 1), i), 0.3)

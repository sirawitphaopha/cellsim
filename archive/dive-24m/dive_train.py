"""เฟืองจิ๋ว ขบวนเฟืองที่ฟันขบกันจริงและหมุนตามอัตราทด อยู่ในผิวเดียวจึงวาดได้ทีละมาก ๆ
แต่ละจุดเก็บจุดหมุนกับอัตราหมุนของเฟืองที่มันสังกัดไว้ใน _GEAR การ์ดจอหมุนให้เอง"""
from dive_kit import *  # noqa: F403


def tag(ob, x, y, rate):
    """ให้ทั้งชิ้นหมุนรอบแกน z ที่จุด (x, y)"""
    a = ob.data.attributes.new("_GEAR", "FLOAT_VECTOR", "POINT")
    a.data.foreach_set("vector", [x, y, rate] * len(ob.data.vertices))
    return ob


def tiny(r, n, thick, mat, at=(0, 0, 0), phase=0.0, spokes=4, both=False):
    """เฟืองเล็กประหยัดผิว ฟันซี่แรกอยู่ที่มุม phase"""
    x, y, z = at
    depth, hole = r * TAU / n * 0.36, r * 0.62 if n > 11 else r * 0.3
    bm = bmesh.new()
    out = []
    for k in range(n):
        for f, rr in ((-0.3, r - depth), (-0.16, r + depth * 0.45), (0.16, r + depth * 0.45), (0.3, r - depth)):
            a = phase + TAU * (k + f) / n
            out.append((x + rr * math.cos(a), y + rr * math.sin(a), x + hole * math.cos(a), y + hole * math.sin(a)))
    m, h = len(out), thick / 2
    rows = [[bm.verts.new((p[i], p[i + 1], z + s * h)) for p in out] for i, s in ((2, 1), (0, 1), (0, -1), (2, -1))]
    for j in range(4 if both else 3):
        if j == 2 and not both:
            continue
        p, q = rows[j], rows[(j + 1) % 4]
        for i in range(m):
            bm.faces.new((p[i], q[i], q[(i + 1) % m], p[(i + 1) % m]))
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context="VERTS")
    ob = new_object("tiny", bm, mat, smooth=False)
    f = Frame(mat)
    if n > 11:
        for k in range(spokes):
            a = phase + TAU * k / spokes
            f.box((x, y, z), (x + hole * 1.05 * math.cos(a), y + hole * 1.05 * math.sin(a), z), r * 0.13, thick * 0.6)
    hub = Frame("steel_light")
    hub.disc((x, y, z + h * 0.4), (0, 0, 1), r * 0.24, thick * 1.7, 0, 7)
    return join("tiny", [ob, f.done(), hub.done()] if n > 11 else [ob, hub.done()])


MATS = ("brass", "steel_light", "copper", "brass", "ochre", "steel", "rose", "teal")


class Train:
    """ขบวนเฟือง ต่อเฟืองใหม่ให้ขบกับตัวเดิม ฟันลงร่องพอดี ความเร็วขอบเท่ากัน"""

    def __init__(self, pitch, thick):
        self.pitch, self.thick = pitch, thick
        self.wheels, self.parts = [], []

    def add(self, x, y, layer, n, rate, phase, mat):
        r = self.pitch * n / TAU
        self.wheels.append((x, y, layer, n, r, rate, phase))
        self.parts.append(tag(tiny(r, n, self.thick, mat, (x, y, layer * self.thick * 1.35), phase), x, y, rate))
        return len(self.wheels) - 1

    def mesh(self, i, angle, n, mat):
        """ต่อเฟือง n ฟันเข้ากับเฟือง i ทางมุม angle"""
        x, y, layer, pn, pr, rate, phase = self.wheels[i]
        r = self.pitch * n / TAU
        lag = (angle - phase) % (TAU / pn)
        return self.add(x + (pr + r) * math.cos(angle), y + (pr + r) * math.sin(angle), layer, n, -rate * pn / n, angle + math.pi + lag * pr / r + math.pi / n, mat)

    def free(self, x, y, layer, r, skip=()):
        gap = self.pitch * 0.3
        return all(w[2] != layer or i in skip or math.hypot(w[0] - x, w[1] - y) > w[4] + r + gap for i, w in enumerate(self.wheels))


def movement(seed, half, count, pitch=0.0125, thick=0.009):
    """แผงเฟืองแบบในเรือนนาฬิกา แผ่นฐาน เฟืองสองชั้น เฟืองซ้อนเพลา จานเหวี่ยงกับสปริงผม"""
    rnd = random.Random(seed)
    t = Train(pitch, thick)
    t.add(0, 0, 0, rnd.choice((26, 30, 34)), 0.9, 0, "brass")
    tries = 0
    while len(t.wheels) < count and tries < 900:
        tries += 1
        i = rnd.randrange(len(t.wheels))
        x, y, layer, pn, pr, rate, phase = t.wheels[i]
        if layer == 0 and pn > 16 and rnd.random() < 0.3 and t.free(x, y, 1, pr * 0.4):
            # เฟืองตัวเล็กซ้อนบนเพลาเดียวกัน หมุนไปด้วยกัน
            t.add(x, y, 1, rnd.choice((8, 9, 10)), rate, rnd.random(), "steel_light")
            continue
        n, a = rnd.choice((8, 9, 10, 12, 14, 16, 18, 22, 26, 30)), rnd.uniform(0, TAU)
        r = pitch * n / TAU
        nx, ny = x + (pr + r) * math.cos(a), y + (pr + r) * math.sin(a)
        if max(abs(nx), abs(ny)) + r < half and t.free(nx, ny, layer, r, (i,)) and abs(rate * pn / n) < 6:
            t.mesh(i, a, n, rnd.choice(MATS))
    base, nuts = Frame("steel"), Frame("brass")
    z = -thick * 1.5
    for s in (-1, 1):
        base.box((-half, s * half * 0.94, z), (half, s * half * 0.94, z), half * 0.12, thick)
        base.box((s * half * 0.94, -half, z), (s * half * 0.94, half, z), half * 0.12, thick)
        for q in (-1, 1):
            nuts.bolt((s * half * 0.94, q * half * 0.94, z + thick * 0.5), (0, 0, 1), half * 0.045)
    # คานรับเพลา พาดจากกรอบไปหาเพลาแต่ละตัว
    for w in t.wheels:
        if w[2] == 0:
            side = half * 0.94 * (1 if w[1] > 0 else -1)
            base.box((w[0], w[1], z), (w[0], side, z), half * 0.05, thick * 0.6)
            nuts.disc((w[0], w[1], z + thick * 0.5), (0, 0, 1), half * 0.05, thick * 0.5, 0, 7)
    x, y = t.wheels[0][0], t.wheels[0][1]
    spring = tube("hair", [(x + (0.004 + 0.0002 * i) * math.cos(i * 0.45), y + (0.004 + 0.0002 * i) * math.sin(i * 0.45), thick * 1.2) for i in range(80)], 0.0011, "copper", 3)
    return [base.done(), nuts.done(), spring, *t.parts]


def movement_low(half):
    """มองไกลเหลือกรอบกับเฟืองแบนหกตัว แต่ยังเห็นฟัน"""
    parts = []
    base = Frame("steel")
    for q in (-0.92, 0.92):
        base.box((-half, q * half, -0.01), (half, q * half, -0.01), half * 0.14, 0.01).box((q * half, -half, -0.01), (q * half, half, -0.01), half * 0.14, 0.01)
    for mat, shapes in (("ochre", ((0, 0, 0.46, 18), (-0.62, -0.52, 0.27, 11))), ("orange", ((0.6, 0.42, 0.24, 10), (-0.55, 0.5, 0.26, 11))), ("steel_light", ((0.55, -0.5, 0.29, 12),)), ("teal", ((0.0, 0.7, 0.2, 9),))):
        bm = bmesh.new()
        for x, y, r, n in shapes:
            out = []
            for k in range(2 * n):
                q, t = (r if k % 2 else r * 0.8) * half, TAU * k / (2 * n)
                out.append(bm.verts.new((x * half + q * math.cos(t), y * half + q * math.sin(t), 0.004)))
            bm.faces.new(out)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        parts.append(new_object("low", bm, mat, smooth=False))
    return join("low", [base.done(), *parts])


def build_movements():
    """แผงเฟืองสี่แบบ กว้างครึ่งเมตรกับยี่สิบห้าเซนติเมตร"""
    for k, (half, count) in enumerate(((0.17, 17), (0.17, 15), (0.12, 10), (0.12, 9))):
        name = f"Movement{k}"
        KINDS.add(name, join(name, movement(30 + k, half, count)), 5, f"MovementLow{k // 2}", 14)
        if k % 2 == 0:
            KINDS.add(f"MovementLow{k // 2}", movement_low(half))


# เครื่องลอยในไซโทซอล ทุกตัวเป็นชิ้นเดียว หมุนช้า ๆ ตามน้ำ เฟืองข้างในหมุนเอง
def proteasome():
    """โปรตีเอโซมยาว 18 เซนติเมตร (ของจริง 45 นาโนเมตร) ถังบดโปรตีน ฝาเป็นเฟืองหมุนดึงสายเข้า"""
    st, br, parts = Frame("steel_light"), Frame("brass"), []
    for k, z in enumerate((-0.036, -0.012, 0.012, 0.036)):
        parts.append(tag(tiny(0.034, 14, 0.021, "rose" if k in (1, 2) else "ochre", (0, 0, z), k * 0.22, both=True), 0, 0, 0.0))
    for s in (-1, 1):
        parts.append(tag(tiny(0.029, 12, 0.012, "copper", (0, 0, s * 0.055), 0, 4, True), 0, 0, 1.6 * s))
        parts.append(tag(tiny(0.021, 12, 0.01, "steel_light", (0, 0, s * 0.069), 0, 4, True), 0, 0, -2.4 * s))
        for q in range(4):
            a = TAU * q / 4
            st.box((0.04 * math.cos(a), 0.04 * math.sin(a), s * 0.03), (0.036 * math.cos(a), 0.036 * math.sin(a), s * 0.085), 0.008, 0.008)
        br.disc((0, 0, s * 0.086), (0, 0, 1), 0.04, 0.006, 0.02, 12)
    return [st.done(), br.done(), tube("chain", [(0.006 * math.sin(i), 0.006 * math.cos(i * 1.4), 0.07 + 0.011 * i) for i in range(12)], 0.003, "blue", 4), *parts]


def glycolysis():
    """ไกลโคไลซิส เอนไซม์สิบตัวเป็นเฟืองสิบตัวขบต่อกันบนรางเดียว กลูโคสเข้าหัวแถว ไพรูเวตออกท้ายแถว"""
    t = Train(0.0125, 0.012)
    i = t.add(-0.155, 0, 0, 12, 2.0, 0, "copper")
    for k, n in enumerate((16, 10, 18, 12, 20, 11, 16, 13, 18)):
        i = t.mesh(i, 0.62 if k % 2 else -0.62, n, MATS[(k + 2) % 8])
    st, br, parts = Frame("steel_light"), Frame("brass"), []
    end = t.wheels[-1][0]
    for y in (-0.055, 0.055):
        st.box((-0.185, y, -0.014), (end + 0.04, y, -0.014), 0.008, 0.012)
    for w in t.wheels:
        st.box((w[0], -0.055, -0.014), (w[0], 0.055, -0.014), 0.007, 0.007)
        br.disc((w[0], w[1], 0.012), (0, 0, 1), 0.005, 0.01, 0, 6)
    for k in range(6):
        a = TAU * k / 6
        parts.append(ball("glc", 0.0042, (-0.2 + 0.009 * math.cos(a), 0.009 * math.sin(a), 0), "iron", 1))
    parts.append(ball("atp", 0.006, (end + 0.05, 0.02, 0.0), "arc_warm", 1))
    return [st.done(), br.done(), *parts, *t.parts]


def chaperonin():
    """แชเปอโรนินกว้าง 7 เซนติเมตร ถังพับโปรตีน ฝาเปิดปิดแบบม่านตากล้อง"""
    st, tl, parts = Frame("steel_light"), Frame("teal"), []
    for k in range(8):
        a = TAU * k / 8
        c, s = math.cos(a), math.sin(a)
        for z in (-0.018, 0.018):
            (tl if k % 2 else st).box((0.028 * c, 0.028 * s, z - 0.015), (0.028 * c, 0.028 * s, z + 0.015), 0.017, 0.013, (c, s, 0))
        for z in (-0.036, 0.036):
            st.box((0.03 * c, 0.03 * s, z), (0.016 * math.cos(a + 0.7), 0.016 * math.sin(a + 0.7), z * 1.15), 0.011, 0.003, (0, 0, 1))
    for z in (-0.036, 0.0, 0.036):
        parts.append(tag(tiny(0.037, 20, 0.005, "brass", (0, 0, z), 0, 0, True), 0, 0, 0.8 if z else -0.8))
    return [st.done(), tl.done(), ball("cargo", 0.011, (0, 0, 0.006), "arc_warm", 1), *parts]


def twin():
    """เอนไซม์คู่แฝด เฟืองสองตัวขบกันในแคร่ ยาว 9 เซนติเมตร"""
    t = Train(0.0115, 0.014)
    i = t.add(-0.02, 0, 0, 14, 1.8, 0, "teal")
    t.mesh(i, 0, 14, "ochre")
    j = t.mesh(i, 2.2, 9, "copper")
    t.mesh(j, 3.4, 11, "steel_light")
    st = Frame("steel")
    for z in (-0.013, 0.013):
        st.box((-0.055, 0, z), (0.05, 0, z), 0.012, 0.004)
        st.box((-0.02, 0, z), (t.wheels[j][0], t.wheels[j][1], z), 0.009, 0.004)
    return [st.done(), *t.parts]


def free_ribosome():
    st, parts = Frame("steel_light"), []
    parts.append(tag(tiny(0.05, 20, 0.03, "rose", (0, 0, 0.018), 0, 5, True), 0, 0, 0.7))
    parts.append(tag(tiny(0.04, 16, 0.02, "copper", (0, 0, -0.018), 0, 5, True), 0, 0, -0.875))
    parts.append(tag(tiny(0.0115, 9, 0.012, "brass", (0.058, 0, -0.001), 0, 0, True), 0.058, 0, 3))
    for k in range(3):
        a = TAU * k / 3 + 1
        st.box((0.03 * math.cos(a), 0.03 * math.sin(a), 0.036), (0.03 * math.cos(a), 0.03 * math.sin(a), -0.032), 0.006, 0.006)
    return [st.done(), ball("dome", 0.03, (0, 0, 0.034), "rose", 1, (1, 1, 0.45)), tube("mrna", [(-0.12 + 0.012 * i, 0.008 * math.sin(i), 0.0) for i in range(21)], 0.0028, "ochre", 4), *parts]


CROWD = (("Proteasome", proteasome, 0.13), ("Glycolysis", glycolysis, 0.2), ("Chaperonin", chaperonin, 0.17), ("Twin", twin, 0.24), ("FreeRibosome", free_ribosome, 0.26))


def build_crowd():
    """คืนรายชื่อเครื่องลอยกับสัดส่วน จำนวนกับที่อยู่คิดใน Rust ตอนเปิดหน้า"""
    for name, make, _ in CROWD:
        KINDS.add(name, join(name, make()), 3, "CrowdMid", 11)
    for name, tint in (("FreeRibosome", "#d4707f"), ("Twin", "#5fb0a6")):
        KINDS.meta[name]["tint"] = tint
    # ระยะกลางเป็นเฟืองสามมิติแปดฟันมีรูกับเพลา ไกลกว่านั้นเป็นล้อหกเหลี่ยม สีใส่ตอนวาดตามชนิด
    bm, n = bmesh.new(), 16
    rows = [[bm.verts.new((q * math.cos(TAU * k / n), q * math.sin(TAU * k / n), z)) for k in range(n) for q in [inner or (0.066 if k % 2 else 0.048)]] for inner, z in ((0.026, 0.017), (0, 0.017), (0, -0.017), (0.026, -0.017))]
    for x, y in zip(rows, rows[1:]):
        for k in range(n):
            bm.faces.new((x[k], y[k], y[(k + 1) % n], x[(k + 1) % n]))
    axle = Frame("tintable")
    axle.box((0, 0, -0.045), (0, 0, 0.045), 0.016, 0.016)
    KINDS.add("CrowdMid", join("mid", [new_object("mid", bm, "tintable", smooth=False), axle.done()]))
    bm = bmesh.new()
    ring = [bm.verts.new((0.05 * math.cos(TAU * k / 6), 0.05 * math.sin(TAU * k / 6), 0)) for k in range(6)]
    for z in (-0.03, 0.03):
        tip = bm.verts.new((0, 0, z))
        for k in range(6):
            bm.faces.new((ring[k], ring[(k + 1) % 6], tip))
    KINDS.add("CrowdLow", new_object("low", bm, "tintable", smooth=False))
    return [{"kind": n, "share": s} for n, _, s in CROWD]

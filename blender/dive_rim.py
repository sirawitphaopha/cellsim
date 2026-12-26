"""รอบนอกเซลล์ ไขมันสองชั้น โปรตีนบนเยื่อ หลุมแคลทริน ไมโครวิลไล ไมโครฟิลาเมนต์ อินเตอร์มีเดียตฟิลาเมนต์ และเส้นใยนอกเซลล์
ชิ้นบนเยื่อปั้นขนาดจริง แล้วขยายสี่เท่าตอนวางพร้อมกันทั้งชุด แกน z ชี้ออกนอกเซลล์"""
from dive_kit import *  # noqa: F403
from dive_train import Train, swing, tag, tiny

U = NM
HALF = 2.5 * U  # ครึ่งความหนาเยื่อ


def spring(at, h, r, mat, name, turns=5, wire=0.2):
    """เกลียวทะลุเยื่อ เป็นสปริงหุ้มแกน"""
    n = turns * 9
    x, y = at
    c = tube("coil", [((x + r * math.cos(TAU * turns * i / n)) * U, (y + r * math.sin(TAU * turns * i / n)) * U, (-h / 2 + h * i / n) * U) for i in range(n + 1)], wire * U, mat, 5)
    f = Frame("steel_light")
    f.disc((x * U, y * U, 0), (0, 0, 1), r * 0.62 * U, h * 1.06 * U, 0, 8)
    return piece(join("spring", [c, f.done()]), name, mat)


def bundle(n, r, h, mats, label, first=1, phase=0.0, size=0.5):
    return [spring((r * math.cos(TAU * k / n + phase), r * math.sin(TAU * k / n + phase)), h, size, mats[k % len(mats)], f"{label}เกลียวที่ {k + first}") for k in range(n)]


def collar(r, z, mat="brass", bolts=10, w=0.5):
    f = Frame(mat, "ระดับเยื่อ")
    f.disc((0, 0, z * U), (0, 0, 1), (r + w) * U, 0.4 * U, r * U, 24).ring((0, 0, (z + (0.2 if z > 0 else -0.2)) * U), (0, 0, 1 if z > 0 else -1), (r + w / 2) * U, bolts, 0.11 * U)
    return f.done()


def lipid_atoms():
    """ฟอสโฟลิพิดหนึ่งตัวละเอียด หัวลูกแก้ว คอฟอสเฟต ฐานกลีเซอรอล หางสองขา หางหนึ่งงอที่พันธะคู่"""
    parts = [piece(ball("head", 0.36 * U, (0, 0, 2.1 * U), "lipid", 3), "หัวโคลีน", "lipid")]
    f, br = Frame("ochre", ""), Frame("brass", "")
    f.disc((0, 0, 1.72 * U), (0, 0, 1), 0.2 * U, 0.16 * U, 0, 12)
    br.ring((0, 0, 1.8 * U), (0, 0, 1), 0.15 * U, 6, 0.03 * U)
    f.box((-0.24 * U, 0, 1.56 * U), (0.24 * U, 0, 1.56 * U), 0.16 * U, 0.14 * U, None, "ฐานกลีเซอรอล")
    for s in (-1, 1):
        last = Vector((0.2 * s, 0, 1.5)) * U
        for k in range(16):
            bend = 0.09 * max(0, k - 8) if s > 0 else 0
            p = Vector((0.2 * s + 0.045 * (-1) ** k + bend, 0, 1.42 - 0.088 * k)) * U
            rodf = Frame("steel", "")
            rodf.box(last, p, 0.04 * U, 0.04 * U, (0, 1, 0), f"หาง {1 if s < 0 else 2} พันธะที่ {k + 1}")
            parts += [rodf.done(), piece(ball("c", 0.062 * U, p, "tail_wax", 1), f"หาง {1 if s < 0 else 2} คาร์บอนที่ {k + 1}", "tail_wax")]
            last = p
    return join("Phospholipid", [f.done(), br.done(), *parts])


def lipid(detail):
    """ลูกไขมันสำหรับปูทั้งผืน"""
    head = ball("head", 0.38 * U, (0, 0, 2.1 * U), "lipid", detail)
    legs = [tube("tail", [(0.14 * s * U, 0, 1.8 * U), (0.2 * s * U, 0.05 * U, 1.0 * U), (0.13 * s * U, -0.04 * U, 0.08 * U)], 0.075 * U, "tail_wax", 3) for s in (-1, 1)]
    return join("lipid", [head, *legs])


def glut():
    """กลูต ประตูโยกของกลูโคส เกลียวสิบสองเส้นเป็นสองซีก กลูโคสลอดรูกลาง"""
    parts = bundle(6, 1.75, 5, ("teal", "blue"), "ซีกซ้าย", 1, 0.26) + bundle(6, 2.75, 5, ("ochre", "orange"), "ซีกขวา", 7, 0.8)
    f = Frame("steel_light", "คันโยก")
    for s in (-1, 1):
        f.path([Vector((1.2 * s, 0, 3.0)) * U, Vector((2.6 * s, 0, 3.6)) * U, Vector((3.3 * s, 0, 2.6)) * U], 1.6 * U, 0.4 * U)
        f.path([Vector((1.2 * s, 0, -3.0)) * U, Vector((2.6 * s, 0, -3.6)) * U, Vector((3.3 * s, 0, -2.6)) * U], 1.6 * U, 0.4 * U)
    t = Train(0.42 * U, 0.35 * U)
    i = t.add(0, 3.9 * U, 0, 16, 1.0, 0, "brass")
    t.mesh(i, 0.3, 9, "copper")
    t.mesh(i, 2.8, 9, "copper")
    return [collar(3.4, 2.5), collar(3.4, -2.5), f.done(), *[moved(p, (0, 0, 2.9 * U)) for p in t.parts], *parts]


def aquaporin():
    """อะควาพอริน สี่ท่อรวมกัน น้ำผ่านทีละโมเลกุล"""
    parts = []
    for q in range(4):
        cx, cy = 2.0 * math.cos(TAU * q / 4), 2.0 * math.sin(TAU * q / 4)
        for k in range(6):
            a = TAU * k / 6
            parts.append(spring((cx + 0.95 * math.cos(a), cy + 0.95 * math.sin(a)), 5, 0.36, ("blue", "teal")[k % 2], f"หน่วย {q + 1} เกลียวที่ {k + 1}", 5, 0.15))
        f = Frame("brass", f"หน่วย {q + 1}")
        for z in (2.7, -2.7):
            f.disc((cx * U, cy * U, z * U), (0, 0, 1), 1.0 * U, 0.3 * U, 0.42 * U, 14)
        parts.append(f.done())
    return [collar(3.6, 2.5, "steel_light", 12), collar(3.6, -2.5, "steel_light", 12), *parts]


def channel():
    """ช่องโพแทสเซียม สี่หน่วยล้อมรู ตัวกรองขั้นบันได ม่านเกียร์เปิดปิดด้านใน"""
    parts = bundle(4, 1.35, 5, ("violet",), "ในช่อง", 1, 0.4) + bundle(8, 3.0, 5.2, ("blue", "teal"), "รับแรงดันไฟฟ้า", 5)
    f = Frame("ochre", "ตัวกรอง")
    for k in range(4):
        f.disc((0, 0, (2.4 - 0.5 * k) * U), (0, 0, 1), 0.75 * U, 0.2 * U, 0.3 * U, 12)
    g = Frame("rose", "ประตู")
    for k in range(4):
        a = TAU * k / 4
        g.box((0.4 * U * math.cos(a), 0.4 * U * math.sin(a), -2.7 * U), (1.7 * U * math.cos(a), 1.7 * U * math.sin(a), -3.2 * U), 0.9 * U, 0.26 * U)
    t = Train(0.4 * U, 0.35 * U)
    i = t.add(0, 0, 0, 38, 0.6, 0, "brass")
    t.wheels, t.parts = t.wheels, t.parts
    for k in range(4):
        t.mesh(i, TAU * k / 4 + 0.4, 9, "copper")
    t.parts[0].hide_render = False
    rim = tag(moved(ring_gear(2.55 * U, 34, 2.1 * U, 0.35 * U, "brass", bevel=False), (0, 0, -3.6 * U)), 0, 0, 0.6)
    return [collar(3.7, 2.5), collar(3.7, -2.5), f.done(), g.done(), rim, *[moved(p, (0, 0, -3.6 * U)) for p in t.parts[1:]], *([bpy.data.objects.remove(t.parts[0])] and []), *parts]


def pump():
    """ปั๊มโซเดียมโพแทสเซียม หัวสามกลีบด้านในเซลล์หมุนโยกด้วย ATP ส่งโซเดียมออกสาม รับโพแทสเซียมเข้าสอง"""
    parts = bundle(10, 2.2, 5, ("ochre", "teal", "blue"), "")
    st, br = Frame("steel_light", "ปั๊ม"), Frame("brass", "ปั๊ม")
    for k, (mat, name, x, y) in enumerate((("rose", "โดเมนจับ ATP", -2.0, 1.4), ("violet", "โดเมนรับฟอสเฟต", 2.0, 1.4), ("green", "โดเมนโยก", 0, -2.2))):
        ob = ball("dom", 1.9 * U, (x * U, y * U, -6.6 * U), mat, 3, (1, 0.9, 1.15))
        parts.append(piece(ob, name, mat))
        st.box((x * U, y * U, -4.9 * U), (x * 0.5 * U, y * 0.5 * U, -2.6 * U), 0.8 * U, 0.8 * U)
        br.disc((x * U, y * U, -6.6 * U), (x or 0.01, y, 0), 2.0 * U, 0.35 * U, 1.7 * U, 20)
    st.path([Vector((1, 0.6, 2.8)) * U, Vector((1.8, 1.1, 4.4)) * U, Vector((0.6, 1.6, 6.2)) * U], 2.2 * U, 1.2 * U)
    t = Train(0.45 * U, 0.4 * U)
    i = t.add(0, 0, 0, 20, 1.2, 0, "brass")
    for k in range(3):
        t.mesh(i, TAU * k / 3 + 0.6, 10, ("copper", "steel_light", "copper")[k])
    ions = [piece(ball("na", 0.42 * U, (0.9 * (k - 1) * U, 0, (0.8 - 1.2 * k) * U), "violet", 2), f"โซเดียมตัวที่ {k + 1}", "violet") for k in range(3)] + [piece(ball("k", 0.5 * U, ((k * 1.2 - 0.6) * U, 0.9 * U, 3.6 * U), "teal", 2), f"โพแทสเซียมตัวที่ {k + 1}", "teal") for k in range(2)]
    return [collar(2.9, 2.5), collar(2.9, -2.5), st.done(), br.done(), *[moved(p, (0, 0, -3.6 * U)) for p in t.parts], *ions, *parts]


def gpcr():
    """จีพีซีอาร์ เสาเจ็ดเกลียว รับสัญญาณข้างนอก ส่งแรงบิดไปโปรตีนจีสามหน่วยข้างใน"""
    parts = bundle(7, 1.5, 5.4, ("blue", "teal", "violet"), "")
    st = Frame("steel_light", "จีพีซีอาร์")
    for k in range(3):
        a = TAU * k / 3
        st.path([Vector((1.5 * math.cos(a), 1.5 * math.sin(a), 2.8)) * U, Vector((2.0 * math.cos(a + 0.4), 2.0 * math.sin(a + 0.4), 4.0)) * U, Vector((1.5 * math.cos(a + 0.9), 1.5 * math.sin(a + 0.9), 2.8)) * U], 0.5 * U, 0.35 * U)
    parts.append(piece(ball("sig", 0.6 * U, (0, 0, 2.7 * U), "arc_warm", 2), "ฮอร์โมนที่จับอยู่", "arc_warm"))
    t = Train(0.55 * U, 1.1 * U)
    i = t.add(0, 0, 0, 24, 0.8, 0, "rose")
    j = t.mesh(i, 0.4, 22, "ochre")
    t.mesh(j, 1.9, 10, "green")
    for ob, name in zip(t.parts, ("หน่วยแอลฟา", "หน่วยเบตา", "หน่วยแกมมา")):
        piece(ob, f"โปรตีนจี {name}", "")
    st.box((0, 0, -2.6 * U), (0, 0, -4.2 * U), 0.9 * U, 0.9 * U)
    return [collar(2.1, 2.5), collar(2.1, -2.5), st.done(), *[moved(p, (0, 0, -4.8 * U)) for p in t.parts], *parts]


def insulin_receptor():
    """ตัวรับอินซูลิน คู่แฝดเชื่อมกัน หัวรูปตัววีอยู่ข้างนอก เอนไซม์คู่อยู่ข้างใน"""
    st, br, parts = Frame("steel_light", "ตัวรับ"), Frame("brass", "ตัวรับ"), []
    for s in (-1, 1):
        parts.append(spring((1.3 * s, 0), 5.2, 0.55, "teal", f"เกลียวทะลุเยื่อ {'ซ้าย' if s < 0 else 'ขวา'}"))
        spots = [Vector((1.3 * s, 0, 3.6)), Vector((1.6 * s, 0, 6)), Vector((2.6 * s, 0, 8.4)), Vector((4.4 * s, 0, 10.2)), Vector((3.4 * s, 0, 12.6)), Vector((1.4 * s, 0, 13.4))]
        for k, p in enumerate(spots):
            parts.append(piece(ball("dom", 1.25 * U, p * U, ("blue", "violet", "rose", "ochre", "green", "teal")[k], 2, (1, 0.85, 0.9)), f"โดเมน {k + 1} {'ซ้าย' if s < 0 else 'ขวา'}", ""))
            br.disc(p * U, (spots[min(k + 1, 5)] - spots[max(k - 1, 0)]), 1.32 * U, 0.22 * U, 1.1 * U, 16)
        st.path([p * U for p in spots], 0.5 * U, 0.5 * U)
        g = tiny(2.1 * U, 18, 1.5 * U, "copper", (1.9 * s * U, 0, -5.2 * U), 0 if s > 0 else math.pi / 18, 5, True)
        parts.append(piece(tag(g, 1.9 * s * U, 0, 0.9 * s), f"ไทโรซีนไคเนส {'ซ้าย' if s < 0 else 'ขวา'}", "copper"))
        st.box((1.3 * s * U, 0, -2.6 * U), (1.9 * s * U, 0, -4.6 * U), 0.6 * U, 0.6 * U)
    parts.append(piece(ball("ins", 0.95 * U, (0, 0, 14.6 * U), "arc_warm", 3), "อินซูลิน", "arc_warm"))
    return [collar(2.2, 2.5, "brass", 12), collar(2.2, -2.5, "brass", 12), st.done(), br.done(), *parts]


def ldl_receptor():
    """ตัวรับแอลดีแอล แขนยาวเจ็ดข้อปลายเป็นมือจับอนุภาคไขมัน"""
    st, br, parts = Frame("steel_light", "แขน"), Frame("brass", "แขน"), [spring((0, 0), 5.2, 0.6, "teal", "เกลียวทะลุเยื่อ")]
    pts = [Vector((1.4 * math.sin(k * 0.55), 0.4 * k * 0.3, 3 + 1.75 * k)) for k in range(9)]
    for k, (a, b) in enumerate(zip(pts, pts[1:])):
        st.girder(a * U, b * U, 0.75 * U, 3)
        br.disc(b * U, (0, 1, 0), 0.55 * U, 0.7 * U, 0.18 * U, 12)
        parts.append(piece(ball("rep", 0.5 * U, (a + b) / 2 * U, ("rose", "ochre", "violet")[k % 3], 2), f"ข้อจับที่ {k + 1}", ""))
    for s in (-1, 0, 1):
        st.path([pts[-1] * U, (pts[-1] + Vector((1.2 * s, 0.9 * (1 - abs(s)), 1.1))) * U, (pts[-1] + Vector((0.8 * s, 0.6 * (1 - abs(s)), 2.2))) * U], 0.3 * U, 0.3 * U)
    st.path([Vector((0, 0, -2.6)) * U, Vector((0.8, 0, -4)) * U, Vector((0.2, 0, -5.4)) * U], 0.4 * U, 0.4 * U)
    return [collar(0.9, 2.5, "brass", 8), collar(0.9, -2.5, "brass", 8), st.done(), br.done(), *parts]


def integrin():
    """อินทีกริน สมอยึดเส้นใยนอกเซลล์กับไมโครฟิลาเมนต์ข้างใน ขาสองข้างหัวรวมกัน"""
    st, br, parts = Frame("steel_light", "สมอ"), Frame("brass", "สมอ"), []
    for s, mat in ((-1, "violet"), (1, "orange")):
        name = "แอลฟา" if s < 0 else "เบตา"
        parts.append(spring((1.6 * s, 0), 5.4, 0.55, mat, f"เกลียวทะลุเยื่อหน่วย{name}"))
        st.girder(Vector((1.6 * s, 0, 2.8)) * U, Vector((2.6 * s, 0, 9)) * U, 1.0 * U, 5)
        st.girder(Vector((2.6 * s, 0, 9)) * U, Vector((1.0 * s, 0, 15)) * U, 1.0 * U, 5)
        br.disc(Vector((2.6 * s, 0, 9)) * U, (0, 1, 0), 0.9 * U, 1.3 * U, 0.3 * U, 14)
        parts.append(piece(ball("head", 1.9 * U, Vector((1.3 * s, 0, 16.2)) * U, mat, 3, (0.8, 1, 0.9)), f"หัวจับหน่วย{name}", mat))
        st.path([Vector((1.6 * s, 0, -2.8)) * U, Vector((1.2 * s, 0, -5)) * U], 0.6 * U, 0.6 * U)
    for k in range(5):
        parts.append(piece(tag(tiny(1.3 * U, 12, 0.8 * U, ("teal", "copper")[k % 2], (0, 0, (-5.6 - 1.0 * k) * U), 0, 0, True), 0, 0, 0.5 * (-1) ** k), f"ทาลินท่อนที่ {k + 1}", ""))
    return [collar(2.4, 2.5), collar(2.4, -2.5), st.done(), br.done(), *parts]


def glycan():
    """ไกลโคเคลิกซ์ กิ่งน้ำตาลบนไกลโคโปรตีน"""
    st, parts = Frame("steel_light", "กิ่ง"), [spring((0, 0), 5.2, 0.5, "blue", "เกลียวทะลุเยื่อ")]
    rnd, tips, n = random.Random(8), [(Vector((0, 0, 2.6)), Vector((0, 0, 1)), 0)], 0
    while tips and n < 46:
        p, d, depth = tips.pop(0)
        q = p + d * 0.95
        st.box(p * U, q * U, 0.2 * U, 0.2 * U)
        n += 1
        f = Frame(("teal", "ochre", "rose", "green", "violet")[(depth + n) % 5], "")
        f.disc(q * U, d, 0.42 * U, 0.3 * U, 0.12 * U, 6)
        parts.append(piece(f.done(), f"น้ำตาลตัวที่ {n}", ""))
        if depth < 9:
            for _ in range(2 if depth in (3, 5, 7) else 1):
                e = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(0.2, 1.4))).normalized()
                tips.append((q, (d * 0.8 + e * 0.8).normalized(), depth + 1))
    return [collar(0.8, 2.5, "brass", 8), collar(0.8, -2.5, "brass", 8), st.done(), *parts]


SURFACE = (("Glut", glut, 0.17), ("Aquaporin", aquaporin, 0.1), ("IonChannel", channel, 0.12), ("SodiumPump", pump, 0.16), ("Gpcr", gpcr, 0.12), ("InsulinReceptor", insulin_receptor, 0.06), ("LdlReceptor", ldl_receptor, 0.08), ("Integrin", integrin, 0.07), ("Glycan", glycan, 0.12))


# ชิ้นต่อไปนี้ขนาดจริง
def triskelion_cage(r, cut=None):
    """กรงแคลทริน ตาข่ายหกเหลี่ยมสลับห้าเหลี่ยม ทุกปมเป็นขาสามแฉก"""
    pts, _, faces = geodesic(r, 2)
    centre = {i: sum(f, Vector()).normalized() * r for i, f in enumerate(faces)}
    st, br = Frame("steel_light", "แคลทริน"), Frame("brass", "ปมแคลทริน")
    key = lambda p: tuple(round(v, 5) for v in p)  # noqa: E731
    share = {}
    for i, f in enumerate(faces):
        for k in range(3):
            share.setdefault(frozenset((key(f[k]), key(f[(k + 1) % 3]))), []).append(i)
    keep = lambda p: cut is None or p.z < cut  # noqa: E731
    for pair in share.values():
        a, b = centre[pair[0]], centre[pair[1]]
        if keep(a) and keep(b):
            st.path([a, (a + b).normalized() * r * 1.03, b], 1.6 * U, 1.2 * U, [a, b])
    for c in centre.values():
        if keep(c):
            br.disc(c * 1.01, c, 2.2 * U, 1.4 * U, 0.7 * U, 9).ring(c * 1.02, c, 1.5 * U, 3, 0.4 * U)
    return [st.done(), br.done()]


VES = 50 * U  # รัศมีถุง


def beads(points, mat="lipid", r=1.55, inside=None):
    """ลูกไขมันบนผิวโค้งของถุง ขนาดเท่าลูกไขมันที่ขยายแล้วบนเยื่อ"""
    bm = bmesh.new()
    lay = bm.verts.layers.float.new("_PART")
    for p, d in points:
        g = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r * U)
        serial = register("ลูกไขมันของถุง", mat)
        for v in g["verts"]:
            v.co += p
            v[lay] = serial
    ob = common.bpy.data.meshes.new("beads")
    bm.to_mesh(ob)
    bm.free()
    o = bpy.data.objects.new("beads", ob)
    bpy.context.scene.collection.objects.link(o)
    ob.materials.append(plain(mat))
    ob.polygons.foreach_set("use_smooth", [True] * len(ob.polygons))
    return o


def sphere_points(n, r, keep):
    for i in range(n):
        z = 1 - 2 * (i + 0.5) / n
        a, q = i * 2.399963229728653, math.sqrt(1 - z * z)
        d = Vector((q * math.cos(a), q * math.sin(a), z))
        if keep(d):
            yield d * r, d


def cargo_ldl(z, n, r, seed):
    """อนุภาคแอลดีแอลที่ถูกจับมาในถุง"""
    rnd, parts = random.Random(seed), []
    for k in range(n):
        d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1) - 0.4)).normalized()
        p = Vector((0, 0, z)) + d * r
        parts.append(piece(ball("ldl", 11 * U, p, "ochre", 2), f"แอลดีแอลตัวที่ {k + 1}", "ochre"))
        f = Frame("copper", "คาดแอลดีแอล")
        f.disc(p, d.orthogonal(), 11.6 * U, 1.6 * U, 10.4 * U, 16)
        parts.append(f.done())
    return parts


def pit(depth):
    """หลุมที่กำลังรับของเข้า depth 0 คือแอ่งตื้น 1 คือคอกิ่วเกือบขาด ขอบหลุมอยู่ที่ z ศูนย์ ตัวหลุมจมลงไปในเซลล์"""
    # มุมเปิดของถุง ยิ่งลึกยิ่งแคบ
    open_ = math.cos(math.radians(100 - 78 * depth))
    z0 = -VES * open_
    r = VES
    pts = [(p + Vector((0, 0, z0)), d) for p, d in sphere_points(760, r, lambda d: d.z < open_)]
    parts = [beads(pts)]
    shell = triskelion_cage(r + 7 * U, open_ * (r + 7 * U) - 4 * U)
    for ob in shell:
        ob.data.transform(Matrix.Translation((0, 0, z0)))
    neck = math.sqrt(max(0.0, 1 - open_ * open_)) * r
    f, br = Frame("brass", "ขอบหลุม"), Frame("copper", "ไดนามิน")
    f.disc((0, 0, 0), (0, 0, 1), neck + 5 * U, 2.4 * U, neck + 1.5 * U, 40).ring((0, 0, 1.2 * U), (0, 0, 1), neck + 3.2 * U, 24, 0.9 * U)
    if depth > 0.6:
        # ไดนามิน วงรัดคอถุงบิดตัดให้ขาด
        for k in range(4):
            parts.append(piece(tag(moved(ring_gear(neck + 9 * U, 30, neck + 3 * U, 3 * U, "copper", bevel=False), (0, 0, (-5 - 4.4 * k) * U)), 0, 0, 0.7 * (-1) ** k), f"ไดนามินวงที่ {k + 1}", "copper"))
    return [f.done(), *shell, *parts, *cargo_ldl(z0, 2 + round(5 * depth), VES * 0.62, 3)] + ([br.done()] if br.marks else [])


def coated_vesicle():
    pts = list(sphere_points(760, VES, lambda d: True))
    return [beads(pts), *triskelion_cage(VES + 7 * U), *cargo_ldl(0, 7, VES * 0.6, 5)]


def bag_low(r, mat):
    return ball("low", r, mat=mat, detail=2)


ACTIN = 0.5  # ความยาวท่อนที่ปั้น 125 นาโนเมตร


def actin():
    """ไมโครฟิลาเมนต์ แอกทินก้อนละสองพู เรียงสองสายไขว้กัน กว้าง 7 นาโนเมตร วนครบทุก 72 นาโนเมตร"""
    parts, n = [], 46
    for i in range(n):
        a = i * math.radians(166.7)
        z = ACTIN * (i + 0.5) / n
        c = Vector((1.75 * U * math.cos(a), 1.75 * U * math.sin(a), z))
        o = Vector((math.cos(a), math.sin(a), 0))
        f, g = Frame("rose" if i % 2 else "orange", ""), Frame("brass", "")
        f.box(c - Vector((0, 0, 2.5 * U)) + o * 0.4 * U, c + Vector((0, 0, 0.1 * U)) + o * 0.9 * U, 3.0 * U, 2.6 * U, o)
        f.held = True
        f.box(c + Vector((0, 0, 0.1 * U)), c + Vector((0, 0, 2.5 * U)), 2.5 * U, 2.2 * U, o)
        g.bolt(c + o * 2.0 * U, o, 0.55 * U)
        parts.append(piece(join("g", [f.done(), g.done()]), f"แอกทินตัวที่ {i + 1}", "rose"))
    return parts


def actin_mid():
    n, parts = 24, []
    for s in (0, math.pi):
        parts.append(tube("strand", [(1.7 * U * math.cos(TAU * 1.736 * i / n + s), 1.7 * U * math.sin(TAU * 1.736 * i / n + s), ACTIN * i / n) for i in range(n + 1)], 2.0 * U, "rose" if s else "orange", 5, radii=[1.08 if i % 2 else 0.86 for i in range(n + 1)]))
    return parts


def rope():
    """อินเตอร์มีเดียตฟิลาเมนต์ เชือกเหล็กกว้าง 10 นาโนเมตร โปรโตฟิลาเมนต์แปดเส้นฟั่นกัน แต่ละเส้นฟั่นจากสี่"""
    parts, n = [], 56
    for k in range(8):
        for q in range(4):
            pts = []
            for i in range(n + 1):
                a = TAU * k / 8 + TAU * 1.3 * i / n
                b = TAU * q / 4 + TAU * 5 * i / n
                rr = 3.7 + 0.75 * math.cos(b)
                pts.append((rr * U * math.cos(a) - 0.75 * U * math.sin(b) * math.sin(a), rr * U * math.sin(a) + 0.75 * U * math.sin(b) * math.cos(a), ACTIN * i / n))
            parts.append(piece(tube("wire", pts, 0.62 * U, ("ochre", "teal", "ochre", "steel")[q], 4), f"โปรโตฟิลาเมนต์ {k + 1} เส้นย่อยที่ {q + 1}", ""))
    f = Frame("brass", "ปลอกเชือก")
    f.disc((0, 0, ACTIN * 0.5), (0, 0, 1), 6.4 * U, 5 * U, 5.0 * U, 20).ring((0, 0, ACTIN * 0.5 + 2.5 * U), (0, 0, 1), 5.7 * U, 8, 0.5 * U)
    return [f.done(), *parts]


def rope_mid():
    n = 14
    return [tube("wire", [(3.6 * U * math.cos(TAU * k / 8 + TAU * 1.3 * i / n), 3.6 * U * math.sin(TAU * k / 8 + TAU * 1.3 * i / n), ACTIN * i / n) for i in range(n + 1)], 1.5 * U, "ochre" if k % 2 else "teal", 4) for k in range(8)]


def actinin():
    """แอลฟาแอกทินิน คานยึดไมโครฟิลาเมนต์สองเส้นให้ขนานกัน ยาว 35 นาโนเมตร ตามแกน x"""
    f, br, tl = Frame("steel_light", "ตัวยึดแอกทิน"), Frame("brass", "ตัวยึดแอกทิน"), Frame("teal", "ตัวยึดแอกทิน")
    f.girder((-14 * U, 0, 0), (14 * U, 0, 0), 3 * U, 8)
    for s in (-1, 1):
        for k in (-1, 1):
            tl.path([Vector((14 * s, 0, 0)) * U, Vector((17 * s, 3.4 * k, 0)) * U, Vector((20 * s, 2.6 * k, 0)) * U], 3.4 * U, 1.2 * U)
        br.disc(Vector((14 * s, 0, 0)) * U, (0, 0, 1), 2.2 * U, 4 * U, 0.8 * U, 12)
    return [f.done(), br.done(), tl.done()]


def myosin():
    """ไมโอซิน 2 แท่งสองหัวยาว 300 นาโนเมตร หัวกลข้างละสิบสี่หัวแกว่งดึงแอกทิน แกนตาม z"""
    st, br, parts = Frame("steel_light", "แท่งไมโอซิน"), Frame("brass", "แท่งไมโอซิน"), []
    for k in range(7):
        a = TAU * k / 7
        st.box(Vector((-120, 3.6 * math.cos(a), 3.6 * math.sin(a))) * U, Vector((120, 3.6 * math.cos(a), 3.6 * math.sin(a))) * U, 2.6 * U, 2.6 * U)
    for x in range(-110, 111, 22):
        br.disc(Vector((x, 0, 0)) * U, (1, 0, 0), 6.4 * U, 2.6 * U, 5 * U, 16)
    for s in (-1, 1):
        for k in range(14):
            x, a = s * (62 + 5.4 * k), 0 if k % 2 else math.pi
            # หัวแกว่งรอบแกน z ที่โคนแขน
            px, py = x * U, 5.5 * U * math.cos(a)
            f, g = Frame("rose", ""), Frame("copper", "")
            tip = Vector((x + 4 * s, 15 * math.cos(a), 0)) * U
            f.box((px, py, 0), tip, 2.2 * U, 2.2 * U)
            f.held = True
            f.box(tip, tip + Vector((3 * s, 4.5 * math.cos(a), 0)) * U, 5 * U, 4.4 * U)
            g.disc((px, py, 0), (0, 0, 1), 2 * U, 4.4 * U, 0.6 * U, 10)
            ob = piece(join("head", [f.done(), g.done()]), f"หัวไมโอซิน {'ขวา' if s > 0 else 'ซ้าย'} {k + 1}", "rose")
            parts.append(swing(ob, py, px, 1.9, 0.42, k * 0.9))
    # หมุนแกน x เป็น z และ y เป็น x ให้หัวแกว่งในระนาบเดียวกับที่การ์ดจอคิด
    turn = Matrix(((0, 1, 0, 0), (0, 0, 1, 0), (1, 0, 0, 0), (0, 0, 0, 1)))
    out = [st.done(), br.done(), *parts]
    for ob in out:
        ob.data.transform(turn)
    return out


def desmosome():
    """เดสโมโซม แผ่นยึดปลายอินเตอร์มีเดียตฟิลาเมนต์กับเยื่อ แกน z ชี้ออก"""
    st, br, parts = Frame("steel", "แผ่นยึด"), Frame("brass", "แผ่นยึด"), []
    st.disc((0, 0, -0.03), (0, 0, 1), 0.36, 0.05, 0, 28)
    for q in range(3):
        br.ring((0, 0, -0.005), (0, 0, 1), 0.1 + 0.1 * q, 8 + 6 * q, 0.014)
    for k in range(18):
        a, q = k * 2.4, 0.075 * math.sqrt(k)
        p = Vector((q * math.cos(a), q * math.sin(a), 0))
        parts.append(piece(tube("cad", [p, p + Vector((0.01, 0, 0.06)), p + Vector((-0.01, 0, 0.12)), p + Vector((0, 0.01, 0.19))], 0.012, "violet", 6), f"แคดเฮอรินที่ {k + 1}", "violet"))
    for k in range(6):
        a = TAU * k / 6
        st.path([Vector((0.3 * math.cos(a), 0.3 * math.sin(a), -0.05)), Vector((0.34 * math.cos(a), 0.34 * math.sin(a), -0.16)), Vector((0.2 * math.cos(a), 0.2 * math.sin(a), -0.16))], 0.05, 0.03)
    return [st.done(), br.done(), *parts]


VILLUS = 4.0  # สูง 1 ไมโครเมตร


def microvillus():
    """ไมโครวิลลัส นิ้วยื่นนอกเซลล์สูง 1 ไมโครเมตร กว้าง 100 นาโนเมตร แกนเป็นมัดไมโครฟิลาเมนต์ 19 เส้น"""
    r, parts, br, st = 0.2, [], Frame("brass", "วงยึดแกน"), Frame("steel_light", "แขนยึดเยื่อ")
    for q, n in ((0, 1), (0.055, 6), (0.108, 12)):
        for k in range(n):
            a = TAU * k / max(1, n)
            parts.append(piece(tube("strand", [(q * math.cos(a), q * math.sin(a), -0.5 + 4.3 * i / 40) for i in range(41)], 3.4 * U, "rose" if (k + n) % 2 else "orange", 5, radii=[1.1 if i % 2 else 0.86 for i in range(41)]), f"ไมโครฟิลาเมนต์ที่ {len(parts) + 1}", "rose"))
    for i in range(20):
        z = 0.05 + 0.185 * i
        br.disc((0, 0, z), (0, 0, 1), 0.13, 0.02, 0.118, 18)
        for k in range(6):
            a = TAU * k / 6 + i * 0.5
            st.box((0.13 * math.cos(a), 0.13 * math.sin(a), z), (r * 0.98 * math.cos(a), r * 0.98 * math.sin(a), z + 0.05), 0.014, 0.014)
    pts = []
    rows = 58
    for i in range(rows):
        z = VILLUS - 0.2 - (VILLUS - 0.2) * i / rows
        for k in range(20):
            a = TAU * (k + 0.5 * (i % 2)) / 20
            d = Vector((math.cos(a), math.sin(a), 0))
            pts.append((d * r + Vector((0, 0, z)), d))
    pts += [(p + Vector((0, 0, VILLUS - 0.2)), d) for p, d in sphere_points(190, r, lambda d: d.z > 0)]
    # เปิดผิวครึ่งด้านให้เห็นแกน
    return [beads([q for q in pts if q[1].y > -0.35 or q[0].z > VILLUS - 0.7], r=3.4), br.done(), st.done(), *parts]


def microvillus_low():
    bm = bmesh.new()
    prof = [(0.2, 0), (0.2, VILLUS - 0.2), (0.14, VILLUS - 0.06), (0.0, VILLUS)]
    bm.free()
    return lathe("low", prof, "lipid", 9)


COLLAGEN = 2.0


def collagen():
    """เส้นใยคอลลาเจนนอกเซลล์ กว้าง 60 นาโนเมตร ลายขวางทุก 67 นาโนเมตร ฟั่นจากเกลียวสามสาย"""
    parts, n, r = [], 40, 0.085
    for k in range(9):
        parts.append(piece(tube("wire", [(r * math.cos(TAU * k / 9 + 1.1 * i / n), r * math.sin(TAU * k / 9 + 1.1 * i / n), COLLAGEN * i / n) for i in range(n + 1)], 0.034, ("enamel", "steel_light", "ochre")[k % 3], 6), f"ไมโครไฟบริลที่ {k + 1}", ""))
    f, br = Frame("copper", "ลายขวาง"), Frame("brass", "ลายขวาง")
    for i in range(7):
        z = 0.134 + 0.268 * i
        f.disc((0, 0, z), (0, 0, 1), 0.128, 0.07, 0.11, 20)
        br.ring((0, 0, z + 0.035), (0, 0, 1), 0.12, 10, 0.008)
    return [f.done(), br.done(), *parts]


def ldl():
    """แอลดีแอล อนุภาคไขมัน 22 นาโนเมตร ผิวเป็นหัวไขมัน มีโปรตีนอะโปบีคาดรอบ ในใจกลางเป็นคอเลสเตอรอล"""
    parts = [piece(ball("core", 8.6 * U, mat="ochre", detail=3), "แกนไขมันกับคอเลสเตอรอล", "ochre"), beads(list(sphere_points(210, 10 * U, lambda d: not (d.y < -0.55))), r=1.3)]
    f, br = Frame("copper", "อะโปบี"), Frame("brass", "อะโปบี")
    f.path([Vector((11.4 * math.cos(t) * math.cos(0.6 * math.sin(2 * t)), 11.4 * math.sin(t) * math.cos(0.6 * math.sin(2 * t)), 11.4 * math.sin(0.6 * math.sin(2 * t)))) * U for t in [TAU * i / 40 for i in range(40)]], 2.4 * U, 1.3 * U, None, True)
    for i in range(12):
        t = TAU * i / 12
        d = Vector((math.cos(t) * math.cos(0.6 * math.sin(2 * t)), math.sin(t) * math.cos(0.6 * math.sin(2 * t)), math.sin(0.6 * math.sin(2 * t))))
        br.bolt(d * 12 * U, d, 0.8 * U)
    return [f.done(), br.done(), *parts]


def albumin():
    """อัลบูมินในพลาสมา รูปหัวใจสามพู ช่องขนกรดไขมัน"""
    st, parts = Frame("steel_light", "อัลบูมิน"), []
    for k, (x, z, mat) in enumerate(((0, 1.6, "blue"), (-2.1, -1.0, "teal"), (2.1, -1.0, "violet"))):
        c = Vector((x, 0, z))
        parts.append(piece(tag(tiny(1.7 * U, 14, 2.2 * U, mat, (x * U, 0, z * U), 0, 5, True), x * U, 0, 0.3 * (-1) ** k), f"พูที่ {k + 1}", mat))
        for q in range(5):
            a = TAU * q / 5
            st.box((c + Vector((1.5 * math.cos(a), 1.5 * math.sin(a), -1.4))) * U, (c + Vector((1.2 * math.cos(a + 0.5), 1.2 * math.sin(a + 0.5), 1.4))) * U, 0.5 * U, 0.5 * U)
    st.path([Vector((-2, 0, -1)) * U, Vector((0, 0.6, 1.6)) * U, Vector((2, 0, -1)) * U], 0.7 * U, 0.7 * U)
    return [st.done(), *parts]


def build_rim():
    KINDS.add("Phospholipid", lipid_atoms())
    # หนึ่งชิ้นคือไขมันสองตัวหันหางชนกัน ปูทั้งสองชั้นพร้อมกัน
    for name, detail in (("LipidPair", 2), ("LipidPairLow", 1)):
        under = lipid(detail)
        under.data.transform(Matrix.Rotation(math.pi, 4, "X"))
        KINDS.add(name, join(name, [lipid(detail), under]))
    for name, make, _ in SURFACE:
        ob = KINDS.add(name, join(name, make()))
        # โปรตีนบนเยื่อไม่มีตัวไหนใหญ่กว่า 40 นาโนเมตร เกินนี้คือลืมคูณหน่วย
        if max(ob.dimensions) > 40 * U:
            raise ValueError(f"{name} กว้าง {max(ob.dimensions) / U:.0f} นาโนเมตร ใหญ่เกินจริง")
    for k, d in enumerate((0.12, 0.62, 1.0)):
        KINDS.add(f"Pit{k + 1}", join(f"Pit{k + 1}", pit(d)), 6, "PitLow", 26)
    KINDS.add("PitLow", moved(bag_low(0.22, "steel_light"), (0, 0, -0.1)))
    KINDS.add("CoatedVesicle", join("CoatedVesicle", coated_vesicle()), 6, "CoatedLow", 26)
    KINDS.add("CoatedLow", bag_low(0.24, "steel_light"))
    KINDS.add("Actin", join("Actin", actin()), 1.6, "ActinMid", 5)
    KINDS.add("ActinMid", join("ActinMid", actin_mid()), 5, "ActinLow", 26)
    low = Frame("rose")
    low.disc((0, 0, ACTIN / 2), (0, 0, 1), 3.2 * U, ACTIN, 0, 5)
    KINDS.add("ActinLow", low.done())
    KINDS.add("Rope", join("Rope", rope()), 1.6, "RopeMid", 5)
    KINDS.add("RopeMid", join("RopeMid", rope_mid()), 5, "RopeLow", 30)
    low = Frame("ochre")
    low.disc((0, 0, ACTIN / 2), (0, 0, 1), 4.8 * U, ACTIN, 0, 6)
    KINDS.add("RopeLow", low.done())
    KINDS.add("Actinin", join("Actinin", actinin()), 4)
    KINDS.add("Myosin", join("Myosin", myosin()), 7)
    KINDS.add("Desmosome", join("Desmosome", desmosome()), 16)
    KINDS.add("Microvillus", join("Microvillus", microvillus()), 7, "MicrovillusLow", 60)
    KINDS.add("MicrovillusLow", microvillus_low())
    KINDS.add("Collagen", join("Collagen", collagen()), 8, "CollagenLow", 50)
    low = Frame("enamel")
    low.disc((0, 0, COLLAGEN / 2), (0, 0, 1), 0.115, COLLAGEN, 0, 8)
    KINDS.add("CollagenLow", low.done())
    KINDS.add("Ldl", join("Ldl", ldl()), 3, "LdlLow", 12)
    KINDS.add("LdlLow", ball("low", 11 * U, mat="ochre", detail=1))
    KINDS.add("Albumin", join("Albumin", albumin()), 3, "AlbuminLow", 10)
    KINDS.add("AlbuminLow", ball("low", 3.4 * U, mat="blue", detail=1))

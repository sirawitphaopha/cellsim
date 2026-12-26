"""โครงค้ำใต้เยื่อหุ้มเซลล์ ตาข่ายสเปกทรินสามเหลี่ยม ข้อต่อแอกทินสั้น แองไครินยึดกับโปรตีนบนเยื่อ
ใต้ลงไปเป็นตาข่ายไมโครฟิลาเมนต์ มีเอซรินเป็นเสายึดกับเยื่อ
ปั้นขนาดจริง วางขยายสี่เท่าเท่ากับไขมันและโปรตีนบนเยื่อ แกน z ของข้อต่อกับเสาชี้ออกนอกเซลล์"""
from mathutils.kdtree import KDTree

from dive_kit import *  # noqa: F403
import dive_rim as rim

U = NM
BIG = 4.0
EDGE = 80.0  # สเปกทรินหนึ่งคู่ยาว 80 นาโนเมตรตอนหดอยู่ในตาข่าย
DEPTH = 0.27  # ตาข่ายอยู่ใต้เยื่อเท่านี้ ขยายแล้ว
POST = 15.0  # ความยาวเสาแองไคริน


def spectrin():
    """สเปกทริน สองสายไขว้กัน สายละสิบเก้าท่อน แต่ละท่อนเป็นโช้กสปริง จึงยืดหดรับแรงได้ ตามแกน z"""
    parts, n = [], 19
    for s in range(2):
        def at(t, s=s):
            wave = math.sin(TAU * 3 * t) * 3.0 * math.sin(math.pi * t) ** 0.5
            a = TAU * 2.5 * t + math.pi * s
            return Vector((wave + 1.5 * math.cos(a), 1.5 * math.sin(a), EDGE * t)) * U
        for k in range(n):
            a, b = at((k + 0.08) / n), at((k + 0.92) / n)
            d = (b - a).normalized()
            u = d.orthogonal().normalized()
            v = d.cross(u)
            coil = tube("coil", [a.lerp(b, i / 14) + (u * math.cos(TAU * 2.5 * i / 14) + v * math.sin(TAU * 2.5 * i / 14)) * 0.95 * U for i in range(15)], 0.26 * U, "violet" if s else "teal", 4)
            f, g = Frame("steel_light", ""), Frame("brass", "")
            f.disc((a + b) / 2, d, 0.55 * U, (b - a).length, 0, 6)
            g.disc(b, d, 1.2 * U, 0.6 * U, 0, 8)
            parts.append(piece(join("rep", [coil, f.done(), g.done()]), f"สเปกทริน{'เบตา' if s else 'แอลฟา'} ท่อนที่ {k + 1}", "violet" if s else "teal"))
    f = Frame("brass", "กลางสาย")
    f.disc((0, 0, EDGE / 2 * U), (0, 0, 1), 3.4 * U, 3 * U, 2.6 * U, 14).ring((0, 0, (EDGE / 2 + 1.5) * U), (0, 0, 1), 3.0 * U, 6, 0.35 * U)
    return [f.done(), *parts]


def spectrin_mid():
    out = []
    for s in range(2):
        pts = []
        for i in range(39):
            t = i / 38
            a = TAU * 2.5 * t + math.pi * s
            pts.append(((math.sin(TAU * 3 * t) * 3.0 * math.sin(math.pi * t) ** 0.5 + 1.5 * math.cos(a)) * U, 1.5 * math.sin(a) * U, EDGE * t * U))
        out.append(tube("wire", pts, 1.15 * U, "violet" if s else "teal", 5, radii=[1.1 if i % 2 else 0.6 for i in range(39)]))
    return out


def spectrin_low():
    f = Frame("violet")
    f.path([(math.sin(TAU * 3 * i / 8) * 2.4 * U, 0, EDGE * i / 8 * U) for i in range(9)], 3.4 * U, 3.0 * U)
    return f.done()


def joint():
    """ข้อต่อของตาข่าย แอกทินเส้นสั้นสิบสี่ก้อน มีโปรตีน 4.1 หกแขนหนีบปลายสเปกทริน ปลายสองข้างมีฝาปิดกันยาวต่อ"""
    parts, st, br = [], Frame("steel_light", "ข้อต่อ"), Frame("brass", "ข้อต่อ")
    for i in range(14):
        a = i * math.radians(166.7)
        x = (i - 6.5) * 2.6
        c = Vector((x, 1.75 * math.cos(a), 1.75 * math.sin(a))) * U
        parts.append(piece(ball("g", 2.3 * U, c, "rose" if i % 2 else "orange", 1, (1.05, 0.95, 0.9)), f"แอกทินตัวที่ {i + 1}", "rose"))
    for s, name, mat in ((-1, "ฝาปิดโทรโปโมดูลิน", "violet"), (1, "ฝาปิดแอดดูซิน", "green")):
        f = Frame(mat, "")
        f.disc(Vector((19.5 * s, 0, 0)) * U, (1, 0, 0), 4.4 * U, 3 * U, 0, 12)
        parts.append(piece(f.done(), name, mat))
        br.ring(Vector((21 * s, 0, 0)) * U, (s, 0, 0), 3.0 * U, 6, 0.6 * U)
    # วงฟันเฟืองประคองรอบข้อต่อ กับแขนหนีบหกแขน
    parts.append(piece(moved(ring_gear(11 * U, 30, 8.2 * U, 2.0 * U, "brass", bevel=False), (0, 0, -1.0 * U)), "วงฟันเฟืองของข้อต่อ", "brass"))
    for k in range(6):
        a = TAU * k / 6
        c, s = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        f = Frame("teal", "")
        f.box(c * 4 * U, c * 13 * U, 2.6 * U, 2.2 * U)
        f.held = True
        for q in (-1, 1):
            f.box((c * 13 + s * 1.2 * q) * U, (c * 17 + s * 2.8 * q) * U, 1.1 * U, 2.6 * U)
        parts.append(piece(f.done(), f"โปรตีน 4.1 แขนที่ {k + 1}", "teal"))
        br.bolt((c * 9.6 + Vector((0, 0, 1.0))) * U, (0, 0, 1), 0.8 * U)
        st.box((c * 3 + Vector((0, 0, -1.6))) * U, (c * 8.6 + Vector((0, 0, -1.6))) * U, 1.0 * U, 0.8 * U)
    return [st.done(), br.done(), *parts]


def joint_low():
    f, g = Frame("rose"), Frame("brass")
    f.disc((0, 0, 0), (1, 0, 0), 3.8 * U, 38 * U, 0, 6)
    g.disc((0, 0, 0), (0, 0, 1), 12 * U, 3 * U, 7 * U, 12)
    return join("low", [f.done(), g.done()])


def ankyrin():
    """แองไคริน เสาสปริงโค้ง แผ่นซ้ำยี่สิบสี่แผ่นเรียงเป็นเกลียว ฐานเกาะสเปกทริน ยอดเกาะโปรตีนบนเยื่อ"""
    parts, st = [], Frame("steel_light", "แองไคริน")
    for k in range(24):
        t = k / 23
        a = TAU * 1.05 * t
        c = Vector((2.6 * math.cos(a) - 1.2, 2.6 * math.sin(a), 1.0 + (POST - 2.4) * t)) * U
        f = Frame("ochre" if k % 2 else "copper", "")
        f.box(c - Vector((math.cos(a), math.sin(a), 0)) * 1.5 * U, c + Vector((math.cos(a), math.sin(a), 0)) * 1.5 * U, 1.9 * U, 0.4 * U)
        parts.append(piece(f.done(), f"แผ่นแองไครินที่ {k + 1}", "ochre"))
        if k:
            st.box(was, c, 0.35 * U, 0.35 * U)
        was = c
    st.disc((0, 0, 0.3 * U), (0, 0, 1), 4.2 * U, 1.0 * U, 1.2 * U, 14).ring((0, 0, 0.8 * U), (0, 0, 1), 3.2 * U, 8, 0.4 * U)
    st.disc((0, 0, (POST - 0.5) * U), (0, 0, 1), 3.8 * U, 0.9 * U, 1.0 * U, 14)
    return [st.done(), *parts]


def ezrin():
    """เอซริน เสายึดไมโครฟิลาเมนต์กับเยื่อ หัวสามแฉกเกาะไขมัน ก้านเกลียวยาว ปลายหนีบแอกทิน"""
    st, br, bl, parts = Frame("steel_light", "เอซริน"), Frame("brass", "เอซริน"), Frame("blue", "เอซริน"), []
    for k in range(2):
        parts.append(piece(tube("stalk", [(0.75 * math.cos(TAU * 3 * i / 40 + math.pi * k) * U, 0.75 * math.sin(TAU * 3 * i / 40 + math.pi * k) * U, (2.5 + 14 * i / 40) * U) for i in range(41)], 0.5 * U, "blue" if k else "teal", 5), f"ก้านเกลียวเอซริน {k + 1}", "blue"))
    for k in range(3):
        a = TAU * k / 3
        c = Vector((math.cos(a), math.sin(a), 0))
        parts.append(piece(ball("lobe", 1.9 * U, (c * 2.0 + Vector((0, 0, 18.2))) * U, ("blue", "teal", "violet")[k], 2), f"หัวเอซรินแฉกที่ {k + 1}", "blue"))
        st.box((c * 1.0 + Vector((0, 0, 16))) * U, (c * 3.4 + Vector((0, 0, 19.6))) * U, 0.7 * U, 0.7 * U)
    for s in (-1, 1):
        bl.path([Vector((0, 0.8 * s, 3)) * U, Vector((0, 4.2 * s, 1.4)) * U, Vector((0, 3.6 * s, -2.0)) * U], 1.6 * U, 1.0 * U)
    br.disc((0, 0, 9.5 * U), (0, 0, 1), 1.9 * U, 1.0 * U, 1.3 * U, 12).disc((0, 0, 2.6 * U), (0, 0, 1), 1.7 * U, 1.0 * U, 0, 12)
    return [st.done(), br.done(), bl.done(), *parts]


def build_cortex():
    KINDS.add("Spectrin", join("Spectrin", spectrin()), 1.7, "SpectrinMid", 5)
    KINDS.add("SpectrinMid", join("SpectrinMid", spectrin_mid()))
    KINDS.add("SpectrinLow", spectrin_low(), 20, None, 0, 5)
    KINDS.add("SpectrinJoint", join("SpectrinJoint", joint()), 3, "SpectrinJointLow", 20)
    KINDS.add("SpectrinJointLow", joint_low())
    KINDS.add("Ankyrin", join("Ankyrin", ankyrin()), 2.6)
    KINDS.add("Ezrin", join("Ezrin", ezrin()), 3.2)


def lattice(wall, holes, rnd):
    """ปูตาข่ายสามเหลี่ยมคลุมทั้งเซลล์ เว้นตรงหลุมแคลทรินกับเดสโมโซมเหมือนของจริง"""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=6, radius=1)
    bm.verts.ensure_lookup_table()
    gaps = [(Vector(d), math.cos((r + 0.15) / wall)) for d, r in holes]
    tree = KDTree(len(gaps))
    for i, (d, _) in enumerate(gaps):
        tree.insert(d, i)
    tree.balance()

    def free(n):
        return all(gaps[i][1] > n.dot(gaps[i][0]) for _, i, _ in tree.find_n(n, 3))
    r, spots = wall - DEPTH, {}
    for v in bm.verts:
        n = v.co.normalized()
        # ตาข่ายจริงไม่เป็นระเบียบเป๊ะ ขยับข้อต่อเล็กน้อย
        n = (n + Vector([rnd.gauss(0, 0.0045) for _ in range(3)])).normalized()
        if free(n):
            spots[v.index] = n
            KINDS.put("SpectrinJoint", pose(n * r, n, rnd.uniform(0, TAU), BIG))
    strands = 0
    for e in bm.edges:
        a, b = (spots.get(v.index) for v in e.verts)
        if a is None or b is None:
            continue
        p, q = a * r, b * r
        d = (q - p).normalized()
        p, q = p + d * 0.05, q - d * 0.05
        k = (q - p).length / (EDGE * U)
        m = basis(p, a.cross(d), d) @ Matrix.Diagonal((BIG, BIG, k, 1))
        KINDS.put("Spectrin", m)
        KINDS.put("SpectrinLow", m)
        strands += 1
        if strands % 2:
            n = (a + b).normalized()
            KINDS.put("Ankyrin", pose(n * r, n, rnd.uniform(0, TAU), BIG))
    bm.free()
    print("ส่งออก ตาข่ายสเปกทริน", len(spots), "ข้อต่อ", strands, "เส้น")
    # ตาข่ายไมโครฟิลาเมนต์ชั้นใต้ลงไป แตกแขนง 70 องศา ยึดเยื่อด้วยเอซริน
    for i in range(3600):
        d = Vector([rnd.gauss(0, 1) for _ in range(3)]).normalized()
        depth = rnd.uniform(0.42, 1.0)
        at = d * (wall - depth)
        t = d.orthogonal().normalized()
        a = rnd.uniform(0, TAU)
        t = t * math.cos(a) + d.cross(t) * math.sin(a)
        for turn, first, n in ((0, 0, 5), (math.radians(70) * rnd.choice((-1, 1)), 2, 3)):
            w = Matrix.Rotation(turn, 3, d) @ t
            for k in range(n):
                p = (at + t * first * rim.ACTIN + w * k * rim.ACTIN).normalized() * at.length
                n_ = p.normalized()
                KINDS.put("Actin", pose(p, w - n_ * w.dot(n_), k))
                if k == 1 and free(n_):
                    # เสาสูงเท่าที่ต้องใช้ ยอดแตะผิวเยื่อพอดี
                    KINDS.put("Ezrin", pose(p, n_, rnd.uniform(0, TAU)) @ Matrix.Diagonal((BIG, BIG, (depth - 0.05) / (20 * U), 1)))

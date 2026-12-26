"""โมเลกุลเล็กในธีมเครื่องจักร อะตอมคือตลับลูกปืน พันธะคือก้านเกลียวขันน็อต พันธะคู่มีสองก้าน
โครงมาจากสูตรเคมีจริง หน่วยพิกัดเป็นนาโนเมตร ไฮโดรเจนเติมให้ครบตามเวเลนซ์"""
from dive_kit import *  # noqa: F403
from dive_train import tiny

# ธาตุ: (ชื่อไทย, สี, รัศมีลูก, เวเลนซ์)
ELEMENT = {"C": ("คาร์บอน", "steel", 0.046, 4), "H": ("ไฮโดรเจน", "enamel", 0.029, 1), "O": ("ออกซิเจน", "rose", 0.045, 2), "N": ("ไนโตรเจน", "blue", 0.046, 3), "P": ("ฟอสฟอรัส", "ochre", 0.06, 5)}


def turned(v, axis, a):
    return Matrix.Rotation(a, 3, axis) @ v


def saturate(atoms, bonds, fixed):
    """เติมไฮโดรเจนให้ครบ fixed คืออะตอมที่กำหนดจำนวนไฮโดรเจนเอง เช่นหมู่ที่มีประจุ"""
    near = [[] for _ in atoms]
    used = [0] * len(atoms)
    for i, j, order in bonds:
        near[i].append(j)
        near[j].append(i)
        used[i] += order
        used[j] += order
    for i in range(len(atoms)):
        el, p = atoms[i]
        want = fixed.get(i, max(0, ELEMENT[el][3] - used[i]))
        if not want:
            continue
        dirs = [(atoms[j][1] - p).normalized() for j in near[i]]
        away = -sum(dirs, Vector())
        away = away.normalized() if away.length > 1e-3 else Vector((0, 0, 1))
        if len(dirs) >= 3 or (len(dirs) == 2 and want == 1):
            got = [away]
        elif len(dirs) == 2:
            side = dirs[0].cross(dirs[1]).normalized()
            got = [away * 0.58 + side * 0.82, away * 0.58 - side * 0.82]
        else:
            side = away.orthogonal().normalized()
            tilt = turned(away, side, 1.23 if want > 1 else 1.0)
            got = [turned(tilt, away, TAU * k / 3 + 0.5) for k in range(3)]
        for d in got[:want]:
            atoms.append(("H", p + d.normalized() * 0.104))
            bonds.append((i, len(atoms) - 1, 1))


def bearing(el, at, k):
    """อะตอมหนึ่งตัว ลูกกลม รางตลับลูกปืนรอบเอว กับหัวน็อตสองขั้ว เป็นชิ้นส่วนเดียว"""
    name, mat, r, _ = ELEMENT[el]
    parts = [ball("a", r * NM, at, mat, 2 if el != "H" else 1)]
    if el != "H":
        f = Frame("brass")
        f.disc(at, (0.25, 0.1, 1), r * NM * 1.16, r * NM * 0.34, r * NM * 0.9, 14)
        for s in (-1, 1):
            f.bolt(Vector(at) + Vector((0.25, 0.1, 1)).normalized() * r * NM * 0.96 * s, Vector((0.25, 0.1, 1)) * s, r * NM * 0.3)
        parts.append(f.done())
    return piece(join("atom", parts), f"อะตอม{name}ตัวที่ {k}", mat)


def rod(a, b, ra, rb, order, k):
    """พันธะ ก้านเกลียวกับน็อตล็อกสองปลาย"""
    d = (b - a).normalized()
    side = d.orthogonal().normalized() * 0.017 * NM if order == 2 else Vector()
    f, nuts = Frame("steel_light"), Frame("copper")
    p, q = a + d * ra * NM * 0.8, b - d * rb * NM * 0.8
    for s in (-1, 1) if order == 2 else (0,):
        f.disc((p + q) / 2 + side * s, d, 0.0095 * NM, (q - p).length, 0, 7)
        for e, w in ((p, 1), (q, -1)):
            nuts.disc(e + side * s + d * 0.012 * NM * w, d, 0.018 * NM, 0.011 * NM, 0, 6)
    return piece(join("bond", [f.done(), nuts.done()]), f"พันธะ{'คู่' if order == 2 else 'เดี่ยว'}เส้นที่ {k}", "steel_light")


def molecule(name, atoms, bonds, fixed=None, extra=()):
    atoms = [(e, Vector(p)) for e, p in atoms]
    bonds = list(bonds)
    saturate(atoms, bonds, fixed or {})
    mid = sum((p for _, p in atoms), Vector()) / len(atoms)
    atoms = [(e, p - mid) for e, p in atoms]
    seen, parts = {}, []
    for e, p in atoms:
        seen[e] = seen.get(e, 0) + 1
        parts.append(bearing(e, p * NM, seen[e]))
    for k, (i, j, order) in enumerate(bonds):
        parts.append(rod(atoms[i][1] * NM, atoms[j][1] * NM, ELEMENT[atoms[i][0]][2], ELEMENT[atoms[j][0]][2], order, k + 1))
    for ob in extra:
        ob.data.transform(Matrix.Translation(-mid * NM))
        parts.append(ob)
    return join(name, parts), atoms


def light(atoms):
    """รุ่นมองไกล ลูกกลมล้วนเฉพาะอะตอมหนัก"""
    parts = []
    for mat in {ELEMENT[e][1] for e, _ in atoms if e != "H"}:
        bm = bmesh.new()
        for e, p in atoms:
            if e != "H" and ELEMENT[e][1] == mat:
                g = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=ELEMENT[e][2] * NM * 1.5)
                bmesh.ops.translate(bm, vec=p * NM, verts=g["verts"])
        parts.append(new_object("low", bm, mat))
    return join("low", parts)


def ring(n, r, start=0.0, pucker=0.0, at=(0, 0, 0)):
    at = Vector(at)
    return [at + Vector((r * math.cos(start + TAU * k / n), r * math.sin(start + TAU * k / n), pucker * (-1) ** k)) for k in range(n)]


def out(p, centre, d=0.143, z=0.0):
    v = (Vector(p) - Vector(centre)) * Vector((1, 1, 0))
    return Vector(p) + (v.normalized() * d + Vector((0, 0, z)))


def glucose():
    """กลูโคส C6H12O6 วงหกเหลี่ยมทรงเก้าอี้"""
    v = ring(6, 0.146, 0, 0.025)
    a = [("O", v[0])] + [("C", p) for p in v[1:]]
    b = [(k, (k + 1) % 6, 1) for k in range(6)]
    for k in range(1, 5):
        a.append(("O", out(v[k], (0, 0, 0), 0.138, 0.035 * (-1) ** (k + 1))))
        b.append((k, len(a) - 1, 1))
    a.append(("C", out(v[5], (0, 0, 0), 0.145, 0.04)))
    b.append((5, len(a) - 1, 1))
    a.append(("O", a[-1][1] + Vector((0.12, -0.05, 0.06))))
    b.append((len(a) - 2, len(a) - 1, 1))
    return a, b, {}


def amino(side):
    """กรดอะมิโน หมู่อะมิโนมีประจุบวก หมู่คาร์บอกซิลมีประจุลบ"""
    a = [("N", (-0.125, 0.075, 0)), ("C", (0, 0, 0)), ("C", (0.13, 0.08, 0)), ("O", (0.14, 0.205, 0)), ("O", (0.24, 0.01, 0)), ("C", (-0.01, -0.13, 0.075))]
    b = [(0, 1, 1), (1, 2, 1), (2, 3, 2), (2, 4, 1), (1, 5, 1)]
    if side == "phe":
        c = Vector((-0.03, -0.38, 0.13))
        v = ring(6, 0.139, math.pi / 2, 0, c)
        base = len(a)
        a += [("C", p) for p in v]
        b += [(base + k, base + (k + 1) % 6, 1 + (k % 2 == 0)) for k in range(6)] + [(5, base, 1)]
    return a, b, {0: 3, 4: 0}


def fatty(n, at=(0, 0, 0), flip=1):
    """โซ่กรดไขมัน n คาร์บอน ซิกแซก"""
    at = Vector(at)
    a = [("C", at + Vector((0.126 * k, 0, 0.043 * flip * (-1) ** k))) for k in range(n)]
    return a, [(k, k + 1, 1) for k in range(n - 1)]


def palmitate():
    a, b = fatty(16)
    a += [("O", (-0.09, 0.09, 0.09)), ("O", (-0.09, -0.09, 0.09))]
    return a, b + [(0, 16, 2), (0, 17, 1)], {0: 0, 17: 0}


def triglyceride():
    """ไตรกลีเซอไรด์ กลีเซอรอลหนึ่ง กรดไขมันสิบหกคาร์บอนสาม"""
    a, b = [("C", (0, 0.25 * (k - 1), 0.04 * (k % 2))) for k in range(3)], [(0, 1, 1), (1, 2, 1)]
    a = [("C", (0, 0.127 * (k - 1), 0.05 * (k % 2))) for k in range(3)]
    for k in range(3):
        y = 0.48 * (k - 1)
        o = len(a)
        a.append(("O", (0.12, y * 0.62, 0.0)))
        b.append((k, o, 1))
        ca, cb = fatty(16, (0.25, y, 0), 1 if k % 2 else -1)
        base = len(a)
        a += ca
        b += [(i + base, j + base, q) for i, j, q in cb] + [(o, base, 1)]
        a.append(("O", (0.2, y + 0.1, 0.09)))
        b.append((base, len(a) - 1, 2))
    return a, b, {}


def cholesterol():
    """คอเลสเตอรอล วงแหวนสี่วงต่อกัน หัวเป็นหมู่ OH หางแปดคาร์บอน"""
    s, h = 0.148, 0.148 * math.sqrt(3) / 2
    cells = [(0, 0, 6), (2 * h, 0, 6), (3 * h, 1.5 * s, 6)]
    pts, bonds = [], set()

    def idx(p):
        for i, q in enumerate(pts):
            if (q - p).length < 0.05:
                return i
        pts.append(p)
        return len(pts) - 1
    for x, y, n in cells:
        ids = [idx(Vector((x + s * math.sin(TAU * k / 6), y + s * math.cos(TAU * k / 6), 0))) for k in range(6)]
        bonds |= {tuple(sorted((ids[k], ids[(k + 1) % 6]))) for k in range(6)}
    # วงห้าเหลี่ยมเกาะด้านขวาของวงที่สาม
    p, q = Vector((4 * h, 1.5 * s + s / 2, 0)), Vector((4 * h, 1.5 * s - s / 2, 0))
    five = [idx(p), idx(p + Vector((0.14, 0.045, 0))), idx((p + q) / 2 + Vector((0.228, 0, 0))), idx(q + Vector((0.14, -0.045, 0))), idx(q)]
    bonds |= {tuple(sorted((five[k], five[(k + 1) % 5]))) for k in range(5)}
    a = [("C", v + Vector((0, 0, 0.018 * (-1) ** i))) for i, v in enumerate(pts)]
    # พันธะคู่หนึ่งเดียวอยู่ระหว่างคาร์บอน 5 กับ 6
    pair = {idx(Vector((h, -s / 2, 0))), idx(Vector((2 * h, -s, 0)))}
    b = [(i, j, 2 if {i, j} == pair else 1) for i, j in sorted(bonds)]
    left = min(range(len(pts)), key=lambda i: pts[i].x + pts[i].y * 0.3)
    a.append(("O", a[left][1] + Vector((-0.12, -0.07, 0))))
    b.append((left, len(a) - 1, 1))
    for i in (idx(Vector((h, s / 2, 0))), five[0]):
        a.append(("C", a[i][1] + Vector((0, 0.03, 0.15))))
        b.append((i, len(a) - 1, 1))
    last, at = five[1], a[five[1]][1]
    for k in range(6):
        at = at + Vector((0.1, 0.09 * (1 if k % 2 == 0 else -0.5), 0.02))
        a.append(("C", at))
        b.append((last, len(a) - 1, 1))
        last = len(a) - 1
        if k in (0, 5):
            a.append(("C", at + Vector((-0.03, 0.14, -0.04))))
            b.append((last, len(a) - 1, 1))
    return a, b, {}


def atp_atoms(phosphates=3):
    """เอทีพี เบสอะดีนีน น้ำตาลไรโบส ฟอสเฟตสามหมู่"""
    six = ring(6, 0.137, math.pi / 6, 0, (-0.62, 0.1, 0))
    a = [("N" if k in (0, 2) else "C", p) for k, p in enumerate([six[3], six[2], six[1], six[0], six[5], six[4]])]
    b = [(0, 1, 2), (1, 2, 1), (2, 3, 2), (3, 4, 1), (4, 5, 2), (5, 0, 1)]
    a += [("N", (-0.37, 0.24, 0)), ("C", (-0.29, 0.13, 0)), ("N", (-0.36, 0.02, 0)), ("N", a[5][1] + Vector((-0.05, -0.135, 0)))]
    b += [(3, 6, 1), (6, 7, 2), (7, 8, 1), (8, 4, 1), (5, 9, 1)]
    sugar = ring(5, 0.125, 2.2, 0.012, (-0.12, -0.2, 0.03))
    base = len(a)
    a += [("C" if k != 1 else "O", p) for k, p in enumerate(sugar)]
    b += [(base + k, base + (k + 1) % 5, 1) for k in range(5)] + [(8, base, 1)]
    for k in (3, 4):
        a.append(("O", out(sugar[k], (-0.12, -0.2, 0), 0.14, -0.03)))
        b.append((base + k, len(a) - 1, 1))
    a.append(("C", sugar[2] + Vector((0.12, 0.08, 0.04))))
    b.append((base + 2, len(a) - 1, 1))
    fixed, last = {}, len(a) - 1
    x = a[last][1]
    for k in range(phosphates):
        x = x + Vector((0.12, 0.06, 0))
        a.append(("O", x))
        b.append((last, len(a) - 1, 1))
        x = x + Vector((0.13, -0.06, 0))
        a.append(("P", x))
        b.append((len(a) - 2, len(a) - 1, 1))
        last = len(a) - 1
        fixed[last] = 0
        for z in (-0.12, 0.12):
            a.append(("O", x + Vector((0, -0.07, z))))
            b.append((last, len(a) - 1, 2 if z > 0 else 1))
            fixed[len(a) - 1] = 0
    a.append(("O", x + Vector((0.14, 0.03, 0))))
    b.append((last, len(a) - 1, 1))
    fixed[len(a) - 1] = 0
    return a, b, fixed


def vitamin_c():
    """วิตามินซี วงห้าเหลี่ยมแล็กโทน"""
    v = ring(5, 0.123, math.pi / 2)
    a = [("O", v[0])] + [("C", p) for p in v[1:]]
    b = [(0, 1, 1), (1, 2, 1), (2, 3, 2), (3, 4, 1), (4, 0, 1)]
    for k, order in ((1, 2), (2, 1), (3, 1)):
        a.append(("O", out(v[k], (0, 0, 0), 0.135)))
        b.append((k, len(a) - 1, order))
    a += [("C", out(v[4], (0, 0, 0), 0.15, 0.03))]
    b.append((4, len(a) - 1, 1))
    c = a[-1][1]
    a += [("O", c + Vector((0.02, 0.05, 0.13))), ("C", c + Vector((0.12, -0.09, -0.02)))]
    b += [(len(a) - 3, len(a) - 2, 1), (len(a) - 3, len(a) - 1, 1)]
    a.append(("O", a[-1][1] + Vector((0.13, 0.05, 0.03))))
    b.append((len(a) - 2, len(a) - 1, 1))
    return a, b, {}


def small(kind):
    return {
        "water": ([("O", (0, 0, 0))], [], {}), "oxygen": ([("O", (-0.06, 0, 0)), ("O", (0.06, 0, 0))], [(0, 1, 2)], {}),
        "carbon_dioxide": ([("C", (0, 0, 0)), ("O", (-0.116, 0, 0)), ("O", (0.116, 0, 0))], [(0, 1, 2), (0, 2, 2)], {}),
        "pyruvate": ([("C", (0, 0, 0)), ("C", (0.13, 0.07, 0)), ("C", (-0.13, 0.07, 0)), ("O", (0, -0.12, 0)), ("O", (0.14, 0.195, 0)), ("O", (0.24, 0, 0))], [(0, 1, 1), (0, 2, 1), (0, 3, 2), (1, 4, 2), (1, 5, 1)], {5: 0}),
    }[kind]


def ion(name, mat, r, charge):
    """ไอออน ลูกโลหะมีเครื่องหมายประจุนูน อยู่ในกรงน้ำหกโมเลกุล"""
    parts = [piece(ball("core", r * NM, mat=mat, detail=3), f"ไอออน{name}", mat)]
    f = Frame("enamel")
    for d in (Vector((0, -1, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)), Vector((0, 0, -1))):
        c, u = d * r * NM * 0.99, d.orthogonal().normalized()
        f.box(c - u * r * NM * 0.45, c + u * r * NM * 0.45, r * NM * 0.2, r * NM * 0.16, d, "เครื่องหมายประจุ")
        if charge > 0:
            w = d.cross(u)
            f.box(c - w * r * NM * 0.45, c + w * r * NM * 0.45, r * NM * 0.2, r * NM * 0.16, d, "เครื่องหมายประจุ")
    parts += [f.done(), piece(tiny(r * NM * 1.12, 18, r * NM * 0.3, "brass", both=True), "วงฟันรอบเอว", "brass")]
    for k, d in enumerate((Vector((1, 0, 0)), Vector((-1, 0, 0)), Vector((0.2, 1, 0.3)), Vector((-0.2, -1, 0.3)), Vector((0.3, 0.2, 1)), Vector((0.3, 0.2, -1)))):
        d = d.normalized()
        c, u = d * (r + 0.155) * NM, d.orthogonal().normalized()
        s = 1 if charge > 0 else -1
        water = [ball("o", 0.045 * NM, c, "rose", 2)]
        for w in (-1, 1):
            water.append(ball("h", 0.029 * NM, c + (d * 0.6 * s + u * 0.8 * w).normalized() * 0.075 * NM, "enamel", 1))
        parts.append(piece(join("water", water), f"น้ำที่ล้อมไอออนตัวที่ {k + 1}", "rose"))
    return join(name, parts)


# ชนิด: (ฟังก์ชันสร้าง, ระยะละเอียด)
SMALL = {
    "Glucose": glucose, "Alanine": lambda: amino("ala"), "Phenylalanine": lambda: amino("phe"), "Palmitate": palmitate, "Triglyceride": triglyceride, "Cholesterol": cholesterol,
    "VitaminC": vitamin_c, "Water": lambda: small("water"), "Oxygen": lambda: small("oxygen"), "CarbonDioxide": lambda: small("carbon_dioxide"), "Pyruvate": lambda: small("pyruvate"),
    "Atp": atp_atoms, "Adp": lambda: atp_atoms(2),
}
IONS = {"Sodium": ("โซเดียม", "violet", 0.102, 1), "Potassium": ("โพแทสเซียม", "teal", 0.138, 1), "Calcium": ("แคลเซียม", "steel_light", 0.1, 2), "Chloride": ("คลอไรด์", "green", 0.167, -1), "Iron": ("เหล็ก", "orange", 0.078, 2)}
# โมเลกุลเล็กกับเยื่อหุ้มเซลล์ขยายสี่เท่าในโลกขับยาน ไม่งั้นเล็กจนมองไม่เห็น
BIGGER = 4.0


def build_molecules():
    for name, make in SMALL.items():
        a, b, fixed = make()
        ob, atoms = molecule(name, a, b, fixed)
        KINDS.add(name, ob, 1.4, f"{name}Low", 7)
        KINDS.add(f"{name}Low", light(atoms))
    for name, (thai, mat, r, charge) in IONS.items():
        KINDS.add(name, ion(thai, mat, r, charge), 1.4, f"{name}Low", 7)
        KINDS.add(f"{name}Low", ball("low", (r + 0.05) * NM, mat=mat, detail=1))

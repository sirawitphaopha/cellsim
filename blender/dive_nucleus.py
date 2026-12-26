"""นิวเคลียสกว้าง 24 เมตร (ของจริง 6 ไมโครเมตร) ผ่าหน้าไว้ให้ยานเข้าไปได้"""
from dive_kit import *  # noqa: F403

R = 12.0
LAMINA = 11.45
OPEN = Vector((0.35, -0.9, 0.22)).normalized()
OPEN_COS = 0.74
CORE = 3.6


def is_open(p, slack=0.0):
    return Vector(p).normalized().dot(OPEN) > OPEN_COS + slack


def shell():
    main, thin, nuts, rim = Frame("steel_light"), Frame("steel"), Frame("brass"), Frame("steel_light")
    _, _, faces = geodesic(R, 3)
    keep = [f for f in faces if not is_open(sum(f, Vector()) / 3)]
    key = lambda p: tuple(round(v, 3) for v in p)  # noqa: E731
    count = {}
    for f in keep:
        for i in range(3):
            a, b = f[i], f[(i + 1) % 3]
            k = tuple(sorted((key(a), key(b))))
            count.setdefault(k, [a, b, 0])[2] += 1
    nodes = {}
    for a, b, n in count.values():
        up = (a + b).normalized()
        main.girder(a, b, 0.3, 6, up)
        nodes[key(a)], nodes[key(b)] = a, b
        if n == 1:
            # ขอบรอยผ่า คานตัวไอคู่กับโครงถักลงไปถึงชั้นใน
            rim.ibeam(a * 1.012, b * 1.012, 0.26, 0.34, up)
            ia, ib = a * (LAMINA / R), b * (LAMINA / R)
            rim.box(ia, ib, 0.14, 0.14, up)
            for t in (0, 1 / 3, 2 / 3):
                rim.box(a.lerp(b, t), ia.lerp(ib, t + 1 / 6), 0.06, 0.06)
                rim.box(ia.lerp(ib, t + 1 / 6), a.lerp(b, t + 1 / 3), 0.06, 0.06)
    for p in nodes.values():
        d = p.normalized()
        thin.box(p, d * LAMINA, 0.09, 0.09)
        nuts.disc(d * (R + 0.17), d, 0.3, 0.08, 0, 14).ring(d * (R + 0.21), d, 0.22, 8, 0.035)
    # ลามินา ตาข่ายเหล็กละเอียดชั้นใน
    _, _, fine = geodesic(LAMINA, 4)
    fine_keep = [f for f in fine if not is_open(sum(f, Vector()) / 3, -0.01)]
    seen = set()
    for f in fine_keep:
        for i in range(3):
            a, b = f[i], f[(i + 1) % 3]
            k = tuple(sorted((key(a), key(b))))
            if k not in seen:
                seen.add(k)
                thin.box(a, b, 0.05, 0.08, a)
    rnd = random.Random(4)
    parts = [main.done(), thin.done(), nuts.done(), rim.done()]
    parts.append(islands(plates("plates", [f for f in keep if rnd.random() < 0.3], 0.16, 0.05, "violet", 0.02), "แผ่นเปลือก", "violet"))
    for r, mat in ((R - 0.03, "film_violet"), (LAMINA - 0.03, "film_violet")):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=5, radius=r)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if is_open(f.calc_center_median())], context="FACES")
        parts.append(new_object("film", bm, mat))
    return join("NucleusShell", parts)


def pore():
    """รูนิวเคลียสกว้าง 48 เซนติเมตร (ของจริง 120 นาโนเมตร) แปดซี่ ลูกสูบแปดตัว"""
    f, g, nuts = Frame("steel_light"), Frame("steel"), Frame("brass")
    f.disc((0, 0, 0.1), (0, 0, 1), 0.235, 0.05, 0.185, 24).disc((0, 0, -0.12), (0, 0, 1), 0.235, 0.05, 0.185, 24)
    nuts.ring((0, 0, 0.125), (0, 0, 1), 0.21, 16, 0.012)
    for k in range(8):
        a = TAU * k / 8
        c, s = math.cos(a), math.sin(a)
        f.ibeam((0.2 * c, 0.2 * s, -0.1), (0.2 * c, 0.2 * s, 0.08), 0.05, 0.04, (c, s, 0))
        g.box((0.17 * c, 0.17 * s, 0.0), (0.115 * c, 0.115 * s, 0.0), 0.032, 0.032).box((0.12 * c, 0.12 * s, 0), (0.065 * c, 0.065 * s, 0.0), 0.016, 0.016)
        nuts.disc((0.062 * c, 0.062 * s, 0), (c, s, 0), 0.018, 0.012, 0, 8)
        a2 = a + 0.2
        g.box((0.22 * math.cos(a2), 0.22 * math.sin(a2), 0.12), (0.25 * math.cos(a2), 0.25 * math.sin(a2), 0.2), 0.012, 0.012)
        g.box((0.25 * math.cos(a2), 0.25 * math.sin(a2), 0.2), (0.19 * math.cos(a2), 0.19 * math.sin(a2), 0.28), 0.01, 0.01)
        g.box((0.19 * c, 0.19 * s, -0.14), (0.06 * c, 0.06 * s, -0.34), 0.01, 0.01)
    g.disc((0, 0, -0.34), (0, 0, 1), 0.07, 0.015, 0.05, 12)
    return join("Pore", [f.done(), g.done(), nuts.done()])


def pore_low():
    f = Frame("steel_light")
    f.disc((0, 0, 0), (0, 0, 1), 0.235, 0.24, 0.14, 8)
    return f.done()


def engine_frame():
    """โครงแท่นนิวคลีโอลัส เสาหกต้น แผ่นแบริ่งบนล่าง คอยล์รอบแกนไฟ"""
    f, thin, nuts = Frame("steel_light"), Frame("steel"), Frame("brass")
    for z in (-3.2, 3.2):
        f.disc((0, 0, z), (0, 0, 1), 1.5, 0.16, 0.5, 24)
        nuts.ring((0, 0, z + 0.08), (0, 0, 1), 1.25, 18, 0.06)
        ring = [Vector((4.35 * math.cos(TAU * k / 24), 4.35 * math.sin(TAU * k / 24), z * 0.94)) for k in range(24)]
        inner = [p * 0.9 for p in ring]
        for p, q in zip(inner, ring):
            p.z = q.z
        f.lattice(ring, inner, 0.09, closed=True)
        for k in range(6):
            a = TAU * k / 6
            f.girder((1.4 * math.cos(a), 1.4 * math.sin(a), z), (4.0 * math.cos(a), 4.0 * math.sin(a), z * 0.94), 0.3, 6)
    for k in range(6):
        a = TAU * k / 6 + 0.26
        c, s = math.cos(a), math.sin(a)
        f.girder((4.15 * c, 4.15 * s, -3.0), (4.15 * c, 4.15 * s, 3.0), 0.34, 12, (c, s, 0))
        b = a + TAU / 6
        thin.box((4.15 * c, 4.15 * s, -2.9), (4.15 * math.cos(b), 4.15 * math.sin(b), 2.9), 0.05, 0.05)
    parts = [f.done(), thin.done(), nuts.done(), tube("axle", [(0, 0, -3.5), (0, 0, 3.5)], 0.32, "steel", 18)]
    for k in range(6):
        a = TAU * k / 6
        x, y = 0.95 * math.cos(a), 0.95 * math.sin(a)
        n = 220
        parts.append(tube("coil", [(x + 0.27 * math.cos(TAU * 20 * i / n), y + 0.27 * math.sin(TAU * 20 * i / n), -0.55 + 1.1 * i / n) for i in range(n + 1)], 0.022, "copper", 5))
        parts.append(tube("core", [(x, y, -0.62), (x, y, 0.62)], 0.15, "iron", 10))
    parts.append(ball("heart", 0.6, (0, 0, 0), "arc_violet", 3, (1, 1, 0.8)))
    return join("NucleolusFrame", parts)


def fiber():
    """เส้นโครมาทินหนา 12 เซนติเมตร (ของจริง 30 นาโนเมตร) นิวคลีโอโซมเรียงเป็นเกลียว ยาวท่อนละครึ่งเมตร"""
    bm_drum, dna = Frame("enamel"), []
    n = 42
    for i in range(n):
        a = TAU * i / 6
        p = Vector((0.04 * math.cos(a), 0.04 * math.sin(a), 0.5 * (i + 0.5) / n))
        axis = Vector((-math.sin(a), math.cos(a), 0.35)).normalized()
        bm_drum.disc(p, axis, 0.0135, 0.022, 0, 6)
        dna.append((p, axis))
    blue, rose = Frame("blue"), Frame("rose")
    for p, axis in dna:
        for off, fr in ((-0.0055, blue), (0.0055, rose)):
            fr.disc(p + axis * off, axis, 0.0195, 0.007, 0, 6)
    return join("Fiber", [bm_drum.done(), blue.done(), rose.done()])


def fiber_low():
    f = Frame("rose")
    f.disc((0, 0, 0.25), (0, 0, 1), 0.056, 0.5, 0, 6)
    return f.done()


def transcription():
    """สถานีถอดรหัส ดีเอ็นเอเกลียวคู่หนา 8 มิลลิเมตรถูกคลายออกจากเส้นโครมาทิน ร้อยผ่านหัวอ่าน ยาว 1 เมตร"""
    f, nuts = Frame("steel_light"), Frame("brass")
    for y in (-0.16, 0.16):
        f.girder((-0.6, y, -0.16), (0.6, y, -0.16), 0.07, 14)
    for x in (-0.45, 0.0, 0.45):
        f.box((x, -0.16, -0.14), (x, 0.16, -0.14), 0.04, 0.03).box((x, 0.1, -0.13), (x, 0.06, 0), 0.03, 0.03).box((x, -0.1, -0.13), (x, -0.06, 0), 0.03, 0.03)
        f.disc((x, 0, 0), (1, 0, 0), 0.075, 0.03, 0.045, 16)
        nuts.ring((x + 0.015, 0, 0), (1, 0, 0), 0.06, 8, 0.006)
    parts = [f.done(), nuts.done()]
    n = 700
    for ph, mat in ((0, "blue"), (2.4, "rose")):
        parts.append(tube("strand", [(-0.62 + 1.24 * i / n, 0.0042 * math.cos(TAU * 90 * i / n + ph), 0.0042 * math.sin(TAU * 90 * i / n + ph)) for i in range(n + 1)], 0.0013, mat, 3))
    parts.append(tube("rna", [(0.03 + 0.02 * math.sin(i * 0.8), 0.03 + 0.02 * i, 0.03 + 0.015 * math.cos(i * 0.9)) for i in range(20)], 0.002, "ochre", 4))
    parts.append(tube("arc", [(-0.02, 0.03, 0.02), (0.0, 0.045, 0.05), (-0.015, 0.04, 0.08), (0.01, 0.05, 0.11), (0, 0.05, 0.15)], 0.003, "arc", 4))
    return join("Transcription", parts)


def build_nucleus(centre):
    c = Matrix.Translation(centre)
    KINDS.add("NucleusShell", shell())
    KINDS.put("NucleusShell", c)
    KINDS.add("Pore", pore(), 9, "PoreLow", 48)
    KINDS.add("PoreLow", pore_low())
    KINDS.add("PoreGear", ring_gear(0.17, 26, 0.13, 0.05, "brass", bevel=False), 9)
    n = 900
    for i in range(n):
        z = 1 - 2 * (i + 0.5) / n
        a, r = i * 2.399963229728653, math.sqrt(1 - z * z)
        d = Vector((r * math.cos(a), r * math.sin(a), z))
        if is_open(d, -0.05):
            continue
        m = c @ pose(d * (R + 0.02), d, i)
        KINDS.put("Pore", m)
        KINDS.put("PoreGear", m, 0.5 if i % 2 else -0.5)

    KINDS.add("NucleolusFrame", engine_frame())
    tilt = c @ Matrix.Translation((0.2, 0.2, -0.4)) @ Matrix.Rotation(0.3, 4, "Y") @ Matrix.Rotation(0.36, 4, "X")
    KINDS.put("NucleolusFrame", tilt)
    pitch = 0.36
    for k, (r, z, mat) in enumerate(((2.55, -2.35, "steel_light"), (3.35, -1.35, "brass"), (3.6, 1.05, "rose"), (2.9, 1.95, "steel_light"), (1.8, 2.7, "brass"))):
        name = f"CoreCog{k}"
        KINDS.add(name, cog(r, teeth_for(r, pitch), 0.34, mat, 7, "copper", 12))
        w = 0.32 / r * (1 if k % 2 else -1)
        KINDS.put(name, tilt @ Matrix.Translation((0, 0, z)), w)
        # เฟืองขับสามตัวรอบวง ขบกับเฟืองใหญ่จริง ความเร็วขอบเท่ากัน
        p = 0.5
        if k == 0:
            KINDS.add("CorePinion", cog(p, teeth_for(p, pitch), 0.36, "copper", 4), 60)
        for q in range(3):
            a = TAU * q / 3 + k * 0.5
            KINDS.put("CorePinion", tilt @ Matrix.Translation(((r + p - 0.06) * math.cos(a), (r + p - 0.06) * math.sin(a), z)), -w * r / p)
    # วงแหวนเฟืองยักษ์สองวง
    for k, (r, rx, ry, mat) in enumerate(((7.0, 0.5, 0.35, "steel_light"), (8.6, -0.75, 0.2, "brass"))):
        f = Frame(mat)
        inner = [Vector((r * 0.955 * math.cos(TAU * i / 60), r * 0.955 * math.sin(TAU * i / 60), 0.2)) for i in range(60)]
        f.lattice(inner, [Vector((p.x * 0.975, p.y * 0.975, -0.2)) for p in inner], 0.06, closed=True)
        name = f"OrbitCog{k}"
        KINDS.add(name, join(name, [ring_gear(r, teeth_for(r, pitch), r * 0.95, 0.3, mat, bevel=False), f.done()]))
        KINDS.put(name, c @ Matrix.Rotation(rx, 4, "X") @ Matrix.Rotation(ry, 4, "Y"), 0.05 * (-1) ** k)

    # โครโมโซม ห่วงเส้นโครมาทินเกาะลามินา แต่ละห่วงมีสถานีถอดรหัส
    KINDS.add("Fiber", fiber(), 6, "FiberLow", 40)
    KINDS.add("FiberLow", fiber_low())
    KINDS.add("Transcription", transcription(), 12)
    KINDS.add("UnwindCog", cog(0.13, 18, 0.05, "teal", 4), 14)
    rnd = random.Random(11)
    for k in range(7):
        az, z0 = TAU * k / 7 + 1.9, rnd.uniform(-5, 5)
        rr = math.sqrt(max(4.0, 9.9 ** 2 - z0 ** 2))
        pts = []
        for i in range(1300):
            t = i / 1299
            a = az + t * 1.5
            q = Vector((rr * math.cos(a), rr * math.sin(a), z0))
            q += q.normalized() * -(0.8 + 0.8 * math.sin(t * 17 + k)) + Vector((0, 0, 1.5 * math.sin(t * 11 + 2 * k)))
            pts.append(q)
        walk, last = 0.0, pts[0]
        mids = []
        for i in range(1, len(pts)):
            if (pts[i] - last).length >= 0.5:
                d = pts[i] - last
                if not is_open(last, -0.02):
                    KINDS.put("Fiber", c @ pose(last, d, 0, d.length / 0.5))
                    mids.append((last.copy(), d.normalized()))
                last = pts[i]
        for t in (0.1, 0.25, 0.4, 0.55, 0.7, 0.85):
            if mids:
                p, d = mids[int(len(mids) * t)]
                inward = -p.normalized()
                m = c @ basis(p + inward * 0.45, d, inward)
                KINDS.put("Transcription", m)
                for s in (-1, 1):
                    KINDS.put("UnwindCog", m @ Matrix.Translation((0.36 * s, 0.17, 0.0)) @ Matrix.Rotation(math.pi / 2, 4, "Y"), 2.2 * s)

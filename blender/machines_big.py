"""ชิ้นใหญ่ของเซลล์เครื่องจักร นิวเคลียส ER ขรุขระ ER เรียบ และกอลจิ"""
from machine import *  # noqa: F403


def ray(az, polar):
    """มุมศูนย์หันเข้าหากล้อง (-y) มุมลบคือทางซ้าย"""
    return Vector((math.sin(polar) * math.sin(az), -math.sin(polar) * math.cos(az), math.cos(polar)))


def rad(d):
    return math.radians(d)


def pore_unit():
    """รูนิวเคลียส วงแหวนกลไกแปดซี่ ลูกสูบแปดตัวหดเข้าออกรอบแกนไฟ"""
    parts = [ring_gear(0.2, 16, 0.145, 0.06, "brass"), moved(ring_gear(0.165, 24, 0.13, 0.05, "steel"), (0, 0, -0.07))]
    for k in range(8):
        a = TAU * k / 8
        c, s = math.cos(a), math.sin(a)
        parts.append(tube("cyl", [(0.17 * c, 0.17 * s, 0.05), (0.1 * c, 0.1 * s, 0.045)], 0.018, "steel_light", 7))
        parts.append(tube("rod", [(0.11 * c, 0.11 * s, 0.046), (0.062 * c, 0.062 * s, 0.03)], 0.009, "iron", 6))
        parts.append(tube("leg", [(0.185 * c, 0.185 * s, 0.02), (0.215 * c, 0.215 * s, 0.075), (0.19 * c, 0.19 * s, 0.12)], 0.01, "copper", 5))
    parts.append(ball("core", 0.048, (0, 0, 0.01), "arc_violet", 2, (1, 1, 0.5)))
    return hide(join("Pore", parts))


def spool_unit():
    """นิวคลีโอโซม แกนม้วนโลหะที่ดีเอ็นเอพันเกือบสองรอบ"""
    parts = [lathe("drum", [(0, -0.058), (0.046, -0.058), (0.056, -0.05), (0.056, 0.05), (0.046, 0.058), (0, 0.058)], "enamel", 14)]
    for off, mat in ((-0.009, "blue"), (0.009, "rose")):
        path = []
        for i in range(26):
            a = TAU * 1.75 * i / 25
            path.append((0.07 * math.cos(a), 0.07 * math.sin(a), -0.03 + 0.055 * i / 25 + off))
        parts.append(tube("dna", path, 0.0125, mat, 6))
    return hide(join("Spool", parts))


def helix(path, r, turns, thick):
    """ดีเอ็นเอเกลียวคู่ สองสายมีคู่เบสเป็นขั้น ตามเส้นทาง"""
    n = len(path)
    ups, side = [], None
    for i in range(n):
        d = (path[min(i + 1, n - 1)] - path[max(i - 1, 0)]).normalized()
        side = side or d.orthogonal().normalized()
        side = (side - d * side.dot(d)).normalized()
        ups.append((side.copy(), d.cross(side)))

    def at(i, phase):
        a = TAU * turns * i / (n - 1) + phase
        return path[i] + (ups[i][0] * math.cos(a) + ups[i][1] * math.sin(a)) * r
    out = [tube("strand", [at(i, 0) for i in range(n)], thick, "blue", 8), tube("strand", [at(i, 2.5) for i in range(n)], thick, "rose", 8)]
    for i in range(1, n - 1, 3):
        x, y = at(i, 0), at(i, 2.5)
        m = x.lerp(y, 0.5)
        pair = ("ochre", "teal") if i % 2 else ("teal", "ochre")
        out += [tube("base", [x, m], thick * 0.55, pair[0], 5), tube("base", [m, y], thick * 0.55, pair[1], 5)]
    return out


def chromatin(at):
    """ดีเอ็นเอม้วนเก็บบนแกน แล้วถูกเฟืองคลายออกเป็นเกลียวคู่ให้หัวคัดลอกอ่าน"""
    spool = spool_unit()
    # ช่วงมุมหันหน้าเข้าหาผู้ชม (มุม, ระดับ, รัศมี) ของสายที่คลายแล้ว
    for c, (a0, a1, z0, z1, rr) in enumerate(((-168, -20, -1.0, -1.35, 2.2), (-160, -28, 1.35, 1.1, 1.95), (20, 160, -0.6, 0.9, 2.1))):
        def way(t, a0=a0, a1=a1, z0=z0, z1=z1, rr=rr, c=c):
            a = rad(a0 + (a1 - a0) * t)
            return Vector((rr * math.cos(a), rr * math.sin(a), z0 + (z1 - z0) * t + 0.16 * math.sin(t * 7 + c)))
        path = [at + way(0.18 + 0.64 * i / 150) for i in range(151)]
        join("Dna", helix(path, 0.15, 7.5, 0.036))
        # สองปลายยังม้วนอยู่บนแกน เรียงเป็นขด
        for lo, hi in ((-0.12, 0.16), (0.84, 1.12)):
            for i in range(15):
                t = lo + (hi - lo) * i / 14
                p, d = way(t), (way(t + 0.01) - way(t - 0.01)).normalized()
                u = d.orthogonal().normalized()
                turn = i * 1.25
                off = (u * math.cos(turn) + d.cross(u) * math.sin(turn)) * 0.17
                place(spool, at + p + off, d + off * 2, 1.35, turn)
        # เฟืองคลายที่สองปลาย กับหัวคัดลอกตรงกลาง มีไฟแล่น
        for t, big in ((0.18, 0.3), (0.5, 0.0), (0.82, 0.3)):
            p, d = at + way(t), (way(t + 0.01) - way(t - 0.01)).normalized()
            if big:
                moved(ring_gear(big, 20, 0.19, 0.1, "brass"), p, d)
                side = d.cross(Vector((0, 0, 1))).normalized()
                moved(gear(0.17, 11, 0.09, "steel_light", "copper", 4), p + side.cross(d) * 0.46, d)
            else:
                for off, mat, size in ((-0.09, "teal", 0.3), (0.05, "brass", 0.27)):
                    moved(ring_gear(size, 16, 0.19, 0.11, mat), p + d * off, d)
                hot = at + Vector((0.1, -0.1, -0.15)) + (p - at).normalized() * 0.95
                bolt(p - (p - at).normalized() * 0.25, hot, "arc", 0.022, 0.16, seed=c + 3)


def nucleus(at, r=3.0):
    at = Vector(at)
    out = []
    pts, edges, faces = geodesic(r, 3)
    _, big_edges, _ = geodesic(r + 0.03, 2)
    look = ray(rad(26), rad(72))

    def open_side(p, limit):
        return Vector(p).normalized().dot(look) > limit
    # โครงเหล็กสองชั้นต่อเนื่องทั้งลูก แผ่นเปลือกกับเยื่ออยู่เฉพาะฝั่งที่ไม่บังข้างใน
    out.append(beams("frame", [e for e in edges if not open_side((e[0] + e[1]) / 2, 0.62)], 0.022, "steel"))
    out.append(beams("ribs", big_edges, 0.05, "steel_light", 8))
    big_pts, _, _ = geodesic(r + 0.03, 2)
    out += [ball("joint", 0.095, p, "brass", 2) for p in big_pts]
    rnd = random.Random(4)
    skin = [f for f in faces if not open_side(sum(f, Vector()) / 3, 0.42 + rnd.uniform(-0.14, 0.12))]
    out.append(plates("plates", [f for f in skin if rnd.random() < 0.72], 0.1, 0.045, "violet", 0.02))
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=5, radius=r - 0.13)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if open_side(f.calc_center_median(), 0.46)], context="FACES")
    out.append(new_object("film", bm, "film_violet"))
    shell = join("Nucleus", out)
    shell.location = at

    pore = pore_unit()
    holes = [p for i, p in enumerate(pts) if i % 5 == 0]
    for p in holes:
        place(pore, at + p * 1.018, p, 1.25)

    # แกนกลาง นิวคลีโอลัส เครื่องประกอบไรโบโซม
    core = []
    for k, (rr, teeth, z, mat) in enumerate(((0.62, 26, -0.52, "steel"), (0.86, 36, -0.2, "brass"), (0.94, 40, 0.14, "rose"), (0.72, 30, 0.44, "steel"), (0.45, 20, 0.68, "brass"))):
        core.append(moved(gear(rr, teeth, 0.12, mat, "copper", 6), (0, 0, z), spin=k * 0.21))
    core.append(tube("axle", [(0, 0, -1.0), (0, 0, 1.05)], 0.1, "steel_light", 14))
    core.append(ball("heart", 0.3, (0, 0, -0.02), "arc_violet", 3))
    for k in range(6):
        a = TAU * k / 6
        core.append(coil((0.52 * math.cos(a), 0.52 * math.sin(a), -0.42), (0.52 * math.cos(a), 0.52 * math.sin(a), 0.4), 0.085, 9, 0.014))
    engine = join("Nucleolus", core)
    engine.matrix_world = Matrix.Translation(at + Vector((0.1, -0.1, -0.15))) @ Matrix.Rotation(0.32, 4, "Y") @ Matrix.Rotation(0.42, 4, "X")
    for rr, teeth, tilt, mat in ((1.72, 84, (0.5, 0.35), "steel_light"), (2.12, 104, (-0.75, 0.2), "brass")):
        g = ring_gear(rr, teeth, rr * 0.93, 0.09, mat)
        g.matrix_world = Matrix.Translation(at + Vector((0.1, -0.1, -0.15))) @ Matrix.Rotation(tilt[0], 4, "X") @ Matrix.Rotation(tilt[1], 4, "Y")

    chromatin(at)
    return shell


def ribosome_unit():
    """ไรโบโซม หัวเครื่องสองซีกขบกัน สาย mRNA ป้อนผ่านร่องกลาง โปรตีนออกด้านล่าง"""
    parts = [moved(ring_gear(0.062, 9, 0.02, 0.05, "rose"), (0, 0, 0.03)), moved(ring_gear(0.05, 8, 0.02, 0.035, "copper"), (0, 0, 0.098)),
             ball("cap", 0.034, (0, 0, 0.114), "brass", 2, (1, 1, 0.6)), tube("belt", [(-0.1, 0, 0.066), (0, 0, 0.066), (0.1, 0, 0.066)], 0.012, "ochre", 5),
             ball("lamp", 0.02, (0.03, -0.02, 0.066), "arc_warm", 1)]
    return hide(join("Ribosome", parts))


def rough_er(at):
    """ER ขรุขระ เยื่อแผ่นขึงบนโครงห้าชั้น สกรูเกลียวยักษ์เชื่อมชั้น ตรงกับทางเกลียวที่พบในเซลล์จริง"""
    at = Vector(at)
    parts, rnd = [], random.Random(9)
    ribo = ribosome_unit()
    levels = [(3.5 + 0.3 * k, rad(-152 + 4 * k), rad(-36 - 7 * k), rad(46 + 4 * k), rad(134 - 4 * k)) for k in range(5)]
    for k, (r, a0, a1, p0, p1) in enumerate(levels):
        def f(u, v, r=r, a0=a0, a1=a1, p0=p0, p1=p1, k=k):
            a, p = a0 + (a1 - a0) * u, p0 + (p1 - p0) * v
            return ray(a, p) * (r + 0.035 * math.sin(a * 9 + k) * math.sin(p * 7)), (u, v)
        film = grid("film", 48, 22, f, "film_blue")
        parts.append(modify(film, "SOLIDIFY", thickness=0.045, offset=0))
        edge = [ray(a0 + (a1 - a0) * i / 30, p0) * r for i in range(31)] + [ray(a1, p0 + (p1 - p0) * i / 20) * r for i in range(1, 21)]
        edge += [ray(a1 + (a0 - a1) * i / 30, p1) * r for i in range(1, 31)] + [ray(a0, p1 + (p0 - p1) * i / 20) * r for i in range(1, 20)]
        parts.append(tube("rim", edge, 0.05, "steel_light", 8, closed=True))
        for j in range(1, 7):
            a = a0 + (a1 - a0) * j / 7
            parts.append(tube("rib", [ray(a, p0 + (p1 - p0) * i / 18) * (r + 0.02) for i in range(19)], 0.024, "blue", 6))
        for j in range(1, 4):
            p = p0 + (p1 - p0) * j / 4
            parts.append(tube("rib", [ray(a0 + (a1 - a0) * i / 28, p) * (r + 0.02) for i in range(29)], 0.02, "steel", 6))
        for _ in range(150):
            a, p = rnd.uniform(a0 + 0.06, a1 - 0.05), rnd.uniform(p0 + 0.06, p1 - 0.06)
            d = ray(a, p)
            place(ribo, at + d * (r + 0.025), d, 1.15, rnd.uniform(0, 6))
    # สกรูเกลียวกับเพลาทะลุทุกชั้น
    for az, pol in ((-54, 66), (-58, 110), (-96, 88)):
        d = ray(rad(az), rad(pol))
        u = d.orthogonal().normalized()
        v = d.cross(u)
        parts.append(tube("shaft", [d * 3.32, d * 4.98], 0.055, "steel_light", 10))

        def screw(s, t, d=d, u=u, v=v):
            a = s * TAU * 5
            return d * (3.4 + 1.45 * s) + (u * math.cos(a) + v * math.sin(a)) * (0.05 + 0.19 * t), (s, t)
        parts.append(modify(grid("screw", 130, 1, screw, "copper"), "SOLIDIFY", thickness=0.03, offset=0))
        parts.append(moved(gear(0.24, 16, 0.07, "brass"), d * 4.98, d))
    ob = join("RoughEr", parts)
    ob.location = at
    # สาย mRNA ร้อยผ่านไรโบโซมด้านนอก
    for k in range(5):
        a, p = rad(-68 - k * 15), rad(64 + (k * 23) % 52)
        path = [at + ray(a + 0.02 * i, p + 0.05 * math.sin(i * 0.7)) * 4.8 for i in range(16)]
        tube("mrna", path, 0.016, "ochre", 5)
    return ob


def smooth_er(at):
    """ER เรียบ ท่อเยื่อต่อกันด้วยหน้าแปลน หัวฉีดไขมันอยู่ตามข้อต่อ"""
    rnd = random.Random(12)
    nodes = []
    while len(nodes) < 13:
        p = Vector([rnd.uniform(-1, 1) for _ in range(3)])
        if p.length < 1 and all((p - q).length > 0.62 for q in nodes):
            nodes.append(p)
    nodes = [Vector((p.x * 1.25, p.y * 0.8, p.z * 0.85)) for p in nodes]
    parts, seen = [], set()
    for i, a in enumerate(nodes):
        parts.append(ball("hub", 0.15, a, "film_mint", 3))
        parts.append(ring_at(a, rnd, 0.17))
        for j in sorted(range(len(nodes)), key=lambda j: (nodes[j] - a).length)[1:4]:
            key = (min(i, j), max(i, j))
            if key in seen:
                continue
            seen.add(key)
            b = nodes[j]
            bend = Vector([rnd.uniform(-0.12, 0.12) for _ in range(3)])
            path = [a.lerp(b, t / 10) + bend * math.sin(math.pi * t / 10) for t in range(11)]
            parts.append(tube("pipe", path, 0.085, "film_mint", 12))
            parts.append(tube("core", path, 0.022, "copper", 6))
            for t in (2, 5, 8):
                parts.append(flange(path[t], path[t + 1] - path[t - 1], 0.078, "steel_light" if t == 5 else "teal", 6))
    ob = join("SmoothEr", parts)
    ob.location = at
    return ob


def ring_at(p, rnd, r):
    n = Vector([rnd.uniform(-1, 1) for _ in range(3)]).normalized()
    return moved(ring_gear(r, 18, r * 0.78, 0.05, "brass"), p, n)


def golgi(at, normal):
    """กอลจิ จานเยื่อโค้งหกใบ ขอบเป็นเฟืองขบกับเพลาข้าง หมุนส่งของจากใบรับไปใบส่ง"""
    parts = []
    for k in range(6):
        z, r = -0.6 + 0.24 * k, (1.15, 1.4, 1.55, 1.5, 1.36, 1.12)[k]
        mat = ("film_g1", "film_g1", "film_g2", "film_g2", "film_g3", "film_g3")[k]
        trim = ("brass", "ochre", "orange", "copper", "rose", "rose")[k]

        def f(u, v, r=r, z=z):
            rr = 0.2 + (r * 0.94 - 0.2) * v
            return Vector((rr * math.cos(u * TAU), rr * math.sin(u * TAU), z - 0.2 * (rr / 1.5) ** 2)), (u, v)
        parts.append(modify(grid("dish", 64, 10, f, mat, wrap_u=True), "SOLIDIFY", thickness=0.05, offset=0))
        rim = z - 0.2 * (r * 0.94 / 1.5) ** 2
        parts.append(moved(ring_gear(r + 0.06, round(r * 34), r * 0.92, 0.085, trim), (0, 0, rim), spin=k * 0.07))
        for j in range(9):
            a = TAU * j / 9 + k * 0.3
            parts.append(tube("arm", [Vector((q * math.cos(a), q * math.sin(a), z - 0.2 * (q / 1.5) ** 2 + 0.035)) for q in (0.15, r * 0.4, r * 0.7, r * 0.93)], 0.02, "steel", 6))
    parts.append(tube("axle", [(0, 0, -1.0), (0, 0, 0.95)], 0.12, "steel_light", 16))
    parts.append(moved(gear(0.34, 18, 0.1, "brass"), (0, 0, 0.92)))
    parts.append(moved(gear(0.3, 16, 0.1, "steel"), (0, 0, -0.98)))
    for a in (0.6, 2.7, 4.6):
        x, y = 1.76 * math.cos(a), 1.76 * math.sin(a)
        parts.append(tube("side", [(x, y, -1.0), (x, y, 0.75)], 0.045, "steel_light", 10))
        for k in range(6):
            r = (1.15, 1.4, 1.55, 1.5, 1.36, 1.12)[k]
            z = -0.6 + 0.24 * k - 0.2 * (r * 0.94 / 1.5) ** 2
            parts.append(moved(gear(1.76 - r - 0.02, max(9, round((1.76 - r) * 34)), 0.07, "steel_light" if k % 2 else "brass", "copper", 4), (x, y, z), spin=k))
    ob = join("Golgi", parts)
    q = Vector(normal).to_track_quat("Z", "Y").to_matrix().to_4x4()
    ob.matrix_world = Matrix.Translation(Vector(at)) @ q
    return ob

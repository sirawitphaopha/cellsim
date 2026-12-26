"""ER ขรุขระ ER เรียบ และกอลจิ"""
from dive_kit import *  # noqa: F403
from dive_train import tag, tiny

# จุดบนท่อ ER เรียบที่ติดเครื่องเพิ่มได้ (จุด ทิศท่อ ทิศออก)
SER_SPOTS = []

ER_IN, ER_STEP, ER_N = 13.0, 0.75, 6
AZ = (math.radians(-148), math.radians(-44))
POL = (math.radians(50), math.radians(130))


def ray(az, pol):
    return Vector((math.sin(pol) * math.sin(az), -math.sin(pol) * math.cos(az), math.cos(pol)))


def polysome():
    """พอลิโซม ไรโบโซมเก้าตัว ตัวละ 10 เซนติเมตร (ของจริง 25 นาโนเมตร) อ่าน mRNA เส้นเดียวกันเป็นก้นหอย
    ใต้ทุกตัวมีช่องส่งโปรตีนทะลุเยื่อ"""
    st, br, tl, parts, rope = Frame("steel"), Frame("brass"), Frame("teal"), [], []
    for i in range(9):
        t = i * 0.62
        x, y = (0.16 + 0.035 * i) * math.cos(t), (0.16 + 0.035 * i) * math.sin(t)
        parts.append(tag(tiny(0.047, 13, 0.034, "rose", (x, y, 0.045), t), x, y, 0.9))
        parts.append(tag(tiny(0.037, 10, 0.02, "copper", (x, y, 0.09), t), x, y, -1.17))
        gx, gy = x + 0.058 * math.cos(t), y + 0.058 * math.sin(t)
        parts.append(tag(tiny(0.0125, 8, 0.012, "brass", (gx, gy, 0.068), t), gx, gy, 3.2))
        st.disc((x, y, 0.012), (0, 0, 1), 0.026, 0.022, 0.012, 8)
        tl.disc((x, y, 0.0), (0, 0, 1), 0.034, 0.008, 0.022, 10)
        for k in range(3):
            a = TAU * k / 3 + t
            st.box((x + 0.03 * math.cos(a), y + 0.03 * math.sin(a), 0.02), (x + 0.026 * math.cos(a), y + 0.026 * math.sin(a), 0.1), 0.006, 0.006)
            br.bolt((x + 0.028 * math.cos(a), y + 0.028 * math.sin(a), 0.004), (0, 0, 1), 0.0035)
        rope.append((x, y, 0.069))
        parts.append(ball("lamp", 0.006, (x + 0.02, y, 0.106), "arc_warm", 1))
    parts.append(tube("mrna", rope, 0.005, "ochre", 5))
    return join("Polysome", [st.done(), br.done(), tl.done(), *parts])


def polysome_low():
    f = Frame("rose")
    for i in range(9):
        t = i * 0.62
        f.disc(((0.16 + 0.035 * i) * math.cos(t), (0.16 + 0.035 * i) * math.sin(t), 0.055), (0, 0, 1), 0.05, 0.1, 0, 5)
    return f.done()


def er_low(r, a0, a1, p0, p1):
    f = Frame("steel_light")
    ring = [(a0, p0, a1, p0), (a1, p0, a1, p1), (a1, p1, a0, p1), (a0, p1, a0, p0)]
    for x0, y0, x1, y1 in ring:
        f.path([ray(x0 + (x1 - x0) * i / 12, y0 + (y1 - y0) * i / 12) * (r + 0.1) for i in range(13)], 0.2, 0.08)
    return join("low", [f.done(), grid("film", 14, 10, lambda u, v: (ray(a0 + (a1 - a0) * u, p0 + (p1 - p0) * v) * (r + 0.1), (u, v)), "film_blue")])


def cop_cage():
    """กรงโปรตีนโคต กว้าง 24 เซนติเมตร (ของจริง 60 นาโนเมตร) ปั้นถุงจากเยื่อ มีเฟืองรัดคอถุง"""
    f, nuts = Frame("steel_light"), Frame("brass")
    pts, edges, _ = geodesic(0.12, 2)
    for a, b in edges:
        if a.z > -0.07 and b.z > -0.07:
            f.box(a, b, 0.006, 0.008, a)
    for p in pts:
        if p.z > -0.07:
            nuts.disc(p, p, 0.009, 0.006, 0, 6)
    return join("CopCage", [f.done(), nuts.done(), ball("film", 0.113, mat="film_peach", detail=2), tag(tiny(0.085, 26, 0.014, "copper", (0, 0, -0.095), 0, 0, True), 0, 0, 0.7), tag(tiny(0.02, 8, 0.014, "steel_light", (0.105, 0, -0.095), 0, 0, True), 0.105, 0, -2.3)])


def er_sheet(k):
    """แผ่น ER หนึ่งแผ่น เยื่อสองชั้นห่าง 20 เซนติเมตร (ของจริง 50 นาโนเมตร) ค้ำด้วยโครงถัก"""
    r = ER_IN + ER_STEP * k
    a0, a1, p0, p1 = AZ[0] + 0.05 * k, AZ[1] - 0.06 * k, POL[0] + 0.03 * k, POL[1] - 0.03 * k
    f, thin, nuts = Frame("steel_light"), Frame("blue"), Frame("brass")

    def line(rr, n, fixed, vertical):
        if vertical:
            return [ray(fixed, p0 + (p1 - p0) * i / n) * rr for i in range(n + 1)]
        return [ray(a0 + (a1 - a0) * i / n, fixed) * rr for i in range(n + 1)]
    for j in range(9):
        a = a0 + (a1 - a0) * j / 8
        (f if j in (0, 8) else thin).lattice(line(r, 26, a, True), line(r + 0.2, 26, a, True), 0.045 if j in (0, 8) else 0.026)
    for j in range(6):
        p = p0 + (p1 - p0) * j / 5
        (f if j in (0, 5) else thin).lattice(line(r, 34, p, False), line(r + 0.2, 34, p, False), 0.045 if j in (0, 5) else 0.026)
    for j in range(9):
        for i in range(6):
            d = ray(a0 + (a1 - a0) * j / 8, p0 + (p1 - p0) * i / 5)
            nuts.disc(d * (r + 0.215), d, 0.07, 0.02, 0, 8).ring(d * (r + 0.225), d, 0.05, 4, 0.01)
    parts = [f.done(), thin.done(), nuts.done()]
    for rr in (r + 0.02, r + 0.18):
        parts.append(grid("film", 30, 20, lambda u, v, rr=rr: (ray(a0 + (a1 - a0) * u, p0 + (p1 - p0) * v) * rr, (u, v)), "film_blue"))
    return join(f"ErSheet{k}", parts), (r, a0, a1, p0, p1)


def screw():
    """ทางเกลียวเชื่อมชั้น แบบที่พบใน ER จริง เป็นสกรูลำเลียงหมุนในกรอบเสา แกนตาม z"""
    length = ER_STEP * (ER_N - 1) + 0.7
    n = 150
    bm = bmesh.new()
    rows = []
    for i in range(n + 1):
        a, z = TAU * 6 * i / n, length * i / n
        rows.append([bm.verts.new((q * math.cos(a), q * math.sin(a), z + dz)) for q, dz in ((0.07, 0), (0.34, 0), (0.34, 0.03), (0.07, 0.03))])
    for x, y in zip(rows, rows[1:]):
        for k in range(4):
            bm.faces.new((x[k], x[(k + 1) % 4], y[(k + 1) % 4], y[k]))
    return join("ErScrew", [new_object("blade", bm, "copper", smooth=False), tube("shaft", [(0, 0, -0.25), (0, 0, length + 0.25)], 0.08, "steel_light", 10)])


def screw_cage():
    length = ER_STEP * (ER_N - 1) + 0.7
    f, nuts = Frame("steel_light"), Frame("brass")
    for k in range(4):
        a = TAU * k / 4 + 0.4
        f.box((0.4 * math.cos(a), 0.4 * math.sin(a), -0.1), (0.4 * math.cos(a), 0.4 * math.sin(a), length + 0.1), 0.05, 0.05, (math.cos(a), math.sin(a), 0))
    for i in range(ER_N + 1):
        z = length * i / ER_N
        f.disc((0, 0, z), (0, 0, 1), 0.46, 0.05, 0.37, 18)
        nuts.ring((0, 0, z + 0.025), (0, 0, 1), 0.42, 10, 0.014)
    return join("ErCage", [f.done(), nuts.done()])


def build_rough_er(centre):
    c = Matrix.Translation(centre)
    KINDS.add("Polysome", polysome(), 5, "PolysomeLow", 19)
    KINDS.add("PolysomeLow", polysome_low())
    KINDS.add("CopCage", cop_cage(), 9, "CopLow", 26)
    KINDS.add("CopLow", ball("low", 0.12, mat="ochre", detail=1))
    rnd = random.Random(9)
    for k in range(ER_N):
        ob, box = er_sheet(k)
        r, a0, a1, p0, p1 = box
        KINDS.add(ob.name, ob, 15, f"ErLow{k}", 90)
        KINDS.add(f"ErLow{k}", er_low(*box))
        KINDS.put(ob.name, c)
        for side in (1, -1):
            taken = []
            for _ in range(1500):
                if len(taken) >= 170:
                    break
                d = ray(rnd.uniform(a0 + 0.045, a1 - 0.045), rnd.uniform(p0 + 0.05, p1 - 0.05))
                if any((d - q).length < 0.92 / r for q in taken):
                    continue
                taken.append(d)
                m = c @ pose(d * (r + (0.205 if side > 0 else -0.005)), d * side, rnd.uniform(0, 6))
                if len(taken) % 3 == 0:
                    KINDS.put(f"Movement{len(taken) % 2}", m @ Matrix.Translation((0, 0, 0.03)))
                else:
                    KINDS.put("Polysome", m)
        for i in range(26):
            # จุดส่งออกไปกอลจิ ถุงในกรงแตกหน่อจากขอบแผ่น
            p = p0 + (p1 - p0) * (i + 0.5) / 26
            KINDS.put("CopCage", c @ pose(ray(a1 + 0.012, p) * (r + 0.1), ray(a1 + 0.3, p) - ray(a1, p), i))
    KINDS.add("ErScrew", screw(), 60)
    KINDS.add("ErCage", screw_cage(), 60)
    KINDS.add("ErCog", cog(0.55, teeth_for(0.55, 0.16), 0.12, "brass", 5), 60)
    KINDS.add("ErPinion", cog(0.24, teeth_for(0.24, 0.16), 0.12, "copper", 4), 60)
    for az, pol, w in ((-70, 74, 0.6), (-118, 100, -0.6), (-96, 62, 0.6)):
        d = ray(math.radians(az), math.radians(pol))
        m = c @ pose(d * (ER_IN - 0.3), d)
        length = ER_STEP * (ER_N - 1) + 0.7
        KINDS.put("ErScrew", m, w)
        KINDS.put("ErCage", m)
        KINDS.put("ErCog", m @ Matrix.Translation((0, 0, length + 0.3)), w)
        KINDS.put("ErPinion", m @ Matrix.Translation((0.765, 0, length + 0.3)), -w * 0.55 / 0.24)


def build_smooth_er(centre):
    """ER เรียบ เครือข่ายท่อโครงเหล็กหุ้มเยื่อ มีสกรูลำเลียงในท่อ"""
    rnd = random.Random(12)
    nodes = []
    while len(nodes) < 13:
        p = Vector([rnd.uniform(-1, 1) for _ in range(3)])
        if p.length < 1 and all((p - q).length > 0.62 for q in nodes):
            nodes.append(p)
    nodes = [Vector((p.x * 5, p.y * 3.2, p.z * 3.4)) for p in nodes]
    f, thin, nuts, films, screws, seen = Frame("steel_light"), Frame("teal"), Frame("brass"), [], [], set()
    for i, a in enumerate(nodes):
        films.append(ball("hub", 0.5, a, "film_mint", 2))
        _, edges, _ = geodesic(0.53, 1)
        for p, q in edges:
            f.box(a + p, a + q, 0.045, 0.06, p)
        for j in sorted(range(len(nodes)), key=lambda j: (nodes[j] - a).length)[1:4]:
            pair = (min(i, j), max(i, j))
            if pair in seen:
                continue
            seen.add(pair)
            b = nodes[j]
            bend = Vector([rnd.uniform(-0.4, 0.4) for _ in range(3)])
            path = [a.lerp(b, t / 16) + bend * math.sin(math.pi * t / 16) for t in range(17)]
            films.append(tube("pipe", path, 0.28, "film_mint", 12))
            for t in range(2, 15, 2):
                d = (path[t + 1] - path[t - 1]).normalized()
                f.disc(path[t], d, 0.33, 0.05, 0.28, 16)
                if t % 4 == 0:
                    f.disc(path[t] + d * 0.06, d, 0.4, 0.04, 0.28, 16)
                    nuts.ring(path[t] + d * 0.08, d, 0.365, 10, 0.016)
            d0 = (b - a).normalized()
            u = d0.orthogonal().normalized()
            v = d0.cross(u)
            for t in range(1, 16):
                for k in range(6):
                    out = (u * math.cos(TAU * (k + 0.5) / 6) + v * math.sin(TAU * (k + 0.5) / 6))
                    SER_SPOTS.append((path[t] + out * 0.29, d0, out))
            for k in range(6):
                o = (u * math.cos(TAU * k / 6) + v * math.sin(TAU * k / 6)) * 0.3
                thin.path([p + o for p in path], 0.022, 0.03)
            n = 90
            screws.append(tube("screw", [path[min(15, i * 16 // n)].lerp(path[min(16, i * 16 // n + 1)], (i * 16 / n) % 1) + (u * math.cos(TAU * 9 * i / n) + v * math.sin(TAU * 9 * i / n)) * 0.14 for i in range(n)], 0.022, "copper", 4))
    KINDS.add("SmoothEr", join("SmoothEr", [f.done(), thin.done(), nuts.done(), *films, *screws]))
    SER_SPOTS[:] = [(p + centre, d, o) for p, d, o in SER_SPOTS]
    KINDS.put("SmoothEr", Matrix.Translation(centre))


GOLGI = ((3.0, "film_g1", "brass"), (3.6, "film_g1", "ochre"), (4.0, "film_g2", "orange"), (3.9, "film_g2", "copper"), (3.5, "film_g3", "rose"), (2.9, "film_g3", "rose"))
SPAN, GAPZ, PITCH = 4.62, 0.62, 0.23


def golgi_disc(k):
    """จานซิสเทอร์นา ขอบเป็นฟันเฟือง หน้าจานเป็นเยื่อบนโครงซี่โค้ง"""
    r, film, trim = GOLGI[k]
    f, nuts = Frame("steel"), Frame("brass")
    dish = lambda q: -0.22 * (q / 4) ** 2  # noqa: E731
    for s in range(12):
        a = TAU * s / 12
        top = [Vector((q * math.cos(a), q * math.sin(a), dish(q) + 0.09)) for q in [0.5 + (r * 0.92 - 0.5) * i / 8 for i in range(9)]]
        f.lattice(top, [Vector((p.x, p.y, p.z - 0.18)) for p in top], 0.04)
    for q in (0.55, r * 0.5, r * 0.75):
        f.disc((0, 0, dish(q) + 0.1), (0, 0, 1), q + 0.05, 0.04, q - 0.05, 32)
    nuts.ring((0, 0, dish(0.55) + 0.12), (0, 0, 1), 0.55, 16, 0.03)
    nuts.ring((0, 0, dish(r * 0.9) + 0.11), (0, 0, 1), r * 0.9, 36, 0.025)
    parts = [f.done(), nuts.done(), moved(ring_gear(r, teeth_for(r, PITCH), r * 0.9, 0.2, trim, bevel=False), (0, 0, dish(r * 0.95)))]
    for dz in (-0.075, 0.075):
        parts.append(grid("film", 40, 6, lambda u, v, dz=dz: (Vector(((0.4 + (r * 0.92 - 0.4) * v) * math.cos(u * TAU), (0.4 + (r * 0.92 - 0.4) * v) * math.sin(u * TAU), dish(0.4 + (r * 0.92 - 0.4) * v) + dz)), (u, v)), film, wrap_u=True))
    return join(f"GolgiDisc{k}", parts)


def golgi_frame():
    f, nuts = Frame("steel_light"), Frame("brass")
    top = GAPZ * 5 + 0.7
    for z in (-0.8, top):
        f.disc((0, 0, z), (0, 0, 1), 0.7, 0.16, 0.24, 24)
        nuts.ring((0, 0, z + 0.08), (0, 0, 1), 0.55, 12, 0.04)
        for k in range(3):
            a = TAU * k / 3
            c, s = math.cos(a), math.sin(a)
            f.girder((0.6 * c, 0.6 * s, z), (SPAN * c, SPAN * s, z), 0.3, 14)
            f.disc((SPAN * c, SPAN * s, z), (0, 0, 1), 0.3, 0.16, 0.12, 16)
    parts = [f.done(), nuts.done(), tube("axle", [(0, 0, -1.1), (0, 0, top + 0.3)], 0.24, "steel", 18)]
    for k in range(3):
        a = TAU * k / 3
        parts.append(tube("side", [(SPAN * math.cos(a), SPAN * math.sin(a), -1.0), (SPAN * math.cos(a), SPAN * math.sin(a), top + 0.2)], 0.11, "steel_light", 12))
    return join("GolgiFrame", parts)


def build_golgi(centre, normal):
    m = pose(centre, normal) @ Matrix.Translation((0, 0, -GAPZ * 2.5))
    KINDS.add("GolgiFrame", golgi_frame())
    KINDS.put("GolgiFrame", m)
    for k, (r, _, _) in enumerate(GOLGI):
        KINDS.add(f"GolgiDisc{k}", golgi_disc(k))
        # เพลาข้างหมุนเท่ากันทุกชั้น จานจึงเร็วช้าตามอัตราทดจริง
        side, w = SPAN - r + 0.05, 0.35
        KINDS.put(f"GolgiDisc{k}", m @ Matrix.Translation((0, 0, GAPZ * k)), -w * side / r)
        KINDS.add(f"GolgiPinion{k}", cog(side, teeth_for(side, PITCH), 0.2, "brass" if k % 2 else "steel_light", 5, "copper"), 70)
        z = GAPZ * k - 0.22 * (r * 0.95 / 4) ** 2
        for q in range(3):
            a = TAU * q / 3
            KINDS.put(f"GolgiPinion{k}", m @ Matrix.Translation((SPAN * math.cos(a), SPAN * math.sin(a), z)), w)

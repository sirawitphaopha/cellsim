"""ปั้นออร์แกเนลล์ของโหมดจำลอง และของที่วิ่งขนส่งในเซลล์
รัน: blender --background --factory-startup --python blender/build_organelles.py
เขียนพิกัดแบบเว็บ (y ชี้ขึ้น) แล้วแปลงด้วย w() ให้เทียบกับแผนผังใน rust/core/src/layout.rs ได้ตรง"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa: E402,F403

NUCLEUS = 3.0


def w(x, y, z):
    return Vector((x, -z, y))


def ray(az, polar):
    """ทิศจากมุมรอบแกนตั้ง (ศูนย์คือ +z ของเว็บ) กับมุมจากยอด"""
    return w(math.sin(polar) * math.sin(az), math.cos(polar), math.sin(polar) * math.cos(az))


def rad(d):
    return math.radians(d)


# ช่องผ่าของนิวเคลียส หันมาทางขวาหน้า
CUT = (rad(-20), rad(78), rad(28), rad(112))


def in_cut(az, polar, pad=0.0):
    a = (az + math.pi) % TAU - math.pi
    return CUT[0] - pad < a < CUT[1] + pad and CUT[2] - pad < polar < CUT[3] + pad


def dome_shell(r, thick, mat):
    """เปลือกทรงกลมเว้นช่องผ่า ขอบหนาเห็นเป็นผนัง"""
    nu, nv = 72, 40
    bm = bmesh.new()
    vs = [[bm.verts.new(ray(TAU * i / nu + CUT[0], math.pi * j / nv) * r) for i in range(nu)] for j in range(1, nv)]
    top, low = bm.verts.new(w(0, r, 0)), bm.verts.new(w(0, -r, 0))
    for j in range(nv - 2):
        for i in range(nu):
            if in_cut(TAU * (i + 0.5) / nu + CUT[0], math.pi * (j + 1.5) / nv):
                continue
            bm.faces.new((vs[j][i], vs[j + 1][i], vs[j + 1][(i + 1) % nu], vs[j][(i + 1) % nu]))
    for i in range(nu):
        bm.faces.new((top, vs[0][i], vs[0][(i + 1) % nu]))
        bm.faces.new((low, vs[-1][(i + 1) % nu], vs[-1][i]))
    for v in [v for v in bm.verts if not v.link_faces]:
        bm.verts.remove(v)
    ob = new_object("shell", bm, mat)
    clean(ob)
    if ob.data.polygons[0].normal.dot(ob.data.polygons[0].center) < 0:
        ob.data.flip_normals()
    return modify(ob, "SOLIDIFY", thickness=thick, offset=-1.0)


def pore(d, r):
    """รูนิวเคลียส วงแหวนแปดกลีบ"""
    u = d.orthogonal().normalized()
    v = d.cross(u)
    c = d * (r + 0.02)
    ring = [c + (u * math.cos(TAU * i / 16) + v * math.sin(TAU * i / 16)) * 0.13 for i in range(16)]
    parts = [tube("ring", ring, 0.04, "brass", 6, closed=True)]
    for k in range(8):
        a = TAU * k / 8
        parts.append(ball("lobe", 0.045, c + (u * math.cos(a) + v * math.sin(a)) * 0.15 + d * 0.03, "ochre", 1))
    parts.append(ball("hole", 0.1, c - d * 0.03, "dark", 2, (1, 1, 1)))
    return parts


def fib(i, n):
    y = 1 - 2 * (i + 0.5) / n
    a = i * 2.399963229728653
    r = math.sqrt(1 - y * y)
    return w(r * math.cos(a), y, r * math.sin(a))


def nucleus():
    parts = [dome_shell(NUCLEUS, 0.07, "envelope"), dome_shell(NUCLEUS - 0.16, 0.06, "envelope_in")]
    # สันโครงบนโดมกับขอบช่องผ่า
    rim = []
    a0, a1, p0, p1 = CUT
    for k in range(20):
        rim.append(ray(a0 + (a1 - a0) * k / 20, p0) * (NUCLEUS - 0.06))
    for k in range(20):
        rim.append(ray(a1, p0 + (p1 - p0) * k / 20) * (NUCLEUS - 0.06))
    for k in range(20):
        rim.append(ray(a1 - (a1 - a0) * k / 20, p1) * (NUCLEUS - 0.06))
    for k in range(20):
        rim.append(ray(a0, p1 - (p1 - p0) * k / 20) * (NUCLEUS - 0.06))
    parts.append(tube("rim", rim, 0.13, "envelope", 10, closed=True))
    for i in range(95):
        d = fib(i, 95).normalized()
        az, polar = math.atan2(d.x, -d.y), math.acos(max(-1, min(1, d.z)))
        if in_cut(az, polar, 0.12):
            continue
        parts += pore(d, NUCLEUS)
    # นิวคลีโอลัส ก้อนพรุนที่สร้างไรโบโซม
    core = ball("core", 0.8, w(-0.35, -0.25, -0.3), "nucleolus", 4)
    for v in core.data.vertices:
        d = v.co - w(-0.35, -0.25, -0.3)
        d *= 1 + 0.09 * math.sin(d.x * 9) * math.sin(d.y * 8 + 1) + 0.06 * math.sin(d.z * 13)
        v.co = d + w(-0.35, -0.25, -0.3)
    parts.append(core)
    random.seed(8)
    for i in range(26):
        d = fib(i, 26).normalized()
        parts.append(ball("grain", 0.07, w(-0.35, -0.25, -0.3) + d * 0.84, "ribo", 1))
    # โครมาทิน เส้นขดในเขตของตัวเอง แต่ละเขตคือโครโมโซมหนึ่งแท่ง
    for c in range(9):
        home = fib(c, 9).normalized() * 1.85
        if home.length < 0.1:
            continue
        p, d, path = home.copy(), fib(c * 3 + 1, 27).normalized(), []
        for _ in range(70):
            d = (d + Vector([random.uniform(-0.75, 0.75) for _ in range(3)]) - (p - home) * 0.55).normalized()
            p = p + d * 0.17
            if p.length > 2.55:
                p = p.normalized() * 2.55
            away = p - w(-0.35, -0.25, -0.3)
            if away.length < 1.02:
                p = w(-0.35, -0.25, -0.3) + away.normalized() * 1.02
            path.append(p.copy())
        smooth = [sum((path[max(0, min(len(path) - 1, i + k))] for k in (-1, 0, 1)), Vector()) / 3 for i in range(len(path))]
        parts.append(tube("chromatin", smooth, 0.062, ("dna_a", "dna_b", "dna_c")[c % 3], 6, radii=[1 + 0.22 * (i % 2) for i in range(len(smooth))]))
    return join("Nucleus", parts)


def sheet(r, az, polar, wave, mat):
    """แผ่นถุงแบนโค้งรอบนิวเคลียส ขอบมนพอง"""
    faces = []
    for side in (1, -1):
        def f(u, v, side=side):
            eu, ev = min(u, 1 - u) * 2, min(v, 1 - v) * 2
            edge = min(1.0, min(eu * 5.5, ev * 4.0))
            half = 0.075 * math.sqrt(max(0.0, 1 - (1 - edge) ** 2)) + 0.02 * (1 - edge) * edge * 4
            # มุมแผ่นมน
            a = az[0] + (az[1] - az[0]) * u
            p = polar[0] + (polar[1] - polar[0]) * (0.5 + (v - 0.5) * (0.62 + 0.38 * math.sin(math.pi * u) ** 0.5))
            rr = r + 0.07 * math.sin(a * 7 + wave) * math.sin(p * 6 + wave * 2) + side * half
            return ray(a, p) * rr, (u * 3, v * 2)
        faces.append(grid("face", 40, 20, f, mat))
    ob = join("sheet", faces)
    clean(ob, 2e-3)
    return ob


def rough_er():
    """ER ขรุขระ แผ่นซ้อนห้าชั้น มีทางลาดเกลียวเชื่อมชั้นแบบอาคารจอดรถ ตามที่พบในเซลล์จริง"""
    parts = []
    levels = [(3.42 + 0.36 * k, (rad(-158 + 5 * k), rad(-42 - 5 * k)), (rad(50 + 3 * k), rad(130 - 3 * k))) for k in range(5)]
    for k, (r, az, polar) in enumerate(levels):
        parts.append(sheet(r, az, polar, k * 1.3, "er"))
    for a0, p0 in ((rad(-76), rad(76)), (rad(-120), rad(102))):
        axis = ray(a0, p0)
        u = axis.orthogonal().normalized()
        v = axis.cross(u)

        def ramp(s, t):
            a = s * TAU * 4
            return axis * (3.42 + 1.44 * s + 0.0) + (u * math.cos(a) + v * math.sin(a)) * (0.09 + 0.24 * t), (s, t)
        strip = grid("ramp", 96, 2, ramp, "er")
        parts.append(modify(strip, "SOLIDIFY", thickness=0.07, offset=0.0))
    random.seed(21)
    for i in range(250):
        k = random.randrange(5)
        r, az, polar = levels[k]
        a, p = random.uniform(az[0] + 0.12, az[1] - 0.12), random.uniform(polar[0] + 0.24, polar[1] - 0.24)
        side = 1 if k == 4 or random.random() < 0.6 else -1
        d = ray(a, p)
        c = d * (r + side * 0.125 + 0.07 * math.sin(a * 7 + k * 1.3) * math.sin(p * 6 + k * 2.6))
        parts.append(ball("r", 0.062, c, "ribo", 2))
        parts.append(ball("r", 0.044, c + d * side * 0.062, "rose", 1))
    return join("RoughEr", parts)


def smooth_er():
    """ER เรียบ ท่อต่อกันเป็นร่างแห ไม่มีไรโบโซม"""
    random.seed(5)
    nodes = []
    while len(nodes) < 20:
        p = Vector([random.uniform(-1, 1) for _ in range(3)])
        if p.length < 1 and all((p - q).length > 0.52 for q in nodes):
            nodes.append(p)
    nodes = [w(p.x * 1.55, p.y * 0.95, p.z * 1.35) for p in nodes]
    parts, seen = [], set()
    for i, a in enumerate(nodes):
        for j in sorted(range(len(nodes)), key=lambda j: (nodes[j] - a).length)[1:4]:
            key = (min(i, j), max(i, j))
            if key in seen:
                continue
            seen.add(key)
            b = nodes[j]
            bend = Vector([random.uniform(-0.16, 0.16) for _ in range(3)])
            path = [a.lerp(b, t / 8) + bend * math.sin(math.pi * t / 8) for t in range(9)]
            parts.append(tube("t", path, 0.095, "ser", 8, radii=[1.35, 1.15, 1, 0.92, 0.9, 0.92, 1, 1.15, 1.35]))
        parts.append(ball("n", 0.15, a, "ser", 2))
    return join("SmoothEr", parts)


def golgi():
    """กอลจิ ถุงแบนหกชั้นซ้อนโค้ง ชั้นรับ (cis) อยู่ทาง -y ของ Blender แกน z ไล่จากรับไปส่ง"""
    parts = []
    for k in range(6):
        z, size = -0.62 + 0.25 * k, 1.25 - 0.09 * abs(k - 2)
        mat = ("golgi_a", "golgi_a", "golgi_b", "golgi_b", "golgi_c", "golgi_c")[k]
        for side in (1, -1):
            def f(u, v, side=side):
                a, t = u * TAU, 1 - (1 - v) ** 1.6
                rr = size * t * (1 + 0.07 * math.sin(a * 3 + k) + 0.04 * math.sin(a * 7 + k * 2))
                x, y = rr * math.cos(a), rr * 0.72 * math.sin(a)
                half = (0.045 + 0.055 * math.exp(-((t - 0.9) / 0.09) ** 2)) * math.sqrt(max(0, 1 - t ** 16))
                return Vector((x, y, z - 0.34 * (x * x + y * y) / 1.5 + side * half)), (u, v)
            parts.append(grid("c", 44, 12, f, mat, wrap_u=True))
        for i in range(7):
            a = TAU * i / 7 + k * 0.9
            rr = size * 1.13
            x, y = rr * math.cos(a), rr * 0.72 * math.sin(a)
            parts.append(ball("bud", 0.085 + 0.02 * (i % 2), (x, y, z - 0.34 * (x * x + y * y) / 1.5), mat, 2))
    ob = join("Golgi", parts)
    clean(ob, 1e-3)
    return ob


def cut_ball(r, mat, inner, thick=0.05):
    """ทรงกลมผ่าเสี้ยวให้เห็นข้างใน ช่องผ่าหันขึ้นและออกหน้า"""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=18, radius=r)
    gone = [f for f in bm.faces if f.calc_center_median().normalized().dot(Vector((0.35, -0.7, 0.62)).normalized()) > 0.62]
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    ob = new_object("skin", bm, mat)
    ob.data.materials.append(material(inner))
    return modify(ob, "SOLIDIFY", thickness=thick, offset=-1.0, material_offset=1)


def lysosome():
    """ไลโซโซม ถังย่อยที่มีเอนไซม์กับเศษของที่กำลังย่อย"""
    parts = [cut_ball(0.52, "lyso", "moss_light")]
    random.seed(2)
    for i in range(20):
        p = Vector([random.uniform(-0.3, 0.3) for _ in range(3)])
        parts.append(ball("e", random.uniform(0.05, 0.1), p, ("ochre", "rose", "moss", "ivory")[i % 4], 2, (1, random.uniform(0.6, 1), 1)))
    for i in range(14):
        d = fib(i, 14).normalized()
        if d.dot(Vector((0.35, -0.7, 0.62)).normalized()) < 0.55:
            parts.append(ball("pump", 0.05, d * 0.53, "brass", 1))
    return join("Lysosome", parts)


def peroxisome():
    """เพอร์ออกซิโซม มีแกนผลึกของเอนไซม์อยู่กลาง"""
    parts = [cut_ball(0.42, "brass", "ivory", 0.045)]
    for x in range(-2, 3):
        for y in range(-2, 3):
            if abs(x) + abs(y) > 3:
                continue
            bm = bmesh.new()
            bmesh.ops.create_cube(bm, size=1)
            bmesh.ops.transform(bm, matrix=Matrix.Translation((x * 0.075, y * 0.075, 0)) @ Matrix.Diagonal((0.058, 0.058, 0.36, 1)), verts=bm.verts)
            parts.append(new_object("rod", bm, "steel", smooth=False))
    return join("Peroxisome", parts)


def centrosome():
    """เซนทริโอลสองท่อนตั้งฉากกัน ผนังเก้าชุด ชุดละสามท่อ"""
    parts = []
    for turn, at in ((Matrix.Identity(4), Vector((0, 0, -0.3))), (Matrix.Rotation(math.pi / 2, 4, "Y"), Vector((0.42, 0, 0.32)))):
        for k in range(9):
            a = TAU * k / 9
            for m in range(3):
                b = a + m * 0.17
                rr = 0.21 + m * 0.052
                x, y = rr * math.cos(b), rr * math.sin(b)
                ob = tube("mt", [(x, y, -0.36), (x, y, 0), (x, y, 0.36)], 0.036, ("tubulin_a", "tubulin_b", "tubulin_a")[m], 7)
                ob.data.transform(Matrix.Translation(at) @ turn)
                parts.append(ob)
        hub = tube("hub", [(0, 0, -0.3), (0, 0, 0.1)], 0.045, "brass", 8)
        hub.data.transform(Matrix.Translation(at) @ turn)
        parts.append(hub)
    random.seed(4)
    for i in range(34):
        d = fib(i, 34).normalized()
        parts.append(ball("pcm", random.uniform(0.04, 0.08), d * random.uniform(0.62, 0.78), "ochre", 1))
    return join("Centrosome", parts)


def mito_small():
    """ไมโทคอนเดรียแบบเบา ผ่าครึ่งบนเห็นคริสตี ขนาดเท่าตัวละเอียดก่อนย่อ"""
    half, r = 2.5, 1.9

    def skin(rr, mat, thick):
        def f(u, v):
            m = -half - rr + (2 * half + 2 * rr) * v
            if m < -half:
                t = math.acos(max(-1, min(1, (m + half) / -rr)))
                x, k = m, rr * math.sin(t)
            elif m > half:
                t = math.acos(max(-1, min(1, (m - half) / rr)))
                x, k = m, rr * math.sin(t)
            else:
                x, k = m, rr
            a = rad(64) + u * (TAU - rad(128))
            return Vector((x, k * math.sin(a), k * math.cos(a))), (v * 3, u * 3)
        ob = grid("skin", 22, 26, f, mat)
        clean(ob, 1e-3)
        return modify(ob, "SOLIDIFY", thickness=thick, offset=0.0)
    parts = [skin(r, "concrete", 0.16), skin(r - 0.32, "clay", 0.1)]
    for k in range(9):
        x = -half + 2 * half * k / 8
        ring = [Vector((x, (r + 0.1) * math.sin(a), (r + 0.1) * math.cos(a))) for a in (rad(64) + (TAU - rad(128)) * i / 18 for i in range(19))]
        parts.append(tube("rib", ring, 0.07, "concrete", 6))
    for i in range(9):
        d = 1 if i % 2 else -1
        x = -half + (i + 0.5) * 2 * half / 9

        def f(u, v, x=x, d=d):
            a = u * TAU
            y = max(-1.45 if d > 0 else -0.5, min(0.5 if d > 0 else 1.45, 1.45 * math.cos(a) * v))
            z = min(0.9, 1.45 * math.sin(a) * v)
            return Vector((x + 0.08 * math.sin(z * 3 + i), y, z)), (u, v)
        parts.append(modify(grid("crista", 24, 4, f, "clay_edge", wrap_u=True), "SOLIDIFY", thickness=0.17, offset=0.0))
    return join("MitoSmall", parts)


def vesicle():
    """ถุงขนส่ง เปลือกไขมันเป็นเม็ด"""
    parts = [ball("skin", 0.23, mat="bubble", detail=3)]
    for i in range(64):
        parts.append(ball("bead", 0.052, fib(i, 64).normalized() * 0.235, "bubble", 1))
    return join("Vesicle", parts)


def kinesin():
    """ไคนีซิน ก้านกับหัวจับถุง ฐานอยู่ที่ศูนย์ ขาแยกอีกชิ้นเพื่อให้ก้าวได้"""
    a = [(0.018 * math.cos(t * 1.4), 0.018 * math.sin(t * 1.4), 0.1 + 0.03 * t) for t in range(9)]
    b = [(-x, -y, z) for x, y, z in a]
    body = join("KinesinBody", [tube("s", a, 0.018, "plum", 6), tube("s", b, 0.018, "plum", 6), ball("t", 0.05, (0, 0, 0.36), "plum", 2, (1.6, 1, 0.6))])
    foot = join("KinesinFoot", [ball("f", 0.05, (0, 0, 0.045), "rose", 2, (1.35, 1, 0.9)), tube("n", [(0, 0, 0.06), (0, 0, 0.13)], 0.016, "plum", 6)])
    return [body, foot]


def cargo():
    out = []
    path = [(0.05 * math.sin(i * 0.9), 0.05 * math.cos(i * 0.9), -0.5 + i * 0.045) for i in range(23)]
    parts = [tube("rna", path, 0.02, "rose", 6)]
    for i, p in enumerate(path[1:-1]):
        a = i * 0.9 + 0.5
        parts.append(ball("base", 0.027, (p[0] + 0.055 * math.sin(a), p[1] + 0.055 * math.cos(a), p[2]), ("ochre", "blue", "moss", "plum")[i % 4], 1))
    parts.append(ball("cap", 0.045, path[-1], "brass", 2))
    out.append(join("Mrna", parts))
    random.seed(6)
    p, d, chain = Vector(), Vector((1, 0, 0)), []
    for _ in range(26):
        d = (d + Vector([random.uniform(-0.9, 0.9) for _ in range(3)]) - p * 7).normalized()
        p = p + d * 0.05
        chain.append(p.copy())
    out.append(join("Protein", [tube("fold", chain, 0.034, "teal", 7)] + [ball("n", 0.05, chain[i], "teal_light", 1) for i in (3, 12, 21)]))
    out.append(join("Ribosome", [ball("large", 0.11, (0, 0, 0.05), "ribo", 3, (1.1, 1, 0.9)), ball("small", 0.08, (0, 0, -0.07), "rose", 2, (1.3, 1, 0.6))]))
    out.append(join("Amino", [ball("a", 0.045, (0, 0, 0), "teal_light", 2), ball("b", 0.032, (0.055, 0, 0.01), "blue", 1), ball("b", 0.032, (-0.045, 0.03, 0), "rose", 1)]))
    out.append(join("CarbonDioxide", [ball("c", 0.055, (0, 0, 0), "steel", 2), ball("o", 0.047, (0.085, 0, 0), "rose", 2), ball("o", 0.047, (-0.085, 0, 0), "rose", 2)]))
    out.append(join("Peroxide", [ball("o", 0.05, (0.04, 0, 0), "rose", 2), ball("o", 0.05, (-0.04, 0, 0), "rose", 2), ball("h", 0.028, (0.09, 0.04, 0), "white", 1), ball("h", 0.028, (-0.09, -0.04, 0), "white", 1)]))
    lip = [ball("h", 0.05, (0, 0, 0.09), "bubble", 2), tube("t", [(-0.02, 0, 0.06), (-0.025, 0, -0.1)], 0.014, "tail", 5), tube("t", [(0.02, 0, 0.06), (0.03, 0, -0.02), (0.05, 0, -0.1)], 0.014, "tail", 5)]
    out.append(join("LipidCargo", lip))
    return out


def pump():
    """ปั๊มโซเดียมโพแทสเซียม ทะลุเยื่อหุ้ม มีหัวใช้ ATP อยู่ด้านใน"""
    parts = []
    for k in range(8):
        a = TAU * k / 8
        x, y = 0.25 * math.cos(a), 0.2 * math.sin(a)
        parts.append(tube("tm", [(x, y, -1.15), (x * 0.92, y * 0.92, -0.5), (x, y, 0.16)], 0.075, "plum" if k % 2 else "rose", 9))
    parts += [ball("head", 0.26, (0.02, 0, -1.42), "plum", 3, (1.15, 0.95, 0.8)), ball("arm", 0.17, (0.3, 0.05, -1.36), "rose", 2), ball("arm", 0.15, (-0.26, 0.1, -1.4), "ochre", 2)]
    parts += [ball("cap", 0.13, (0.1 * math.cos(a), 0.1 * math.sin(a), 0.22), "rose", 2, (1, 1, 0.7)) for a in (0.5, 2.6, 4.7)]
    return join("SodiumPump", parts)


def main():
    start()
    big = [nucleus(), rough_er(), smooth_er(), golgi()]
    mid = [lysosome(), peroxisome(), centrosome(), mito_small()]
    small = [vesicle()] + kinesin() + cargo() + [pump()]
    for ob in mid:
        sharpen(ob, 45)
    everything = big + mid + small
    for i, ob in enumerate(everything):
        ob.location.x = i * 14
    bpy.context.view_layer.update()
    bake_ao(big, distance=0.8, samples=40, floor=0.4)
    bake_ao(mid, distance=0.45, samples=40, floor=0.4)
    bake_ao(small, distance=0.12, samples=40, floor=0.5)
    for ob in everything:
        ob.location = (0, 0, 0)
    bpy.context.view_layer.update()
    export("organelles.glb", everything)
    spots = [(0, 0, 0), (0, 0, 0), (-3.4, -3.2, -3.0), (4.6, -2.0, -1.4), (4.2, -2.8, 1.2), (5.6, -2.6, 1.3), (3.2, -3.4, 2.9), (5.4, 1.5, 3.4)]
    for ob, at in zip(big + mid, spots):
        ob.location = at
    mid[3].scale = (0.32, 0.32, 0.32)
    golgi_ob = big[3]
    golgi_ob.rotation_euler = (0.5, 0.9, 0)
    for i, ob in enumerate(small):
        ob.location, ob.scale = (-2.5 + i * 0.95, -5.6, -2.6), (1.7, 1.7, 1.7)
    preview("organelles.png", (3.4, -15.5, 5.2), (0.6, 0, -0.1), 50, (1400, 900))
    save("organelles.blend")


run(main)

"""ปั้นไมโทคอนเดรีย เปลือกคอนกรีตมีหลังคาเลื่อนเปิดได้ ข้างในเป็นคริสตีกับเครื่องทำ ATP
รัน: blender --background --factory-startup --python blender/build_mito.py
แกนยาวตามแกน x มุมศูนย์คือด้านบน"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa: E402,F403

HALF, OUTER, INNER, OPEN = 2.5, 1.8, 1.5, 1.12
ROOF, CRISTAE = 8, 8
THICK, CREST, EDGE = 0.12, 0.95, 0.5


def profile(m, r):
    cap = r * math.pi / 2
    if m < cap:
        t = m / r
        return -HALF - r * math.cos(t), r * math.sin(t), -math.cos(t), math.sin(t)
    if m <= cap + 2 * HALF:
        return m - cap - HALF, r, 0.0, 1.0
    t = min((m - cap - 2 * HALF) / r, math.pi / 2)
    return HALF + r * math.sin(t), r * math.cos(t), math.sin(t), math.cos(t)


def on_shell(m, r, a, lift=0.0):
    x, rad, nx, nr = profile(m, r)
    n = Vector((nx, nr * math.sin(a), nr * math.cos(a)))
    return Vector((x, rad * math.sin(a), rad * math.cos(a))) + n * lift, n


def slab(r, m, a, lift, thick, mat, bevel=0.02):
    """แผ่นโค้งมีความหนา ขอบลบมุม"""
    full = a[1] - a[0] > TAU - 1e-4
    nu = max(1, math.ceil((m[1] - m[0]) / 0.22))
    nv = max(2, math.ceil((a[1] - a[0]) / 0.115))

    def f(v, u):
        mm, aa = m[0] + (m[1] - m[0]) * u, a[0] + (a[1] - a[0]) * v
        return on_shell(mm, r, aa, lift)[0], (mm * 0.4, aa * r * 0.4)
    ob = grid("slab", nv, nu, f, mat, wrap_u=full)
    clean(ob)
    # ทิศผิวต้องชี้ออกก่อนเพิ่มความหนา
    p = ob.data.polygons[len(ob.data.polygons) // 2]
    mid = on_shell((m[0] + m[1]) / 2, r, (a[0] + a[1]) / 2)
    if p.normal.dot(p.center - Vector((max(-HALF, min(HALF, p.center.x)), 0, 0))) < 0:
        ob.data.flip_normals()
    modify(ob, "SOLIDIFY", thickness=thick, offset=1.0, use_even_offset=True)
    if bevel:
        modify(ob, "BEVEL", width=min(bevel, thick * 0.3), segments=2, limit_method="ANGLE", angle_limit=math.radians(50))
    return ob


def porin(p, n, r=0.09):
    """รูพอรินบนเยื่อหุ้มชั้นนอก วงแหวนทองเหลืองรอบช่องมืด"""
    u = n.orthogonal().normalized()
    w = n.cross(u)
    ring = tube("ring", [p + (u * math.cos(t) + w * math.sin(t)) * r for t in (TAU * i / 18 for i in range(18))],
                0.028, "brass", sides=8, closed=True)
    hole = grid("hole", 18, 1, lambda s, t: (p + n * 0.006 + (u * math.cos(s * TAU) + w * math.sin(s * TAU)) * r * max(t, 1e-3), (s, t)),
                "dark", wrap_u=True)
    return [ring, hole]


def fibonacci(i, n):
    y = 1 - 2 * (i + 0.5) / n
    return y, (i * 2.399963229728653) % TAU


def build_shell():
    cap = OUTER * math.pi / 2
    b0, b1 = cap, cap + 2 * HALF
    low = (OPEN, TAU - OPEN)
    parts = [slab(OUTER, (0.001, b0), (0, TAU), 0, THICK, "concrete"),
             slab(OUTER, (b1, b1 + cap - 0.001), (0, TAU), 0, THICK, "concrete"),
             slab(OUTER, (b0, b1), low, 0, THICK, "concrete")]
    for i in range(ROOF + 1):
        c = b0 + (b1 - b0) * i / ROOF
        end = i in (0, ROOF)
        w = 0.11 if end else 0.045
        parts.append(slab(OUTER, (c - w, c + w), (0, TAU) if end else low, THICK, 0.17 if end else 0.1, "concrete"))
    for a in (OPEN, TAU - OPEN - 0.09):
        parts.append(slab(OUTER, (b0, b1), (a, a + 0.09), THICK, 0.15, "steel"))
    # สันรัศมีบนหัวท้าย เหมือนโครงโดม
    for m0, m1 in ((0.5, b0 - 0.1), (b1 + 0.1, b1 + cap - 0.5)):
        for k in range(12):
            a = TAU * (k + 0.5) / 12
            pts = [on_shell(m0 + (m1 - m0) * j / 14, OUTER, a, THICK + 0.02)[0] for j in range(15)]
            parts.append(tube("rib", pts, 0.042, "concrete", sides=8))
        m = m0 if m0 < b0 else m1
        ring = [on_shell(m, OUTER, TAU * j / 40, THICK + 0.02)[0] for j in range(40)]
        parts.append(tube("crown", ring, 0.06, "brass", sides=10, closed=True))
    total = b1 + cap
    for i in range(120):
        y, a = fibonacci(i, 120)
        m = (y * 0.5 + 0.5) * total
        if profile(m, OUTER)[1] < 0.75:
            continue
        rib = (m - b0) / (b1 - b0) * ROOF
        if b0 - 0.25 < m < b1 + 0.25:
            if abs(rib - round(rib)) < 0.27 or not OPEN + 0.22 < a < TAU - OPEN - 0.22:
                continue
        else:
            spoke = a / TAU * 12 - 0.5
            if abs(spoke - round(spoke)) * TAU / 12 * profile(m, OUTER)[1] < 0.16:
                continue
        parts += porin(*[(p, n) for p, n in [on_shell(m, OUTER, a, THICK)]][0])
    return join("Shell", parts)


def build_inner():
    cap = INNER * math.pi / 2
    b0, b1 = cap, cap + 2 * HALF
    return join("Inner", [slab(INNER, (0.001, b0), (0, TAU), 0, 0.08, "clay"),
                          slab(INNER, (b1, b1 + cap - 0.001), (0, TAU), 0, 0.08, "clay"),
                          slab(INNER, (b0, b1), (OPEN, TAU - OPEN), 0, 0.08, "clay")])


def build_roof(i, right):
    cap = OUTER * math.pi / 2
    step = 2 * HALF / ROOF
    m0 = cap + step * i
    a = (0.012, OPEN + 0.05) if right else (-OPEN - 0.05, -0.012)
    lift = THICK + 0.17
    parts = [slab(OUTER, (m0 + 0.02, m0 + step - 0.02), a, lift, 0.09, "concrete", 0.025)]
    for x in (0.02, step - 0.1):
        parts.append(slab(OUTER, (m0 + x, m0 + x + 0.08), a, lift + 0.09, 0.05, "concrete", 0.015))
    handle = (0.012, 0.06) if right else (-0.06, -0.012)
    parts.append(slab(OUTER, (m0 + 0.02, m0 + step - 0.02), handle, lift + 0.09, 0.05, "brass", 0.015))
    for k in (-0.27, 0.27):
        p, n = on_shell(m0 + step / 2, OUTER, (a[0] + a[1]) / 2 + k, lift + 0.09)
        parts += porin(p, n)
    return join(f"Roof_{'R' if right else 'L'}{i}", parts)


def crista_x(i):
    return -HALF + (i + 0.5) * 2 * HALF / CRISTAE


def center(i):
    return -0.2, -0.45 * (1 if i % 2 == 0 else -1)


def outline(i, t):
    """ขอบคริสตีบนระนาบตัดขวาง (บน, ข้าง) งอกจากผนังข้างหนึ่ง เว้นช่องไว้อีกข้าง"""
    d = 1 if i % 2 == 0 else -1
    cy, cz = center(i)
    uy, uz = math.cos(t), math.sin(t)
    b = cy * uy + cz * uz
    wall = INNER + 0.02
    inv = (1 / (-b + math.sqrt(max(0, b * b - cy * cy - cz * cz + wall * wall)))) ** 9
    for num, den in ((CREST - cy, uy), (EDGE * d - cz, uz)):
        if abs(den) > 1e-6 and num / den > 0:
            inv += (den / num) ** 9
    r = inv ** (-1 / 9)
    return cy + uy * r, cz + uz * r


def wobble(i, y, z):
    return 0.07 * math.sin(y * 2.1 + i) + 0.05 * math.sin(z * 3 + i * 2)


def build_crista(i):
    """พับของเยื่อหุ้มชั้นใน กลางแผ่นบาง ขอบพองมน"""
    cy, cz = center(i)
    faces = []
    for side in (1, -1):
        def f(u, v, side=side):
            t = u * TAU
            k = 1 - (1 - v) ** 2
            ey, ez = outline(i, t)
            y, z = cy + (ey - cy) * k, cz + (ez - cz) * k
            bulge = 0.075 + 0.05 * math.exp(-((k - 0.88) / 0.1) ** 2)
            half = bulge * math.sqrt(max(0, 1 - k ** 14))
            return Vector((crista_x(i) + wobble(i, y, z) + side * half, z, y)), (y * 0.6, z * 0.6)
        faces.append(grid("face", 72, 18, f, "clay", wrap_u=True))
    ob = join(f"Crista_{i}", faces)
    clean(ob, 1e-3)
    ob.data.materials.append(material("clay_edge"))
    for p in ob.data.polygons:
        y, z = p.center.z, p.center.y
        t = math.atan2(z - cz, y - cy)
        ey, ez = outline(i, t)
        if math.hypot(y - cy, z - cz) > 0.93 * math.hypot(ey - cy, ez - cz):
            p.material_index = 1
    return ob


def sites():
    """เครื่องทำ ATP เรียงเป็นคู่ตามสันคริสตี คืนพิกัดแบบเว็บ (แกน y ชี้ขึ้น)"""
    out = []
    for i in range(CRISTAE):
        d = 1 if i % 2 == 0 else -1
        for k in range(8):
            t = d * (0.42 + 1.75 * k / 7)
            y, z = outline(i, t)
            (ay, az), (by, bz) = outline(i, t - 0.03), outline(i, t + 0.03)
            n = Vector((0, bz - az, -(by - ay))).normalized()  # (x, บน, ข้าง)
            if n.y * math.cos(t) + n.z * math.sin(t) < 0:
                n = -n
            for lean in (-0.5, 0.5):
                o = Vector((lean, n.y, n.z)).normalized()
                p = Vector((crista_x(i) + wobble(i, y, z) + lean * 0.12, y, z)) - n * 0.03
                # แกนข้างของ Blender (y) กลายเป็น -z ในเว็บ
                out += [round(c, 4) for c in (p.x, p.y, -p.z, o.x, o.y, -o.z)]
    return out


def build_synthase():
    """เครื่องทำ ATP ฐานหมุน (วงแหวน c) กับหัว F1 หกกลีบที่อยู่กับที่ ยืนบนแกน z"""
    rotor = [lathe("drum", [(0.0, 0.0), (0.075, 0.0), (0.082, 0.01), (0.082, 0.075), (0.07, 0.085), (0.0, 0.085)], "steel", 20)]
    for k in range(10):
        a = TAU * k / 10
        x, y = 0.082 * math.cos(a), 0.082 * math.sin(a)
        rotor.append(tube("c", [(x, y, -0.012), (x, y, 0.0), (x, y, 0.08), (x, y, 0.094)], 0.02, "steel", 8, radii=[0.4, 1, 1, 0.4]))
    rotor.append(tube("shaft", [(0, 0, 0.08), (0.008, 0, 0.17), (0, 0, 0.27)], 0.022, "brass", 8))
    # ลูกเบี้ยวข้างเดียว ตาจึงเห็นว่ากำลังหมุน
    rotor.append(ball("cam", 0.026, (0.04, 0, 0.125), "ochre", 2))
    head = []
    for k in range(6):
        a = TAU * k / 6
        head.append(ball("lobe", 0.062, (0.06 * math.cos(a), 0.06 * math.sin(a), 0.245), "brass" if k % 2 else "ivory", 2, (1, 1, 1)))
        ob = head[-1]
        for v in ob.data.vertices:
            v.co.z = 0.245 + (v.co.z - 0.245) * 1.3
    head.append(tube("stalk", [(0.118, 0, 0.0), (0.135, 0, 0.1), (0.128, 0, 0.24), (0.085, 0, 0.335), (0.0, 0, 0.345)], 0.015, "steel", 8))
    head.append(ball("a", 0.035, (0.118, 0, 0.03), "steel", 2))
    r, h = join("SynthaseRotor", rotor), join("SynthaseHead", head)
    return [r, h]


def build_matrix():
    """ดีเอ็นเอวงกับไรโบโซมของไมโทคอนเดรีย ลอยอยู่ในเมทริกซ์"""
    parts = []
    for k, i in enumerate((1, 4, 6)):
        x = crista_x(i) + HALF / CRISTAE
        side = 0.95 if i % 2 == 0 else -0.95
        for strand, mat in ((0, "blue"), (math.pi, "blue_light")):
            path = []
            for j in range(96):
                t = TAU * j / 96
                r = 0.26 + 0.05 * math.sin(t * 3 + k) + 0.03 * math.cos(t * 14 + strand)
                path.append((x + 0.03 * math.sin(t * 14 + strand), side + r * math.sin(t), 0.42 + r * math.cos(t)))
            parts.append(tube("dna", path, 0.015, mat, 6, closed=True))
    for n in range(26):
        y, a = fibonacci(n, 26)
        i = n % (CRISTAE - 1)
        x = crista_x(i) + HALF / CRISTAE
        r = 0.5 + 0.75 * abs(y)
        p = (x, r * math.sin(a), min(0.6, r * math.cos(a)))
        parts.append(ball("ribo", 0.045, p, "plum", 2))
        parts.append(ball("ribo", 0.032, (p[0] + 0.02, p[1], p[2] + 0.05), "plum", 2))
    return join("Matrix", parts)


def place_machines(machine):
    """ตั้งเครื่องทำ ATP ทุกเครื่องบนสันคริสตี"""
    flat = sites()
    for i in range(0, len(flat), 6):
        s = flat[i:i + 6]
        p, o = Vector((s[0], -s[2], s[1])), Vector((s[3], -s[5], s[4]))
        q = o.to_track_quat("Z", "Y").to_matrix().to_4x4()
        for part in machine:
            c = bpy.data.objects.new("Synthase", part.data)
            c.matrix_world = Matrix.Translation(p) @ q
            bpy.context.scene.collection.objects.link(c)
        tick(0.01)


def main():
    start()
    if LIVE:
        aim((1.8, -6.0, 6.2), (0, 0, 0), 15)
    fixed = [build_shell(), build_inner()] + [build_crista(i) for i in range(CRISTAE)]
    matrix = build_matrix()
    machine = build_synthase()
    if LIVE:
        for ob in fixed[:2] + machine:
            sharpen(ob)
        for ob in machine:
            ob.hide_set(True)
        place_machines(machine)
    roofs = [build_roof(i, r) for i in range(ROOF) for r in (True, False)]
    for ob in fixed[:2] + roofs + machine:
        sharpen(ob)
    if LIVE:
        # เลื่อนหลังคาเปิดทีละแผ่น จบแล้วค้างไว้ให้หมุนดู
        for f in range(110):
            for k, ob in enumerate(roofs):
                t = max(0, min(1, (f - (k // 2) * 7) / 45))
                turn = (OPEN + 0.1) * t * t * (3 - 2 * t)
                ob.rotation_euler.x = -turn if k % 2 == 0 else turn
            tick(0.01)
        return
    # อบเงาตอนหลังคาไม่อยู่ เพราะภาพที่ต้องสวยที่สุดคือตอนเปิดดูข้างใน
    for ob in roofs + machine:
        ob.hide_render = True
    bake_ao(fixed + [matrix], distance=1.1)
    for ob in fixed + [matrix]:
        ob.hide_render = True
    for group in (roofs, machine):
        for ob in group:
            ob.hide_render = False
        bake_ao(group, distance=0.3)
        for ob in group:
            ob.hide_render = True
    everything = fixed + roofs + machine + [matrix]
    export("mito.glb", everything)
    with open(os.path.join(ROOT, "src", "scene", "mito-sites.json"), "w", encoding="utf-8") as fh:
        json.dump(sites(), fh)
    for ob in everything:
        ob.hide_render = ob in roofs or ob in machine
    place_machines(machine)
    preview("mito-open.png", (1.6, -5.2, 7.2), (0, 0, 0), 46)
    save("mito.blend")


run(main)

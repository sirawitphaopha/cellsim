"""ปั้นของบนผิวเซลล์และในน้ำ ตัวรับ ช่องผ่าน สายน้ำตาล โมเลกุล และโครงคลาทริน
รัน: blender --background --factory-startup --python blender/build_surface.py
ทุกชิ้นบนผิวยืนบนแกน z ความสูงศูนย์คือระดับหัวไขมันชั้นนอก"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa: E402,F403

BELOW = -1.2  # ปลายที่ฝังทะลุเยื่อหุ้มสองชั้น
CAGE = 2.75  # รัศมีโครงคลาทริน ต้องครอบเยื่อหุ้มทั้งสองชั้นของถุง


def circle(n, r, z=0.0, turn=0.0):
    return [Vector((r * math.cos(TAU * i / n + turn), r * math.sin(TAU * i / n + turn), z)) for i in range(n)]


def helix_column(x, y, z0, z1, r, mat, lean=(0, 0), cap=None):
    """แท่งเกลียวแอลฟาแบบเสา มีร่องเกลียวพาดรอบ หัวเสามน"""
    n = max(10, int((z1 - z0) / 0.065))
    path, radii = [], []
    for i in range(n + 1):
        t = i / n
        path.append((x + lean[0] * (t - 0.5), y + lean[1] * (t - 0.5), z0 + (z1 - z0) * t))
        end = min(t, 1 - t) * (z1 - z0) / r
        radii.append(math.sqrt(max(0.05, 1 - max(0, 1 - end) ** 2)) * (1 + 0.075 * math.sin(i * 2.2)))
    parts = [tube("helix", path, r, mat, 10, radii=radii)]
    if cap:
        parts.append(ball("cap", r * 1.16, path[-1], cap, 2, (1, 1, 0.55)))
    return parts


def collar(r, z, w, mat, sides=28):
    return tube("collar", circle(sides, r, z), w, mat, 10, closed=True)


def ldl_receptor():
    """ตัวรับ LDL ก้านยาว มีใบพัดเบตาหกกลีบกลางก้าน ปลายเป็นปมเจ็ดปมโค้งเป็นมือรับ"""
    # ตัวรับนี้ถูกย่อตอนวาง ก้านจึงต้องยาวกว่าตัวอื่นถึงจะทะลุเยื่อหุ้มทั้งสองชั้น
    parts = helix_column(0, 0, BELOW * 1.9, 0.12, 0.085, "teal")
    parts.append(collar(0.15, 0.03, 0.045, "teal_light"))
    parts.append(tube("stem", [(0, 0, 0.0), (0.01, 0, 0.3), (0, 0, 0.62)], 0.055, "teal", 12))
    for k in range(6):
        a = TAU * k / 6
        blade = ball("blade", 0.12, (0, 0, 0), "teal" if k % 2 else "teal_light", 2, (1, 0.42, 0.8))
        blade.data.transform(Matrix.Translation((0, 0, 0.7)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Translation((0.13, 0, 0)) @ Matrix.Rotation(0.45, 4, "X"))
        parts.append(blade)
    parts.append(tube("neck", [(0, 0, 0.7), (0, 0, 0.9), (0.03, 0, 1.0)], 0.045, "teal", 10))
    arc = []
    for k in range(7):
        t = k / 6
        a = math.pi * 0.86 * (1 - t)
        arc.append(Vector((0.36 + 0.36 * math.cos(a), 0, 1.36 - 0.36 * math.sin(a))))
    parts.append(tube("arm", [(0.03, 0, 1.0)] + arc, 0.034, "teal", 8))
    for k, p in enumerate(arc):
        parts.append(ball("repeat", 0.082, p, "ochre" if 2 <= k <= 4 else "teal_light", 2, (1, 1.1, 1)))
    return join("LdlReceptor", parts)


def gpcr():
    """ตัวรับ GPCR เสาเกลียวเจ็ดต้นทะลุเยื่อหุ้ม เรียงเป็นวงรี มีห่วงเชื่อมหัวเสา"""
    spots = []
    for k in range(7):
        a = TAU * k / 7
        spots.append((0.235 * math.cos(a), 0.185 * math.sin(a), a))
    parts, tops = [], []
    for k, (x, y, a) in enumerate(spots):
        top = 0.26 + 0.05 * math.sin(k * 2.1)
        lean = (0.09 * math.sin(a * 2 + k), 0.08 * math.cos(a + k))
        parts += helix_column(x, y, BELOW, top, 0.078, "ochre" if k % 2 else "clay", lean, "ivory")
        tops.append(Vector((x + lean[0] / 2, y + lean[1] / 2, top)))
    for a, b in ((0, 1), (2, 3), (4, 5)):
        mid = (tops[a] + tops[b]) / 2 + Vector((0, 0, 0.17))
        arch = [tops[a].lerp(mid, t) * (1 - t) + mid.lerp(tops[b], t) * t for t in (i / 10 for i in range(11))]
        parts.append(tube("loop", arch, 0.034, "ivory", 8))
    tail = [tops[6] + Vector((0.02 * i * math.cos(i * 1.3), 0.02 * i * math.sin(i), 0.055 * i)) for i in range(8)]
    parts.append(tube("tail", tail, 0.032, "ivory", 8))
    return join("Gpcr", parts)


def ion_channel():
    """ช่องโซเดียม สี่โดเมนล้อมรูตรงกลาง แบบหอสี่เสา"""
    parts = []
    for k in range(4):
        a = TAU * k / 4 + TAU / 8
        x, y = 0.29 * math.cos(a), 0.29 * math.sin(a)
        parts += helix_column(x, y, BELOW, 0.22, 0.125, "blue", (-0.05 * math.cos(a), -0.05 * math.sin(a)))
        for s in (-1, 1):
            b = a + s * 0.42
            parts += helix_column(0.47 * math.cos(b), 0.47 * math.sin(b), BELOW + 0.05, 0.13, 0.07, "blue_light", cap="blue_light")
        dome = ball("dome", 0.135, (x * 0.97, y * 0.97, 0.25), "blue_light", 3, (1, 1, 0.62))
        parts.append(dome)
    parts.append(collar(0.175, 0.3, 0.032, "brass", 24))
    # ปล่องเปิดทะลุสองด้าน ผิวหันเข้าข้างใน โซเดียมลอดลงไปได้จริง
    pore = lathe("pore", [(0.165, 0.3), (0.16, 0.1), (0.14, -0.3), (0.135, -0.45), (0.15, -0.8), (0.165, BELOW)], "blue_light", 24)
    p = pore.data.polygons[0]
    if p.normal.x * p.center.x + p.normal.y * p.center.y > 0:
        pore.data.flip_normals()
    parts.append(pore)
    return join("IonChannel", parts)


def glut():
    """ช่องกลูโคส GLUT สองซีก ซีกละหกเสา ประกบเป็นช่องเปิดออกด้านนอก"""
    parts = []
    for half in (-1, 1):
        for k in range(6):
            a = math.pi * (k + 0.5) / 6 - math.pi / 2
            x = half * (0.24 + 0.17 * math.cos(a))
            y = 0.34 * math.sin(a)
            top = 0.22 + 0.03 * (k % 3)
            parts += helix_column(x, y, BELOW, top, 0.072, "moss" if k % 2 else "moss_light", (half * 0.16, 0), "moss_light")
    return join("Glut", parts)


def sugar(at, kind):
    """น้ำตาลหนึ่งหน่วย รูปทรงตามสัญลักษณ์สากล กลมคือแมนโนสหรือกาแล็กโทส เหลี่ยมคือกลูโคซามีน"""
    mat = {"glcnac": "blue", "man": "moss", "gal": "ochre", "sia": "plum"}[kind]
    if kind in ("glcnac", "sia"):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=0.115)
        spin = Matrix.Rotation(math.pi / 4, 4, "Y") if kind == "sia" else Matrix.Identity(4)
        bmesh.ops.transform(bm, matrix=Matrix.Translation(at) @ spin, verts=bm.verts)
        ob = new_object("sugar", bm, mat, smooth=False)
        return modify(ob, "BEVEL", width=0.024, segments=3)
    return ball("sugar", 0.066, at, mat, 2)


def glycoprotein():
    """ไกลโคโปรตีน แกนโปรตีนมีสายน้ำตาลแตกกิ่ง ปลายเป็นกรดไซอะลิก"""
    parts = helix_column(0, 0, BELOW, 0.1, 0.075, "rose")
    parts += [ball("body", 0.17, (0, 0, 0.17), "rose", 3, (1.1, 0.95, 0.85)), ball("body", 0.12, (0.09, 0.05, 0.3), "rose", 3)]

    def chain(points, kinds):
        parts.append(tube("bond", points, 0.02, "ivory", 7))
        for p, k in zip(points[1:], kinds):
            parts.append(sugar(p, k))
    root = Vector((0.03, 0.0, 0.34))
    trunk = [root, root + Vector((0, 0, 0.16)), root + Vector((0.01, 0, 0.32)), root + Vector((0, 0, 0.48))]
    chain(trunk, ("glcnac", "glcnac", "man"))
    for s, twist in ((-1, 0.25), (1, -0.25)):
        d = Vector((s * 0.11, twist * 0.3, 0.115))
        pts = [trunk[-1]] + [trunk[-1] + d * (k + 1) + Vector((0, 0, 0.012 * k * k)) for k in range(4)]
        chain(pts, ("man", "glcnac", "gal", "sia"))
    side = Vector((-0.13, 0.02, 0.24))
    chain([side, side + Vector((-0.12, 0, 0.09)), side + Vector((-0.22, 0.02, 0.2))], ("glcnac", "gal"))
    return join("Glycoprotein", parts)


def molecules():
    """สารในน้ำ ขนาดเทียบกันเป็นลำดับ ไม่ใช่สัดส่วนจริง"""
    random.seed(3)
    out = []
    # LDL ก้อนไขมันมีโปรตีน ApoB คาดรอบเหมือนสายรัด
    parts = [ball("core", 0.4, mat="ivory", detail=4)]
    for v in parts[0].data.vertices:
        v.co *= 1 + 0.012 * math.sin(v.co.x * 38) * math.sin(v.co.y * 38) * math.sin(v.co.z * 38)
    band = []
    for i in range(140):
        t = TAU * i / 140
        lat = 0.55 * math.sin(2 * t)
        band.append(Vector((math.cos(t) * math.cos(lat), math.sin(t) * math.cos(lat), math.sin(lat))) * 0.41)
    parts.append(tube("apob", band, 0.055, "ochre", 10, closed=True, radii=[1 + 0.25 * math.sin(i * 0.9) for i in range(140)]))
    out.append(join("Ldl", parts))
    # กลูโคส วงหกเหลี่ยม คาร์บอนห้า ออกซิเจนหนึ่ง มีหมู่ข้าง
    ring = circle(6, 0.115)
    for i, p in enumerate(ring):
        p.z = 0.028 * (-1) ** i
    parts = [tube("ring", ring, 0.028, "white", 8, closed=True)]
    for i, p in enumerate(ring):
        parts.append(ball("atom", 0.05, p, "rose" if i == 0 else "steel", 2))
        if i:
            q = p * 1.62
            q.z = p.z * 2.4
            parts += [tube("bond", [p, q], 0.018, "white", 6), ball("oh", 0.038, q, "rose", 2)]
    out.append(join("Glucose", parts))
    out.append(ball("Sodium", 0.075, mat="ochre", detail=3))
    out.append(ball("Potassium", 0.1, mat="plum", detail=3))
    out.append(ball("Chloride", 0.095, mat="moss", detail=3))
    out.append(join("Oxygen", [ball("o", 0.07, (-0.048, 0, 0), "rose", 2), ball("o", 0.07, (0.048, 0, 0), "rose", 2)]))
    # ไพรูเวต สามคาร์บอน
    c = [Vector((-0.12, 0, 0)), Vector((0, 0, 0.05)), Vector((0.12, 0, 0))]
    parts = [tube("bond", c, 0.022, "white", 7)] + [ball("c", 0.052, p, "steel", 2) for p in c]
    parts += [ball("o", 0.044, p, "rose", 2) for p in ((0, 0, 0.14), (0.19, 0, 0.06), (0.15, 0, -0.08))]
    out.append(join("Pyruvate", parts))
    # ATP อะดีนีน ไรโบส ฟอสเฟตสามก้อน
    parts = [tube("bond", [(-0.2, 0, 0), (-0.05, 0, 0), (0.05, 0, 0.02), (0.15, 0, 0), (0.25, 0, 0.02)], 0.022, "white", 7)]
    parts += [ball("base", 0.08, (-0.2, 0, 0), "blue", 2, (1, 1, 0.45)), ball("base", 0.06, (-0.11, 0.05, 0), "blue", 2, (1, 1, 0.5)),
              ball("ribose", 0.058, (-0.03, 0, 0), "moss_light", 2, (1, 1, 0.6))]
    parts += [ball("p", 0.06, (0.06 + 0.1 * k, 0, 0.02 * (k % 2)), "ochre", 2) for k in range(3)]
    out.append(join("Atp", parts))
    out.append(ball("Proton", 0.03, mat="ochre", detail=2))
    return out


def clathrin():
    """โครงคลาทรินรอบถุง ห้าเหลี่ยมกับหกเหลี่ยมต่อกันเป็นโดมจีโอเดสิก"""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    bm.faces.ensure_lookup_table()
    centers = {f.index: f.calc_center_median().normalized() * CAGE for f in bm.faces}
    pairs = [tuple(f.index for f in e.link_faces) for e in bm.edges]
    bm.free()
    parts = []
    for a, b in pairs:
        p, q = centers[a], centers[b]
        path = [p.lerp(q, i / 4).normalized() * CAGE for i in range(5)]
        parts.append(tube("leg", path, 0.05, "brass", 7))
    parts += [ball("hub", 0.09, c, "steel", 1) for c in centers.values()]
    return join("Clathrin", parts)


def main():
    start()
    if LIVE:
        aim((0.4, -6.0, 2.2), (0.2, 0, 0.4), 8.5)
        # ปั้นทีละตัวกลางจอ เสร็จแล้วเลื่อนไปยืนที่ของตัวเอง
        for i, make in enumerate((ldl_receptor, gpcr, ion_channel, glut, glycoprotein, clathrin)):
            ob = make()
            sharpen(ob, 50)
            for k in range(12):
                t = (k + 1) / 12
                ob.location = Vector((i * 1.25 - 3.0, 1.1, 0) if i < 5 else (0.4, 5.0, 1.6)) * t
                tick(0.01)
        for i, ob in enumerate(molecules()):
            ob.location = (i * 0.72 - 2.6, -1.1, -0.2)
            tick(0.05)
        return
    surface = [ldl_receptor(), gpcr(), ion_channel(), glut(), glycoprotein()]
    mols = molecules()
    cage = clathrin()
    for ob in surface:
        sharpen(ob, 50)
    everything = surface + mols + [cage]
    for i, ob in enumerate(everything):
        ob.location.x = i * 6
    bpy.context.view_layer.update()
    bake_ao(everything, distance=0.35, samples=40, floor=0.42)
    for ob in everything:
        ob.location = (0, 0, 0)
    bpy.context.view_layer.update()
    export("surface.glb", everything)
    for i, ob in enumerate(surface):
        ob.location = (i * 1.15 - 2.3, 0, 0)
    for i, ob in enumerate(mols):
        ob.location = (i * 0.62 - 2.4, -1.0, -0.4)
    cage.location = (1.6, 5.5, 0.6)
    preview("surface.png", (0, -7.2, 2.4), (0, 0, 0.35), 55)
    save("surface.blend")


run(main)

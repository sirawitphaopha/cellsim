"""ชิ้นส่วนกลางของธีมกึ่งจริง เยื่อมีชีวิตขึงบนโครงเหล็ก มีเฟือง เพลา ขดลวด และไฟฟ้า
ทุกออร์แกเนลล์ใช้ชุดเดียวกัน จะได้เป็นภาษาเดียวกันทั้งเซลล์ · 1 หน่วยเท่ากับ 1 ไมโครเมตร"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402
from common import *  # noqa: E402,F403

FOG = "#f8e2b4"
FOG_NEAR, FOG_FAR = 13.6, 33.0

# ชื่อ: (สี, ด้าน, โลหะ, ทึบ, แสงเรือง)
KIT = {
    "steel": ("#8d9aa3", 0.34, 0.9, 1, 0), "steel_light": ("#c4ccd0", 0.3, 0.85, 1, 0), "iron": ("#565f68", 0.45, 0.8, 1, 0),
    "brass": ("#d0a04a", 0.28, 0.95, 1, 0), "copper": ("#cf7a4c", 0.28, 0.95, 1, 0), "enamel": ("#efe6d6", 0.42, 0.0, 1, 0),
    "violet": ("#9a82c4", 0.4, 0.1, 1, 0), "blue": ("#4f8fc0", 0.4, 0.1, 1, 0), "teal": ("#3f9f98", 0.4, 0.1, 1, 0),
    "rose": ("#d4657a", 0.4, 0.1, 1, 0), "orange": ("#e07b45", 0.42, 0.05, 1, 0), "green": ("#7fa84e", 0.42, 0.05, 1, 0),
    "ochre": ("#e3ab45", 0.4, 0.1, 1, 0),
    "film_violet": ("#cdbcf0", 0.3, 0, 0.26, 0), "film_blue": ("#7fbfe0", 0.3, 0, 0.5, 0), "film_orange": ("#ee9566", 0.3, 0, 0.42, 0),
    "film_green": ("#a6cc6a", 0.3, 0, 0.36, 0), "film_gold": ("#f0c465", 0.3, 0, 0.4, 0), "film_mint": ("#8fd6c2", 0.3, 0, 0.55, 0), "film_glass": ("#dff3f0", 0.08, 0, 0.16, 0),
    "film_g1": ("#f3cd6a", 0.3, 0, 0.62, 0), "film_g2": ("#f0a35f", 0.3, 0, 0.62, 0), "film_g3": ("#e4747c", 0.3, 0, 0.62, 0),
    "film_peach": ("#f6bf9c", 0.25, 0, 0.55, 0), "lipid": ("#f3bd94", 0.15, 0, 1, 0),
    "tail_wax": ("#e6bf6a", 0.55, 0.0, 1, 0), "tintable": ("#ffffff", 0.36, 0.45, 1, 0),
    "arc": ("#0a94ff", 0.4, 0, 1, 4.5), "arc_warm": ("#ff8200", 0.4, 0, 1, 2.6), "arc_violet": ("#b04dff", 0.4, 0, 1, 3.2),
    "arc_green": ("#8fe02a", 0.4, 0, 1, 1.3),
}


def kit(name):
    """วัสดุของธีม มีหมอกในตัวเมื่อเรนเดอร์ภาพ"""
    found = bpy.data.materials.get("kit_" + name)
    if found:
        return found
    color, rough, metal, alpha, glow = KIT[name]
    m = bpy.data.materials.new("kit_" + name)
    m.use_nodes = True
    t = m.node_tree
    b = t.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = linear(color)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Alpha"].default_value = alpha
    if glow:
        b.inputs["Emission Color"].default_value = linear(color)
        b.inputs["Emission Strength"].default_value = glow
    out = t.nodes["Material Output"]
    fog = t.nodes.new("ShaderNodeEmission")
    fog.inputs[0].default_value = linear(FOG)
    cam = t.nodes.new("ShaderNodeCameraData")
    rng = t.nodes.new("ShaderNodeMapRange")
    for key, v in ((1, FOG_NEAR), (2, FOG_FAR), (3, 0.0), (4, 0.86)):
        rng.inputs[key].default_value = v
    mix = t.nodes.new("ShaderNodeMixShader")
    t.links.new(cam.outputs["View Distance"], rng.inputs[0])
    t.links.new(rng.outputs[0], mix.inputs[0])
    t.links.new(b.outputs[0], mix.inputs[1])
    if alpha < 1:
        # เยื่อโปร่งต้องยังโปร่งเมื่ออยู่ในหมอก
        clear = t.nodes.new("ShaderNodeBsdfTransparent")
        half = t.nodes.new("ShaderNodeMixShader")
        half.inputs[0].default_value = alpha
        t.links.new(clear.outputs[0], half.inputs[1])
        t.links.new(fog.outputs[0], half.inputs[2])
        t.links.new(half.outputs[0], mix.inputs[2])
    else:
        t.links.new(fog.outputs[0], mix.inputs[2])
    t.links.new(mix.outputs[0], out.inputs[0])
    return m


# ตัวช่วยเดิมถามหาวัสดุจากชื่อ ให้มาหยิบจากชุดนี้
common.material = kit


QUEUE = []


def facing(src, at, eye, scale=1.0, roll=0.0):
    """วางโดยหันด้านเปิด (-y ของต้นแบบ) เข้าหาผู้ชม"""
    back = (Vector(at) - Vector(eye)).normalized()
    side = back.cross(Vector((0, 0, 1))).normalized()
    m = Matrix((side, back, side.cross(back))).transposed().to_4x4()
    stamp(src, Matrix.Translation(Vector(at)) @ m @ Matrix.Rotation(roll, 4, "Y") @ Matrix.Scale(scale, 4))


def stamp(src, matrix):
    """จองที่วางสำเนา ลงฉากจริงตอน flush เพราะคำสั่งรวมชิ้นช้าลงตามจำนวนของในฉาก"""
    QUEUE.append((src.name, src.data, matrix))


def place(src, at, normal=(0, 0, 1), scale=1.0, spin=0.0):
    """วางสำเนาที่ใช้ผิวร่วมกับต้นแบบ หันแกน z ไปตาม normal"""
    q = Vector(normal).to_track_quat("Z", "Y").to_matrix().to_4x4()
    s = (scale,) * 3 if isinstance(scale, (int, float)) else scale
    stamp(src, Matrix.Translation(Vector(at)) @ q @ Matrix.Rotation(spin, 4, "Z") @ Matrix.Diagonal((*s, 1)))


def flush():
    """วางสำเนาที่จองไว้ทั้งหมดในรอบเดียว"""
    link = bpy.context.scene.collection.objects.link
    for name, data, matrix in QUEUE:
        ob = bpy.data.objects.new(name, data)
        ob.matrix_world = matrix
        link(ob)
    print("ส่งออก วางสำเนา", len(QUEUE))
    QUEUE.clear()


def hide(ob):
    """ต้นแบบไม่ขึ้นในภาพ"""
    ob.hide_render = True
    return ob


def ring_gear(r, teeth, inner, thick, mat, depth=None, bevel=True):
    """เฟืองวงแหวนวางบนระนาบ xy ฟันอยู่ด้านนอก"""
    depth = depth or r * TAU / teeth * 0.42
    prof = []
    for k in range(teeth):
        for f, rr in ((0.0, r - depth), (0.22, r - depth), (0.34, r), (0.66, r), (0.78, r - depth)):
            a = TAU * (k + f) / teeth
            prof.append((rr * math.cos(a), rr * math.sin(a), inner * math.cos(a), inner * math.sin(a)))
    bm = bmesh.new()
    n = len(prof)
    rows = [[bm.verts.new((p[i], p[i + 1], z)) for p in prof] for i, z in ((0, thick / 2), (2, thick / 2), (2, -thick / 2), (0, -thick / 2))]
    for j in range(4):
        a, b = rows[j], rows[(j + 1) % 4]
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    ob = new_object("gear", bm, mat, smooth=False)
    clean(ob, 1e-5)
    if bevel:
        modify(ob, "BEVEL", width=min(thick, depth) * 0.12, segments=1, limit_method="ANGLE", angle_limit=0.6)
    return ob


def gear(r, teeth, thick, mat, hub="brass", spokes=5):
    """เฟืองมีซี่ล้อกับดุมเพลา"""
    parts = [ring_gear(r, teeth, r * 0.72, thick, mat)]
    parts.append(lathe("hub", [(0, -thick * 0.9), (r * 0.2, -thick * 0.9), (r * 0.24, -thick * 0.6), (r * 0.24, thick * 0.6), (r * 0.2, thick * 0.9), (0, thick * 0.9)], hub, 14))
    for k in range(spokes):
        a = TAU * k / spokes
        parts.append(tube("spoke", [(r * 0.2 * math.cos(a), r * 0.2 * math.sin(a), 0), (r * 0.75 * math.cos(a), r * 0.75 * math.sin(a), 0)], thick * 0.42, mat, 6))
    return join("gear", parts)


def moved(ob, at=(0, 0, 0), normal=None, scale=1.0, spin=0.0):
    """ย้ายผิวจริงของชิ้น ไม่ใช่แค่ตำแหน่งวัตถุ"""
    q = Vector(normal).to_track_quat("Z", "Y").to_matrix().to_4x4() if normal is not None else Matrix.Identity(4)
    ob.data.transform(Matrix.Translation(Vector(at)) @ q @ Matrix.Rotation(spin, 4, "Z") @ Matrix.Scale(scale, 4))
    return ob


def beams(name, edges, r, mat, sides=6):
    """โครงเหล็กจากคู่จุด"""
    bm = bmesh.new()
    for p, q in edges:
        p, q = Vector(p), Vector(q)
        d = (q - p).normalized()
        u = d.orthogonal().normalized()
        v = d.cross(u)
        a = [bm.verts.new(p + (u * math.cos(TAU * k / sides) + v * math.sin(TAU * k / sides)) * r) for k in range(sides)]
        b = [bm.verts.new(q + (u * math.cos(TAU * k / sides) + v * math.sin(TAU * k / sides)) * r) for k in range(sides)]
        for k in range(sides):
            bm.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
    return new_object(name, bm, mat)


def geodesic(r, level):
    """จุด เส้น และหน้าของทรงกลมโครงสามเหลี่ยม"""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=level, radius=r)
    pts = [v.co.copy() for v in bm.verts]
    edges = [(e.verts[0].co.copy(), e.verts[1].co.copy()) for e in bm.edges]
    faces = [[v.co.copy() for v in f.verts] for f in bm.faces]
    bm.free()
    return pts, edges, faces


def plates(name, faces, inset, thick, mat, lift=0.0):
    """แผ่นเหล็กแยกชิ้นวางบนโครง เห็นร่องระหว่างแผ่น"""
    bm = bmesh.new()
    for f in faces:
        c = sum(f, Vector()) / len(f)
        n = c.normalized()
        top = [bm.verts.new(c + (p - c) * (1 - inset) + n * (lift + thick)) for p in f]
        low = [bm.verts.new(c + (p - c) * (1 - inset) + n * lift) for p in f]
        bm.faces.new(top)
        bm.faces.new(low[::-1])
        for i in range(len(f)):
            j = (i + 1) % len(f)
            bm.faces.new((low[i], low[j], top[j], top[i]))
    ob = new_object(name, bm, mat, smooth=False)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    return modify(ob, "BEVEL", width=thick * 0.35, segments=2)


def coil(a, b, r, turns, wire, mat="copper", sides=6):
    """ขดลวดพันจากจุดหนึ่งไปอีกจุด"""
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    u = d.orthogonal().normalized()
    v = d.cross(u)
    n = int(turns * 14)
    return tube("coil", [a.lerp(b, i / n) + (u * math.cos(TAU * turns * i / n) + v * math.sin(TAU * turns * i / n)) * r for i in range(n + 1)], wire, mat, sides)


def bolt(a, b, mat="arc", width=0.02, jag=0.12, steps=11, seed=0, branch=True):
    """สายฟ้า เส้นหักเรืองแสง แตกกิ่งได้"""
    rnd = random.Random(seed)
    a, b = Vector(a), Vector(b)
    span = (b - a).length
    pts = [a]
    for i in range(1, steps):
        pts.append(a.lerp(b, i / steps) + Vector([rnd.uniform(-1, 1) for _ in range(3)]) * jag * span * math.sin(math.pi * i / steps))
    pts.append(b)
    out = [tube("bolt", pts, width, mat, 5, radii=[1 - 0.5 * i / steps for i in range(steps + 1)])]
    if branch:
        s = pts[steps // 2]
        e = s + (b - a).normalized() * span * 0.24 + Vector([rnd.uniform(-1, 1) for _ in range(3)]) * span * 0.16
        out.append(tube("bolt", [s, s.lerp(e, 0.5) + Vector((0, 0, jag * span * 0.3)), e], width * 0.6, mat, 5))
    return join("bolt", out)


def flange(at, normal, r, mat="steel_light", bolts=8):
    """หน้าแปลนรัดท่อ มีหัวน็อตรอบวง"""
    n = Vector(normal).normalized()
    u = n.orthogonal().normalized()
    v = n.cross(u)
    parts = [moved(lathe("fl", [(r * 0.8, -r * 0.16), (r * 1.4, -r * 0.16), (r * 1.4, r * 0.16), (r * 0.8, r * 0.16)], mat, 20), at, n)]
    for k in range(bolts):
        a = TAU * k / bolts
        parts.append(ball("nut", r * 0.13, Vector(at) + (u * math.cos(a) + v * math.sin(a)) * r * 1.17 + n * r * 0.17, "brass", 1))
    return join("flange", parts)

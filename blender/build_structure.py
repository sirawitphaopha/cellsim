"""ปั้นของที่วางซ้ำจำนวนมาก ฟอสโฟลิพิด ไมโครทิวบูล แอกทิน เส้นใยขนาดกลาง และอัลบูมินในพลาสมา
รัน: blender --background --factory-startup --python blender/build_structure.py
ท่อนยาวทุกชนิดต่อกันสนิทตามแกน z"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa: E402,F403


def lipid(name, detail):
    """ฟอสโฟลิพิดหนึ่งตัว หัวลูกแก้วรัศมีหนึ่งหน่วย ขากรดไขมันสองเส้น เส้นหนึ่งตรง อีกเส้นหักงอแบบไขมันไม่อิ่มตัว"""
    segs, rings, sides, steps = {"near": (32, 18, 6, 6), "mid": (18, 10, 4, 3)}[detail]
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0)
    parts = [new_object("head", bm, "marble")]

    def leg(points):
        path = []
        for k in range(steps + 1):
            t = k / steps * (len(points) - 1)
            i = min(int(t), len(points) - 2)
            path.append(Vector(points[i]).lerp(Vector(points[i + 1]), t - i))
        parts.append(tube("leg", path, 0.2, "tail", sides, radii=[1.25 if k == 0 else 0.7 if k == steps else 1 for k in range(steps + 1)]))
    leg([(-0.36, 0, -0.8), (-0.42, 0.04, -1.5), (-0.38, -0.03, -2.2), (-0.42, 0, -2.95)])
    leg([(0.36, 0, -0.8), (0.4, 0, -1.65), (0.72, 0.06, -2.2), (0.66, 0, -2.9)])
    if detail == "near":
        parts.append(ball("phosphate", 0.42, (0, 0, -0.86), "ochre", 1, (1.35, 0.8, 0.6)))
    return join(name, parts)


def lipid_far():
    """มองจากไกลเห็นแค่โดมของหัว"""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=8, radius=1.0)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.45], context="VERTS")
    return new_object("LipidFar", bm, "marble")


def microtubule():
    """ไมโครทิวบูลหนึ่งท่อน ทูบูลินสิบสามแถวเรียงเป็นเกลียว แอลฟากับบีตาสลับสี"""
    r, bead, count = 0.145, 0.16, 4

    def phase(u, z):
        return z / bead + u * 3

    def f(u, v):
        a, z = u * TAU, v * bead * count
        across = abs(math.cos(u * 13 * math.pi))
        along = abs(math.sin(phase(u, z) * math.pi))
        k = r * (0.74 + 0.26 * across ** 0.6 * (0.45 + 0.55 * along ** 0.6))
        return Vector((k * math.cos(a), k * math.sin(a), z)), (u, v)
    ob = grid("Microtubule", 39, 10, f, "tubulin_a", wrap_u=True)
    ob.data.materials.append(material("tubulin_b"))
    for p in ob.data.polygons:
        c = p.center
        u = (math.atan2(c.y, c.x) / TAU) % 1
        p.material_index = int(math.floor(phase(u, c.z))) % 2
    return ob


def collar():
    """ปลอกโปรตีนรัดไมโครทิวบูล"""
    parts = [tube("ring", [(0.17 * math.cos(TAU * i / 20), 0.17 * math.sin(TAU * i / 20), 0) for i in range(20)], 0.036, "brass", 8, closed=True)]
    for k in range(3):
        a = TAU * k / 3
        parts.append(ball("lug", 0.052, (0.2 * math.cos(a), 0.2 * math.sin(a), 0), "ochre", 2))
    return join("Collar", parts)


def twist(name, strands, r, spread, mat, steps, sides):
    """เกลียวหลายสายพันกันครบหนึ่งรอบพอดี ต่อท่อนแล้วไม่เห็นรอย"""
    parts = []
    for k in range(strands):
        a0 = TAU * k / strands
        path = [(spread * math.cos(a0 + TAU * i / steps), spread * math.sin(a0 + TAU * i / steps), i / steps) for i in range(steps + 1)]
        parts.append(tube("strand", path, r, mat, sides, radii=[1.18 if i % 2 else 0.9 for i in range(steps + 1)]))
    return join(name, parts)


def albumin():
    """อัลบูมิน โปรตีนที่มีมากที่สุดในพลาสมา รูปหัวใจสามโดเมน"""
    return join("Albumin", [ball("d", 0.12, (-0.1, 0, 0.05), "plasma", 2, (1, 0.75, 1.1)), ball("d", 0.12, (0.1, 0.02, 0.05), "plasma", 2, (1, 0.75, 1.1)),
                            ball("d", 0.115, (0, -0.02, -0.1), "plasma", 2, (1.1, 0.8, 1))])


def main():
    start()
    everything = [lipid("Lipid", "near"), lipid("LipidMid", "mid"), lipid_far(), microtubule(), collar(),
                  twist("Actin", 2, 0.03, 0.026, "actin", 8, 4), twist("Filament", 3, 0.034, 0.03, "rope", 8, 4), albumin()]
    for i, ob in enumerate(everything):
        ob.location.x = i * 8
    bpy.context.view_layer.update()
    bake_ao(everything[:3], distance=1.6, samples=48, floor=0.5)
    bake_ao(everything[3:], distance=0.12, samples=48, floor=0.42)
    for ob in everything:
        ob.location = (0, 0, 0)
    export("structure.glb", everything)
    for i, (ob, k) in enumerate(zip(everything, (0.5, 0.5, 0.5, 3, 2.4, 1.6, 1.6, 3))):
        ob.location, ob.scale = (i * 1.35 - 4.7, 0, 0.9 if i < 3 else 0), (k, k, k)
    preview("structure.png", (0, -12, 2.6), (0, 0, 0.6), 50)
    save("structure.blend")


run(main)

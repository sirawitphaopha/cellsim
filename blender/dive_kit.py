"""ชุดชิ้นส่วนวิศวกรรมของโลกขับยาน คานตัวไอ โครงถัก เฟือง น็อต
หน่วยเป็นเมตรในเกม ไมโทคอนเดรียยาว 10 เมตร จึงได้ 1 ไมโครเมตรจริงเท่ากับ 4 เมตร และ 1 นาโนเมตรเท่ากับ 4 มิลลิเมตร"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402
from common import *  # noqa: E402,F403
import machine  # noqa: E402
from machine import KIT, geodesic, moved, plates, ring_gear  # noqa: E402,F401

M = 4.0  # เมตรในเกมต่อหนึ่งไมโครเมตรจริง
NM = 0.004


def plain(name):
    """วัสดุเรียบที่ส่งออกไปเว็บได้ ชื่อขึ้นต้น arc คือส่วนที่เรืองแสง"""
    found = bpy.data.materials.get("kit_" + name)
    if found:
        return found
    color, rough, metal, alpha, _ = KIT[name]
    m = bpy.data.materials.new("kit_" + name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = linear(color)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Alpha"].default_value = alpha
    if alpha < 1:
        m.surface_render_method = "BLENDED"
    m.use_backface_culling = False
    return m


common.material = plain

# โลกจริงขยายจากหน่วยที่ปั้นเท่านี้ นิวเคลียสปั้นกว้าง 24 หน่วย ขยายแล้วได้ 100 เมตร
GROW = 100 / 24

# ทะเบียนชิ้นส่วน เลขลำดับในนี้ติดไปกับทุกจุดของชิ้นนั้นทาง _PART หน้าแยกชิ้นใช้ถอดทีละชิ้น
PARTS = []
THAI = {
    "shaft": "เพลา", "axle": "เพลาหลัก", "coil": "ขดลวดทองแดง", "arc": "สายไฟฟ้า", "film": "เยื่อ", "skin": "เยื่อ", "lobe": "กลีบโปรตีน", "rna": "สายอาร์เอ็นเอ",
    "mrna": "สายเอ็มอาร์เอ็นเอ", "chain": "สายโปรตีน", "blade": "ใบเกลียว", "hub": "ดุมล้อ", "lamp": "ไฟสถานะ", "cargo": "สินค้า", "atp": "ATP", "wire": "สายอิเล็กตรอน",
    "tail": "หางไขมัน", "head": "หัวไขมัน", "strand": "สายดีเอ็นเอ", "dna": "สายดีเอ็นเอ", "stalk": "ก้านเกลียว", "side": "เพลาข้าง", "screw": "สกรูลำเลียง", "pipe": "ท่อเยื่อ",
    "pin": "สลัก", "hair": "สปริงผม", "core": "แกนขดลวด", "bus": "บัสบาร์", "sheet": "แผ่นคริสตี", "gear": "วงฟันเฟือง", "tiny": "เฟืองจิ๋ว", "pot": "ลูกถ้วยฉนวน", "sugar": "น้ำตาล",
    "spark": "จุดประกาย", "nadh": "NADH", "heme": "ฮีม", "heart": "แกนไฟ", "glc": "คาร์บอนของกลูโคส", "fes": "คลัสเตอร์เหล็กกำมะถัน", "dome": "ฝาครอบ", "c": "คาร์บอน", "bit": "เศษที่ถูกย่อย",
    "acid": "อ่างกรด", "t": "ท่อทูบูลิน", "p": "แถวโปรโตฟิลาเมนต์", "cable": "สายเคเบิล", "tower": "หอบน", "tank": "ถังอับเฉา", "boss": "ดุมใบพัด", "bulb": "หลอดไฟ",
}


def register(name, mat):
    PARTS.append((THAI.get(name, name), mat))
    return len(PARTS) - 1


def stamp_part(ob, serial):
    """ทั้งชิ้นเป็นชิ้นส่วนเดียว"""
    a = ob.data.attributes.get("_PART") or ob.data.attributes.new("_PART", "FLOAT", "POINT")
    a.data.foreach_set("value", [float(serial)] * len(ob.data.vertices))
    return ob


def piece(ob, name, mat=""):
    """รวมทั้งชิ้นเป็นชิ้นส่วนเดียวในชื่อใหม่"""
    return stamp_part(ob, register(name, mat))


def islands(ob, name, mat):
    """แต่ละเกาะที่ไม่ติดกันเป็นคนละชิ้น"""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    lay = bm.verts.layers.float.get("_PART") or bm.verts.layers.float.new("_PART")
    seen = set()
    for v in bm.verts:
        if v in seen:
            continue
        serial, stack = register(name, mat), [v]
        seen.add(v)
        while stack:
            q = stack.pop()
            q[lay] = serial
            for e in q.link_edges:
                w = e.other_vert(q)
                if w not in seen:
                    seen.add(w)
                    stack.append(w)
    bm.to_mesh(ob.data)
    bm.free()
    return ob


_new_object = common.new_object


def new_object(name, bm, mat, smooth=True):  # noqa: F811
    return stamp_part(_new_object(name, bm, mat, smooth), register(name, mat))


common.new_object = new_object
machine.new_object = new_object


class Frame:
    """โครงเหล็กก้อนเดียว สะสมคานกับแผ่นไว้ในผิวเดียวกัน จึงเร็วและวาดในคำสั่งเดียว"""

    def __init__(self, mat, label=""):
        self.bm, self.mat, self.label, self.held, self.marks = bmesh.new(), mat, label, False, []

    def mark(self, kind):
        """เริ่มชิ้นส่วนใหม่ จุดที่สร้างต่อจากนี้เป็นของชิ้นนี้"""
        if not self.held or not self.marks:
            self.marks.append((len(self.bm.verts), register(f"{kind}{self.label}", self.mat)))

    def box(self, a, b, w, h, up=None, kind="คาน"):
        """คานหน้าตัดสี่เหลี่ยม กว้าง w สูง h"""
        self.mark(kind)
        a, b = Vector(a), Vector(b)
        d = b - a
        if d.length < 1e-6:
            return self
        d.normalize()
        up = Vector(up) if up is not None else Vector((0, 0, 1))
        up = up - d * up.dot(d)
        up = up.normalized() if up.length > 1e-4 else d.orthogonal().normalized()
        side = d.cross(up)
        q = [side * (sx * w / 2) + up * (sy * h / 2) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        x, y = [self.bm.verts.new(a + c) for c in q], [self.bm.verts.new(b + c) for c in q]
        for i in range(4):
            j = (i + 1) % 4
            self.bm.faces.new((x[i], x[j], y[j], y[i]))
        self.bm.faces.new(x[::-1])
        self.bm.faces.new(y)
        return self

    def ibeam(self, a, b, w, h, up=None):
        """คานตัวไอ ปีกบนล่างกับเอวกลาง"""
        a, b = Vector(a), Vector(b)
        d = (b - a).normalized()
        u = Vector(up) if up is not None else Vector((0, 0, 1))
        u = u - d * u.dot(d)
        u = u.normalized() if u.length > 1e-4 else d.orthogonal().normalized()
        t = h * 0.16
        self.mark("คานตัวไอ")
        was, self.held = self.held, True
        for s in (-1, 1):
            o = u * (s * (h - t) / 2)
            self.box(a + o, b + o, w, t, u)
        self.box(a, b, w * 0.2, h - 2 * t, u)
        self.held = was
        return self

    def path(self, pts, w, h, ups=None, closed=False):
        """คานต่อท่อนตามทาง"""
        n = len(pts)
        self.mark("คานโค้ง")
        was, self.held = self.held, True
        for i in range(n if closed else n - 1):
            self.box(pts[i], pts[(i + 1) % n], w, h, ups[i] if ups else None)
        self.held = was
        return self

    def lattice(self, a, b, w, up=None, closed=False):
        """โครงถักระหว่างสองทาง คานบน คานล่าง และค้ำซิกแซก"""
        self.path(a, w, w, None, closed).path(b, w, w, None, closed)
        n = len(a)
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            self.box(a[i], b[i], w * 0.7, w * 0.7, None, "ค้ำตั้ง")
            self.box(*((a[i], b[j]) if i % 2 else (b[i], a[j])), w * 0.6, w * 0.6, None, "ค้ำทแยง")
        if not closed:
            self.box(a[-1], b[-1], w * 0.7, w * 0.7, None, "ค้ำตั้ง")
        return self

    def girder(self, a, b, size, bays, up=None, bar=0.13):
        """คานถักสามขา มีค้ำทแยงทุกด้าน"""
        a, b = Vector(a), Vector(b)
        d = (b - a).normalized()
        u = Vector(up) if up is not None else Vector((0, 0, 1))
        u = u - d * u.dot(d)
        u = u.normalized() if u.length > 1e-4 else d.orthogonal().normalized()
        s = d.cross(u)
        legs = [(u * math.cos(TAU * k / 3) + s * math.sin(TAU * k / 3)) * size / 2 for k in range(3)]
        t = size * bar
        for o in legs:
            self.box(a + o, b + o, t, t, o, "ขาคานถัก")
        for i in range(bays):
            p, q = a.lerp(b, i / bays), a.lerp(b, (i + 1) / bays)
            for k in range(3):
                self.box(p + legs[k], q + legs[(k + 1) % 3], t * 0.6, t * 0.6, None, "ค้ำทแยง")
        return self

    def bolt(self, at, normal, r):
        """หัวน็อตหกเหลี่ยม"""
        self.mark("น็อต")
        at, n = Vector(at), Vector(normal).normalized()
        u = n.orthogonal().normalized()
        v = n.cross(u)
        low = [self.bm.verts.new(at + (u * math.cos(TAU * k / 6) + v * math.sin(TAU * k / 6)) * r) for k in range(6)]
        top = [self.bm.verts.new(p.co + n * r * 0.75) for p in low]
        for k in range(6):
            self.bm.faces.new((low[k], low[(k + 1) % 6], top[(k + 1) % 6], top[k]))
        self.bm.faces.new(top)
        return self

    def ring(self, at, normal, r, count, size):
        """น็อตเรียงรอบวง"""
        at, n = Vector(at), Vector(normal).normalized()
        u = n.orthogonal().normalized()
        v = n.cross(u)
        for k in range(count):
            a = TAU * k / count
            self.bolt(at + (u * math.cos(a) + v * math.sin(a)) * r, n, size)
        return self

    def disc(self, at, normal, r, thick, hole=0.0, sides=32):
        """แผ่นกลม มีรูกลางได้"""
        self.mark("วงแหวน" if hole else "แผ่นกลม")
        at, n = Vector(at), Vector(normal).normalized()
        u = n.orthogonal().normalized()
        v = n.cross(u)
        rows = []
        for rr, z in ((hole, thick / 2), (r, thick / 2), (r, -thick / 2), (hole, -thick / 2)):
            rows.append([self.bm.verts.new(at + (u * math.cos(TAU * k / sides) + v * math.sin(TAU * k / sides)) * rr + n * z) for k in range(sides)])
        for j in range(4 if hole else 3):
            x, y = rows[j], rows[(j + 1) % 4]
            for k in range(sides):
                q = (k + 1) % sides
                self.bm.faces.new((x[k], y[k], y[q], x[q]))
        return self

    def done(self, name="frame"):
        lay = self.bm.verts.layers.float.new("_PART")
        marks, k = self.marks, -1
        for i, v in enumerate(self.bm.verts):
            while k + 1 < len(marks) and marks[k + 1][0] <= i:
                k += 1
            v[lay] = marks[k][1]
        return _new_object(name, self.bm, self.mat, smooth=False)


def teeth_for(r, pitch):
    return max(8, round(TAU * r / pitch))


def cog(r, teeth, thick, mat="brass", spokes=5, hub="steel", bolts=6, bore=0.16, name="Cog"):
    """เฟืองเครื่องจักร ฟัน ขอบ ซี่คานตัวไอ ดุมมีบ่า น็อตรอบดุม แกนกลมตามแกน z"""
    parts = [ring_gear(r, teeth, r * 0.8, thick, mat, bevel=False)]
    web = Frame(mat)
    web.disc((0, 0, 0), (0, 0, 1), r * 0.82, thick * 1.25, r * 0.74, 28)
    for k in range(spokes):
        a = TAU * k / spokes
        c, s = math.cos(a), math.sin(a)
        web.ibeam((r * 0.2 * c, r * 0.2 * s, 0), (r * 0.76 * c, r * 0.76 * s, 0), r * 0.12, thick * 0.86)
    parts.append(web.done())
    b = r * bore
    parts.append(lathe("hub", [(0, -thick * 1.15), (b, -thick * 1.15), (b, -thick * 0.7), (r * 0.25, -thick * 0.62), (r * 0.25, thick * 0.62), (b, thick * 0.7), (b, thick * 1.15), (0, thick * 1.15)], hub, 14))
    nuts = Frame("steel_light")
    for z in (-1, 1):
        nuts.ring((0, 0, z * thick * 0.62), (0, 0, z), r * 0.205, bolts, r * 0.03)
    parts.append(nuts.done())
    return join(name, parts)


class Kinds:
    """คลังชิ้นส่วนที่จะส่งออก กับรายการว่าแต่ละชิ้นวางที่ไหน หมุนเร็วเท่าไร"""

    def __init__(self):
        self.mesh, self.meta, self.places, self.groups = {}, {}, {}, []
        self.pieces, self.names, self.tally, self.scope = {}, {}, {}, ""

    def add(self, name, ob, far=0.0, low=None, low_far=0.0, near=0.0):
        """far คือระยะที่เลิกวาดตัวละเอียด 0 คือวาดเสมอ low คือชื่อตัวหยาบที่มาแทน near คือเริ่มวาดเมื่อไกลกว่านี้"""
        if name in self.mesh:
            raise ValueError(f"ชื่อ {name} ซ้ำ ตัวหลังจะทับตัวแรก")
        ob.name = ob.data.name = name
        self.mesh[name] = ob
        self.meta[name] = {"far": far, "low": low, "lowFar": low_far, "near": near}
        self.places.setdefault(name, [])
        # เลขทะเบียนรวมเปลี่ยนเป็นเลขภายในชิ้น เริ่มที่ 0
        a = ob.data.attributes["_PART"].data
        v = np.empty(len(a), np.float32)
        a.foreach_get("value", v)
        serial, local = np.unique(np.rint(v).astype(np.int64), return_inverse=True)
        a.foreach_set("value", local.astype(np.float32))
        self.names[name] = [PARTS[i] for i in serial]
        self.pieces[name] = len(serial)
        return ob

    def put(self, name, m, spin=0.0, run=(0.0, 0.0)):
        """run คือสายพาน ความเร็วกับระยะตามแกน x ของชิ้น สุดระยะแล้ววนกลับต้นทาง"""
        self.places[name].append((m, spin, run, self.scope))
        self.tally[self.scope] = self.tally.get(self.scope, 0) + self.pieces[name]


KINDS = Kinds()


class Machine:
    """ออร์แกเนลล์หนึ่งแบบ ประกอบจากหลายชิ้นที่หมุนแยกกันได้"""

    def __init__(self):
        self.parts = []

    def use(self, kind, m=None, spin=0.0, run=(0.0, 0.0)):
        self.parts.append((kind, m or Matrix.Identity(4), spin, run))
        return self

    def total(self):
        """จำนวนชิ้นส่วนในหนึ่งลำ"""
        return sum(KINDS.pieces[p[0]] for p in self.parts)


def pose(at, normal=(0, 0, 1), spin=0.0, scale=1.0):
    q = Vector(normal).to_track_quat("Z", "Y").to_matrix().to_4x4()
    return Matrix.Translation(Vector(at)) @ q @ Matrix.Rotation(spin, 4, "Z") @ Matrix.Scale(scale, 4)


def basis(at, x, z):
    """วางโดยกำหนดแกน x กับแกน z"""
    x, z = Vector(x).normalized(), Vector(z)
    z = (z - x * z.dot(x)).normalized()
    return Matrix.Translation(Vector(at)) @ Matrix((x, z.cross(x), z)).transposed().to_4x4()

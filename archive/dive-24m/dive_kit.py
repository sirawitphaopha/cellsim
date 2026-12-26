"""ชุดชิ้นส่วนวิศวกรรมของโลกขับยาน คานตัวไอ โครงถัก เฟือง น็อต
หน่วยเป็นเมตรในเกม ไมโทคอนเดรียยาว 10 เมตร จึงได้ 1 ไมโครเมตรจริงเท่ากับ 4 เมตร และ 1 นาโนเมตรเท่ากับ 4 มิลลิเมตร"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402
from common import *  # noqa: E402,F403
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

# ตัวนับชิ้นส่วน คานหนึ่งท่อน น็อตหนึ่งตัว เฟืองหนึ่งตัว นับเป็นหนึ่งชิ้น
PIECES = {"n": 0}
_new_object = common.new_object


def new_object(*a, **k):  # noqa: F811
    PIECES["n"] += 1
    return _new_object(*a, **k)


common.new_object = new_object


class Frame:
    """โครงเหล็กก้อนเดียว สะสมคานกับแผ่นไว้ในผิวเดียวกัน จึงเร็วและวาดในคำสั่งเดียว"""

    def __init__(self, mat):
        self.bm, self.mat, self.held = bmesh.new(), mat, False

    def box(self, a, b, w, h, up=None):
        """คานหน้าตัดสี่เหลี่ยม กว้าง w สูง h"""
        PIECES["n"] += 0 if self.held else 1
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
        was, self.held = self.held, True
        for s in (-1, 1):
            o = u * (s * (h - t) / 2)
            self.box(a + o, b + o, w, t, u)
        self.box(a, b, w * 0.2, h - 2 * t, u)
        self.held = was
        PIECES["n"] += 0 if was else 1
        return self

    def path(self, pts, w, h, ups=None, closed=False):
        """คานต่อท่อนตามทาง"""
        n = len(pts)
        was, self.held = self.held, True
        for i in range(n if closed else n - 1):
            self.box(pts[i], pts[(i + 1) % n], w, h, ups[i] if ups else None)
        self.held = was
        PIECES["n"] += 0 if was else 1
        return self

    def lattice(self, a, b, w, up=None, closed=False):
        """โครงถักระหว่างสองทาง คานบน คานล่าง และค้ำซิกแซก"""
        self.path(a, w, w, None, closed).path(b, w, w, None, closed)
        n = len(a)
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            self.box(a[i], b[i], w * 0.7, w * 0.7)
            self.box(*((a[i], b[j]) if i % 2 else (b[i], a[j])), w * 0.6, w * 0.6)
        if not closed:
            self.box(a[-1], b[-1], w * 0.7, w * 0.7)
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
            self.box(a + o, b + o, t, t, o)
        for i in range(bays):
            p, q = a.lerp(b, i / bays), a.lerp(b, (i + 1) / bays)
            for k in range(3):
                self.box(p + legs[k], q + legs[(k + 1) % 3], t * 0.6, t * 0.6)
        return self

    def bolt(self, at, normal, r):
        """หัวน็อตหกเหลี่ยม"""
        PIECES["n"] += 1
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
        PIECES["n"] += 1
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
        self.pieces, self.tally, self.scope, self.seen = {}, {}, "", 0

    def add(self, name, ob, far=0.0, low=None, low_far=0.0):
        """far คือระยะที่เลิกวาดตัวละเอียด 0 คือวาดเสมอ low คือชื่อตัวหยาบที่มาแทน"""
        ob.name = ob.data.name = name
        self.mesh[name] = ob
        self.meta[name] = {"far": far, "low": low, "lowFar": low_far}
        self.places.setdefault(name, [])
        self.pieces[name], self.seen = PIECES["n"] - self.seen, PIECES["n"]
        return ob

    def put(self, name, m, spin=0.0):
        self.places[name].append((m, spin))
        self.tally[self.scope] = self.tally.get(self.scope, 0) + self.pieces[name]


KINDS = Kinds()


class Machine:
    """ออร์แกเนลล์หนึ่งแบบ ประกอบจากหลายชิ้นที่หมุนแยกกันได้"""

    def __init__(self):
        self.parts = []

    def use(self, kind, m=None, spin=0.0):
        self.parts.append((kind, m or Matrix.Identity(4), spin))
        return self

    def total(self):
        """จำนวนชิ้นส่วนในหนึ่งลำ"""
        return sum(KINDS.pieces[k] for k, _, _ in self.parts)


def pose(at, normal=(0, 0, 1), spin=0.0, scale=1.0):
    q = Vector(normal).to_track_quat("Z", "Y").to_matrix().to_4x4()
    return Matrix.Translation(Vector(at)) @ q @ Matrix.Rotation(spin, 4, "Z") @ Matrix.Scale(scale, 4)


def basis(at, x, z):
    """วางโดยกำหนดแกน x กับแกน z"""
    x, z = Vector(x).normalized(), Vector(z)
    z = (z - x * z.dot(x)).normalized()
    return Matrix.Translation(Vector(at)) @ Matrix((x, z.cross(x), z)).transposed().to_4x4()

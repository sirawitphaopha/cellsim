"""ระบบส่งกำลังของทั้งเซลล์ เฟืองทุกชุดต่อถึงกัน
วงฟันแม่รอบเซนโทรโซมขับเฟืองลูก เฟืองลูกหมุนเพลาที่ทอดไปถึงทุกออร์แกเนลล์ตามแนวเดียวกับไมโครทิวบูล ปลายทางมีชุดเฟืองดอกจอก
แผงเฟืองบนออร์แกเนลล์ต่อกันเองด้วยเพลาข้าม ความเร็วทุกตัวคิดจากอัตราทดของวงฟันแม่"""
from mathutils.kdtree import KDTree

from dive_genes import curve
from dive_kit import *  # noqa: F403

PITCH = 0.12
CROWN = 2.5  # รัศมีวงฟันแม่
MASTER = 0.1  # อัตราหมุนวงฟันแม่ เรเดียนต่อวินาที
PINION = 0.2
SHAFT = 1.0
BEVEL_N = 16
PANEL = 0.9  # เฟืองกลางของแผงเฟืองหมุนเท่านี้


def shaft():
    """เพลาท่อนหนึ่งเมตร มีครีบเกลียวให้เห็นว่าหมุน ปลายเป็นหน้าแปลนยึดน็อต"""
    f, g = Frame("steel_light", "เพลาส่งกำลัง"), Frame("brass", "เพลาส่งกำลัง")
    f.disc((0, 0, 0.5), (0, 0, 1), 0.034, 1.0, 0, 10)
    for k in range(3):
        a = TAU * k / 3
        g.path([(0.037 * math.cos(a + TAU * 0.75 * i / 12), 0.037 * math.sin(a + TAU * 0.75 * i / 12), 0.08 + 0.84 * i / 12) for i in range(13)], 0.012, 0.012)
    for z in (0.02, 0.98):
        g.disc((0, 0, z), (0, 0, 1), 0.068, 0.03, 0.03, 16).ring((0, 0, z + (0.015 if z < 0.5 else -0.03)), (0, 0, 1), 0.053, 6, 0.008)
    return [f.done(), g.done()]


def shaft_low():
    f = Frame("brass")
    f.disc((0, 0, 0.5), (0, 0, 1), 0.046, 1.0, 0, 5)
    return f.done()


def hanger():
    """ตุ๊กตาลูกปืนรับเพลาตรงข้อโค้ง ตัวเรือนไม่หมุน"""
    f, g, parts = Frame("steel", "ตุ๊กตาลูกปืน"), Frame("brass", "ตุ๊กตาลูกปืน"), []
    f.disc((0, 0, 0), (0, 0, 1), 0.13, 0.07, 0.1, 18)
    g.disc((0, 0, 0), (0, 0, 1), 0.078, 0.075, 0.07, 18).ring((0, 0, 0.035), (0, 0, 1), 0.115, 8, 0.01)
    for k in range(10):
        a = TAU * k / 10
        parts.append(piece(ball("b", 0.013, (0.089 * math.cos(a), 0.089 * math.sin(a), 0), "steel_light", 1), f"ลูกปืนลูกที่ {k + 1}", "steel_light"))
    return [f.done(), g.done(), *parts]


def bevel():
    """เฟืองดอกจอก ฟันเอียงเข้าหาปลายกรวย"""
    f, g = Frame("copper", "เฟืองดอกจอก"), Frame("steel_light", "เฟืองดอกจอก")
    for k in range(BEVEL_N):
        a = TAU * k / BEVEL_N
        c, s = math.cos(a), math.sin(a)
        f.box((0.165 * c, 0.165 * s, 0.0), (0.1 * c, 0.1 * s, 0.07), 0.03, 0.03, (c, s, 1), "ฟัน")
    body = lathe("gear", [(0.03, -0.03), (0.15, -0.03), (0.158, -0.01), (0.094, 0.06), (0.03, 0.06)], "copper", 24)
    g.disc((0, 0, -0.05), (0, 0, 1), 0.06, 0.05, 0, 12).ring((0, 0, -0.03), (0, 0, -1), 0.1, 6, 0.012)
    return [f.done(), g.done(), body]


def gearbox():
    """เรือนเฟืองดอกจอกปลายทาง โครงเปิดให้เห็นเฟือง เพลาเข้าตามแกน z ออกตามแกน x"""
    f, g, w = Frame("steel", "เรือนเฟือง"), Frame("brass", "เรือนเฟือง"), 0.26
    q = [(-w, -w), (w, -w), (w, w), (-w, w)]
    for k in range(4):
        (x, y), (x2, y2) = q[k], q[(k + 1) % 4]
        f.box((x, y, -w), (x, y, w), 0.035, 0.035)
        for z in (-w, w):
            f.box((x, y, z), (x2, y2, z), 0.035, 0.035)
            g.bolt((x, y, z + (0.018 if z > 0 else -0.018)), (0, 0, 1 if z > 0 else -1), 0.018)
    for p, n in (((0, 0, -w), (0, 0, 1)), ((w, 0, 0), (1, 0, 0))):
        g.disc(p, n, 0.1, 0.05, 0.04, 18)
        u = Vector(n).orthogonal().normalized()
        for s in (-1, 1):
            f.box(Vector(p) + u * 0.09 * s, Vector(p) + u * w * s, 0.03, 0.04)
    return [f.done(), g.done()]


def link():
    """เพลาข้ามระหว่างแผงเฟือง ยาวหนึ่งเมตรตอนปั้น ยืดหดตามระยะจริง"""
    f, g = Frame("steel_light", "เพลาข้าม"), Frame("copper", "เพลาข้าม")
    f.disc((0, 0, 0.5), (0, 0, 1), 0.008, 1.0, 0, 7)
    for k in range(2):
        a = math.pi * k
        g.path([(0.0085 * math.cos(a + TAU * i / 10), 0.0085 * math.sin(a + TAU * i / 10), 0.06 + 0.88 * i / 10) for i in range(11)], 0.004, 0.004)
    return [f.done(), g.done()]


def build_drive():
    n = teeth_for(CROWN, PITCH)
    crown = Frame("steel", "วงฟันแม่")
    for r in (CROWN - 0.12, CROWN - 0.3):
        crown.disc((0, 0, 0), (0, 0, 1), r + 0.03, 0.2, r - 0.03, 96)
    ins, out = ([(q * math.cos(TAU * k / 72), q * math.sin(TAU * k / 72), 0) for k in range(72)] for q in (CROWN - 0.3, CROWN - 0.12))
    crown.lattice(ins, out, 0.045, None, True)
    nuts = Frame("brass", "วงฟันแม่")
    for s in (-1, 1):
        nuts.ring((0, 0, 0.1 * s), (0, 0, s), CROWN - 0.12, 72, 0.02)
    KINDS.add("DriveCrown", join("DriveCrown", [ring_gear(CROWN, n, CROWN - 0.1, 0.16, "brass", bevel=False), crown.done(), nuts.done()]))
    KINDS.add("DrivePinion", cog(PINION, teeth_for(PINION, PITCH), 0.16, "copper", 4), 30)
    KINDS.add("DriveShaft", join("DriveShaft", shaft()), 8, "DriveShaftLow", 60)
    KINDS.add("DriveShaftLow", shaft_low())
    KINDS.add("DriveHanger", join("DriveHanger", hanger()), 9)
    KINDS.add("BevelGear", join("BevelGear", bevel()), 16)
    KINDS.add("DriveBox", join("DriveBox", gearbox()), 24)
    KINDS.add("LinkShaft", join("LinkShaft", link()), 6)


def route(a, out, b, wall, hits, skip, rnd):
    """ทางเพลาที่ไม่ชนออร์แกเนลล์ หาไม่ได้เอาทางที่ชนน้อยที่สุด"""
    best, least = None, 1e9
    for i in range(50):
        sway = 0.4 + i * 0.13
        mids = [a.lerp(b, t) + Vector([rnd.gauss(0, sway) for _ in range(3)]) for t in (0.4, 0.72)]
        path = curve([a, a + out * 1.0, *mids, b], 6)
        bad = int(hits(path[7:-4], 0.0, skip).sum()) + sum(p.length > wall - 1.3 for p in path) * 3
        if bad < least:
            best, least = path, bad
        if not bad:
            break
    return best, least


def lay_shaft(path, w):
    """เพลาหมุนรอบแกนตัวเองทุกท่อนด้วยความเร็วเดียวกัน ข้อโค้งมีตุ๊กตาลูกปืนรับ"""
    gears = 0
    for i, (p, q) in enumerate(zip(path, path[1:])):
        d = q - p
        if d.length < 1e-4:
            continue
        KINDS.put("DriveShaft", pose(p, d, i) @ Matrix.Diagonal((1, 1, d.length / SHAFT, 1)), w)
        gears += 1
        if i:
            KINDS.put("DriveHanger", pose(p, d))
    return gears


def transmission(hub, targets, wall, hits, rnd):
    """targets คือ (จุดบนผิวออร์แกเนลล์ ทิศออกจากผิว จุดกลางออร์แกเนลล์)"""
    KINDS.scope = "centrosome"
    axes = [Vector((1, 0.2, 0.1)).normalized(), Vector((-0.2, 1, 0.3)).normalized(), Vector((0.1, -0.3, 1)).normalized()]
    w = -MASTER * teeth_for(CROWN, PITCH) / teeth_for(PINION, PITCH)
    slots = []
    for k, ax in enumerate(axes):
        m = pose(hub, ax) @ Matrix.Scale(1 + 0.16 * k, 4)
        KINDS.put("DriveCrown", m, MASTER)
        r = (CROWN + PINION) * (1 + 0.16 * k)
        u, v = m.to_3x3() @ Vector((1, 0, 0)), m.to_3x3() @ Vector((0, 1, 0))
        u, v = u.normalized(), v.normalized()
        slots += [(hub + (u * math.cos(TAU * j / 30) + v * math.sin(TAU * j / 30)) * r, ax, 1 + 0.16 * k) for j in range(30)]
    KINDS.scope, crossed = "drive", 0
    for at, n, heart in sorted(targets, key=lambda t: (t[0] - hub).length):
        end = at + n * 0.55
        slots.sort(key=lambda s: (s[0] - end).length)
        p, ax, size = slots.pop(0)
        side = 1 if (end - p).dot(ax) > 0 else -1
        KINDS.put("DrivePinion", pose(p, ax * side) @ Matrix.Scale(size, 4), w * side)
        path, bad = route(p, ax * side, end, wall, hits, np.array(heart, float), rnd)
        crossed += bad > 0
        lay_shaft(path, w * side)
        d = (path[-1] - path[-2]).normalized()
        x = d.orthogonal().normalized()
        KINDS.put("DriveBox", basis(end, x, d))
        KINDS.put("BevelGear", pose(end - d * 0.165, d), w * side)
        KINDS.put("BevelGear", pose(end + x * 0.165, -x, math.pi / BEVEL_N), w * side)
        # เพลาออกจากเรือนเฟืองลงไปขับตัวออร์แกเนลล์
        KINDS.put("DriveShaft", pose(end + x * 0.2, at + x * 0.2 - n * 0.3 - (end + x * 0.2)) @ Matrix.Diagonal((1, 1, 0.85, 1)), w * side)
    # เฟืองบริวารของเซนโทรโซมขบวงฟันแม่ ไม่ลอยเดี่ยว
    KINDS.scope = "centrosome"
    for p, ax, size in slots[:34]:
        KINDS.put("SatelliteCog", pose(p - (p - hub).normalized() * 0.04, ax) @ Matrix.Scale(size, 4), w * PINION / 0.16)
    print("ส่งออก เพลาส่งกำลัง", len(targets), "สาย ลอดชน", crossed)


def link_panels():
    """แผงเฟืองที่อยู่ติดกันต่อเพลาข้าม เฟืองกลางของทุกแผงหมุนเท่ากัน จึงทดผ่านเพลาได้พอดี"""
    by = {}
    for k in range(4):
        for m, _, _, scope in KINDS.places[f"Movement{k}"]:
            by.setdefault(scope, []).append(m)
    total = 0
    for scope, rows in by.items():
        KINDS.scope = scope
        total += link_rows(rows, lambda m: KINDS.put("LinkShaft", m, PANEL * 3))
    print("ส่งออก เพลาข้ามแผงเฟือง", total)


def link_rows(rows, put, most=1.5):
    """ต่อแต่ละแผงกับเพื่อนบ้านที่ใกล้ที่สุดสองแผง"""
    pts = [m.to_translation() + (m.to_3x3() @ Vector((0, 0, 1))).normalized() * 0.03 for m in rows]
    tree = KDTree(len(pts))
    for i, p in enumerate(pts):
        tree.insert(p, i)
    tree.balance()
    done = set()
    for i, p in enumerate(pts):
        for q, j, far in tree.find_n(p, 3):
            pair = (min(i, j), max(i, j))
            if i == j or pair in done or not 0.12 < far < most:
                continue
            done.add(pair)
            put(pose(p, q - p) @ Matrix.Diagonal((1, 1, far, 1)))
    return len(done)

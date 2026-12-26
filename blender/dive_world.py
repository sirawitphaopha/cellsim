"""จัดวางทั้งเซลล์ หน่วยที่ปั้นคือ 4 ต่อไมโครเมตร ตอนส่งออกคูณ GROW ให้นิวเคลียสกว้าง 100 เมตร"""
from dive_kit import *  # noqa: F403
import dive_cortex as cx
import dive_detail2 as d2
import dive_drive as drive
import dive_membranes as dm
import dive_molecules as mol
import dive_nucleus as dn
import dive_rim as rim
from dive_detail import build_mito_detail
from dive_genes import build_genes, chromatin_loops, curve, free_polysome, lay, RNA_LEN
from dive_mito import GAP, HALF, R as MITO_R, TOP, around, build_mito
from dive_small import SEG, build_small
from dive_train import build_crowd, build_movements

WALL = 34.0
EDGE = 48.0  # ขอบโลกนอกเซลล์
NUC = Vector((-8.5, 1.0, 0.5))
HUB = Vector((13.5, -2.0, 7.0))
GOLGI = Vector((14.5, -7.0, -6.0))
GOLGI_UP = Vector((0.86, -0.36, 0.36)).normalized()
SER = Vector((-13.0, -14.5, -13.5))
START = NUC + dn.OPEN * 23.5
MITOS = (((7.0, -17.5, -9.0), (0.12, -0.45, 0.88), 0.3), ((-13.0, -11.0, 16.0), (0.2, -0.6, 0.77), -0.35), ((22.0, 4.0, 14.5), (-0.3, -0.7, 0.65), 0.9),
         ((23.5, -1.0, -13.0), (-0.2, -0.6, 0.77), 2.4), ((4.0, 5.0, 21.0), (0, -0.7, 0.7), 0.1), ((-3.0, -2.0, -20.0), (0, -0.5, 0.86), -0.2), ((9.0, 20.0, 1.0), (0.1, -0.8, 0.6), 1.2))
LYSOS = ((17.5, -15.0, 6.5), (11.0, -14.5, 1.5), (24.5, -8.5, 2.0), (-7.0, -15.5, -13.0), (24.0, -10.0, -5.5), (5.0, -14.0, 12.0))
PEROXS = ((21.0, -11.5, 9.0), (4.5, -13.5, 7.0), (-21.0, -14.0, 9.0), (19.0, -14.5, -8.0), (12.0, 4.0, -17.0))


def web(v, k=1.0):
    return [round(v.x * k, 4), round(v.z * k, 4), round(-v.y * k, 4)]


SOLIDS, SIGHTS, HOLES = [], [], []
DRIVEN = []  # จุดรับเพลาส่งกำลังของแต่ละออร์แกเนลล์ จุดบนผิว ทิศออก จุดกลาง


def driven(heart, r, axis=None, avoid=None):
    """จุดบนผิวด้านที่หันเข้าหาเซนโทรโซม ไม่ใช่ด้านที่เปิดให้มอง"""
    n = HUB - heart
    if axis is not None:
        n -= axis * n.dot(axis)
    n.normalize()
    if avoid is not None and n.dot(avoid) > -0.1:
        n = (n - avoid * (n.dot(avoid) + 0.25)).normalized()
    DRIVEN.append((heart + n * r, n, heart))


def solid(kind, a, b=None, r=0.0, r2=0.0, n=(0, 0, 1), k=0.0):
    """สิ่งกีดขวาง ชนิด 0 แคปซูลมีรอยตัด 1 เปลือกทรงกลมมีช่องเปิด 2 เปลือกเฉพาะด้าน 3 ขอบโลก"""
    SOLIDS.append((kind, np.array(a, float), np.array(a if b is None else b, float), r, r2, np.array(Vector(n).normalized(), float), k))


def solid_rows():
    out = []
    for kind, a, b, r, r2, n, k in SOLIDS:
        # ค่ากำกับของแคปซูลเป็นระยะ ของเปลือกเป็นโคไซน์
        out += [kind, *web(Vector(a), GROW), *web(Vector(b), GROW), round(r * GROW, 4), round(r2 * GROW, 4), *web(Vector(n)), round(k * GROW if kind == 0 else k, 4)]
    return out


def sight(ident, name, micron, at, reach, view=None):
    """ป้ายชื่อ ขนาดคิดจากของจริงเป็นไมโครเมตร view คือทิศที่ยานควรมองเข้ามา"""
    view = Vector(view) if view is not None else START - Vector(at)
    m = micron * M * GROW
    SIGHTS.append({"id": ident, "name": name, "size": f"{'ยาว' if ident in ('mito', 'centrosome') else 'กว้าง'} {m:.0f} m ของจริง {micron:g} µm", "at": web(Vector(at), GROW), "reach": round(reach * GROW, 2), "view": web(view.normalized())})


def hits(points, more=0.0, skip=None):
    """จุดไหนชนออร์แกเนลล์บ้าง คิดพร้อมกันทั้งชุด"""
    p = np.array(points, float).reshape(-1, 3)
    bad = np.zeros(len(p), bool)
    for kind, a, b, r, r2, n, k in SOLIDS:
        if skip is not None and np.linalg.norm(a - skip) < 0.1:
            continue
        q = p - a
        if kind == 0:
            ab = b - a
            t = np.clip(q @ ab / max(1e-6, ab @ ab), 0, 1)
            bad |= np.linalg.norm(q - t[:, None] * ab, axis=1) < r + 0.35 + more
        elif kind in (1, 2):
            d = np.linalg.norm(q, axis=1)
            side = (q @ n) / np.maximum(d, 1e-6) - k
            if kind == 1:
                bad |= d < r2 + 0.4 + more
            else:
                bad |= (d > r - more) & (d < r2 + 0.4 + more) & (side > -0.12 - more / 14)
    return bad


def blocked(p, more=0.0):
    return bool(hits([p], more)[0])


def clear(points, r):
    """ที่ตรงนี้ว่างพอไหม ไม่ชนของเดิม ไม่ทะลุผนัง ไม่บังจุดเริ่ม และไม่ขวางหน้านิวเคลียสกับกอลจิ"""
    if any(p.length > WALL - 2.2 - r or (p - START).length < 4 + r for p in points):
        return False
    for c, d in ((NUC, dn.OPEN), (GOLGI, Vector((-0.1, -0.95, 0.3)))):
        if any(0 < (p - c).dot(d) < 27 and ((p - c) - d * (p - c).dot(d)).length < 6.5 + r for p in points):
            return False
    return not hits(points, r).any()


def scatter(found, count, r, rnd):
    """หาที่ว่างเพิ่มจนครบ"""
    for _ in range(4000):
        if len(found) >= count:
            return
        p = Vector([rnd.uniform(-31, 31) for _ in range(3)])
        if clear([p], r) and all((p - q).length > r * 2 for q in found):
            found.append(p)


def any_dir(rnd):
    return Vector([rnd.gauss(0, 1) for _ in range(3)]).normalized()


def face(at, roll):
    """หันด้านที่ผ่าไว้เข้าหาจุดเริ่มของยาน"""
    back = (at - START).normalized()
    side = back.cross(Vector((0, 0, 1))).normalized()
    return Matrix.Translation(at) @ Matrix((side, back, side.cross(back))).transposed().to_4x4() @ Matrix.Rotation(roll, 4, "Y")


def upright(at, d, up):
    """แกน z ตาม d และแกน x ชี้ตรงข้ามกับ up"""
    x = (d * d.dot(up) - up).normalized()
    return Matrix.Translation(at) @ Matrix((x, d.cross(x), d)).transposed().to_4x4()


# ---------- ออร์แกเนลล์ ----------
def nucleus(rnd):
    KINDS.scope = "nucleus"
    dn.build_nucleus(NUC)
    core = NUC + Vector((0.2, 0.2, -0.4))
    solid(1, NUC, r=dn.LAMINA - 0.1, r2=dn.R + 0.25, n=dn.OPEN, k=dn.OPEN_COS)
    solid(0, core, r=4.5, k=99)
    sight("nucleus", "นิวเคลียส", 6, NUC, 12.5, dn.OPEN)
    sight("nucleolus", "นิวคลีโอลัส", 2.2, core, 4.5, dn.OPEN)
    chromatin_loops(NUC, 5.6, dn.LAMINA - 0.3, 26, dn.is_open, rnd)


def endomembranes():
    KINDS.scope = "er"
    dm.build_rough_er(NUC)
    mid = dm.ray((dm.AZ[0] + dm.AZ[1]) / 2, math.pi / 2)
    solid(2, NUC, r=dm.ER_IN - 0.2, r2=dm.ER_IN + dm.ER_STEP * 5 + 0.5, n=mid, k=math.cos(math.radians(50)))
    sight("er", "ร่างแหเอนโดพลาซึมแบบขรุขระ", 5, NUC + mid * 15, 6, mid + Vector((0.5, -0.8, 0.2)))
    KINDS.scope = "ser"
    dm.build_smooth_er(SER)
    solid(0, SER - Vector((2.4, 0, 0)), SER + Vector((2.4, 0, 0)), 2.6, k=99)
    sight("ser", "ร่างแหเอนโดพลาซึมแบบเรียบ", 2.5, SER, 4)
    driven(SER, 4.2)
    KINDS.scope = "golgi"
    dm.build_golgi(GOLGI, GOLGI_UP)
    solid(0, GOLGI - GOLGI_UP * 0.6, GOLGI + GOLGI_UP * 0.6, 3.9, k=99)
    sight("golgi", "กอลจิคอมเพล็กซ์", 2.3, GOLGI, 4.6, (-0.1, -0.95, 0.3))
    driven(GOLGI, 4.9, GOLGI_UP)
    for k in (-1, 1):
        out = (HUB - NUC).normalized()
        n = (Matrix.Rotation(0.42 * k, 3, out.orthogonal()) @ out).normalized()
        DRIVEN.append((NUC + n * 12.5, n, NUC))


def add_mito(m):
    at, ax, up = m.to_translation(), m.to_3x3() @ Vector((1, 0, 0)), m.to_3x3() @ Vector((0, 0, 1))
    solid(0, at - ax * HALF, at + ax * HALF, MITO_R + 0.12, 0, up, TOP + 0.12)
    sight("mito", "ไมโทคอนเดรีย", 2.5, at, 2.2, up)
    driven(at, MITO_R + 0.1, ax.normalized(), up.normalized())


def mitochondria(rnd):
    mito = build_mito()
    build_mito_detail(mito)
    for k in range(12):
        x = -3.245 + 0.59 * k
        for j in range(10):
            an = GAP + (TAU - 2 * GAP) * (j + 0.5) / 10
            p = around(x, MITO_R + 0.05, an)
            mito.use(f"Movement{(k + j) % 4}", basis(p, (1, 0, 0), (0, p.y, p.z)))
    # แผงเฟืองในลำเดียวกันต่อเพลาข้ามถึงกันทั้งหมด
    panels = [p[1] for p in mito.parts if p[0].startswith("Movement")]
    drive.link_rows(panels, lambda m: mito.use("LinkShaft", m, drive.PANEL * 3))
    KINDS.tally["mito"] = mito.total()
    spots = [pose(at, n, spin) for at, n, spin in MITOS]
    for m in spots:
        add_mito(m)
    for _ in range(4000):
        if len(spots) >= 17:
            break
        at = Vector([rnd.uniform(-29, 29) for _ in range(3)])
        m = pose(at, (rnd.uniform(-0.5, 0.5), -0.7, rnd.uniform(0.2, 0.9)), rnd.uniform(0, 3))
        ax = m.to_3x3() @ Vector((1, 0, 0))
        if clear([at + ax * k for k in (-3.6, -1.8, 0, 1.8, 3.6)], 2.4):
            spots.append(m)
            add_mito(m)
    KINDS.groups.append(("mito", mito.parts, spots))


def bags(rnd):
    d2.bag_kinds()
    found = [Vector(p) for p in LYSOS]
    scatter(found, 17, 1.9, rnd)
    for i, at in enumerate(found):
        KINDS.scope = "" if i else "lysosome"
        m = face(at, rnd.uniform(-0.4, 0.4))
        KINDS.put("Lysosome", m)
        d2.dress_lysosome(m, rnd)
        for s in (-1, 1):
            KINDS.put("LysoRoller", m @ Matrix.Translation((0.445 * s, -0.05, 0.1)) @ Matrix.Rotation(math.pi / 2, 4, "X") @ Matrix.Rotation(0.24 if s > 0 else 0, 4, "Z"), 0.7 * s)
        solid(0, at, r=1.3, k=99)
        sight("lysosome", "ไลโซโซม", 0.6, at, 1.3)
        driven(at, 1.32, None, (START - at).normalized())
    found = [Vector(p) for p in PEROXS]
    scatter(found, 15, 1.7, rnd)
    for i, at in enumerate(found):
        KINDS.scope = "" if i else "peroxisome"
        m = face(at, 0)
        KINDS.put("Peroxisome", m)
        d2.dress_peroxisome(m, rnd)
        solid(0, at, r=1.1, k=99)
        sight("peroxisome", "เพอร์ออกซิโซม", 0.5, at, 1.1)
        driven(at, 1.12, None, (START - at).normalized())


def centrosome(rnd):
    KINDS.scope = "centrosome"
    for m in (Matrix.Translation(HUB) @ Matrix.Rotation(0.4, 4, "X"), Matrix.Translation(HUB + Vector((1.6, 0, 0.4))) @ Matrix.Rotation(math.pi / 2, 4, "Y")):
        KINDS.put("Barrel", m)
    solid(0, HUB, HUB + Vector((1.6, 0, 0.3)), 1.0, k=99)
    sight("centrosome", "เซนทริโอล", 0.5, HUB, 1.6)


# ---------- โครงร่างเซลล์ ----------
def rails(rnd):
    """ไมโครทิวบูลแผ่จากเซนทริโอลไปถึงผนัง ไคนีซินเดินต่อเนื่องไม่มีสะดุด เพราะตัวที่ถึงปลายช่วงทับตำแหน่งต้นช่วงของตัวถัดไปพอดี"""
    n, hub = 150, np.array(HUB, float)
    for i in range(n):
        z = 1 - 2 * (i + 0.5) / n
        a, r = i * 2.399963229728653, math.sqrt(1 - z * z)
        d = Vector((r * math.cos(a), r * math.sin(a), z))
        ts = np.arange(1.4, 60, 0.3)
        pts = np.array(HUB) + ts[:, None] * np.array(d)
        stop = (np.linalg.norm(pts, axis=1) > WALL - 1.2) | hits(pts, skip=hub)
        length = ts[np.argmax(stop)]
        if length < 9:
            continue
        q = d.orthogonal()
        KINDS.put("GammaRing", basis(HUB + d * 1.4, q, d))
        count = int((length - 1.4) / SEG)
        for k in range(count):
            KINDS.put("Rail", basis(HUB + d * (1.4 + k * SEG), q, d))
        lap, side = count * SEG / 3, any_dir(rnd)
        side = (side - d * side.dot(d)).normalized()
        for k in range(3):
            inward = i % 3 == 0
            at = HUB + d * (1.4 + lap * (k + (1 if inward else 0)))
            KINDS.put("Walker", upright(at, -d if inward else d, side), 0, (0.12, lap))


def actin_bundles(rnd):
    """สายใยรับแรง มัดไมโครฟิลาเมนต์เจ็ดเส้นขึงข้ามเซลล์ มีแอลฟาแอกทินินยึดและไมโอซินดึง"""
    made = 0
    for _ in range(3000):
        if made >= 30:
            break
        a, b = any_dir(rnd) * (WALL - 0.25), any_dir(rnd) * (WALL - 0.25)
        if not 16 < (a - b).length < 44:
            continue
        mid = (a + b) / 2 + any_dir(rnd) * 1.5
        path = curve([a, mid, b], 26)
        if hits(path, 0.2).any() or min((p - START).length for p in path) < 2.5:
            continue
        made += 1
        d = (b - a).normalized()
        u = d.orthogonal().normalized()
        v = d.cross(u)
        for k in range(7):
            o = Vector() if k == 0 else (u * math.cos(TAU * k / 6) + v * math.sin(TAU * k / 6)) * 0.15
            lay("Actin", rim.ACTIN, [p + o for p in path])
        for i in range(2, len(path) - 2):
            for k in range(3):
                w = u * math.cos(TAU * k / 6 + i) + v * math.sin(TAU * k / 6 + i)
                KINDS.put("Actinin", basis(path[i].lerp(path[i + 1], k / 3) + w * 0.075, w, d))
            if i % 5 == 0:
                KINDS.put("Myosin", basis(path[i] + u * 0.22, v, path[i + 1] - path[i - 1]))
    print("ส่งออก มัดไมโครฟิลาเมนต์", made)


def ropes(rnd):
    """อินเตอร์มีเดียตฟิลาเมนต์ กรงรอบนิวเคลียส แล้วแผ่ไปยึดผนังที่เดสโมโซม"""
    made = 0
    for _ in range(6000):
        if made >= 90:
            break
        d = any_dir(rnd)
        if d.dot(dn.OPEN) > dn.OPEN_COS - 0.12:
            continue
        a, end = NUC + d * 12.75, (NUC + d * 12.75 + d * 30 + any_dir(rnd) * 9).normalized() * (WALL - 0.12)
        mids = [a.lerp(end, t) + any_dir(rnd) * 1.8 for t in (0.3, 0.65)]
        path = curve([a, *mids, end], 16)
        if hits(path[3:], 0.05).any() or max(p.length for p in path) > WALL:
            continue
        made += 1
        lay("Rope", rim.ACTIN, path)
        n = end.normalized()
        KINDS.put("Desmosome", pose(n * WALL, n, made))
        HOLES.append((n, 0.36))
    for _ in range(80):
        a = any_dir(rnd)
        t = a.orthogonal().normalized()
        t = Matrix.Rotation(rnd.uniform(0, TAU), 3, a) @ t
        path = [NUC + (a * math.cos(q) + t * math.sin(q)) * (12.62 + 0.1 * math.sin(q * 9)) for q in [0.045 * i for i in range(24)]]
        if not any(dn.is_open(p - NUC, -0.03) for p in path):
            lay("Rope", rim.ACTIN, path)
    print("ส่งออก อินเตอร์มีเดียตฟิลาเมนต์", made)


# ---------- ขนส่ง ----------
def traffic(rnd):
    """เวสิเคิลจาก ER ไปกอลจิ จากกอลจิไปผนัง และเอ็มอาร์เอ็นเอออกทางรูนิวเคลียส"""
    a, b = Vector((3.4, -8.6, -3.0)), Vector((10.6, -7.2, -4.8))
    for _ in range(150):
        o = Vector([rnd.uniform(-1.7, 1.7) for _ in range(3)])
        d = b - a
        KINDS.put("Vesicle", pose(a.lerp(b, rnd.random()) + o, d, rnd.uniform(0, 6), rnd.uniform(0.7, 1.2)), 0, (rnd.uniform(0.12, 0.25), 3.2))
    for _ in range(110):
        d = (GOLGI_UP + any_dir(rnd) * 0.75).normalized()
        at = GOLGI + GOLGI_UP * 2.6 + d * rnd.uniform(0.4, 7)
        KINDS.put("Vesicle", pose(at, d, rnd.uniform(0, 6), rnd.uniform(0.9, 1.5)), 0, (rnd.uniform(0.15, 0.3), 5))
    pores = [m.to_translation() - NUC for m, *_ in KINDS.places["Pore"]]
    rnd.shuffle(pores)
    for p in pores[:210]:
        d = p.normalized()
        u = d.orthogonal().normalized()
        side = [u * rnd.uniform(-1, 1) + d.cross(u) * rnd.uniform(-1, 1) for _ in range(4)]
        path = curve([NUC + d * 10.0 + side[0], NUC + d * 11.0 + side[1] * 0.2, NUC + d * 12.05, NUC + d * 12.9 + side[2] * 0.2, NUC + d * 14.0 + side[3]], 12)
        lay("Rna", RNA_LEN, path, run=0.05)
    count = 0
    for _ in range(4000):
        if count >= 230:
            break
        at = NUC + any_dir(rnd) * rnd.uniform(13, 24)
        if at.length < WALL - 3 and not blocked(at, 1.0):
            count += 1
            free_polysome(at, rnd)


# ---------- รอบนอก ----------
def outside(rnd):
    KINDS.scope = "rim"
    villi = []
    for _ in range(18):
        c = any_dir(rnd)
        u = c.orthogonal().normalized()
        v = c.cross(u)
        for k in range(34):
            a, q = k * 2.399963, 0.021 * math.sqrt(k + 0.5)
            d = (c + (u * math.cos(a) + v * math.sin(a)) * q).normalized()
            villi.append(d)
            KINDS.put("Microvillus", pose(d * WALL, (d + any_dir(rnd) * 0.05), rnd.uniform(0, 6), 1) @ Matrix.Diagonal((1, 1, rnd.uniform(0.75, 1.2), 1)))
            HOLES.append((d, 0.19))
    busy = [np.array(h[0]) for h in HOLES]
    pits, angle = 0, [100, 51.6, 22]
    for _ in range(9000):
        if pits >= 420:
            break
        d = any_dir(rnd)
        if min(np.linalg.norm(np.array(busy) - np.array(d), axis=1)) < 0.034:
            continue
        busy.append(np.array(d))
        stage = pits % 3
        pits += 1
        KINDS.put(f"Pit{stage + 1}", pose(d * WALL, d, rnd.uniform(0, 6)))
        HOLES.append((d, 0.03 + rim.VES * math.sin(math.radians(angle[stage]))))
        if stage:
            # ถุงที่ขาดจากเยื่อแล้ว วิ่งเข้าข้างในเรื่อย ๆ
            for k in range(2):
                KINDS.put("CoatedVesicle", pose(d * (WALL - 0.55 - 1.7 * k), -d, k), 0, (0.16, 1.7))
            KINDS.put("Vesicle", pose(d * (WALL - 4.0), -d, 0, 1.1), 0, (0.16, 3.4))
    print("ส่งออก หลุมรับของ", pits)
    for _ in range(70):
        a = any_dir(rnd)
        t = Matrix.Rotation(rnd.uniform(0, TAU), 3, a) @ a.orthogonal().normalized()
        r = rnd.uniform(36.5, 46)
        knots = [(a * math.cos(q) + t * math.sin(q)) * (r + rnd.uniform(-1.6, 1.6)) for q in [0.2 * i for i in range(7)]]
        lay("Collagen", rim.COLLAGEN, curve(knots, 14))


ZONES = {
    # ชนิด สัดส่วน ขยายกี่เท่า
    "inside": (("Proteasome", 0.1, 1), ("Glycolysis", 0.13, 1), ("Chaperonin", 0.13, 1), ("Twin", 0.13, 1), ("Ribosome", 0.09, 1), ("Trna", 0.08, 1), ("Atp", 0.07, 4), ("Glucose", 0.06, 4), ("Alanine", 0.05, 4), ("Phenylalanine", 0.03, 4),
               ("Palmitate", 0.02, 4), ("Potassium", 0.05, 4), ("Pyruvate", 0.03, 4), ("Calcium", 0.01, 4), ("Adp", 0.02, 4)),
    "outside": (("Glucose", 0.17, 4), ("Alanine", 0.08, 4), ("Phenylalanine", 0.04, 4), ("Sodium", 0.14, 4), ("Chloride", 0.12, 4), ("Oxygen", 0.1, 4), ("Water", 0.05, 4), ("Albumin", 0.11, 1), ("Ldl", 0.07, 1), ("VitaminC", 0.03, 4),
                ("Calcium", 0.03, 4), ("Iron", 0.02, 4), ("Triglyceride", 0.02, 4), ("CarbonDioxide", 0.02, 4)),
    "nucleus": (("Spliceosome", 0.16, 1), ("Twin", 0.14, 1), ("Importin", 0.2, 1), ("Atp", 0.18, 4), ("Trna", 0.1, 1), ("Proteasome", 0.06, 1), ("Potassium", 0.08, 4), ("Ribosome", 0.08, 1)),
}


def crowd_table():
    """ตัวระยะกลางของเครื่องคือเฟืองมีเพลา ของโมเลกุลคือลูกกลมทรงเดียวกับมันเอง"""
    tints = {"Proteasome": "#d9a24a", "Glycolysis": "#d98052", "Chaperonin": "#5fb0a6", "Twin": "#b7c2c8", "Ribosome": "#d4707f", "Trna": "#9a82c4", "Spliceosome": "#d4707f", "Importin": "#c4ccd0", "Glucose": "#d4657a", "Sodium": "#9a82c4",
             "Chloride": "#7fa84e", "Potassium": "#3f9f98", "Oxygen": "#e2708a", "Ldl": "#e3ab45", "Albumin": "#4f8fc0"}
    out = {}
    for zone, rows in ZONES.items():
        out[zone] = [{"kind": k, "share": s, "scale": round(GROW * z, 4), "mid": f"{k}Low" if f"{k}Low" in KINDS.mesh and z > 1 or k in ("Ldl", "Albumin") else "CrowdMid", "tint": tints.get(k, "#cfae4e")} for k, s, z in rows]
    return out


def lipid_table():
    return {"spacing": round(0.78 * NM * mol.BIGGER * GROW, 5), "scale": round(mol.BIGGER * GROW, 4), "holes": [x for d, r in HOLES for x in [*web(Vector(d)), round(r * GROW, 3)]],
            "proteins": [{"kind": k, "share": s} for k, _, s in rim.SURFACE], "girth": round(3.6 * NM * mol.BIGGER * GROW, 4)}


def place_all(note):
    rnd = random.Random(2)
    build_movements()
    build_crowd()
    build_genes()
    mol.build_molecules()
    rim.build_rim()
    build_small()
    cx.build_cortex()
    drive.build_drive()
    note("ชิ้นส่วนกลาง")
    nucleus(rnd)
    note("นิวเคลียส")
    endomembranes()
    note("ER กับกอลจิ")
    mitochondria(rnd)
    bags(rnd)
    centrosome(rnd)
    note("ออร์แกเนลล์ที่เหลือ")
    d2.build_detail(NUC, pose(GOLGI, GOLGI_UP) @ Matrix.Translation((0, 0, -dm.GAPZ * 2.5)), HUB, rnd)
    KINDS.scope = "skeleton"
    rails(rnd)
    actin_bundles(rnd)
    ropes(rnd)
    KINDS.scope = "traffic"
    traffic(rnd)
    outside(rnd)
    note("ขนส่งกับรอบนอก")
    # หลุมบนเยื่อครบแล้วจึงปูตาข่ายค้ำ เว้นตรงหลุม
    KINDS.scope = "cortex"
    cx.lattice(WALL, HOLES, random.Random(77))
    note("โครงค้ำใต้เยื่อ")
    drive.transmission(HUB, DRIVEN, WALL, hits, random.Random(78))
    drive.link_panels()
    note("เพลาส่งกำลัง")
    solid(3, (0, 0, 0), r=EDGE)

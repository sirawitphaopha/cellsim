"""ขนาดของลำ ชิ้นใช้ซ้ำ และทะเบียนของที่กดโยกหมุนได้"""
from dive_kit import *  # noqa: F403

KIT.update({
    "leather": ("#7e2a24", 0.46, 0.0, 1, 0), "leather_dark": ("#3a2723", 0.5, 0.0, 1, 0), "wood": ("#8a5530", 0.42, 0.0, 1, 0), "wood_dark": ("#5a3520", 0.4, 0.0, 1, 0), "canvas": ("#c8a56a", 0.85, 0.0, 1, 0),
    "ink": ("#26252a", 0.5, 0.3, 1, 0), "rubber": ("#2d2c2e", 0.8, 0.0, 1, 0), "lining": ("#efe7d6", 0.55, 0.0, 1, 0), "red": ("#b8332a", 0.35, 0.0, 1, 0), "chrome": ("#dfe4e6", 0.12, 1.0, 1, 0),
})
THAI.update({"skin": "ผิวตัวถัง", "roll": "ม้วนเบาะ", "rbox": "กล่อง"})

R, RI, F = 1.42, 1.34, -0.80  # รัศมีนอก รัศมีใน ระดับพื้น
NOSE, AFT, TAIL = 3.1, -3.2, -6.2
CAB, LOCK, BAY = (-0.55, NOSE), (-3.02, -0.60), (-4.95, -3.07)  # ช่วงของสามห้อง
WINDOW, SKY = math.radians(64), math.radians(38)  # ครึ่งมุมกระจกหลังคาห้องโดยสาร กับช่องแสงห้องเครื่อง
SEATS = ((1.85, 0.70), (1.85, -0.70), (0.35, 0.70), (0.35, -0.70))
EYE_SIT, EYE_STAND = 1.20, 1.62
Z = Vector((0, 0, 1))

FIX, DIALS, LABELS, BLOCKS, DOORS = [], [], [], [], []


def hull_r(x):
    if x < AFT:
        return R * math.sqrt(max(0.0, 1 - ((AFT - x) / 3.15) ** 2))
    return R


def rim(x, a, more=0.0):
    """จุดบนผิวตัวถัง มุมนับจากด้านบน บวกคือกราบซ้าย"""
    r = hull_r(x) + more
    return Vector((x, r * math.sin(a), r * math.cos(a)))


def out(a):
    return Vector((0, math.sin(a), math.cos(a)))


def quat(m):
    q = m.to_quaternion()
    return [round(v, 5) for v in (q.x, q.z, -q.y, q.w)]


def spot(v):
    return [round(v[0], 4), round(v[2], 4), round(-v[1], 4)]


def facing(at, n, up=Z):
    """วางของบนแผง n ชี้เข้าหาคน up คือด้านบนของตัวหนังสือ"""
    n = Vector(n).normalized()
    return basis(at, Vector(up).cross(n), n)


def fit(kind, m, **more):
    """ติดชิ้นหนึ่งเข้ากับลำ more บอกว่าขยับตามอะไร"""
    FIX.append({"kind": kind, "at": spot(m.to_translation()), "turn": quat(m), **more})


def move(by, how, axis, start, end):
    return {"by": by, "how": how, "axis": axis, "from": round(start, 4), "to": round(end, 4)}


def dial(gauge, title, unit, lo, hi, step, m, r, warn=None):
    DIALS.append({"gauge": gauge, "title": title, "unit": unit, "min": lo, "max": hi, "step": step, "at": spot(m.to_translation()), "turn": quat(m), "r": r, **({"warn": warn} if warn else {})})
    fit("DialCase", m, scale=r)
    fit("DialNeedle", m, scale=r, dial=len(DIALS) - 1)


def label(text, m, h, down=0.0):
    """ป้ายทองเหลืองสลัก down คือเลื่อนลงจากจุดของปุ่ม"""
    p = m.to_translation() - m.col[1].xyz.normalized() * down + m.col[2].xyz.normalized() * 0.002
    LABELS.append({"text": text, "at": spot(p), "turn": quat(m), "h": h})


COLORS = {"red": "red", "amber": "ochre", "green": "green", "blue": "blue", "white": "lining", "teal": "teal"}


def button(control, text, m, color="white"):
    fit("ButtonBase", m)
    fit(f"Button_{color}", m, control=control, lit=control, move=move(f"control:{control}", "slide", "z", 0, -0.005))
    label(text, m, 0.0085, 0.031)


def switch(control, text, m):
    fit("SwitchBase", m)
    fit("SwitchLever", m, control=control, move=move(f"control:{control}", "turn", "x", 0.45, -0.45))
    label(text, m, 0.0085, 0.034)


def valve(control, text, m, color="red", big=1.0):
    fit("ValveBody", m, scale=big)
    fit(f"Valve_{color}", m, scale=big, control=control, move=move(f"control:{control}", "turn", "z", 0, -4.7))
    label(text, m, 0.011 * big, 0.088 * big)


def lathe_x(name, prof, mat, sides, at=(0, 0, 0)):
    """กลึงตามแกน x รับเป็น (x, รัศมี)"""
    ob = lathe(name, [(r, x) for x, r in prof], mat, sides)
    ob.data.transform(Matrix.Translation(Vector(at)) @ Matrix.Rotation(math.pi / 2, 4, "Y"))
    return ob


def panel(x0, x1, a0, a1, mat, more=0.0, nu=28, nv=8, name="skin"):
    def f(u, v):
        return rim(x0 + (x1 - x0) * v, a0 + (a1 - a0) * u, more), (u, v)
    return grid(name, nu, nv, f, mat)


def rib(f, x, a0, a1, w, h, more=0.0, n=24):
    """วงโค้งขวางลำ ด้านแบนหันออกตามรัศมี"""
    an = [a0 + (a1 - a0) * i / n for i in range(n + 1)]
    f.path([rim(x, a, more) for a in an], w, h, [out((p + q) / 2) for p, q in zip(an, an[1:])])
    return f


def spar(f, x0, x1, a, w, h, more=0.0, n=8):
    f.path([rim(x0 + (x1 - x0) * i / n, a, more) for i in range(n + 1)], w, h, [out(a)] * n)
    return f


def rbox(c, size, mat, r=0.015, name="", turn=None, seg=2):
    """กล่องลบมุมมน"""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    ob = modify(new_object("rbox", bm, mat), "BEVEL", width=min(r, min(size) * 0.48), segments=seg)
    ob.data.transform(Matrix.Translation(Vector(c)) @ (turn.to_4x4() if turn else Matrix.Identity(4)))
    return piece(ob, name or "กล่อง", mat)


def pipe(pts, r, mat="copper", name="ท่อ", sides=10):
    return piece(tube("p", curve_pts(pts), r, mat, sides), name, mat)


def curve_pts(pts, n=5):
    """มนทุกข้องอ"""
    pts = [Vector(p) for p in pts]
    if len(pts) < 3:
        return pts
    out_ = [pts[0]]
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        k = min((b - a).length, (c - b).length) * 0.42
        p, q = b + (a - b).normalized() * k, b + (c - b).normalized() * k
        out_ += [p.lerp(b, t).lerp(b.lerp(q, t), t) for t in [i / n for i in range(n + 1)]]
    return [*out_, pts[-1]]


def wheel(r, mat, spokes, rim_w=0.1, name="วงล้อ"):
    """วงล้อรอบแกน z"""
    ring = tube("w", [(r * math.cos(TAU * k / 40), r * math.sin(TAU * k / 40), 0) for k in range(40)], r * rim_w, mat, 10, closed=True)
    f = Frame("brass", "")
    for k in range(spokes):
        a = TAU * k / spokes
        f.box((r * 0.12 * math.cos(a), r * 0.12 * math.sin(a), -r * 0.06), (r * 0.96 * math.cos(a), r * 0.96 * math.sin(a), 0), r * 0.1, r * 0.08)
    f.disc((0, 0, -r * 0.05), Z, r * 0.22, r * 0.2, 0, 18)
    f.bolt((0, 0, r * 0.05), Z, r * 0.1)
    return piece(join("w", [ring, f.done()]), name, mat)


def small_parts():
    """ปุ่ม สวิตช์ คันโยก วาล์ว เรือนหน้าปัด โคมไฟ ใช้ซ้ำทั้งลำ"""
    b = Frame("brass", "ฐานปุ่ม")
    b.disc((0, 0, 0.002), Z, 0.024, 0.006, 0.0165, 28).ring((0, 0, 0.004), Z, 0.0205, 4, 0.0018)
    KINDS.add("ButtonBase", join("ButtonBase", [b.done(), piece(lathe("cup", [(0.0165, -0.012), (0.0165, 0.003)], "ink", 24), "ปลอกปุ่ม", "ink")]))
    for name, mat in COLORS.items():
        KINDS.add(f"Button_{name}", piece(lathe("cap", [(0.0155, -0.008), (0.0155, 0.007), (0.0135, 0.0102), (0.007, 0.0112), (0, 0.0112)], mat, 28), "หัวปุ่ม", mat))
    b = Frame("brass", "ฐานสวิตช์")
    b.box((-0.014, 0, 0.0015), (0.014, 0, 0.0015), 0.044, 0.003, Z)
    for q in (-1, 1):
        b.bolt((0, 0.0175 * q, 0.003), Z, 0.0026)
    KINDS.add("SwitchBase", join("SwitchBase", [b.done(), piece(lathe("nut", [(0.0085, 0.002), (0.0085, 0.007), (0.0065, 0.01), (0, 0.01)], "chrome", 12), "แหวนสวิตช์", "chrome")]))
    KINDS.add("SwitchLever", piece(lathe("bat", [(0.0022, 0), (0.0026, 0.012), (0.0048, 0.028), (0.0044, 0.032), (0, 0.0335)], "chrome", 14), "ก้านสวิตช์", "chrome"))
    for name, mat in (("Throttle", "red"), ("SideFan", "ink"), ("Ballast", "ochre"), ("Trim", "ink")):
        arm = Frame("chrome", "ก้านคันโยก")
        arm.box((0, 0, -0.02), (0, 0, 0.17), 0.013, 0.007, (0, 1, 0))
        KINDS.add(f"Lever{name}", join("Lever", [arm.done(), piece(lathe("knob", [(0.007, 0.16), (0.012, 0.168), (0.0185, 0.19), (0.0185, 0.2), (0.012, 0.212), (0, 0.216)], mat, 22), "หัวคันโยก", mat)]))
    f = Frame("brass", "ตัววาล์ว")
    f.disc((0, 0, 0.008), Z, 0.04, 0.016, 0, 24).ring((0, 0, 0.016), Z, 0.031, 6, 0.005).disc((0, 0, 0.034), Z, 0.0165, 0.04, 0, 6).disc((0, 0, 0.056), Z, 0.007, 0.03, 0, 12)
    KINDS.add("ValveBody", f.done())
    for name in ("red", "blue", "amber", "green"):
        KINDS.add(f"Valve_{name}", moved(wheel(0.058, COLORS[name], 5, 0.12, "วงล้อวาล์ว"), (0, 0, 0.07)))
    # เรือนหน้าปัดรัศมีหนึ่ง ขยายตามขนาดจริงตอนวาง
    case = lathe("case", [(1.0, -0.3), (1.12, -0.28), (1.17, -0.1), (1.17, 0.1), (1.12, 0.2), (1.03, 0.22), (0.985, 0.14), (0.985, 0.0)], "brass", 56)
    s = Frame("brass", "เรือนหน้าปัด")
    s.ring((0, 0, 0.14), Z, 1.09, 6, 0.032)
    KINDS.add("DialCase", join("DialCase", [piece(case, "เรือนหน้าปัด", "brass"), s.done()]))
    n = Frame("red", "เข็ม")
    n.box((0, -0.2, 0.06), (0, 0.42, 0.06), 0.045, 0.012, Z)
    n.held = True
    n.box((0, 0.42, 0.06), (0, 0.76, 0.06), 0.022, 0.012, Z)
    KINDS.add("DialNeedle", join("DialNeedle", [n.done(), piece(lathe("pin", [(0.085, 0.04), (0.085, 0.085), (0.05, 0.1), (0, 0.1)], "brass", 18), "หมุดเข็ม", "brass")]))
    # โคมเพดาน ลูกแก้วฝ้าในกรงทองเหลือง หันลงตามแกน z
    cage = Frame("brass", "กรงโคม")
    cage.disc((0, 0, 0.006), Z, 0.085, 0.014, 0, 32).ring((0, 0, 0.013), Z, 0.074, 8, 0.004)
    for k in range(4):
        a = TAU * k / 8
        cage.path([(0.066 * math.cos(a) * math.cos(t), 0.066 * math.sin(a) * math.cos(t), 0.012 + 0.066 * math.sin(t)) for t in [math.pi * i / 12 for i in range(13)]], 0.004, 0.004)
    KINDS.add("LampCage", cage.done())
    KINDS.add("LampGlobe", piece(lathe("globe", [(0.054, 0.012), (0.057, 0.03), (0.045, 0.056), (0.022, 0.067), (0, 0.069)], "arc_warm", 24), "ลูกแก้วโคม", "arc_warm"))
    KINDS.add("LampRed", piece(lathe("globe", [(0.022, 0.0), (0.024, 0.016), (0.016, 0.03), (0, 0.034)], "red", 18), "โคมแดง", "red"))


def lamp(m, by="CabinLight"):
    fit("LampCage", m)
    fit("LampGlobe", m, lit=by)

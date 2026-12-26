"""ภาพรวมทุกออร์แกเนลล์ในธีมเครื่องจักรกึ่งจริง ใช้ดูสไตล์ ยังไม่ใช่ไฟล์ของเว็บ
รัน: blender --background --factory-startup --python blender/build_overview.py
1 หน่วยเท่ากับ 1 ไมโครเมตร นิวเคลียส 6 ไมโทคอนเดรียยาว 2.4 ไลโซโซม 0.7 ของที่เล็กกว่า 0.1 ขยายให้มองเห็น"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import memory  # noqa: E402

memory.guard()
from machines_big import *  # noqa: E402,F403
from machines_small import *  # noqa: E402,F403

WALL = 8.6
MID = Vector((0.9, 0, 0))
NUC = Vector((-1.7, 0.2, 0.1))
HUB = Vector((2.75, -0.7, 1.35))
GOLGI = Vector((3.75, -1.7, -0.75))
EYE = Vector((3.0, -13.6, 3.0))

SHOTS = {
    "overview": (EYE, (0.35, 0, -0.25), 29.5, (1800, 1060), 52),
    "nucleus": ((1.6, -7.6, 1.6), (-1.5, 0, 0), 42, (1100, 800), 30),
    "mito": ((2.4, -7.9, -0.35), (2.1, -4.3, -2.15), 44, (1100, 800), 30),
    "golgi": ((3.3, -7.4, 1.1), (3.7, -1.7, -0.75), 46, (1100, 800), 30),
    "er": ((-5.2, -7.0, 1.4), (-4.0, -1.8, 0.2), 44, (1100, 800), 30),
    "small": ((5.0, -5.6, 2.9), (4.3, -2.2, 2.2), 50, (1100, 800), 30),
}


def wall():
    """เยื่อหุ้มด้านไกล ลูกแก้วไขมันบนโครงแอกทิน"""
    bead = hide(ball("Lipid", 0.15, mat="lipid", detail=2))
    look = (MID - EYE).normalized()
    n = 13500
    for i in range(n):
        z = 1 - 2 * (i + 0.5) / n
        a, r = i * 2.399963229728653, math.sqrt(1 - z * z)
        d = Vector((r * math.cos(a), r * math.sin(a), z))
        if d.dot(look) > -0.12:
            stamp(bead, Matrix.Translation(MID + d * WALL))
    pts, edges, _ = geodesic(WALL - 0.42, 3)
    keep = [e for e in edges if min(p.normalized().dot(look) for p in e) > 0.0]
    net = beams("Actin", keep, 0.035, "rose", 6)
    net.location = MID
    knot = hide(ball("k", 0.075, mat="brass", detail=2))
    for p in pts:
        if p.normalized().dot(look) > 0.0:
            place(knot, MID + p)


# จุดกับรัศมีที่รางต้องหลบ เติมตอนวางออร์แกเนลล์แต่ละชิ้น
OBSTACLES = [(NUC, 3.35), (GOLGI, 1.95)]


def blocked(p):
    """รางเส้นนี้จะทะลุออร์แกเนลล์ไหม"""
    if any((p - q).length < r for q, r in OBSTACLES):
        return True
    q = p - NUC
    az, pol = math.degrees(math.atan2(q.x, -q.y)), math.degrees(math.acos(max(-1, min(1, q.z / q.length))))
    return q.length < 5.2 and -158 < az < -32 and 38 < pol < 142


def rails():
    """รางไมโครทิวบูลแผ่จากเซนทริโอล มีไคนีซินลากถุงเดินอยู่"""
    seg, step = rail_segment(), 0.64
    tracks = []
    n = 64
    for i in range(n):
        z = 1 - 2 * (i + 0.5) / n
        a, r = i * 2.399963229728653, math.sqrt(1 - z * z)
        d = Vector((r * math.cos(a), r * math.sin(a), z))
        if d.y < -0.5:
            continue
        length = 0.0
        while (HUB + d * length - MID).length < WALL - 0.8 and length < 14:
            length += 0.1
        if any(blocked(HUB + d * t * 0.1) for t in range(int(length * 10))):
            continue
        for k in range(1, int(length / step)):
            place(seg, HUB + d * k * step, d)
        tracks.append((d, length))
    who = walker()
    for i, (d, length) in enumerate(tracks):
        for t in ((0.32, 0.72) if i % 2 else (0.5,)):
            up = (EYE - HUB).normalized() * 0.5 + Vector((0, 0, 1))
            up = (up - d * up.dot(d)).normalized()
            side = up.cross(d)
            m = Matrix((d, side, up)).transposed().to_4x4()
            stamp(who, Matrix.Translation(HUB + d * max(1.0, length * t)) @ m)
    return tracks


def charges(paths):
    """ATP กับประจุไฟวิ่งจากเครื่องปั่นไปเลี้ยงชิ้นอื่น"""
    dot = hide(ball("c", 0.04, mat="arc_warm", detail=2))
    blue = hide(ball("c", 0.03, mat="arc", detail=2))
    rnd = random.Random(1)
    for a, b, lift in paths:
        a, b = Vector(a), Vector(b)
        for i in range(17):
            t = (i + 0.5) / 17
            p = a.lerp(b, t) + Vector((0, -0.4, lift)) * math.sin(math.pi * t) + Vector([rnd.uniform(-0.05, 0.05) for _ in range(3)])
            place(dot if i % 3 else blue, p, scale=rnd.uniform(0.7, 1.3))


def build():
    start()
    bpy.context.preferences.edit.use_global_undo = False
    memory.note("เริ่ม")
    nucleus(NUC)
    memory.note("นิวเคลียส")
    rough_er(NUC)
    memory.note("ER ขรุขระ")
    smooth_er((-4.3, -3.1, -2.55))
    memory.note("ER เรียบ")
    golgi(GOLGI, (0.86, -0.36, 0.36))
    memory.note("กอลจิ")
    place(centrosome(), HUB, (0.3, -0.5, 1), 1.25)
    mito = mitochondrion()
    for at, n, spin in (((2.1, -4.3, -2.1), (0.12, -0.62, 0.8), 0.3), ((-3.3, -2.6, 3.35), (0.2, -0.7, 0.7), -0.35), ((5.9, 1.2, 3.3), (-0.3, -0.75, 0.6), 0.9),
                        ((6.3, 0.6, -2.9), (-0.2, -0.7, 0.7), 2.4), ((1.0, 1.6, 4.3), (0, -0.8, 0.6), 0.1), ((-1.5, -0.6, -4.55), (0, -0.6, 0.8), -0.15)):
        put_mito(mito, at, n, spin)
        long = Vector(n).to_track_quat("Z", "Y").to_matrix() @ Vector((math.cos(spin), math.sin(spin), 0))
        OBSTACLES.extend((Vector(at) + long * k, 0.62) for k in (-0.95, -0.5, 0, 0.5, 0.95))
    memory.note("ไมโทคอนเดรีย")
    lyso, perox = lysosome(), peroxisome()
    for at, s in (((4.45, -3.1, 2.35), 0.3), ((3.5, -3.0, 3.75), -0.4), ((5.9, -1.9, 0.9), 0.8), ((-2.4, -3.9, -3.0), 0.1), ((6.4, -2.0, -0.95), 0.5)):
        facing(lyso, at, EYE, 1.1, s)
        OBSTACLES.append((Vector(at), 0.5))
    for at, s in (((5.35, -2.75, 1.75), 0.2), ((1.35, -3.0, 3.3), -0.3), ((-5.2, -2.9, 2.3), 0.4), ((5.3, -2.1, -2.35), 0.2)):
        facing(perox, at, EYE, 1.15, s)
        OBSTACLES.append((Vector(at), 0.45))
    bag = vesicle()
    rnd = random.Random(21)
    for i in range(26):
        t = i / 25
        place(bag, Vector((1.75, -2.5, -1.9)).lerp(Vector((3.0, -3.1, 0.35)), t) + Vector([rnd.uniform(-0.42, 0.42) for _ in range(3)]), scale=rnd.uniform(0.65, 0.95))
    memory.note("ถุงเล็ก")
    tracks = rails()
    memory.note("ราง")
    wall()
    memory.note("ผนัง")
    charges([((1.75, -4.4, -2.2), (3.4, -2.3, -1.2), 0.5), ((1.2, -4.3, -2.2), (0.5, -2.9, -0.4), 0.3), ((-3.3, -2.6, 3.5), (-1.7, -2.4, 1.7), 0.4), ((2.4, -4.3, -2.2), (4.9, -3.0, 1.4), 0.2)])
    flush()
    memory.note("วางครบ")
    print("ส่งออก ราง", len(tracks), "ชิ้นในฉาก", len(bpy.data.objects))


def lights():
    sc = bpy.context.scene
    sc.world = bpy.data.worlds.new("World")
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = linear("#ffeac4")
    bg.inputs[1].default_value = 0.85
    for at, power, size, color in (((8, -12, 12), 2300, 5, "#fff2dc"), ((-10, -9, 3), 700, 8, "#dfe9ff"), ((3, 3, 7), 420, 5, "#ffe2c0"), ((-1.2, -2.0, 2.4), 60, 1.2, "#fff4ea")):
        lamp = bpy.data.objects.new("L", bpy.data.lights.new("L", "AREA"))
        lamp.data.energy, lamp.data.size, lamp.data.color = power, size, linear(color)[:3]
        lamp.location = at
        lamp.rotation_euler = ((NUC if power < 100 else Vector((0.5, 0, 0))) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(lamp)


TILES = os.path.join(ROOT, ".shots", "tiles")


def tiled(sc, name, out, pad=24):
    """เรนเดอร์ทีละช่องแล้วต่อกัน ช่องที่เสร็จเก็บลงดิสก์ โดนหยุดกลางทางแล้วรันใหม่ทำต่อจากเดิม"""
    import numpy as np
    r = sc.render
    w, h = r.resolution_x, r.resolution_y
    nx, ny = math.ceil(w / 600), math.ceil(h / 400)
    os.makedirs(TILES, exist_ok=True)
    r.use_border = r.use_crop_to_border = True
    boxes = []
    for j in range(ny):
        for i in range(nx):
            x0, x1, y0, y1 = w * i // nx, w * (i + 1) // nx, h * j // ny, h * (j + 1) // ny
            bx0, bx1, by0, by1 = max(0, x0 - pad), min(w, x1 + pad), max(0, y0 - pad), min(h, y1 + pad)
            path = os.path.join(TILES, f"{name}-{j}-{i}.png")
            boxes.append((path, x0, x1, y0, y1, bx0, by0))
            if os.path.exists(path):
                continue
            r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = bx0 / w, bx1 / w, by0 / h, by1 / h
            r.filepath = path + ".part.png"
            bpy.ops.render.render(write_still=True)
            os.replace(r.filepath, path)
            memory.note(f"{name} ช่อง {j * nx + i + 1} จาก {nx * ny}")
    r.use_border = False
    whole = np.ones((h, w, 4), np.float32)
    for path, x0, x1, y0, y1, bx0, by0 in boxes:
        img = bpy.data.images.load(path, check_existing=False)
        iw, ih = img.size
        px = np.empty(iw * ih * 4, np.float32)
        img.pixels.foreach_get(px)
        whole[y0:y1, x0:x1] = px.reshape(ih, iw, 4)[y0 - by0:y1 - by0, x0 - bx0:x1 - bx0]
        bpy.data.images.remove(img)
    full = bpy.data.images.new("full", w, h, alpha=False)
    full.pixels.foreach_set(whole.ravel())
    full.filepath_raw, full.file_format = out, "PNG"
    full.save()
    bpy.data.images.remove(full)


def walker_shot():
    """ซูมไคนีซินตัวที่ใกล้ผู้ชมที่สุดและอยู่ในภาพ"""
    near = [o for o in bpy.data.objects if o.name.startswith("Walker") and not o.hide_render and o.matrix_world.translation.x > 3]
    m = min(near, key=lambda o: (o.matrix_world.translation - EYE).length).matrix_world
    p = m @ Vector((0, 0, 0.25))
    side = m.to_3x3() @ Vector((0, 1, 0))
    side = side if side.dot(EYE - p) > 0 else -side
    return p + (side + (EYE - p).normalized() * 0.5).normalized() * 1.5 + Vector((0, 0, 0.12)), p, 50, (1100, 800), 30


def shoot(name):
    eye, look, lens, size, samples = walker_shot() if name == "walker" else SHOTS[name]
    sc = bpy.context.scene
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    sc.collection.objects.link(cam)
    cam.location = eye
    cam.rotation_euler = (Vector(look) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    sc.camera = cam
    sc.render.engine = "CYCLES"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = not os.environ.get("RAW")
    sc.cycles.max_bounces, sc.cycles.transparent_max_bounces = 5, 14
    sc.render.threads_mode, sc.render.threads = "FIXED", max(2, (os.cpu_count() or 4) - 3)
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = 0.3
    q = float(os.environ.get("QUALITY", 1))
    samples = max(8, round(samples * q))
    sc.cycles.samples = samples
    sc.render.resolution_x, sc.render.resolution_y = (round(v * (0.5 if q < 1 else 1)) for v in size)
    sc.render.filepath = os.path.join(ROOT, ".shots", f"machine-{name}{'' if q >= 1 else '-draft'}.png")
    t = time.time()
    if sc.render.resolution_x > 1000:
        tiled(sc, name, sc.render.filepath)
    else:
        bpy.ops.render.render(write_still=True)
    memory.note("เรนเดอร์")
    print("ส่งออก ภาพ", name, round(time.time() - t), "วินาที")


BLEND = os.path.join(ROOT, "blender", "overview.blend")
want = os.environ.get("SHOTS", "overview").split(",")
if os.environ.get("REUSE") and os.path.exists(BLEND):
    bpy.ops.wm.open_mainfile(filepath=BLEND)
else:
    t0 = time.time()
    build()
    lights()
    save("overview.blend")
    print("ส่งออก ปั้นเสร็จ", round(time.time() - t0), "วินาที")
if not os.environ.get("DRY"):
    for s in want:
        shoot(s)

"""ตัวช่วยปั้นโมเดลที่ใช้ร่วมกัน แกน z ชี้ขึ้น หน่วยเดียวกับโลกเซลล์ในเว็บ"""
import math
import os
import time
import traceback
import bpy
import bmesh
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAU = math.tau
LIVE = not bpy.app.background  # เปิดเป็นหน้าต่างจริง ปั้นให้เห็นทีละชิ้น


def tick(wait=0.02):
    """วาดจอหนึ่งครั้งระหว่างปั้น"""
    if LIVE:
        bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=1)
        time.sleep(wait)


def run(main):
    """เบื้องหลังรันจบทีเดียว หน้าต่างจริงรอให้จอพร้อมก่อนแล้วค่อยเริ่มปั้น"""
    if not LIVE:
        main()
        return

    def go():
        win = bpy.context.window_manager.windows[0]
        area = max(win.screen.areas, key=lambda a: a.width * a.height)
        area.type = "VIEW_3D"
        space = area.spaces.active
        space.shading.type = "MATERIAL"
        space.overlay.show_overlays = False
        space.show_gizmo = False
        region = next(r for r in area.regions if r.type == "WINDOW")
        try:
            with bpy.context.temp_override(window=win, area=area, region=region):
                main()
                space.overlay.show_overlays = True
                space.show_gizmo = True
        except Exception:
            with open(os.path.join(ROOT, ".shots", "live-error.txt"), "w", encoding="utf-8") as fh:
                fh.write(traceback.format_exc())
        return None
    bpy.app.timers.register(go, first_interval=1.5)


def aim(eye, look, dist):
    """หันมุมมองของหน้าต่าง"""
    view = bpy.context.space_data.region_3d
    view.view_location = look
    view.view_rotation = (Vector(eye) - Vector(look)).to_track_quat("Z", "Y")
    view.view_distance = dist
    tick(0)

# ชื่อ: (สี sRGB, ความด้าน, ความเป็นโลหะ)
PALETTE = {
    "concrete": ("#e4ddd0", 0.86, 0.0),
    "clay": ("#d98a68", 0.62, 0.0),
    "clay_edge": ("#b9583c", 0.5, 0.0),
    "brass": ("#c79a4b", 0.34, 0.75),
    "steel": ("#7f97a6", 0.38, 0.6),
    "dark": ("#3a3f45", 0.8, 0.0),
    "teal": ("#3f9c94", 0.45, 0.0),
    "teal_light": ("#8fcfc4", 0.5, 0.0),
    "blue": ("#4f7fae", 0.42, 0.0),
    "blue_light": ("#a4c4de", 0.5, 0.0),
    "ochre": ("#dba33f", 0.48, 0.0),
    "moss": ("#7da05a", 0.5, 0.0),
    "moss_light": ("#bcd29a", 0.55, 0.0),
    "plum": ("#94628e", 0.5, 0.0),
    "ivory": ("#f4ead6", 0.55, 0.0),
    "rose": ("#d8737a", 0.45, 0.0),
    "white": ("#f7f5f0", 0.4, 0.0),
    "marble": ("#ffffff", 0.12, 0.0),
    "tail": ("#e6bf6a", 0.55, 0.0),
    "plasma": ("#efd590", 0.6, 0.0),
    "tubulin_a": ("#7fa3b3", 0.45, 0.1),
    "tubulin_b": ("#b4ccd4", 0.45, 0.1),
    "actin": ("#d9828a", 0.5, 0.0),
    "rope": ("#d9b878", 0.65, 0.0),
    "envelope": ("#b9a3cf", 0.6, 0.0),
    "envelope_in": ("#d9cbe6", 0.65, 0.0),
    "nucleolus": ("#8a5a86", 0.6, 0.0),
    "dna_a": ("#6f8fc4", 0.5, 0.0),
    "dna_b": ("#c77f9b", 0.5, 0.0),
    "dna_c": ("#7fb39a", 0.5, 0.0),
    "er": ("#7fb0c9", 0.55, 0.0),
    "ser": ("#9fd0c0", 0.5, 0.0),
    "ribo": ("#b0496a", 0.5, 0.0),
    "golgi_a": ("#e8c069", 0.5, 0.0),
    "golgi_b": ("#e59a6a", 0.5, 0.0),
    "golgi_c": ("#d9737a", 0.5, 0.0),
    "lyso": ("#8fae5f", 0.5, 0.0),
    "bubble": ("#f3c9a8", 0.35, 0.0),
}


def linear(hexa):
    out = []
    for i in (1, 3, 5):
        c = int(hexa[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (*out, 1.0)


def material(name):
    found = bpy.data.materials.get(name)
    if found:
        return found
    color, rough, metal = PALETTE[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = linear(color)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    m.diffuse_color = linear(color)
    return m


def start():
    """เริ่มไฟล์ว่างในโปรเซสเบื้องหลัง ไม่แตะงานที่เปิดอยู่บนจอ"""
    if LIVE:
        for ob in list(bpy.data.objects):
            bpy.data.objects.remove(ob)
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)


def new_object(name, bm, mat, smooth=True):
    if not bm.loops.layers.uv:
        # ชิ้นที่ไม่มีลาย ชี้ไปจุดที่ว่างบนลายคอนกรีต ไม่งั้นได้สีของรอยต่อแล้วดำทั้งชิ้น
        uv = bm.loops.layers.uv.new("UVMap")
        for face in bm.faces:
            for loop in face.loops:
                loop[uv].uv = (0.25, 0.25)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    me.materials.append(material(mat))
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    tick()
    return ob


def grid(name, nu, nv, f, mat, wrap_u=False):
    """ผิวตาราง f(u, v) คืน (ตำแหน่ง, uv)"""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    cols = nu if wrap_u else nu + 1
    pts = [[f(i / nu, j / nv) for i in range(nu + 1)] for j in range(nv + 1)]
    vs = [[bm.verts.new(pts[j][i][0]) for i in range(cols)] for j in range(nv + 1)]
    for j in range(nv):
        for i in range(nu):
            corner = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            try:
                face = bm.faces.new([vs[b][a % cols] for a, b in corner])
            except ValueError:
                continue
            for loop, (a, b) in zip(face.loops, corner):
                loop[uv].uv = pts[b][a][1]
    return new_object(name, bm, mat)


def ball(name, r, at=(0, 0, 0), mat="ivory", detail=3, scale=(1, 1, 1)):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=r)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(at) @ Matrix.Diagonal((*scale, 1)), verts=bm.verts)
    return new_object(name, bm, mat)


def tube(name, path, r, mat, sides=12, closed=False, radii=None):
    """ท่อมนตามเส้นทาง radii ปรับความหนารายจุด"""
    path = [Vector(p) for p in path]
    n = len(path)
    bm = bmesh.new()
    side = None
    rings = []
    for i, p in enumerate(path):
        a = path[(i + 1) % n] if closed or i < n - 1 else p
        b = path[i - 1] if closed or i else p
        d = (a - b).normalized()
        if side is None:
            side = d.orthogonal().normalized()
        side = (side - d * side.dot(d)).normalized()
        other = d.cross(side)
        k = r * (radii[i] if radii else 1)
        rings.append([bm.verts.new(p + (side * math.cos(t) + other * math.sin(t)) * k)
                      for t in (TAU * s / sides for s in range(sides))])
    for i in range(n if closed else n - 1):
        x, y = rings[i], rings[(i + 1) % n]
        for s in range(sides):
            bm.faces.new((x[s], x[(s + 1) % sides], y[(s + 1) % sides], y[s]))
    if not closed:
        bm.faces.new(reversed(rings[0]))
        bm.faces.new(rings[-1])
    return new_object(name, bm, mat)


def lathe(name, profile, mat, sides=24, at=(0, 0, 0)):
    """หมุนเส้น (รัศมี, สูง) รอบแกนตั้ง"""
    n = len(profile) - 1

    def f(u, v):
        r, z = profile[round(v * n)]
        a = u * TAU
        return Vector((r * math.cos(a) + at[0], r * math.sin(a) + at[1], z + at[2])), (u * 2, z)
    ob = grid(name, sides, n, f, mat, wrap_u=True)
    clean(ob)
    return ob


def clean(ob, dist=1e-4):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=dist)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()


def modify(ob, kind, **kw):
    m = ob.modifiers.new(kind, kind)
    for k, v in kw.items():
        setattr(m, k, v)
    bpy.context.view_layer.objects.active = ob
    for o in bpy.context.selected_objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.ops.object.modifier_apply(modifier=m.name)
    return ob


def join(name, parts):
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1:
        bpy.ops.object.join()
    parts[0].name = parts[0].data.name = name
    return parts[0]


def sharpen(ob, angle=38):
    """ขอบคมเห็นเป็นขอบ ส่วนโค้งยังเรียบ"""
    ob.data.set_sharp_from_angle(angle=math.radians(angle))


def bake_ao(objects, distance=0.9, samples=48, floor=0.35):
    """อบเงาในร่องลงสีรายจุด เว็บจึงมีเงาละเอียดโดยไม่ต้องคำนวณสด"""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    if sc.world is None:
        sc.world = bpy.data.worlds.new("World")
    sc.world.light_settings.distance = distance
    sc.render.bake.target = "VERTEX_COLORS"
    for ob in objects:
        attr = ob.data.color_attributes.new("Shade", "FLOAT_COLOR", "POINT")
        ob.data.color_attributes.active_color = attr
        for o in bpy.context.selected_objects:
            o.select_set(False)
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.bake(type="AO")
        for c in attr.data:
            k = floor + (1 - floor) * min(1.0, c.color[0] * 1.15)
            c.color = (k, k, k, 1.0)


def export(path, objects, uv=True):
    for o in bpy.data.objects:
        o.select_set(o in objects)
    out = os.path.join(ROOT, "public", "models", path)
    bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", use_selection=True, export_yup=True,
                              export_apply=True, export_vertex_color="ACTIVE", export_animations=False,
                              export_cameras=False, export_lights=False, export_texcoords=uv, export_attributes=True)
    tris = sum(len(p.vertices) - 2 for o in objects for p in o.data.polygons)
    for o in objects:
        if len(objects) < 20:
            print("ส่งออก", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
    print(f"ส่งออก {path} {len(objects)} ชิ้น {tris} สามเหลี่ยม {os.path.getsize(out) // 1024} KB")


def preview(path, eye, look, lens=45, size=(1200, 760)):
    """ภาพตรวจงาน ไม่ได้ใช้ในเว็บ"""
    sc = bpy.context.scene
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    sc.collection.objects.link(cam)
    cam.location = eye
    cam.rotation_euler = (Vector(look) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    sc.camera = cam
    for at, power, dim in (((6, -7, 10), 1100, 5), ((-8, -4, 4), 350, 7)):
        light = bpy.data.objects.new("Key", bpy.data.lights.new("Key", "AREA"))
        light.data.energy, light.data.size = power, dim
        light.location = at
        light.rotation_euler = (Vector(look) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(light)
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = linear("#dff0f2")
        bg.inputs[1].default_value = 0.7
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 24
    sc.cycles.use_denoising = True
    sc.view_settings.view_transform = "AgX"
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.filepath = os.path.join(ROOT, ".shots", path)
    bpy.ops.render.render(write_still=True)


def save(name):
    """เก็บไฟล์ Blender ไว้เปิดดูหรือแก้ต่อ"""
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "blender", name), compress=True)

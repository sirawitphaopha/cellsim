"""สายพันธุกรรมกับการสร้างโปรตีน ดีเอ็นเอ นิวคลีโอโซม อาร์เอ็นเอโพลิเมอเรส อาร์เอ็นเอ ทีอาร์เอ็นเอ ไรโบโซม"""
from dive_kit import *  # noqa: F403
from dive_train import Train, sway, tag, tiny

BP = 0.34 * NM  # ระยะต่อหนึ่งคู่เบส
BASES = {"A": "rose", "T": "teal", "G": "ochre", "C": "blue", "U": "violet"}
MATE = {"A": "T", "T": "A", "G": "C", "C": "G"}
SEQ = "ATGGCTTACGGATCCTGCAAGTTCGACGAGCTGATCAAGGGCTACGTGACC"


def frames(path):
    """แกนขวางที่ไม่บิดตามทางโค้ง"""
    side, out = None, []
    n = len(path)
    for i in range(n):
        d = (path[min(i + 1, n - 1)] - path[max(i - 1, 0)]).normalized()
        side = side or d.orthogonal().normalized()
        side = (side - d * side.dot(d)).normalized()
        out.append((d, side.copy(), d.cross(side)))
    return out


def duplex(path, start=0, r=1.0 * NM, thick=0.14 * NM):
    """เกลียวคู่ตามทาง หนึ่งจุดต่อหนึ่งคู่เบส 10.5 คู่ต่อรอบ มีฟอสเฟตเป็นหมุดและสลักพันธะไฮโดรเจนสองหรือสามตัว"""
    fr, parts = frames(path), []
    rails, node = [[], []], Frame("steel_light", "ฟอสเฟต")
    base = {k: Frame(m, f"เบส {k}") for k, m in BASES.items()}
    pins = Frame("brass", "พันธะไฮโดรเจน")
    for i, p in enumerate(path):
        d, u, v = fr[i]
        a = TAU * i / 10.5 + start
        ends = []
        for s, off in ((0, 0.0), (1, 2.45)):
            q = p + (u * math.cos(a + off) + v * math.sin(a + off)) * r
            rails[s].append(q)
            ends.append(q)
            node.disc(q, d, thick * 1.5, thick * 1.1, 0, 6)
        letter = SEQ[i % len(SEQ)]
        m = ends[0].lerp(ends[1], 0.5)
        x, y = ends[0].lerp(m, 0.93), ends[1].lerp(m, 0.93)
        base[letter].box(ends[0], x, BP * 0.72, BP * 0.34, d, "")
        base[MATE[letter]].box(ends[1], y, BP * 0.72, BP * 0.34, d, "")
        w = d.cross((ends[1] - ends[0]).normalized())
        for k in (-1, 0, 1) if letter in "GC" else (-0.6, 0.6):
            pins.box(x + w * k * BP * 0.24, y + w * k * BP * 0.24, BP * 0.1, BP * 0.1, d, "")
    for s, mat in ((0, "copper"), (1, "steel")):
        parts.append(piece(tube("strand", rails[s], thick, mat, 6), f"แกนน้ำตาลฟอสเฟตสาย {s + 1}", mat))
    return parts + [f.done() for f in (node, pins, *base.values()) if f.marks]


def duplex_mid(path, start=0, r=1.0 * NM):
    fr, a, b, f = frames(path), [], [], Frame("ochre")
    for i, p in enumerate(path):
        _, u, v = fr[i]
        t = TAU * i / 10.5 + start
        x, y = p + (u * math.cos(t) + v * math.sin(t)) * r, p + (u * math.cos(t + 2.45) + v * math.sin(t + 2.45)) * r
        a.append(x)
        b.append(y)
        if i % 2 == 0:
            f.box(x, y, BP * 0.9, BP * 0.6)
    return [tube("strand", a, 0.2 * NM, "copper", 3), tube("strand", b, 0.2 * NM, "steel", 3), f.done()]


DNA_LEN = 84 * BP


def straight(n, step):
    return [Vector((0, 0, step * i)) for i in range(n + 1)]


def rna_path(n):
    return [Vector((0.55 * NM * math.sin(i * 0.52) + 0.3 * NM * math.sin(i * 0.17), 0.55 * NM * math.cos(i * 0.43), 0.5 * NM * i)) for i in range(n + 1)]


RNA_N = 48
RNA_LEN = RNA_N * 0.5 * NM


def strand_rna(path, grow=None):
    """สายเดี่ยว เบสยื่นข้างเดียว สามตัวต่อหนึ่งโคดอนสีคั่นเดียวกัน grow ทำให้สายค่อยงอกออกมา"""
    fr, parts, n = frames(path), [], len(path)
    pieces = []
    for i in range(n - 1):
        d, u, v = fr[i]
        a = i * 0.6
        out = u * math.cos(a) + v * math.sin(a)
        letter = SEQ[i % len(SEQ)].replace("T", "U")
        f, g = Frame("ochre", ""), Frame(BASES[letter], "")
        f.box(path[i], path[i + 1], 0.32 * NM, 0.32 * NM, out, f"แกนอาร์เอ็นเอข้อที่ {i + 1}")
        g.box(path[i], path[i] + out * 0.8 * NM, 0.3 * NM, 0.16 * NM, d, f"เบส {letter} โคดอนที่ {i // 3 + 1}")
        ob = [f.done(), g.done()]
        if grow is not None:
            for o in ob:
                sway(o, grow=grow[0] + (grow[1] - grow[0]) * i / n)
        pieces += ob
    return parts + pieces


def trna():
    """ทีอาร์เอ็นเอสูง 7 นาโนเมตร รูปตัวแอล ปลายหนึ่งคือแอนติโคดอนสามฟัน อีกปลายแบกกรดอะมิโน แกน z ขึ้นไปหากรดอะมิโน"""
    u = NM
    f, g, br = Frame("teal", ""), Frame("violet", ""), Frame("brass", "ทีอาร์เอ็นเอ")
    f.path([(0, 0, 0.3 * u), (0, 0, 2.6 * u), (0.3 * u, 0, 3.6 * u)], 0.9 * u, 0.7 * u)
    f.path([(0.2 * u, 0, 3.7 * u), (1.4 * u, 0, 4.6 * u), (2.9 * u, 0, 5.0 * u)], 0.8 * u, 0.7 * u)
    for k in range(9):
        g.box((-0.5 * u, 0, (0.5 + 0.28 * k) * u), (0.5 * u, 0, (0.55 + 0.28 * k) * u), 0.24 * u, 0.12 * u, None, f"คู่เบสก้านที่ {k + 1} ")
    for k in range(3):
        g.box(((k - 1) * 0.34 * u, 0, 0.35 * u), ((k - 1) * 0.34 * u, 0, -0.45 * u), 0.24 * u, 0.3 * u, None, f"ฟันแอนติโคดอนที่ {k + 1} ")
    br.disc((0.1 * u, 0, 3.6 * u), (0, 1, 0), 0.7 * u, 1.0 * u, 0.25 * u, 12).ring((0.1 * u, -0.5 * u, 3.6 * u), (0, -1, 0), 0.48 * u, 6, 0.09 * u)
    return [f.done(), g.done(), br.done(), piece(ball("aa", 0.42 * u, (3.2 * u, 0, 5.1 * u), "arc_warm", 2), "กรดอะมิโนที่แบกมา", "arc_warm")]


def ribosome_parts(tunnel=True):
    """ไรโบโซมกว้าง 25 นาโนเมตร หน่วยใหญ่อยู่ล่าง หน่วยเล็กอยู่บน เอ็มอาร์เอ็นเอร้อยร่องกลางตามแกน x
    ทีอาร์เอ็นเอสามตัวที่ช่อง A P E โปรตีนที่กำลังสร้างออกทางอุโมงค์ด้านล่าง"""
    u, parts, rnd = NM, [], random.Random(17)
    parts.append(tag(tiny(10.4 * u, 26, 6 * u, "rose", (0, 0, -5.2 * u), 0, 6, True), 0, 0, 0.35))
    parts.append(tag(tiny(8.6 * u, 22, 3.2 * u, "copper", (0, 0, -10.2 * u), 0.1, 5, True), 0, 0, 0.35))
    parts.append(tag(tiny(8.4 * u, 21, 4 * u, "ochre", (0, 0, 5.4 * u), 0, 5, True), 0, 0, -0.43))
    st, br, tl = Frame("steel_light", "ไรโบโซม"), Frame("brass", "ไรโบโซม"), Frame("teal", "")
    # โครงอาร์เอ็นเอไรโบโซม ซี่โค้งห่อทั้งสองหน่วย
    for k in range(12):
        a = TAU * k / 12
        c, s = math.cos(a), math.sin(a)
        st.path([Vector((q * c, q * s, z)) * u for q, z in ((11.2, -1.8), (12.2, -5), (10.6, -9.4), (6.2, -12.4), (3.0, -13))], 1.3 * u, 0.9 * u, [Vector((c, s, 0))] * 5)
        if k % 2 == 0:
            st.path([Vector((q * c, q * s, z)) * u for q, z in ((9.2, 2.6), (9.6, 5.6), (7.4, 9), (3.4, 10.4))], 1.1 * u, 0.8 * u, [Vector((c, s, 0))] * 4)
        br.bolt(Vector((12.1 * c, 12.1 * s, -4.2)) * u, (c, s, 0), 0.62 * u)
    # โปรตีนไรโบโซม ก้อนเล็กเกาะตามซี่
    for k in range(34):
        big = k < 21
        a, z = rnd.uniform(0, TAU), rnd.uniform(-11.5, -2.5) if big else rnd.uniform(3, 9.5)
        q = (12.2 if big else 9.6) - abs(z + 5 if big else z - 5.5) * 0.42
        p = Vector((q * math.cos(a), q * math.sin(a), z)) * u
        parts.append(piece(ball("rp", rnd.uniform(1.0, 1.7) * u, p, ("teal", "blue", "violet", "green")[k % 4], 2, (1, 1, 0.72)), f"โปรตีนไรโบโซม {'L' if big else 'S'}{k + 1 if big else k - 20}", ""))
    # หัวกับแท่นของหน่วยเล็ก แขนสองข้างของหน่วยใหญ่
    tl.box(Vector((-5, 5.5, 8)) * u, Vector((-1, 8.5, 12)) * u, 4 * u, 3 * u, None, "หัวหน่วยย่อยเล็ก")
    tl.box(Vector((5, 7, 5)) * u, Vector((8.5, 9.5, 5)) * u, 2.6 * u, 3.4 * u, None, "แท่นหน่วยย่อยเล็ก")
    st.girder(Vector((-9, 0, -2)) * u, Vector((-16, 2, 2)) * u, 2 * u, 5)
    st.girder(Vector((9, 0, -2)) * u, Vector((15, -3, 1.5)) * u, 1.7 * u, 5)
    br.disc(Vector((-16.4, 2.1, 2.2)) * u, (-1, 0.3, 0.5), 1.8 * u, 1.1 * u, 0.6 * u, 14)
    # ทีอาร์เอ็นเอสามช่อง
    for k, x in enumerate((4.6, 0.0, -4.6)):
        for o in trna():
            o.data.transform(Matrix.Translation(Vector((x, 0, 1.6)) * u) @ Matrix.Rotation(math.pi, 4, "Y") @ Matrix.Rotation(math.pi / 2 + 0.25 * (k - 1), 4, "Z"))
            parts.append(o)
    path = [Vector((-19 + 38 * i / 76, 0.5 * math.sin(i * 0.5), 2.3 + 0.35 * math.cos(i * 0.7) + max(0, abs(-19 + 38 * i / 76) - 11) * 0.35)) * u for i in range(77)]
    parts += strand_rna(path)
    br.disc(Vector((0, 0, -13)) * u, (0, 0, 1), 2.6 * u, 1.4 * u, 1.3 * u, 16)
    if tunnel:
        parts += nascent(Vector((0, 0, -12.4)) * u, 34, 1.15)
    return [st.done(), br.done(), tl.done(), *parts]


def nascent(at, n, coilr):
    """สายโปรตีนที่กำลังสร้าง ลูกปัดกรดอะมิโนออกมาทีละเม็ด ปลายเริ่มม้วนเป็นเกลียวแอลฟา"""
    parts, mats = [], ("rose", "ochre", "teal", "blue", "orange", "violet", "green")
    pts = []
    for i in range(n):
        k = max(0, i - 5)
        w = min(1, k / 6) * coilr
        pts.append(at + Vector((w * math.cos(k * 1.75), w * math.sin(k * 1.75), -(min(i, 5) * 0.55 + k * 0.33))) * NM)
    for i, p in enumerate(pts):
        f = Frame("steel_light", "")
        if i:
            f.box(pts[i - 1], p, 0.16 * NM, 0.16 * NM, None, f"พันธะเพปไทด์ที่ {i}")
        ob = ball("aa", 0.27 * NM, p, mats[(i * 5) % 7], 1)
        ob = join("aa", [piece(ob, f"กรดอะมิโนตัวที่ {i + 1}", mats[(i * 5) % 7]), *([f.done()] if i else [])])
        parts.append(sway(ob, grow=0.04 + 0.9 * i / n))
    return parts


def ribosome_mid():
    u = NM
    f = Frame("steel_light")
    for k in range(6):
        a = TAU * k / 6
        f.path([Vector((q * math.cos(a), q * math.sin(a), z)) * u for q, z in ((11.4, -2), (11, -9), (4, -13))], 1.6 * u, 1.0 * u)
    return join("mid", [tag(tiny(10.8 * u, 16, 9 * u, "rose", (0, 0, -6.4 * u), 0, 0, True), 0, 0, 0.35), tag(tiny(8.6 * u, 13, 5.5 * u, "ochre", (0, 0, 5.4 * u), 0, 0, True), 0, 0, -0.43), f.done(),
                        tube("mrna", [Vector((-19 + 3.8 * i, 0, 2.4)) * u for i in range(11)], 0.45 * u, "ochre", 4), tube("chain", [Vector((1.0 * math.cos(i), 1.0 * math.sin(i), -13 - 0.9 * i)) * u for i in range(10)], 0.4 * u, "teal", 4)])


def nucleosome():
    """นิวคลีโอโซมกว้าง 11 นาโนเมตร ฮิสโตนแปดตัวเป็นเฟืองแปดตัวซ้อนกัน ดีเอ็นเอ 147 คู่เบสพัน 1.65 รอบ แกน z คือแกนม้วน"""
    u, parts = NM, []
    for k in range(8):
        a, z = TAU * k / 4 + (0.78 if k > 3 else 0), 1.35 if k > 3 else -1.35
        parts.append(piece(tiny(1.75 * u, 12, 2.3 * u, ("rose", "blue", "ochre", "green")[k % 4], (1.75 * u * math.cos(a), 1.75 * u * math.sin(a), z * u), a, 4, True), f"ฮิสโตน {('H2A', 'H2B', 'H3', 'H4')[k % 4]} ตัวที่ {k // 4 + 1}", ("rose", "blue", "ochre", "green")[k % 4]))
    n = 146
    path = [Vector((4.2 * math.cos(1.65 * TAU * i / n), 4.2 * math.sin(1.65 * TAU * i / n), -2.15 + 4.3 * i / n)) * u for i in range(n + 1)]
    parts += duplex(path)
    st, br = Frame("steel_light", ""), Frame("brass", "คลิปฮิสโตน")
    for k in range(8):
        a = TAU * k / 8 + 0.2
        st.path([Vector((q * math.cos(a + 0.16 * j), q * math.sin(a + 0.16 * j), (1 if k % 2 else -1) * z)) * u for j, (q, z) in enumerate(((2.6, 1.6), (3.4, 0.4), (5.6, 0.1), (6.8, 0.9), (7.6, 0.4)))], 0.3 * u, 0.3 * u)
    br.path([Vector((5.6, -1.6, -3.2)) * u, Vector((6.3, 0, 0)) * u, Vector((5.6, 1.6, 3.2)) * u], 1.3 * u, 0.6 * u)
    br.disc((0, 0, 3.0 * u), (0, 0, 1), 1.1 * u, 0.6 * u, 0.4 * u, 10).disc((0, 0, -3.0 * u), (0, 0, 1), 1.1 * u, 0.6 * u, 0.4 * u, 10)
    return [st.done(), br.done(), *parts]


def nucleosome_mid():
    u, n = NM, 40
    path = [Vector((4.2 * math.cos(1.65 * TAU * i / n), 4.2 * math.sin(1.65 * TAU * i / n), -2.15 + 4.3 * i / n)) * u for i in range(n + 1)]
    return [tiny(3.3 * u, 9, 4.6 * u, "ochre", both=True), tube("dna", path, 1.0 * u, "copper", 5)]


def nucleosome_low():
    f, g = Frame("ochre"), Frame("copper")
    f.disc((0, 0, 0), (0, 0, 1), 3.4 * NM, 5 * NM, 0, 6)
    for z in (-1.3, 1.3):
        g.disc((0, 0, z * NM), (0, 0, 1), 5.2 * NM, 1.7 * NM, 0, 7)
    return [f.done(), g.done()]


def polymerase():
    """อาร์เอ็นเอโพลิเมอเรส 2 กว้าง 15 นาโนเมตร ก้ามหนีบดีเอ็นเอ เฟืองคลายเกลียว อาร์เอ็นเอสายใหม่งอกออกด้านบน ดีเอ็นเอตามแกน x"""
    u, parts = NM, []
    st, br, tl, vi = Frame("steel_light", "โพลิเมอเรส"), Frame("brass", "โพลิเมอเรส"), Frame("teal", ""), Frame("violet", "")
    for s in (-1, 1):
        for k in range(5):
            x = (-4.6 + 2.3 * k) * u
            tl.path([Vector((x, 1.2 * u * s, -5.6 * u)), Vector((x, 5.6 * u * s, -3.6 * u)), Vector((x, 6.6 * u * s, 0.6 * u)), Vector((x, 4.4 * u * s, 4.4 * u)), Vector((x, 1.9 * u * s, 5.2 * u))], 1.9 * u, 1.3 * u)
            br.bolt(Vector((x, 7.2 * u * s, 0.6 * u)), (0, s, 0), 0.6 * u)
        st.ibeam(Vector((-6, 6.4 * s, -2)) * u, Vector((6, 6.4 * s, -2)) * u, 1.2 * u, 1.6 * u)
    vi.box(Vector((-6, 0, -6)) * u, Vector((6, 0, -6)) * u, 5 * u, 1.6 * u, None, "ฐานเร่งปฏิกิริยา")
    vi.box(Vector((0.4, -3.2, -1.9)) * u, Vector((0.4, 3.2, -1.9)) * u, 0.9 * u, 0.9 * u, None, "สะพานเฮลิกซ์")
    for x, w in ((-5.2, 1.6), (5.2, -1.6)):
        g = tiny(3.4 * u, 15, 1.6 * u, "copper", (0, 0, 0), 0, 0, True)
        g.data.transform(Matrix.Translation((x * u, 0, 0)) @ Matrix.Rotation(math.pi / 2, 4, "Y"))
        parts.append(piece(g, "เฟืองคลายเกลียว", "copper"))
    parts.append(piece(ball("mg", 0.55 * u, (0.6 * u, 0, -3.2 * u), "arc", 2), "ไอออนแมกนีเซียมที่จุดเร่ง", "arc"))
    parts += duplex([Vector((-15 * u + BP * i, 0, 0)) for i in range(28)]) + duplex([Vector((5.6 * u + BP * i, 0, 0)) for i in range(28)], 1.2)
    for s, mat in ((1, "copper"), (-1, "steel")):
        parts.append(piece(tube("strand", [Vector((-5.5 + 0.55 * i, s * (0.9 + 0.9 * math.sin(math.pi * i / 20)), -0.4 * s)) * u for i in range(21)], 0.15 * u, mat, 6), "สายดีเอ็นเอที่ถูกแยก", mat))
    path = [Vector((0.8 - 0.06 * i, 0.25 * math.sin(i * 0.6), 0.6 + 0.36 * i + 0.0016 * i * i)) * u for i in range(56)]
    parts += strand_rna(path, (0.02, 0.92))
    return [st.done(), br.done(), tl.done(), vi.done(), *parts]


def polymerase_mid():
    u, f = NM, Frame("teal")
    for s in (-1, 1):
        f.path([Vector((0, 1.2 * s, -5.6)) * u, Vector((0, 6 * s, -2)) * u, Vector((0, 5.4 * s, 3.6)) * u, Vector((0, 1.9 * s, 5.2)) * u], 11 * u, 1.4 * u)
    return [f.done(), tube("rna", [Vector((0, 0.4 * math.sin(i), 0.6 + 2 * i)) * u for i in range(12)], 0.4 * u, "ochre", 4)]


def low_rod(length, r, mat):
    f = Frame(mat)
    f.disc((0, 0, length / 2), (0, 0, 1), r, length, 0, 5)
    return f.done()


def build_genes():
    KINDS.add("Dna", join("Dna", duplex(straight(84, BP))), 1.5, "DnaMid", 5)
    KINDS.add("DnaMid", join("DnaMid", duplex_mid(straight(84, BP))), 5, "DnaLow", 22)
    KINDS.add("DnaLow", low_rod(DNA_LEN, 1.0 * NM, "copper"))
    KINDS.add("Rna", join("Rna", strand_rna(rna_path(RNA_N))), 1.8, "RnaLow", 9)
    KINDS.add("RnaLow", tube("rna", rna_path(RNA_N)[::4], 0.3 * NM, "ochre", 4))
    KINDS.add("Nucleosome", join("Nucleosome", nucleosome()), 1.3, "NucleosomeMid", 4.5)
    KINDS.add("NucleosomeMid", join("NucleosomeMid", nucleosome_mid()), 4.5, "NucleosomeLow", 20)
    KINDS.add("NucleosomeLow", join("NucleosomeLow", nucleosome_low()))
    KINDS.add("Linker", join("Linker", duplex(straight(20, BP))), 1.5, "LinkerLow", 9)
    KINDS.add("LinkerLow", low_rod(20 * BP, 1.0 * NM, "copper"))
    KINDS.add("Trna", join("Trna", trna()), 2.2)
    KINDS.add("Ribosome", join("Ribosome", ribosome_parts()), 2.0, "RibosomeMid", 5.5)
    KINDS.add("RibosomeMid", ribosome_mid())
    KINDS.add("Polymerase", join("Polymerase", polymerase()), 2.4, "PolymeraseMid", 9)
    KINDS.add("PolymeraseMid", join("PolymeraseMid", polymerase_mid()))


def lay(kind, length, path, base=None, run=0.0):
    """เรียงท่อนตามทาง ยืดเล็กน้อยให้ต่อกันพอดี run คือความเร็วที่ทั้งสายเลื่อนไปข้างหน้า"""
    base = base or Matrix.Identity(4)
    total = sum((q - p).length for p, q in zip(path, path[1:]))
    n = max(1, round(total / length))
    step, walk, k, last = total / n, 0.0, 0, path[0]
    for p, q in zip(path, path[1:]):
        seg = (q - p).length
        while k < n and walk + seg >= (k + 1) * step - 1e-9:
            t = ((k + 1) * step - walk) / max(seg, 1e-9)
            here = p.lerp(q, min(1, t))
            d = here - last
            if d.length > 1e-6:
                KINDS.put(kind, base @ pose(last, d, k * 0.7) @ Matrix.Diagonal((1, 1, d.length / length, 1)), 0, (run, d.length) if run else (0.0, 0.0))
            last = here
            k += 1
        walk += seg
    return n


def curve(points, n):
    """เส้นโค้งเรียบผ่านทุกจุด (Catmull-Rom)"""
    p = [points[0], *points, points[-1]]
    out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1], p[i], p[i + 1], p[i + 2]
        for k in range(n):
            t = k / n
            out.append((b * 2 + (c - a) * t + (a * 2 - b * 5 + c * 4 - d) * t * t + (b * 3 - a - c * 3 + d) * t ** 3) * 0.5)
    return [*out, p[-2]]


def chromatin_loops(centre, inner, outer, count, is_open, rnd):
    """ห่วงโครมาทินคลายตัว ลูกปัดนิวคลีโอโซมบนสายดีเอ็นเอ กลางห่วงเป็นดีเอ็นเอเปลือยมีโพลิเมอเรสกำลังถอดรหัส"""
    base = Matrix.Translation(centre)
    for k in range(count):
        d = Vector([rnd.gauss(0, 1) for _ in range(3)]).normalized()
        if is_open(d, -0.25):
            d = -d
        side = d.orthogonal().normalized()
        up = d.cross(side)
        turn = rnd.uniform(0, TAU)
        u, v = side * math.cos(turn) + up * math.sin(turn), up * math.cos(turn) - side * math.sin(turn)
        r0, r1 = outer, rnd.uniform(inner, inner + 1.6)
        w = rnd.uniform(1.6, 3.2)
        knots = [d * r0 - u * w * 0.5, d * (r0 * 0.72 + r1 * 0.28) - u * w + v * rnd.uniform(-1, 1), d * r1 - u * w * 0.55 + v * rnd.uniform(-1, 1), d * r1 + u * w * 0.55 + v * rnd.uniform(-1, 1), d * (r0 * 0.72 + r1 * 0.28) + u * w + v * rnd.uniform(-1, 1), d * r0 + u * w * 0.5]
        path = curve(knots, 60)
        a, b = int(len(path) * 0.4), int(len(path) * 0.6)
        for part in (path[:a + 1], path[b:]):
            walk, last, turnz = 0.0, part[0], 0.0
            for p, q in zip(part, part[1:]):
                walk += (q - p).length
                if walk < 0.062:
                    continue
                walk, turnz = 0.0, turnz + 2.1
                n = (q - last).normalized()
                off = n.orthogonal().normalized()
                off = off * math.cos(turnz) + n.cross(off) * math.sin(turnz)
                here = q + off * 0.02
                KINDS.put("Nucleosome", base @ basis(here, n, off))
                KINDS.put("Linker", base @ pose(last + n * 0.018, here - last - n * 0.02, turnz))
                last = here
        lay("Dna", DNA_LEN, path[a:b + 1], base)
        for t in (0.25, 0.5, 0.75):
            i = a + int((b - a) * t)
            n = (path[i + 1] - path[i]).normalized()
            KINDS.put("Polymerase", base @ basis(path[i], n, -d))


def loose_rna(path, base=None):
    lay("Rna", RNA_LEN, path, base)


def free_polysome(at, rnd):
    """พอลิโซมอิสระในไซโทซอล ไรโบโซมเรียงบนเอ็มอาร์เอ็นเอเส้นเดียว"""
    d = Vector([rnd.gauss(0, 1) for _ in range(3)]).normalized()
    u = d.orthogonal().normalized()
    path = curve([at + d * (0.45 * k) + u * rnd.uniform(-0.25, 0.25) + d.cross(u) * rnd.uniform(-0.25, 0.25) for k in range(5)], 24)
    loose_rna(path)
    walk = 0.0
    for p, q in zip(path, path[1:]):
        walk += (q - p).length
        if walk > 0.17:
            walk = 0.0
            KINDS.put("Ribosome", basis(q, q - p, u))

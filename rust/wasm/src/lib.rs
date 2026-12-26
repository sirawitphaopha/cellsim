//! ตัวเชื่อม `cell-core` กับหน้าเว็บ
//!
//! บางที่สุด รับค่าแล้วส่งต่อ ห้ามคิดกติกาที่นี่ · จุดในสามมิติส่งเป็นตัวเลขเรียงกันทีละสาม

use cell_core::bilayer;
use cell_core::crew;
use cell_core::crowd;
use cell_core::cytoskeleton::{self, Beam, Keep};
use cell_core::cytosol;
use cell_core::energy;
use cell_core::membrane::{self, Pit};
use cell_core::mesh;
use cell_core::submarine::{self, Helm, Solid};
use cell_core::systems;
use cell_core::texture::{self, Finish};
use cell_core::vec3::{Vec3, v3};
use cell_core::water::{self, Port};
use wasm_bindgen::prelude::wasm_bindgen;

fn flat(points: impl IntoIterator<Item = Vec3>) -> Vec<f32> {
    points.into_iter().flat_map(|p| [p.x, p.y, p.z]).collect()
}

fn points(a: &[f32]) -> impl Iterator<Item = Vec3> + '_ {
    a.as_chunks::<3>().0.iter().map(|c| v3(c[0], c[1], c[2]))
}

fn first(a: &[f32]) -> Vec3 {
    points(a).next().unwrap_or_default()
}

fn beams(list: Vec<Beam>) -> Vec<f32> {
    flat(list.into_iter().flat_map(|b| [b.a, b.b]))
}

/// ผิวสามเหลี่ยมที่พร้อมส่งให้การ์ดจอ
#[wasm_bindgen]
pub struct Mesh(mesh::Mesh);

#[wasm_bindgen]
impl Mesh {
    /// ตำแหน่งจุด
    #[must_use]
    pub fn positions(&self) -> Vec<f32> {
        flat(self.0.pos.iter().copied())
    }

    /// ทิศผิว
    #[must_use]
    pub fn normals(&self) -> Vec<f32> {
        flat(self.0.normal.iter().copied())
    }

    /// ตำแหน่งบนลาย
    #[must_use]
    pub fn uvs(&self) -> Vec<f32> {
        self.0.uv.iter().flatten().copied().collect()
    }

    /// ความสว่างรายจุด
    #[must_use]
    pub fn shades(&self) -> Vec<f32> {
        self.0.shade.clone()
    }

    /// ลำดับสามเหลี่ยม
    #[must_use]
    pub fn indices(&self) -> Vec<u32> {
        self.0.index.clone()
    }
}

/// เยื่อหุ้มเซลล์
#[wasm_bindgen]
pub struct Membrane {
    inner: membrane::Membrane,
    pit: Pit,
}

#[wasm_bindgen]
impl Membrane {
    /// ตั้งทิศของจุดที่พาของเข้า
    #[wasm_bindgen(constructor)]
    #[must_use]
    pub fn new(x: f32, y: f32, z: f32) -> Self {
        Self { inner: membrane::Membrane::new(v3(x, y, z)), pit: Pit::default() }
    }

    /// รัศมีของแผ่นที่กลายเป็นถุง
    #[must_use]
    pub fn patch() -> f32 {
        membrane::PATCH
    }

    /// ระยะระหว่างหัวไขมันสองชั้น
    #[must_use]
    pub fn thickness() -> f32 {
        membrane::THICKNESS
    }

    /// ตั้งสภาพหลุม
    #[wasm_bindgen(js_name = setPit)]
    pub fn set_pit(&mut self, close: f32, sink: f32) {
        self.pit = Pit { close, sink };
    }

    /// ทิศของหัวไขมัน `moving` เลือกชุดที่ขยับตามหลุม
    #[must_use]
    pub fn heads(&self, n: usize, moving: bool) -> Vec<f32> {
        let (near, rest) = self.inner.heads(n);
        flat(if moving { near } else { rest })
    }

    /// ย้ายทิศทุกตัวไปอยู่บนเยื่อหุ้มตามสภาพหลุม คืนตำแหน่งกับทิศออกสลับกัน
    #[must_use]
    pub fn place(&self, dirs: &[f32]) -> Vec<f32> {
        flat(points(dirs).flat_map(|d| {
            let s = self.inner.place(d.unit(), self.pit);
            [s.pos, s.out]
        }))
    }

    /// จุดกลางของถุง
    #[wasm_bindgen(js_name = vesicleCenter)]
    #[must_use]
    pub fn vesicle_center(&self) -> Vec<f32> {
        flat([self.inner.vesicle_center(self.pit)])
    }

    /// แผ่นรองใต้หัวไขมัน
    #[must_use]
    pub fn sheet(&self, inset: f32) -> Mesh {
        Mesh(self.inner.sheet(self.pit, inset))
    }
}

/// น้ำรอบเซลล์
#[wasm_bindgen]
pub struct Water(water::Water);

#[wasm_bindgen]
impl Water {
    /// `ports` ตัวเลขชุดละเจ็ด ตำแหน่ง ทิศออก และเลขชนิด
    #[wasm_bindgen(constructor)]
    #[must_use]
    pub fn new(counts: &[u32], ports: &[f32], seed: u32) -> Self {
        let ports = ports
            .as_chunks::<7>()
            .0
            .iter()
            .map(|c| Port { pos: v3(c[0], c[1], c[2]), out: v3(c[3], c[4], c[5]).unit(), kind: c[6] as u8 })
            .collect();
        Self(water::Water::new(counts, ports, u64::from(seed)))
    }

    /// เดินเวลา
    pub fn step(&mut self, dt: f32) {
        self.0.step(dt);
    }

    /// ปากช่องย้ายที่ไปพร้อมเยื่อหุ้ม ส่งตำแหน่งใหม่เรียงตามลำดับเดิม
    #[wasm_bindgen(js_name = movePorts)]
    pub fn move_ports(&mut self, at: &[f32]) {
        self.0.move_ports(points(at));
    }

    /// มือจับโมเลกุลตัวที่ `i` ไว้ที่จุดนี้
    pub fn hold(&mut self, i: usize, x: f32, y: f32, z: f32) {
        self.0.hold(i, v3(x, y, z));
    }

    /// ปล่อยมือ
    pub fn release(&mut self) {
        self.0.release();
    }

    /// ชนิดของโมเลกุลที่เพิ่งถูกมือพาลอดช่องสำเร็จ อ่านแล้วล้าง
    #[wasm_bindgen(js_name = takeDelivered)]
    pub fn take_delivered(&mut self) -> Option<u8> {
        self.0.take_delivered()
    }

    /// โมเลกุลทุกตัว ตัวเลขชุดละสี่ ตำแหน่งกับขนาด เรียงตามชนิด
    #[must_use]
    pub fn drifters(&self) -> Vec<f32> {
        self.0.drifters().iter().flat_map(|d| [d.pos.x, d.pos.y, d.pos.z, d.size]).collect()
    }
}

/// ของที่ลอยในไซโทซอล
#[wasm_bindgen]
pub struct Cytosol(cytosol::Cytosol);

#[wasm_bindgen]
impl Cytosol {
    /// วางของรอบออร์แกเนลล์ทรงแคปซูลที่มีแกน `a` ถึง `b`
    #[wasm_bindgen(constructor)]
    #[must_use]
    pub fn new(n: usize, a: &[f32], b: &[f32], radius: f32) -> Self {
        Self(cytosol::Cytosol::new(n, keep(a, b, radius), 5))
    }

    /// เดินเวลา
    pub fn step(&mut self, dt: f32) {
        self.0.step(dt);
    }

    /// ตำแหน่งทุกชิ้น
    #[must_use]
    pub fn motes(&self) -> Vec<f32> {
        flat(self.0.motes().iter().copied())
    }
}

/// พลังงานของไมโทคอนเดรีย
#[wasm_bindgen]
#[derive(Default)]
pub struct Energy(energy::Energy);

#[wasm_bindgen]
impl Energy {
    /// เริ่มจากว่าง
    #[wasm_bindgen(constructor)]
    #[must_use]
    pub fn new() -> Self {
        Self::default()
    }

    /// จำนวน ATP ที่ครบภารกิจ
    #[must_use]
    pub fn goal() -> u32 {
        energy::GOAL
    }

    /// ส่งออกซิเจน
    #[wasm_bindgen(js_name = addOxygen)]
    pub fn add_oxygen(&mut self) {
        self.0.add_oxygen();
    }

    /// ส่งไพรูเวต
    #[wasm_bindgen(js_name = addFuel)]
    pub fn add_fuel(&mut self) {
        self.0.add_fuel();
    }

    /// เดินเวลา คืนจำนวน ATP ที่เพิ่งทำได้
    pub fn step(&mut self, dt: f32) -> u32 {
        self.0.step(dt)
    }

    /// ออกซิเจน ไพรูเวต แรงดันโปรตอน และจำนวน ATP
    #[must_use]
    pub fn state(&self) -> Vec<f32> {
        vec![self.0.oxygen(), self.0.fuel(), self.0.gradient(), self.0.made() as f32]
    }
}

fn keep(a: &[f32], b: &[f32], radius: f32) -> Keep {
    Keep { core: Beam { a: first(a), b: first(b) }, radius }
}

/// ไมโครทิวบูล ปลายสองข้างสลับกัน
#[wasm_bindgen]
#[must_use]
pub fn microtubules(n: usize, hub: &[f32], a: &[f32], b: &[f32], radius: f32) -> Vec<f32> {
    beams(cytoskeleton::microtubules(n, first(hub), keep(a, b, radius), 4))
}

/// ตาข่ายแอกทิน ปลายสองข้างสลับกัน
#[wasm_bindgen]
#[must_use]
pub fn actin(n: usize) -> Vec<f32> {
    beams(cytoskeleton::actin(n, 2))
}

/// เส้นใยขนาดกลาง ปลายสองข้างของทุกท่อนสลับกัน
#[wasm_bindgen]
#[must_use]
pub fn ropes(n: usize, a: &[f32], b: &[f32], radius: f32) -> Vec<f32> {
    beams(cytoskeleton::ropes(n, keep(a, b, radius), 8))
}

/// ลายผิววัสดุ
#[wasm_bindgen]
#[must_use]
pub fn surface(formwork: bool, size: usize) -> Vec<u8> {
    texture::surface(if formwork { Finish::Formwork } else { Finish::Plaster }, size)
}

/// ยานดำน้ำที่ผู้เล่นขับ
#[wasm_bindgen]
pub struct Submarine {
    inner: submarine::Submarine,
    helm: Helm,
}

#[wasm_bindgen]
impl Submarine {
    /// `start` จุดเริ่ม `look` จุดที่หันไปหา `solids` สิ่งกีดขวางชิ้นละสิบสามตัวเลข
    #[wasm_bindgen(constructor)]
    #[must_use]
    pub fn new(start: &[f32], look: &[f32], solids: &[f32]) -> Self {
        Self { inner: submarine::Submarine::new(first(start), first(look), read_solids(solids)), helm: Helm::default() }
    }

    /// ตั้งคันบังคับ เดินหน้า ไถลขวา ลอยขึ้น หันซ้าย เงยหัว
    pub fn steer(&mut self, thrust: f32, strafe: f32, lift: f32, yaw: f32, pitch: f32, boost: bool) {
        self.helm = Helm { thrust, strafe, lift, yaw, pitch, boost };
    }

    /// หันตามที่ลากเมาส์
    pub fn turn(&mut self, yaw: f32, pitch: f32) {
        self.inner.turn(yaw, pitch);
    }

    /// เดินเวลา คืน ตำแหน่งสามค่า หัน เงย เอียง มุมใบพัด ความเร็ว แรงกระแทก
    pub fn step(&mut self, dt: f32) -> Vec<f32> {
        self.inner.step(dt, self.helm);
        let (p, (yaw, pitch, roll)) = (self.inner.pos(), self.inner.attitude());
        vec![p.x, p.y, p.z, yaw, pitch, roll, self.inner.screw(), self.inner.speed(), self.inner.bump()]
    }
}

/// คนในยานกับระบบทั้งลำ
#[wasm_bindgen]
pub struct Vessel {
    systems: systems::Systems,
    crew: crew::Crew,
    around: systems::Around,
}

#[wasm_bindgen]
impl Vessel {
    /// `deck` พื้นที่เดินได้สี่ตัวเลข `blocks` ของขวางทาง `doors` บานประตู ชิ้นละสี่ตัวเลข
    #[wasm_bindgen(constructor)]
    #[must_use]
    pub fn new(deck: &[f32], blocks: &[f32], doors: &[f32]) -> Self {
        let all = |a: &[f32]| -> Vec<crew::Rect> { a.as_chunks::<4>().0.iter().filter_map(crew::Rect::parse).collect() };
        let deck = all(deck).first().copied().unwrap_or(crew::Rect { x0: -1.0, z0: -1.0, x1: 1.0, z1: 1.0 });
        Self { systems: systems::Systems::default(), crew: crew::Crew::new(0.0, 0.0, deck, all(blocks), all(doors)), around: systems::Around::default() }
    }

    /// ตั้งค่าช่องควบคุม คืน 0 เมื่อทำแล้ว ไม่งั้นคืนรหัสเหตุผล
    pub fn command(&mut self, control: usize, value: f32) -> u8 {
        let Some(c) = systems::Control::from_index(control) else { return 0 };
        if self.systems.command(c, value, self.around) { 0 } else { self.systems.take_refusal().map_or(0, |r| r as u8) }
    }

    /// บอกว่าคนอยู่ในห้องปรับแรงดันไหม สวมชุดแล้วหรือยัง
    pub fn person(&mut self, in_lock: bool, suited: bool) {
        self.around.crew_in_lock = in_lock;
        self.around.suited = suited;
    }

    /// เดินเวลา `now` คือ ความลึก ความเร็ว มุมหัน มุมเงย แรงขับที่สั่ง และเร่งเครื่อง คืนรหัสเหตุผลที่ระบบหยุดเอง หรือ 0
    pub fn step(&mut self, dt: f32, now: &[f32]) -> u8 {
        let get = |i: usize| now.get(i).copied().filter(|v| v.is_finite()).unwrap_or(0.0);
        self.around = systems::Around { depth: get(0), speed: get(1), yaw: get(2), pitch: get(3), thrust: get(4), boost: get(5) > 0.5, ..self.around };
        self.systems.step(dt, self.around);
        self.systems.take_refusal().map_or(0, |r| r as u8)
    }

    /// ทุกช่องควบคุมตามลำดับ
    #[must_use]
    pub fn controls(&self) -> Vec<f32> {
        self.systems.controls().to_vec()
    }

    /// หน้าปัดทุกตัวตามลำดับ
    #[must_use]
    pub fn gauges(&self) -> Vec<f32> {
        let g = self.systems.gauge();
        vec![
            g.depth, g.speed, g.heading, g.pitch, g.water_temp, g.outside, g.cabin, g.lock, g.lock_water, g.oxygen, g.carbon, g.fuel_left, g.fuel_right, g.battery, g.rpm, g.oil, g.ballast, g.inner_door,
            g.outer_door, g.engine_door, g.arm_left, g.arm_right, g.crank,
        ]
    }

    /// แรงขับที่ใช้ได้ กับแรงลอยจากอับเฉา
    #[must_use]
    pub fn force(&self) -> Vec<f32> {
        vec![self.systems.drive(), self.systems.lift()]
    }

    /// ยืนที่จุดนี้
    pub fn stand(&mut self, x: f32, z: f32) {
        self.crew.stand(x, z);
    }

    /// เดิน คืนที่อยู่บนพื้น ประตูเรียงตามลำดับ ใน ห้องเครื่อง
    pub fn walk(&mut self, dt: f32, dx: f32, dz: f32) -> Vec<f32> {
        let g = self.systems.gauge();
        self.crew.step(dt, dx, dz, &[g.inner_door > 0.85, g.engine_door > 0.85]);
        let (x, z) = self.crew.at();
        vec![x, z]
    }
}

fn read_solids(a: &[f32]) -> Vec<Solid> {
    a.as_chunks::<13>().0.iter().filter_map(Solid::parse).collect()
}

/// ของที่ลอยรอบยาน แบ่งสามเขต
#[wasm_bindgen]
pub struct Crowd(crowd::Crowd);

#[wasm_bindgen]
impl Crowd {
    /// `world` คือ รัศมีเยื่อ รัศมีขอบโลก จุดกลางนิวเคลียสสามค่า รัศมีนิวเคลียส ความหนาแน่นสามเขต
    #[wasm_bindgen(constructor)]
    #[must_use]
    pub fn new(world: &[f32], solids: &[f32], inside: Vec<f32>, outside: Vec<f32>, nucleus: Vec<f32>) -> Self {
        let get = |i: usize| world.get(i).copied().unwrap_or(0.0);
        Self(crowd::Crowd {
            wall: get(0),
            edge: get(1),
            nucleus: v3(get(2), get(3), get(4)),
            nucleus_r: get(5),
            density: [get(6), get(7), get(8)],
            solids: read_solids(solids),
            shares: [inside, outside, nucleus],
        })
    }

    /// ของในช่องเดียว แถวละสิบสามค่า จุดสาม การวางตัวสี่ สเกลสอง อัตราหมุน สายพานสองค่าที่เป็นศูนย์ ชนิด
    #[must_use]
    pub fn cell(&self, x: i32, y: i32, z: i32, size: f32) -> Vec<f32> {
        self.0
            .cell(x, y, z, size)
            .into_iter()
            .flat_map(|d| {
                let [i, j, k, w] = d.turn;
                [d.pos.x, d.pos.y, d.pos.z, i, j, k, w, d.scale, d.scale, d.spin, 0.0, 0.0, d.kind as f32]
            })
            .collect()
    }
}

/// เยื่อหุ้มเซลล์สองชั้น
#[wasm_bindgen]
pub struct Bilayer(bilayer::Bilayer);

#[wasm_bindgen]
impl Bilayer {
    /// `holes` ชุดละสี่ค่า ทิศกับรัศมี
    #[wasm_bindgen(constructor)]
    #[must_use]
    pub fn new(radius: f32, spacing: f32, girth: f32, holes: &[f32], shares: Vec<f32>) -> Self {
        let holes = holes.as_chunks::<4>().0.iter().map(|h| (v3(h[0], h[1], h[2]).unit(), h[3])).collect();
        Self(bilayer::Bilayer { radius, spacing, girth, holes, shares })
    }

    /// แผ่นที่อยู่ใกล้ตา คืนแถวกับหลักสลับกัน
    #[must_use]
    pub fn near(&self, x: f32, y: f32, z: f32, reach: f32) -> Vec<i32> {
        self.0.near(v3(x, y, z), reach).into_iter().flat_map(|(r, c)| [r, c]).collect()
    }

    /// ของบนแผ่น ชุดละห้าค่า ทิศสามค่า มุมหมุน ชนิดโปรตีน ลบหนึ่งคือไขมัน
    #[must_use]
    pub fn tile(&self, row: i32, col: i32) -> Vec<f32> {
        self.0.tile(row, col).into_iter().flat_map(|s| [s.out.x, s.out.y, s.out.z, s.twist, s.kind.map_or(-1.0, |k| k as f32)]).collect()
    }
}

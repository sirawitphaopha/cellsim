//! สารน้ำรอบเซลล์ และโมเลกุลที่ลอยไปตามกระแส
//!
//! กระแสหลักไหลอ้อมเซลล์แบบของไหลรอบทรงกลม (potential flow) บวกกระแสหมุนวนเล็ก ๆ
//! โมเลกุลที่ผ่านใกล้ช่องของตัวเองถูกพาเข้าเซลล์ แล้วเกิดใหม่ที่ต้นน้ำ

use crate::membrane::{RADIUS, shape};
use crate::noise::{Rng, curl};
use crate::vec3::{Vec3, v3};

/// ครึ่งความกว้างของบริเวณน้ำที่จำลอง
pub const BOX: f32 = 25.0;
const FLOW: Vec3 = v3(1.15, 0.12, 0.0);
const WALL: f32 = RADIUS + 0.9;
const CATCH: f32 = 3.2;
/// เวลาที่ใช้เล็งให้ตรงปากช่อง และเวลาที่ลอดลงไป
const LINE_UP: f32 = 0.5;
const THROUGH: f32 = 1.5;
const DEPTH: f32 = 1.9;

/// ทางผ่านเข้าเซลล์ของโมเลกุลหนึ่งชนิด
#[derive(Clone, Copy, Debug)]
pub struct Port {
    /// ปากช่อง
    pub pos: Vec3,
    /// ทิศออกนอกเซลล์
    pub out: Vec3,
    /// ชนิดโมเลกุลที่ผ่านได้
    pub kind: u8,
}

/// การลอดช่องที่กำลังเกิด
#[derive(Clone, Copy, Debug)]
struct Pass {
    port: usize,
    from: Vec3,
    time: f32,
}

/// โมเลกุลหนึ่งตัว
#[derive(Clone, Copy, Debug)]
pub struct Drifter {
    /// ตำแหน่ง
    pub pos: Vec3,
    /// ชนิด
    pub kind: u8,
    /// ขนาดที่วาด 0 ถึง 1 หดตอนผ่านเข้าเซลล์
    pub size: f32,
    passing: Option<Pass>,
    by_hand: bool,
}

/// น้ำรอบเซลล์
#[derive(Clone, Debug)]
pub struct Water {
    drifters: Vec<Drifter>,
    ports: Vec<Port>,
    rng: Rng,
    time: f32,
    held: Option<usize>,
    delivered: Option<u8>,
}

/// ความเร็วน้ำที่จุดหนึ่ง
#[must_use]
pub fn flow(p: Vec3, time: f32) -> Vec3 {
    let r = p.len().max(WALL);
    let n = p.unit();
    let k = 0.5 * (WALL / r).powi(3);
    let main = FLOW + (FLOW - n * (3.0 * FLOW.dot(n))) * k;
    main + curl(p * 0.16 + v3(0.0, time * 0.03, 0.0)) * 0.55
}

impl Water {
    /// `counts` คือจำนวนของแต่ละชนิด เรียงตามเลขชนิด
    #[must_use]
    pub fn new(counts: &[u32], ports: Vec<Port>, seed: u64) -> Self {
        let mut rng = Rng::new(seed);
        let mut drifters = Vec::new();
        for (kind, n) in counts.iter().enumerate() {
            for _ in 0..*n {
                let mut pos = Vec3::ZERO;
                while pos.len() < WALL + 0.4 {
                    pos = v3(rng.range(-BOX, BOX), rng.range(-BOX, BOX), rng.range(-BOX, BOX));
                }
                drifters.push(Drifter { pos, kind: kind as u8, size: 1.0, passing: None, by_hand: false });
            }
        }
        Self { drifters, ports, rng, time: 0.0, held: None, delivered: None }
    }

    /// โมเลกุลทุกตัว
    #[must_use]
    pub fn drifters(&self) -> &[Drifter] {
        &self.drifters
    }

    /// ปากช่องย้ายที่ไปพร้อมเยื่อหุ้ม
    pub fn move_ports(&mut self, at: impl IntoIterator<Item = Vec3>) {
        for (p, q) in self.ports.iter_mut().zip(at) {
            p.pos = q;
        }
    }

    /// มือจับโมเลกุลไว้ที่จุดนี้ ลากเข้าไปในเซลล์ไม่ได้ ต้องไปทางช่อง
    pub fn hold(&mut self, i: usize, at: Vec3) {
        let Some(d) = self.drifters.get_mut(i) else { return };
        if d.passing.is_some() || !at.len().is_finite() {
            return;
        }
        let wall = clearance(d.kind, at);
        d.pos = if at.len() < wall { at.unit() * wall } else { at };
        d.by_hand = true;
        self.held = Some(i);
    }

    /// ปล่อยมือ โมเลกุลลอยต่อหรือถูกช่องที่อยู่ใกล้พาเข้าไป
    pub fn release(&mut self) {
        self.held = None;
    }

    /// ชนิดของโมเลกุลที่เพิ่งถูกมือพาลอดช่องสำเร็จ อ่านแล้วล้าง
    pub fn take_delivered(&mut self) -> Option<u8> {
        self.delivered.take()
    }

    /// เดินเวลาไป `dt` วินาที
    pub fn step(&mut self, dt: f32) {
        // แท็บที่ถูกซ่อนนานส่งช่วงเวลายาวมา ตัดไม่ให้โมเลกุลกระโดด
        let dt = if dt.is_finite() { dt.clamp(0.0, 0.05) } else { 0.0 };
        self.time += dt;
        for (i, d) in self.drifters.iter_mut().enumerate() {
            if self.held == Some(i) {
                continue;
            }
            if let Some(mut pass) = d.passing {
                let Some(p) = self.ports.get(pass.port) else {
                    d.passing = None;
                    continue;
                };
                pass.time += dt;
                let (mouth, t) = (p.pos, pass.time);
                if t < LINE_UP {
                    d.pos = pass.from + (mouth - pass.from) * (t / LINE_UP);
                } else {
                    // ลงตามแกนของรูตรง ๆ ไม่เฉียดผนังช่อง
                    let k = ((t - LINE_UP) / THROUGH).min(1.0);
                    d.pos = mouth - p.out * (DEPTH * k);
                    d.size = ((1.0 - k) * 5.0).min(1.0);
                }
                d.passing = Some(pass);
                if t >= LINE_UP + THROUGH {
                    if d.by_hand {
                        self.delivered = Some(d.kind);
                    }
                    *d = upstream(d.kind, &mut self.rng);
                }
                continue;
            }
            let mut vel = flow(d.pos, self.time);
            if let Some((k, p, dist)) = nearest(&self.ports, d) {
                if dist < 0.32 {
                    d.passing = Some(Pass { port: k, from: d.pos, time: 0.0 });
                    continue;
                }
                let pull = 1.0 - dist / CATCH;
                vel = vel * (1.0 - pull) + (p.pos + p.out * 0.2 - d.pos).unit() * (2.4 * pull + 0.4);
            }
            d.pos += vel * dt;
            d.size = (d.size + dt * 0.8).min(1.0);
            let wall = clearance(d.kind, d.pos);
            if d.pos.len() < wall {
                d.pos = d.pos.unit() * wall;
            }
            if d.pos.x > BOX || d.pos.y.abs() > BOX || d.pos.z.abs() > BOX {
                *d = upstream(d.kind, &mut self.rng);
            }
        }
    }
}

/// ชนิดที่ตัวใหญ่ (LDL) ลอยห่างผิวกว่าตัวอื่น ไม่จมลงไปในแนวตัวรับ
pub const LARGE: u8 = 0;

/// ระยะจากกลางเซลล์ที่โมเลกุลชนิดนี้เข้าใกล้ได้มากที่สุด
fn clearance(kind: u8, at: Vec3) -> f32 {
    shape(at.unit()) + if kind == LARGE { 1.35 } else { 0.5 }
}

fn upstream(kind: u8, rng: &mut Rng) -> Drifter {
    // กว่าครึ่งมาทางแนวที่ไหลผ่านเซลล์ จึงมีของแวะช่องให้เห็นอยู่เรื่อย ๆ
    let half = if rng.unit() < 0.6 { 13.0 } else { BOX * 0.9 };
    let pos = v3(-BOX, rng.range(-half, half), rng.range(-half, half));
    Drifter { pos, kind, size: 0.0, passing: None, by_hand: false }
}

fn nearest(ports: &[Port], d: &Drifter) -> Option<(usize, Port, f32)> {
    ports
        .iter()
        .enumerate()
        .filter(|(_, p)| p.kind == d.kind)
        .map(|(i, p)| (i, *p, (p.pos - d.pos).len()))
        .filter(|(_, _, l)| *l < CATCH)
        .min_by(|a, b| a.2.total_cmp(&b.2))
}

#[cfg(test)]
#[path = "water_tests.rs"]
mod tests;

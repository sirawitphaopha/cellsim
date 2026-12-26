//! เยื่อหุ้มเซลล์ รูปทรงของเซลล์ และหลุมที่เยื่อหุ้มเว้าลงตอนพาของเข้าเซลล์
//!
//! หลุมใช้หลักว่าพื้นที่เยื่อหุ้มคงที่ แผ่นกลมรัศมี [`PATCH`] ค่อย ๆ โค้งจนปิดเป็นถุงกลมรัศมี [`VESICLE`]
//! ผิวด้านนอกของเยื่อหุ้มจึงกลายเป็นผิวด้านในของถุง ตรงกับที่เกิดในเซลล์จริง

use crate::mesh::{Mesh, normals, weld_seam};
use crate::noise::noise3;
use crate::vec3::{Vec3, fibonacci};

/// รัศมีเฉลี่ยของเซลล์
pub const RADIUS: f32 = 10.0;
/// รัศมีของถุงที่ปิดสนิทแล้ว
pub const VESICLE: f32 = 1.6;
/// รัศมีของแผ่นเยื่อหุ้มที่กลายเป็นถุง พื้นที่เท่ากับผิวของถุงพอดี
pub const PATCH: f32 = 2.0 * VESICLE;
/// ระยะจากหัวไขมันชั้นนอกถึงหัวไขมันชั้นใน
pub const THICKNESS: f32 = 0.95;
/// ไกลเกินนี้เยื่อหุ้มไม่ขยับตามหลุม
pub const REACH: f32 = 9.0;

/// ความกว้างของขอบปากหลุมที่เกลี่ยให้มน
const LIP: f32 = 1.2;
const RINGS: usize = 84;
const SPOKES: usize = 96;

/// สภาพของหลุม
#[derive(Clone, Copy, Debug, Default)]
pub struct Pit {
    /// 0 คือผิวเรียบ 1 คือปิดเป็นถุงแล้ว
    pub close: f32,
    /// ถุงจมลึกลงไปอีกเท่าไหร่หลังปิด
    pub sink: f32,
}

/// จุดบนเยื่อหุ้ม
#[derive(Clone, Copy, Debug)]
pub struct Spot {
    /// ตำแหน่ง
    pub pos: Vec3,
    /// ทิศที่หันออกนอกเซลล์
    pub out: Vec3,
}

/// เยื่อหุ้มทั้งเซลล์ มีจุดที่พาของเข้าได้หนึ่งจุด
#[derive(Clone, Debug)]
pub struct Membrane {
    gate: Vec3,
    axis_u: Vec3,
    axis_v: Vec3,
}

fn smooth(t: f32) -> f32 {
    let t = t.clamp(0.0, 1.0);
    t * t * (3.0 - 2.0 * t)
}

/// ระยะจากจุดกลางเซลล์ถึงผิวในทิศนั้น เซลล์จริงไม่กลมเป๊ะ
#[must_use]
pub fn shape(dir: Vec3) -> f32 {
    RADIUS + 0.62 * noise3(dir * 1.35, 5) + 0.16 * noise3(dir * 4.2, 9)
}

impl Membrane {
    /// ตั้งทิศของจุดที่พาของเข้า
    #[must_use]
    pub fn new(gate: Vec3) -> Self {
        let gate = gate.unit();
        let (axis_u, axis_v) = gate.frame();
        Self { gate, axis_u, axis_v }
    }

    /// ระยะบนผิวจากจุดพาของเข้าถึงทิศที่กำหนด
    #[must_use]
    pub fn reach_of(&self, dir: Vec3) -> f32 {
        RADIUS * self.gate.dot(dir).clamp(-1.0, 1.0).acos()
    }

    /// ตำแหน่งจริงของจุดบนเยื่อหุ้มที่เดิมอยู่ทิศ `dir`
    #[must_use]
    pub fn place(&self, dir: Vec3, pit: Pit) -> Spot {
        let s = self.reach_of(dir);
        let side = dir - self.gate * self.gate.dot(dir);
        let e = if side.len() < 1e-6 { self.axis_u } else { side.unit() };
        self.place_polar(s, e, pit)
    }

    fn place_polar(&self, s: f32, e: Vec3, pit: Pit) -> Spot {
        let t = pit.close.clamp(0.0, 1.0);
        let on_sphere = |radial: f32, depth: f32| {
            // วัดมุมที่ความลึกนั้น ถุงจึงไม่บีบเล็กลงเมื่อจมลึก
            let a = radial / (RADIUS - depth).max(1.0);
            let d = self.gate * a.cos() + e * a.sin();
            (d, d * (shape(d) - depth))
        };
        // ปากหลุมมนต่อเนื่องกับผิวรอบนอก ปิดสนิทแล้วสองฝั่งแยกขาดจากกัน
        let lip = 1.0 - smooth((t - 0.93) / 0.07);
        if t > 0.0 && s < PATCH {
            let x = (s * t / PATCH).min(1.0);
            let radial = s * (1.0 - x * x).max(0.0).sqrt();
            let height = 2.0 * VESICLE * s * s * t / (PATCH * PATCH);
            let (_, pos) = on_sphere(radial, 2.0 * VESICLE * t - height + pit.sink.max(0.0));
            // มุมจากก้นหลุม ก้นหลุมหันออกนอกเซลล์ ปากหลุมหันเข้าหากัน
            let phi = 2.0 * x.asin() * (1.0 - 0.5 * lip * smooth((s - PATCH + LIP) / LIP));
            return Spot { pos, out: (self.gate * phi.cos() - e * phi.sin()).unit() };
        }
        // ปากหลุมหดเข้าหากัน เยื่อหุ้มรอบนอกยืดตามเข้ามาปิด
        let pull = PATCH * (1.0 - (1.0 - t * t).max(0.0).sqrt());
        let w = 1.0 - smooth((s - PATCH) / (REACH - PATCH));
        let (d, pos) = on_sphere(s - pull * w, 0.0);
        let phi = t.asin() * lip * (1.0 - smooth((s - PATCH) / (1.6 * LIP)));
        Spot { pos, out: (d * phi.cos() - e * phi.sin()).unit() }
    }

    /// จุดกลางของถุงที่ปิดแล้ว
    #[must_use]
    pub fn vesicle_center(&self, pit: Pit) -> Vec3 {
        let depth = VESICLE * pit.close.clamp(0.0, 1.0) + pit.sink.max(0.0);
        self.gate * (shape(self.gate) - depth)
    }

    /// ทิศของหัวไขมันทุกหัว ชุดแรกคือหัวที่ขยับตามหลุม ชุดหลังอยู่นิ่ง
    #[must_use]
    pub fn heads(&self, n: usize) -> (Vec<Vec3>, Vec<Vec3>) {
        (0..n).map(|i| fibonacci(i, n)).partition(|d| self.reach_of(*d) < REACH)
    }

    /// แผ่นรองใต้หัวไขมัน ปิดทึบไม่ให้เห็นข้างใน ห่างเข้าไปจากผิว `inset`
    #[must_use]
    pub fn sheet(&self, pit: Pit, inset: f32) -> Mesh {
        let far = std::f32::consts::PI * RADIUS;
        let mut m = Mesh::grid(SPOKES, RINGS, 1.0, |u, v| {
            // วงถี่ตรงหลุม ห่างขึ้นเมื่อไกลออกไป
            let s = if v < 0.6 { v / 0.6 * 5.4 } else { 5.4 + (far - 5.4) * ((v - 0.6) / 0.4) };
            let a = u * std::f32::consts::TAU;
            let e = self.axis_u * a.cos() + self.axis_v * a.sin();
            let spot = self.place_polar(s, e, pit);
            (spot.pos - spot.out * inset, [u * 24.0, s * 0.4])
        });
        m.normal = normals(&m.pos, &m.index);
        weld_seam(&mut m.normal, SPOKES);
        m
    }
}

#[cfg(test)]
#[path = "membrane_tests.rs"]
mod tests;

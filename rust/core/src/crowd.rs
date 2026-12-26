//! ความแน่นของเซลล์ โปรยเครื่องกับโมเลกุลทีละช่องรอบยาน ช่องเดิมได้ของเดิมทุกครั้ง
//!
//! แบ่งสามเขต ในไซโทซอล นอกเซลล์ และในนิวเคลียส แต่ละเขตมีสัดส่วนของตัวเอง

use crate::noise::Rng;
use crate::submarine::Solid;
use crate::vec3::{Vec3, v3};

/// ระยะที่เว้นจากผิวออร์แกเนลล์ เมตร
pub const MARGIN: f32 = 0.5;
/// ระยะที่เว้นจากเยื่อหุ้มเซลล์ เมตร
pub const SKIN: f32 = 1.4;

/// เครื่องลอยหนึ่งตัว
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Drifter {
    /// ที่อยู่
    pub pos: Vec3,
    /// การวางตัว ควอเทอร์เนียน x y z w
    pub turn: [f32; 4],
    /// ขนาดเทียบกับต้นแบบ
    pub scale: f32,
    /// อัตราหมุน เรเดียนต่อวินาที
    pub spin: f32,
    /// ชนิด เป็นลำดับในรายการที่ต่อกันสามเขต
    pub kind: usize,
}

/// แผนที่ของทั้งโลก ใช้ตัดสินว่าจุดไหนอยู่เขตใด
#[derive(Clone, Debug, Default)]
pub struct Crowd {
    /// รัศมีเยื่อหุ้มเซลล์
    pub wall: f32,
    /// รัศมีขอบโลก
    pub edge: f32,
    /// จุดกลางนิวเคลียส
    pub nucleus: Vec3,
    /// รัศมีข้างในนิวเคลียส
    pub nucleus_r: f32,
    /// จำนวนต่อลูกบาศก์เมตรของแต่ละเขต เรียงแบบเดียวกับ `shares`
    pub density: [f32; 3],
    /// สิ่งกีดขวาง
    pub solids: Vec<Solid>,
    /// สัดส่วนของแต่ละเขต เรียง ในเซลล์ นอกเซลล์ ในนิวเคลียส
    pub shares: [Vec<f32>; 3],
}

/// ทิศวางตัวแบบสุ่มเท่ากันทุกทิศ
fn any_turn(rng: &mut Rng) -> [f32; 4] {
    let (u, a, b) = (rng.unit(), rng.range(0.0, std::f32::consts::TAU), rng.range(0.0, std::f32::consts::TAU));
    let (p, q) = ((1.0 - u).sqrt(), u.sqrt());
    [p * a.sin(), p * a.cos(), q * b.sin(), q * b.cos()]
}

fn weight(s: f32) -> f32 {
    if s.is_finite() { s.max(0.0) } else { 0.0 }
}

/// เลือกชนิดตามสัดส่วน สัดส่วนที่ติดลบหรือไม่ใช่ตัวเลขถือเป็นศูนย์ ไม่มีสัดส่วนเลยได้ `None`
#[must_use]
pub fn choose(shares: &[f32], at: f32) -> Option<usize> {
    let mut left = at * shares.iter().copied().map(weight).sum::<f32>();
    let mut last = None;
    for (i, s) in shares.iter().copied().map(weight).enumerate() {
        if s > 0.0 {
            if left < s {
                return Some(i);
            }
            left -= s;
            last = Some(i);
        }
    }
    last
}

/// เมล็ดของช่อง ช่องต่างกันได้เลขต่างกัน
#[must_use]
pub fn cell_seed(x: i32, y: i32, z: i32) -> u64 {
    let mix = |v: i32, k: u64| (i64::from(v) as u64).wrapping_mul(k);
    mix(x, 0x9E37_79B9_7F4A_7C15) ^ mix(y, 0xC2B2_AE3D_27D4_EB4F).rotate_left(21) ^ mix(z, 0x1656_67B1_9E37_79F9).rotate_left(42)
}

impl Crowd {
    /// จุดนี้อยู่เขตไหน 0 ในเซลล์ 1 นอกเซลล์ 2 ในนิวเคลียส ใกล้เยื่อหรือพ้นขอบโลกได้ `None`
    #[must_use]
    pub fn zone(&self, p: Vec3) -> Option<usize> {
        let r = p.len();
        if (r - self.wall).abs() < SKIN || r > self.edge {
            None
        } else if r > self.wall {
            Some(1)
        } else if (p - self.nucleus).len() < self.nucleus_r {
            Some(2)
        } else {
            Some(0)
        }
    }

    /// ของในช่องลูกบาศก์กว้าง `size` ที่พิกัดช่อง (x, y, z)
    #[must_use]
    pub fn cell(&self, x: i32, y: i32, z: i32, size: f32) -> Vec<Drifter> {
        let most = self.density.iter().copied().map(weight).fold(0.0, f32::max);
        if !size.is_finite() || size <= 0.0 || most <= 0.0 {
            return Vec::new();
        }
        let corner = v3(x as f32, y as f32, z as f32) * size;
        // ช่องที่พ้นขอบโลกทั้งช่องไม่ต้องคิดทีละตัว
        if (corner + v3(size, size, size) * 0.5).len() > self.edge + size {
            return Vec::new();
        }
        let mut rng = Rng::new(cell_seed(x, y, z));
        let want = most * size * size * size;
        let tries = want.max(0.0) as usize + usize::from(rng.unit() < want.fract());
        let near: Vec<&Solid> = {
            let mid = corner + v3(size, size, size) * 0.5;
            self.solids.iter().filter(|s| s.distance(mid).0 < size * 0.87 + MARGIN).collect()
        };
        let mut out = Vec::with_capacity(tries);
        for _ in 0..tries {
            let pos = corner + v3(rng.unit(), rng.unit(), rng.unit()) * size;
            let (turn, scale, spin, pick) = (any_turn(&mut rng), rng.range(0.8, 1.25), rng.range(-0.25, 0.25), rng.unit());
            let keep = rng.unit() * most;
            let Some(zone) = self.zone(pos) else { continue };
            // โปรยเท่าเขตที่แน่นที่สุด แล้วคัดออกตามความแน่นของเขตจริง
            if keep >= weight(self.density[zone]) {
                continue;
            }
            let Some(kind) = choose(&self.shares[zone], pick) else { continue };
            if near.iter().any(|s| s.distance(pos).0 < MARGIN) {
                continue;
            }
            let before: usize = self.shares[..zone].iter().map(Vec::len).sum();
            out.push(Drifter { pos, turn, scale, spin, kind: before + kind });
        }
        out
    }
}

#[cfg(test)]
#[path = "crowd_tests.rs"]
mod tests;

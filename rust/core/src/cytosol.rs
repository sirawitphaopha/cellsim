//! ของที่ลอยในไซโทซอล หมุนวนช้า ๆ อยู่ระหว่างเยื่อหุ้มกับออร์แกเนลล์

use crate::cytoskeleton::Keep;
use crate::membrane::shape;
use crate::noise::{Rng, curl};
use crate::vec3::{Vec3, v3};

/// ระยะห่างจากเยื่อหุ้มที่น้อยที่สุด
const GAP: f32 = 1.5;

/// ของที่ลอยในเซลล์
#[derive(Clone, Debug)]
pub struct Cytosol {
    motes: Vec<Vec3>,
    keep: Keep,
    time: f32,
}

impl Cytosol {
    /// วาง `n` ชิ้นในที่ว่างรอบ `keep`
    #[must_use]
    pub fn new(n: usize, keep: Keep, seed: u64) -> Self {
        let mut rng = Rng::new(seed);
        let motes = (0..n)
            .map(|_| {
                let d = rng.dir();
                settle(d * (shape(d) - GAP) * rng.range(0.1, 1.0).cbrt(), &keep)
            })
            .collect();
        Self { motes, keep, time: 0.0 }
    }

    /// ตำแหน่งทุกชิ้น
    #[must_use]
    pub fn motes(&self) -> &[Vec3] {
        &self.motes
    }

    /// เดินเวลาไป `dt` วินาที
    pub fn step(&mut self, dt: f32) {
        let dt = if dt.is_finite() { dt.clamp(0.0, 0.05) } else { 0.0 };
        self.time += dt;
        for p in &mut self.motes {
            let vel = curl(*p * 0.3 + v3(self.time * 0.05, 0.0, 0.0)) * 0.42;
            *p = settle(*p + vel * dt, &self.keep);
        }
    }
}

/// ดันออกจากออร์แกเนลล์ แล้วดันกลับเข้ามาถ้าเลยเยื่อหุ้ม
fn settle(p: Vec3, keep: &Keep) -> Vec3 {
    let p = keep.push_out(p);
    let d = p.unit();
    let edge = shape(d) - GAP;
    if p.len() > edge { d * edge } else { p }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::cytoskeleton::Beam;

    #[test]
    fn motes_stay_between_organelle_and_membrane() {
        let core = Beam { a: v3(-2.5, 0.0, 0.0), b: v3(2.5, 0.0, 0.0) };
        let mut c = Cytosol::new(200, Keep { core, radius: 2.3 }, 5);
        for _ in 0..1500 {
            c.step(0.04);
        }
        for p in c.motes() {
            assert!(p.len() <= shape(p.unit()) - GAP + 1e-3, "ของในเซลล์หลุดออกนอกเยื่อหุ้ม");
            let x = p.x.clamp(-2.5, 2.5);
            assert!((*p - v3(x, 0.0, 0.0)).len() > 2.29, "ของในเซลล์ทะลุออร์แกเนลล์");
        }
    }
}

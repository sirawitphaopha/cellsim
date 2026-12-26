//! โครงร่างของเซลล์ เสาไมโครทิวบูล ตาข่ายแอกทินใต้เยื่อหุ้ม และเส้นใยขนาดกลาง

use crate::membrane::shape;
use crate::noise::{Rng, curl};
use crate::vec3::{Vec3, fibonacci};

/// เส้นใยขนาดกลางอยู่ลึกจากหัวไขมันชั้นนอกเท่านี้ ใต้ตาข่ายแอกทิน
const ROPE_GAP: f32 = 2.0;

/// ท่อนตรงหนึ่งท่อน
#[derive(Clone, Copy, Debug)]
pub struct Beam {
    /// ปลายหนึ่ง
    pub a: Vec3,
    /// อีกปลาย
    pub b: Vec3,
}

/// บริเวณที่ห้ามโครงผ่าน ทรงแคปซูลรอบออร์แกเนลล์
#[derive(Clone, Copy, Debug)]
pub struct Keep {
    /// แกนกลาง
    pub core: Beam,
    /// รัศมี
    pub radius: f32,
}

impl Keep {
    fn nearest(&self, p: Vec3) -> Vec3 {
        let d = self.core.b - self.core.a;
        let t = ((p - self.core.a).dot(d) / d.dot(d).max(1e-6)).clamp(0.0, 1.0);
        self.core.a + d * t
    }

    fn blocks(&self, p: Vec3) -> bool {
        (p - self.nearest(p)).len() < self.radius
    }

    /// ดันจุดที่อยู่ข้างในออกมาที่ขอบ
    #[must_use]
    pub fn push_out(&self, p: Vec3) -> Vec3 {
        let q = self.nearest(p);
        if (p - q).len() < self.radius { q + (p - q).unit() * self.radius } else { p }
    }

    fn crosses(&self, beam: Beam) -> bool {
        (0..=60).any(|i| self.blocks(beam.a + (beam.b - beam.a) * (i as f32 / 60.0)))
    }
}

/// ไมโครทิวบูลแผ่จากจุดศูนย์รวม `hub` ไปเกือบถึงเยื่อหุ้ม
#[must_use]
pub fn microtubules(n: usize, hub: Vec3, keep: Keep, seed: u64) -> Vec<Beam> {
    let mut rng = Rng::new(seed);
    let mut out = Vec::with_capacity(n);
    // ลองจำกัดรอบ ที่ว่างไม่พอก็ได้น้อยกว่าที่ขอ ไม่วนไม่จบ
    for _ in 0..n * 40 {
        if out.len() == n {
            break;
        }
        let d = rng.dir();
        let beam = Beam { a: hub, b: d * (shape(d) - 1.6) };
        if (beam.b - beam.a).len() > 4.0 && !keep.crosses(beam) {
            out.push(beam);
        }
    }
    out
}

/// ตาข่ายแอกทินแนบใต้เยื่อหุ้ม เชื่อมจุดใกล้กันเป็นสามเหลี่ยม
#[must_use]
pub fn actin(n: usize, seed: u64) -> Vec<Beam> {
    let mut rng = Rng::new(seed);
    let nodes: Vec<Vec3> = (0..n)
        .map(|i| {
            let d = (fibonacci(i, n) + rng.dir() * 0.05).unit();
            d * (shape(d) - rng.range(1.45, 1.75))
        })
        .collect();
    let mut out = Vec::new();
    for (i, a) in nodes.iter().enumerate() {
        let mut near: Vec<(f32, usize)> =
            nodes.iter().enumerate().skip(i + 1).map(|(j, b)| ((*b - *a).len(), j)).collect();
        near.sort_by(|x, y| x.0.total_cmp(&y.0));
        out.extend(near.iter().take(3).filter(|x| x.0 < 2.4).map(|x| Beam { a: *a, b: nodes[x.1] }));
    }
    out
}

/// เส้นใยขนาดกลาง เชือกโค้งแนบไปตามผนังด้านใน ไม่พาดผ่านกลางเซลล์
#[must_use]
pub fn ropes(n: usize, keep: Keep, seed: u64) -> Vec<Beam> {
    let mut rng = Rng::new(seed);
    let mut out = Vec::new();
    let mut made = 0;
    for _ in 0..n * 40 {
        if made == n {
            break;
        }
        let (a, b) = (rng.dir(), rng.dir());
        // สั้นไปเห็นเป็นท่อน อ้อมเกือบครึ่งเซลล์แล้วเส้นหักตรงกลาง
        if !(-0.5..0.6).contains(&a.dot(b)) {
            continue;
        }
        let path: Vec<Vec3> = (0..=22)
            .map(|i| {
                let t = i as f32 / 22.0;
                let d = (a + (b - a) * t).unit();
                let d = (d + curl(d * 1.6) * (0.12 * (t * std::f32::consts::PI).sin())).unit();
                d * (shape(d) - ROPE_GAP)
            })
            .collect();
        if path.iter().any(|p| keep.blocks(*p)) {
            continue;
        }
        out.extend(path.windows(2).map(|w| Beam { a: w[0], b: w[1] }));
        made += 1;
    }
    out
}

#[cfg(test)]
#[path = "cytoskeleton_tests.rs"]
mod tests;

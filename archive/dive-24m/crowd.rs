//! ความแน่นของไซโทซอล กระจายเครื่องจิ๋วเต็มเซลล์ เว้นเนื้อของออร์แกเนลล์

use crate::noise::Rng;
use crate::submarine::Solid;
use crate::vec3::Vec3;

/// ระยะที่เว้นจากผิวออร์แกเนลล์ เมตร
pub const MARGIN: f32 = 0.3;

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
    /// ชนิด เป็นลำดับในรายการสัดส่วน
    pub kind: usize,
}

/// ทิศวางตัวแบบสุ่มเท่ากันทุกทิศ
fn any_turn(rng: &mut Rng) -> [f32; 4] {
    let (u, a, b) = (rng.unit(), rng.range(0.0, std::f32::consts::TAU), rng.range(0.0, std::f32::consts::TAU));
    let (p, q) = ((1.0 - u).sqrt(), u.sqrt());
    [p * a.sin(), p * a.cos(), q * b.sin(), q * b.cos()]
}

/// เลือกชนิดตามสัดส่วน สัดส่วนที่ติดลบหรือไม่ใช่ตัวเลขถือเป็นศูนย์ ไม่มีสัดส่วนเลยได้ชนิดแรก
fn choose(shares: &[f32], total: f32, at: f32) -> usize {
    let mut left = at * total;
    for (i, s) in shares.iter().enumerate() {
        let s = if s.is_finite() { s.max(0.0) } else { 0.0 };
        if left < s {
            return i;
        }
        left -= s;
    }
    0
}

/// โปรย `tries` ครั้งในทรงกลมรัศมี `radius` ตัวที่ตกในเนื้อออร์แกเนลล์ถูกทิ้ง เมล็ดเดิมได้ผลเดิม
#[must_use]
pub fn fill(tries: usize, radius: f32, solids: &[Solid], shares: &[f32], seed: u64) -> Vec<Drifter> {
    if !radius.is_finite() || radius <= 0.0 {
        return Vec::new();
    }
    let mut rng = Rng::new(seed);
    let total: f32 = shares.iter().filter(|s| s.is_finite()).map(|s| s.max(0.0)).sum();
    let mut out = Vec::with_capacity(tries);
    for _ in 0..tries {
        let pos = rng.dir() * (radius * rng.unit().cbrt());
        let d = Drifter {
            pos,
            turn: any_turn(&mut rng),
            scale: rng.range(0.75, 1.35),
            spin: rng.range(-0.25, 0.25),
            kind: choose(shares, total, rng.unit()),
        };
        if solids.iter().all(|s| s.distance(pos).0 > MARGIN) {
            out.push(d);
        }
    }
    out
}

#[cfg(test)]
#[path = "crowd_tests.rs"]
mod tests;

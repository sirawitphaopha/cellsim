//! ความขรุขระแบบธรรมชาติ และตัวสุ่มที่ได้ผลเดิมทุกครั้งจากเมล็ดเดิม

use crate::vec3::{Vec3, v3};

/// ตัวสุ่มเล็ก (splitmix64)
#[derive(Clone, Debug)]
pub struct Rng(u64);

impl Rng {
    /// เริ่มจากเมล็ด
    #[must_use]
    pub const fn new(seed: u64) -> Self {
        Self(seed)
    }

    /// เลขสุ่ม 0 ถึงไม่เกิน 1
    pub fn unit(&mut self) -> f32 {
        self.0 = self.0.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        ((z ^ (z >> 31)) >> 40) as f32 / 16_777_216.0
    }

    /// เลขสุ่มในช่วง
    pub fn range(&mut self, a: f32, b: f32) -> f32 {
        a + (b - a) * self.unit()
    }

    /// ทิศสุ่มบนทรงกลม
    pub fn dir(&mut self) -> Vec3 {
        let y = self.range(-1.0, 1.0);
        let a = self.range(0.0, std::f32::consts::TAU);
        let r = (1.0 - y * y).max(0.0).sqrt();
        v3(r * a.cos(), y, r * a.sin())
    }
}

fn hash(x: i32, y: i32, z: i32, seed: u32) -> f32 {
    let mut h = seed
        ^ (x as u32).wrapping_mul(0x8DA6_B343)
        ^ (y as u32).wrapping_mul(0xD816_3841)
        ^ (z as u32).wrapping_mul(0xCB1A_B31F);
    h = (h ^ (h >> 13)).wrapping_mul(0x5BD1_E995);
    h ^= h >> 15;
    (h & 0xFFFF) as f32 / 32_767.5 - 1.0
}

fn fade(t: f32) -> f32 {
    t * t * t * (t * (t * 6.0 - 15.0) + 10.0)
}

fn lerp(a: f32, b: f32, t: f32) -> f32 {
    a + (b - a) * t
}

/// คลื่นสุ่มเรียบในสามมิติ ได้ค่า -1 ถึง 1
#[must_use]
pub fn noise3(p: Vec3, seed: u32) -> f32 {
    noise_tiled(p, seed, 0)
}

/// แบบเดียวกับ [`noise3`] แต่แกน x กับ y วนซ้ำทุก `wrap` ช่อง ใช้ทำลายผิวที่ต่อกันสนิท (0 คือไม่วน)
#[must_use]
pub fn noise_tiled(p: Vec3, seed: u32, wrap: i32) -> f32 {
    let (fx, fy, fz) = (p.x.floor(), p.y.floor(), p.z.floor());
    let (ix, iy, iz) = (fx as i32, fy as i32, fz as i32);
    let (u, v, w) = (fade(p.x - fx), fade(p.y - fy), fade(p.z - fz));
    let m = |a: i32| if wrap > 0 { a.rem_euclid(wrap) } else { a };
    let c = |dx: i32, dy: i32, dz: i32| {
        hash(m(ix.wrapping_add(dx)), m(iy.wrapping_add(dy)), iz.wrapping_add(dz), seed)
    };
    let row = |dy: i32, dz: i32| lerp(c(0, dy, dz), c(1, dy, dz), u);
    let plane = |dz: i32| lerp(row(0, dz), row(1, dz), v);
    lerp(plane(0), plane(1), w)
}

fn potential(p: Vec3) -> Vec3 {
    v3(noise3(p, 11), noise3(p, 23), noise3(p, 37))
}

/// กระแสหมุนวนที่ไม่มีจุดอัดแน่น ของที่ลอยตามจึงไม่กองรวมกัน
#[must_use]
pub fn curl(p: Vec3) -> Vec3 {
    const E: f32 = 0.18;
    let step = |d: Vec3| (potential(p + d) - potential(p - d)) * (0.5 / E);
    let (dx, dy, dz) = (step(v3(E, 0.0, 0.0)), step(v3(0.0, E, 0.0)), step(v3(0.0, 0.0, E)));
    v3(dy.z - dz.y, dz.x - dx.z, dx.y - dy.x)
}

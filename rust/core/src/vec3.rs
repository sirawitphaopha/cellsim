//! เวกเตอร์สามมิติ เท่าที่โลกเซลล์ใช้

use std::ops::{Add, AddAssign, Mul, Neg, Sub};

/// จุดหรือทิศในสามมิติ
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Vec3 {
    /// แกนซ้ายขวา
    pub x: f32,
    /// แกนบนล่าง
    pub y: f32,
    /// แกนใกล้ไกล
    pub z: f32,
}

/// สร้างเวกเตอร์
#[must_use]
pub const fn v3(x: f32, y: f32, z: f32) -> Vec3 {
    Vec3 { x, y, z }
}

impl Vec3 {
    /// จุดกำเนิด
    pub const ZERO: Self = v3(0.0, 0.0, 0.0);

    /// ผลคูณจุด
    #[must_use]
    pub fn dot(self, o: Self) -> f32 {
        self.x * o.x + self.y * o.y + self.z * o.z
    }

    /// ผลคูณไขว้
    #[must_use]
    pub fn cross(self, o: Self) -> Self {
        v3(
            self.y * o.z - self.z * o.y,
            self.z * o.x - self.x * o.z,
            self.x * o.y - self.y * o.x,
        )
    }

    /// ความยาว
    #[must_use]
    pub fn len(self) -> f32 {
        self.dot(self).sqrt()
    }

    /// ทำให้ยาวหนึ่งหน่วย เวกเตอร์ที่สั้นเกินหรือไม่ใช่ตัวเลขได้แกนบนแทน
    #[must_use]
    pub fn unit(self) -> Self {
        let l = self.len();
        if l.is_finite() && l > 1e-9 { self * (1.0 / l) } else { v3(0.0, 1.0, 0.0) }
    }

    /// แกนสองแกนที่ตั้งฉากกับทิศนี้และตั้งฉากกันเอง
    #[must_use]
    pub fn frame(self) -> (Self, Self) {
        let helper = if self.y.abs() < 0.9 { v3(0.0, 1.0, 0.0) } else { v3(1.0, 0.0, 0.0) };
        let u = helper.cross(self).unit();
        (u, self.cross(u))
    }
}

impl Add for Vec3 {
    type Output = Self;
    fn add(self, o: Self) -> Self {
        v3(self.x + o.x, self.y + o.y, self.z + o.z)
    }
}

impl AddAssign for Vec3 {
    fn add_assign(&mut self, o: Self) {
        *self = *self + o;
    }
}

impl Sub for Vec3 {
    type Output = Self;
    fn sub(self, o: Self) -> Self {
        v3(self.x - o.x, self.y - o.y, self.z - o.z)
    }
}

impl Mul<f32> for Vec3 {
    type Output = Self;
    fn mul(self, k: f32) -> Self {
        v3(self.x * k, self.y * k, self.z * k)
    }
}

impl Neg for Vec3 {
    type Output = Self;
    fn neg(self) -> Self {
        self * -1.0
    }
}

/// ทิศที่กระจายสม่ำเสมอบนทรงกลม ตัวที่ `i` จาก `n`
#[must_use]
pub fn fibonacci(i: usize, n: usize) -> Vec3 {
    let y = 1.0 - 2.0 * (i as f32 + 0.5) / n.max(1) as f32;
    let r = (1.0 - y * y).max(0.0).sqrt();
    // คิดมุมด้วย f64 ไม่งั้นลำดับท้าย ๆ เพี้ยนจนเรียงไม่สม่ำเสมอ
    let a = (i as f64 * 2.399_963_229_728_653) % std::f64::consts::TAU;
    v3(r * a.cos() as f32, y, r * a.sin() as f32)
}

//! เยื่อหุ้มเซลล์ของโลกขับยาน ปูไขมันสองชั้นกับโปรตีนทีละแผ่นรอบยาน แผ่นเดิมได้ของเดิมทุกครั้ง

use crate::crowd::{cell_seed, choose};
use crate::noise::Rng;
use crate::vec3::{Vec3, v3};
use std::f32::consts::{PI, TAU};

/// ความกว้างของแผ่นหนึ่งแผ่น เมตร
pub const TILE: f32 = 2.4;
/// โปรตีนต่อตารางเมตร
pub const PROTEINS: f32 = 0.26;

/// จุดหนึ่งบนเยื่อ
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Seat {
    /// ทิศออกจากจุดกลางเซลล์
    pub out: Vec3,
    /// มุมหมุนรอบทิศออก
    pub twist: f32,
    /// ชนิดโปรตีน `None` คือไขมัน
    pub kind: Option<usize>,
}

/// เยื่อหุ้มทรงกลม
#[derive(Clone, Debug, Default)]
pub struct Bilayer {
    /// รัศมี เมตร
    pub radius: f32,
    /// ระยะห่างระหว่างหัวไขมัน เมตร
    pub spacing: f32,
    /// ที่ว่างรอบโปรตีน เมตร
    pub girth: f32,
    /// จุดที่ห้ามปูไขมัน ทิศกับรัศมี เช่นปากหลุมและโคนไมโครวิลลัส
    pub holes: Vec<(Vec3, f32)>,
    /// สัดส่วนโปรตีนแต่ละชนิด
    pub shares: Vec<f32>,
}

impl Bilayer {
    fn rows(&self) -> i32 {
        ((PI * self.radius / TILE).round() as i32).max(1)
    }

    fn columns(&self, row: i32) -> i32 {
        let theta = (row as f32 + 0.5) / self.rows() as f32 * PI;
        ((TAU * self.radius * theta.sin() / TILE).round() as i32).max(3)
    }

    /// แผ่นที่อยู่ในระยะ `reach` จากจุด `eye` คืนแถวกับหลัก
    #[must_use]
    pub fn near(&self, eye: Vec3, reach: f32) -> Vec<(i32, i32)> {
        let far = eye.len();
        if !far.is_finite() || self.radius <= 0.0 || (far - self.radius).abs() > reach {
            return Vec::new();
        }
        let (rows, dir) = (self.rows(), eye.unit());
        let theta = dir.y.clamp(-1.0, 1.0).acos();
        let mid = (theta / PI * rows as f32) as i32;
        let span = (reach / TILE).ceil() as i32 + 1;
        let mut out = Vec::new();
        for row in (mid - span).max(0)..=(mid + span).min(rows - 1) {
            for col in 0..self.columns(row) {
                let gap = self.middle(row, col) * self.radius - eye;
                if gap.len() < reach + TILE * 0.71 {
                    out.push((row, col));
                }
            }
        }
        out
    }

    fn at(&self, theta: f32, phi: f32) -> Vec3 {
        v3(theta.sin() * phi.cos(), theta.cos(), theta.sin() * phi.sin())
    }

    fn middle(&self, row: i32, col: i32) -> Vec3 {
        self.at((row as f32 + 0.5) / self.rows() as f32 * PI, (col as f32 + 0.5) / self.columns(row) as f32 * TAU)
    }

    /// ทุกอย่างบนแผ่นหนึ่ง โปรตีนมาก่อนแล้วตามด้วยไขมันที่เรียงชิดแบบรังผึ้ง
    #[must_use]
    pub fn tile(&self, row: i32, col: i32) -> Vec<Seat> {
        let (rows, cols) = (self.rows(), self.columns(row));
        if self.radius <= 0.0 || self.spacing <= 1e-4 || row < 0 || row >= rows || col < 0 || col >= cols {
            return Vec::new();
        }
        let mut rng = Rng::new(cell_seed(row, col, 77));
        let (t0, dt) = (row as f32 / rows as f32 * PI, PI / rows as f32);
        let (p0, dp) = (col as f32 / cols as f32 * TAU, TAU / cols as f32);
        let mid = self.middle(row, col);
        let holes: Vec<(Vec3, f32)> = self.holes.iter().copied().filter(|(d, r)| (*d - mid).len() * self.radius < r + TILE).collect();
        let free = |p: Vec3, more: f32| holes.iter().all(|(d, r)| (*d - p).len() * self.radius > r + more);

        let mut out: Vec<Seat> = Vec::new();
        for _ in 0..(TILE * TILE * PROTEINS + rng.unit()) as usize {
            // เว้นขอบแผ่น โปรตีนของแผ่นข้างกันจึงไม่ทับกัน
            let p = self.at(t0 + dt * rng.range(0.16, 0.84), p0 + dp * rng.range(0.16, 0.84));
            let (twist, pick) = (rng.range(0.0, TAU), rng.unit());
            let apart = out.iter().all(|s| (s.out - p).len() * self.radius > self.girth * 2.2);
            if apart && free(p, self.girth) {
                out.push(Seat { out: p, twist, kind: choose(&self.shares, pick) });
            }
        }
        out.retain(|s| s.kind.is_some());
        let proteins = out.len();
        let lines = (TILE / (self.spacing * 0.866)).round().max(1.0) as i32;
        for i in 0..lines {
            let theta = t0 + dt * (i as f32 + 0.5) / lines as f32;
            let count = (dp * theta.sin() * self.radius / self.spacing).round().max(1.0) as i32;
            let shift = if (i + row * lines) % 2 == 0 { 0.25 } else { 0.75 };
            for k in 0..count {
                let (a, b) = (rng.range(-0.07, 0.07), rng.range(-0.07, 0.07));
                let p = self.at(theta + a * self.spacing / self.radius, p0 + dp * (k as f32 + shift + b) / count as f32);
                let clear = out[..proteins].iter().all(|s| (s.out - p).len() * self.radius > self.girth * 0.82);
                if clear && free(p, 0.0) {
                    out.push(Seat { out: p, twist: rng.range(0.0, TAU), kind: None });
                }
            }
        }
        out
    }
}

#[cfg(test)]
#[path = "bilayer_tests.rs"]
mod tests;

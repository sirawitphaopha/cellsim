//! ลายผิววัสดุที่ต่อกันสนิททุกด้าน

use crate::noise::noise_tiled;
use crate::vec3::v3;

/// ชนิดวัสดุ
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Finish {
    /// ปูนฉาบเนื้อละเอียด
    Plaster,
    /// คอนกรีตหล่อในแบบ เห็นรอยต่อแผ่นและรูยึดแบบ
    Formwork,
}

/// ความสว่างของผิว ภาพสี่เหลี่ยมจัตุรัสด้านละ `size` จุด
#[must_use]
pub fn surface(finish: Finish, size: usize) -> Vec<u8> {
    let n = size.max(1);
    let mut out = Vec::with_capacity(n * n);
    for y in 0..n {
        for x in 0..n {
            let (u, v) = (x as f32 / n as f32, y as f32 / n as f32);
            let mut h = 0.0;
            for (k, amp) in [(4, 0.5), (8, 0.28), (16, 0.16), (64, 0.12)] {
                let s = k as f32;
                h += amp * noise_tiled(v3(u * s, v * s, 0.5), 40 + k as u32, k);
            }
            let mut b = 0.88 + 0.12 * h;
            if finish == Finish::Formwork {
                b -= seam(u, v);
            }
            out.push((b.clamp(0.0, 1.0) * 255.0) as u8);
        }
    }
    out
}

fn seam(u: f32, v: f32) -> f32 {
    let line = |t: f32, w: f32| (1.0 - (t - t.round()).abs() / w).clamp(0.0, 1.0);
    let joint = line(u * 2.0, 0.018).max(line(v * 2.0, 0.018));
    let hole = {
        let (a, b) = ((u * 4.0).fract() - 0.5, (v * 4.0).fract() - 0.5);
        (1.0 - (a * a + b * b).sqrt() / 0.06).clamp(0.0, 1.0)
    };
    0.42 * joint + 0.5 * hole.sqrt()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn edges_meet() {
        const N: usize = 64;
        let t = surface(Finish::Plaster, N);
        for i in 0..N {
            let (l, r) = (i32::from(t[i * N]), i32::from(t[i * N + N - 1]));
            let (a, b) = (i32::from(t[i]), i32::from(t[(N - 1) * N + i]));
            assert!((l - r).abs() < 40 && (a - b).abs() < 40, "ลายไม่ต่อกันที่แถว {i}");
        }
    }
}

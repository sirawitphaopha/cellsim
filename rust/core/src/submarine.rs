//! ยานดำน้ำ แรงขับ แรงต้านน้ำ การเลี้ยว และการชนออร์แกเนลล์
//!
//! หน่วยเป็นเมตรกับวินาทีในเกม หัวเรือชี้ไปทาง +x ของตัวยาน แกน y คือด้านบน

use crate::vec3::{Vec3, v3};

/// รัศมีชนกลางลำ ครอบถังเชื้อเพลิงสองข้าง
pub const GIRTH: f32 = 2.4;
/// ยานยาว จึงชนด้วยลูกกลมสามลูกเรียงตามลำ ระยะจากจุดกลางไปทางหัว กับรัศมี
pub const HULL: [(f32, f32); 3] = [(0.0, GIRTH), (3.0, 1.6), (-4.2, 1.6)];
/// เงยหรือก้มได้มากสุด เรเดียน
pub const MAX_PITCH: f32 = 1.35;
/// ความเร็วสูงสุดเดินหน้าปกติ เมตรต่อวินาที
pub const CRUISE: f32 = 9.0;
/// ตัวคูณแรงขับตอนเร่ง
pub const BOOST: f32 = 3.4;
/// แรงต้านน้ำต่อความเร็ว ต่อวินาที
const DRAG: f32 = 1.5;
/// แรงต้านการหมุน ต่อวินาที
const TURN_DRAG: f32 = 5.0;
/// หนึ่งก้าวคำนวณห้ามยาวเกินนี้ ยานเร็วจึงไม่ทะลุของบาง
const MAX_STEP: f32 = 1.0 / 60.0;
/// เวลาที่ยอมไล่ให้ทันในหนึ่งครั้ง สลับแท็บไปนานแล้วกลับมายานต้องไม่กระโดด
const MAX_CATCH_UP: f32 = 0.25;

/// สิ่งกีดขวาง
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Solid {
    /// แคปซูลที่ถูกตัดเปิดด้านบน มีเนื้อเฉพาะส่วนที่ต่ำกว่าระนาบตัด
    Capsule {
        /// ปลายหนึ่ง
        a: Vec3,
        /// อีกปลาย
        b: Vec3,
        /// รัศมี
        r: f32,
        /// ทิศขึ้นของระนาบตัด
        up: Vec3,
        /// ระยะจากแกนถึงระนาบตัด
        cut: f32,
    },
    /// เปลือกทรงกลมที่มีเนื้อเฉพาะด้านเดียวของกรวย
    Shell {
        /// จุดกลาง
        c: Vec3,
        /// รัศมีใน
        inner: f32,
        /// รัศมีนอก
        outer: f32,
        /// ทิศของกรวย
        axis: Vec3,
        /// โคไซน์ครึ่งมุมของกรวย
        cos: f32,
        /// จริงคือกรวยเป็นช่องเปิด เท็จคือกรวยเป็นเนื้อ
        hole: bool,
    },
    /// ขอบโลก อยู่ข้างในได้อย่างเดียว
    Wall {
        /// จุดกลาง
        c: Vec3,
        /// รัศมีที่อยู่ได้
        r: f32,
    },
}

impl Solid {
    /// อ่านจากตัวเลขสิบสามตัว ชนิด จุดแรก จุดสอง รัศมีสองค่า ทิศ และค่ากำกับ ค่าที่ไม่ใช่ตัวเลขหรือชนิดที่ไม่รู้จักถูกข้าม
    #[must_use]
    pub fn parse(n: &[f32; 13]) -> Option<Self> {
        if n.iter().any(|v| !v.is_finite()) {
            return None;
        }
        let [kind, ax, ay, az, bx, by, bz, r, r2, nx, ny, nz, k] = *n;
        let (a, b, dir) = (v3(ax, ay, az), v3(bx, by, bz), v3(nx, ny, nz).unit());
        match kind as i32 {
            0 => Some(Self::Capsule { a, b, r, up: dir, cut: k }),
            1 | 2 => Some(Self::Shell { c: a, inner: r, outer: r2, axis: dir, cos: k.clamp(-1.0, 1.0), hole: kind < 1.5 }),
            3 => Some(Self::Wall { c: a, r }),
            _ => None,
        }
    }

    /// ระยะถึงผิว ติดลบคืออยู่ในเนื้อ กับทิศที่ดันออก
    #[must_use]
    pub fn distance(&self, p: Vec3) -> (f32, Vec3) {
        match *self {
            Self::Capsule { a, b, r, up, cut } => {
                let along = b - a;
                let t = ((p - a).dot(along) / along.dot(along).max(1e-6)).clamp(0.0, 1.0);
                let from = p - (a + along * t);
                let side = from.len() - r;
                let top = from.dot(up) - cut;
                if side > top { (side, from.unit()) } else { (top, up) }
            }
            Self::Shell { c, inner, outer, axis, cos, hole } => {
                let from = p - c;
                let len = from.len();
                let out = from.unit();
                let half = (outer - inner) * 0.5;
                let mid = len - (inner + half);
                let skin = mid.abs() - half;
                // ระยะตามผิวโค้งถึงขอบกรวย เป็นบวกเมื่ออยู่ฝั่งที่ไม่มีเนื้อ
                let angle = out.dot(axis).clamp(-1.0, 1.0).acos() - cos.acos();
                let rim = if hole { -angle * len } else { angle * len };
                if rim > skin {
                    let across = (axis - out * out.dot(axis)).unit();
                    (rim, if hole { across } else { -across })
                } else {
                    (skin, if mid < 0.0 { -out } else { out })
                }
            }
            Self::Wall { c, r } => {
                let from = p - c;
                (r - from.len(), -from.unit())
            }
        }
    }
}

/// คำสั่งจากคนขับ ทุกค่าอยู่ระหว่างลบหนึ่งถึงหนึ่ง
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Helm {
    /// เดินหน้าเป็นบวก ถอยเป็นลบ
    pub thrust: f32,
    /// ไถลขวาเป็นบวก
    pub strafe: f32,
    /// ลอยขึ้นเป็นบวก
    pub lift: f32,
    /// หันซ้ายเป็นบวก
    pub yaw: f32,
    /// เงยหัวเป็นบวก
    pub pitch: f32,
    /// เร่งเครื่อง
    pub boost: bool,
}

/// ค่าคำสั่งที่ใช้ได้ ค่าที่ไม่ใช่ตัวเลขถือว่าไม่ได้สั่ง
fn stick(v: f32) -> f32 {
    if v.is_finite() { v.clamp(-1.0, 1.0) } else { 0.0 }
}

/// ยานดำน้ำหนึ่งลำ
#[derive(Clone, Debug)]
pub struct Submarine {
    pos: Vec3,
    vel: Vec3,
    yaw: f32,
    pitch: f32,
    yaw_rate: f32,
    pitch_rate: f32,
    screw: f32,
    bump: f32,
    solids: Vec<Solid>,
}

impl Submarine {
    /// วางยานที่จุดเริ่ม หันหัวไปหาเป้า
    #[must_use]
    pub fn new(pos: Vec3, look: Vec3, solids: Vec<Solid>) -> Self {
        let d = (look - pos).unit();
        Self {
            pos,
            vel: Vec3::ZERO,
            yaw: (-d.z).atan2(d.x),
            pitch: d.y.clamp(-1.0, 1.0).asin().clamp(-MAX_PITCH, MAX_PITCH),
            yaw_rate: 0.0,
            pitch_rate: 0.0,
            screw: 0.0,
            bump: 0.0,
            solids,
        }
    }

    /// ตำแหน่ง
    #[must_use]
    pub fn pos(&self) -> Vec3 {
        self.pos
    }

    /// ความเร็ว เมตรต่อวินาที
    #[must_use]
    pub fn speed(&self) -> f32 {
        self.vel.len()
    }

    /// มุมหัน เงย และเอียงตัวตอนเลี้ยว
    #[must_use]
    pub fn attitude(&self) -> (f32, f32, f32) {
        (self.yaw, self.pitch, -self.yaw_rate * 0.28)
    }

    /// มุมสะสมของใบพัดหลัก
    #[must_use]
    pub fn screw(&self) -> f32 {
        self.screw
    }

    /// แรงกระแทกล่าสุด จางหายเอง
    #[must_use]
    pub fn bump(&self) -> f32 {
        self.bump
    }

    /// ทิศหัวเรือ
    #[must_use]
    pub fn forward(&self) -> Vec3 {
        let (s, c) = self.pitch.sin_cos();
        v3(c * self.yaw.cos(), s, -c * self.yaw.sin())
    }

    /// หันตามที่ลากเมาส์ เป็นเรเดียน
    pub fn turn(&mut self, yaw: f32, pitch: f32) {
        if yaw.is_finite() && pitch.is_finite() {
            self.yaw = (self.yaw + yaw) % std::f32::consts::TAU;
            self.pitch = (self.pitch + pitch).clamp(-MAX_PITCH, MAX_PITCH);
        }
    }

    /// เดินเวลาไป `dt` วินาที
    pub fn step(&mut self, dt: f32, helm: Helm) {
        if !dt.is_finite() || dt <= 0.0 {
            return;
        }
        let mut left = dt.min(MAX_CATCH_UP);
        while left > 1e-5 {
            let h = left.min(MAX_STEP);
            self.tick(h, helm);
            left -= h;
        }
    }

    fn tick(&mut self, h: f32, helm: Helm) {
        self.yaw_rate += (stick(helm.yaw) * 1.25 - self.yaw_rate) * (TURN_DRAG * h).min(1.0);
        self.pitch_rate += (stick(helm.pitch) - self.pitch_rate) * (TURN_DRAG * h).min(1.0);
        self.turn(self.yaw_rate * h, self.pitch_rate * h);

        let ahead = self.forward();
        let right = v3(self.yaw.sin(), 0.0, self.yaw.cos());
        let power = if helm.boost { BOOST } else { 1.0 };
        let push = ahead * stick(helm.thrust) + right * (stick(helm.strafe) * 0.6) + v3(0.0, stick(helm.lift) * 0.6, 0.0);
        self.vel += (push * (CRUISE * power) - self.vel) * (DRAG * h).min(1.0);
        self.pos += self.vel * h;
        self.bump *= (1.0 - 4.0 * h).max(0.0);
        self.resolve();
        // ใบพัดหมุนตามแรงที่สั่ง มีรอบเดินเบาเล็กน้อย
        let spin = 1.2 + 16.0 * stick(helm.thrust) * power.sqrt();
        self.screw = (self.screw + spin * h) % (std::f32::consts::TAU * 1000.0);
    }

    /// ดันยานออกจากเนื้อ แล้วไถลไปตามผิว ไม่เด้ง
    fn resolve(&mut self) {
        let ahead = self.forward();
        for _ in 0..4 {
            let mut clear = true;
            for (s, (along, r)) in self.solids.iter().flat_map(|s| HULL.map(|h| (s, h))) {
                let (d, out) = s.distance(self.pos + ahead * along);
                if d < r {
                    self.pos += out * (r - d);
                    let into = self.vel.dot(out);
                    if into < 0.0 {
                        self.vel += out * -into;
                        self.bump = self.bump.max(-into);
                    }
                    clear = false;
                }
            }
            if clear {
                return;
            }
        }
    }
}

#[cfg(test)]
#[path = "submarine_tests.rs"]
mod tests;

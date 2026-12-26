//! คนเดินในยาน พื้นห้อง ของที่ขวางทาง และประตูที่ต้องเปิดก่อนจึงผ่านได้
//!
//! พิกัดเป็นเมตรในตัวยาน x ชี้หัวเรือ z ชี้กราบขวา

/// รัศมีตัวคนตอนเดิน ไหล่กว้างราว 44 เซนติเมตร
pub const BODY: f32 = 0.22;
/// เดินปกติ เมตรต่อวินาที
pub const PACE: f32 = 1.35;

/// สี่เหลี่ยมบนพื้น มุมต่ำกับมุมสูง
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Rect {
    /// x ต่ำ
    pub x0: f32,
    /// z ต่ำ
    pub z0: f32,
    /// x สูง
    pub x1: f32,
    /// z สูง
    pub z1: f32,
}

impl Rect {
    /// อ่านจากตัวเลขสี่ตัว
    #[must_use]
    pub fn parse(n: &[f32; 4]) -> Option<Self> {
        let [x0, z0, x1, z1] = *n;
        (n.iter().all(|v| v.is_finite()) && x0 < x1 && z0 < z1).then_some(Self { x0, z0, x1, z1 })
    }

    /// ดันวงกลมออกจากสี่เหลี่ยมทางที่ใกล้ที่สุด
    fn push(&self, x: f32, z: f32) -> Option<(f32, f32)> {
        let (cx, cz) = (x.clamp(self.x0, self.x1), z.clamp(self.z0, self.z1));
        let (dx, dz) = (x - cx, z - cz);
        let d = dx.hypot(dz);
        if d >= BODY {
            return None;
        }
        if d > 1e-4 {
            let k = BODY / d;
            return Some((cx + dx * k, cz + dz * k));
        }
        // จุดกลางอยู่ในเนื้อ ออกทางขอบที่ใกล้สุด
        let outs = [
            (x - self.x0, (self.x0 - BODY, z)),
            (self.x1 - x, (self.x1 + BODY, z)),
            (z - self.z0, (x, self.z0 - BODY)),
            (self.z1 - z, (x, self.z1 + BODY)),
        ];
        outs.into_iter().min_by(|a, b| a.0.total_cmp(&b.0)).map(|o| o.1)
    }
}

/// คนหนึ่งคน
#[derive(Clone, Debug)]
pub struct Crew {
    x: f32,
    z: f32,
    /// พื้นที่เดินได้ทั้งหมด
    deck: Rect,
    blocks: Vec<Rect>,
    /// บานประตู ปิดอยู่คือขวาง
    doors: Vec<Rect>,
}

impl Crew {
    /// วางคนที่จุดเริ่ม
    #[must_use]
    pub fn new(x: f32, z: f32, deck: Rect, blocks: Vec<Rect>, doors: Vec<Rect>) -> Self {
        Self { x, z, deck, blocks, doors }
    }

    /// ที่อยู่บนพื้น
    #[must_use]
    pub fn at(&self) -> (f32, f32) {
        (self.x, self.z)
    }

    /// ลุกขึ้นยืนที่จุดใหม่
    pub fn stand(&mut self, x: f32, z: f32) {
        if x.is_finite() && z.is_finite() {
            (self.x, self.z) = (x, z);
        }
    }

    /// เดินตามทิศที่ส่งมา ความยาวไม่เกินหนึ่ง `open` บอกว่าประตูแต่ละบานเปิดพอให้ผ่านหรือยัง
    pub fn step(&mut self, dt: f32, dx: f32, dz: f32, open: &[bool]) {
        if ![dt, dx, dz].iter().all(|v| v.is_finite()) || dt <= 0.0 {
            return;
        }
        let len = dx.hypot(dz).max(1.0);
        let mut left = dt.min(0.25);
        while left > 1e-5 {
            // ก้าวละไม่เกินสามเซนติเมตร ทะลุบานประตูบางไม่ได้
            let h = left.min(0.02);
            left -= h;
            self.x += dx / len * PACE * h;
            self.z += dz / len * PACE * h;
            self.settle(open);
        }
    }

    fn settle(&mut self, open: &[bool]) {
        for _ in 0..4 {
            let shut = self.doors.iter().enumerate().filter(|(i, _)| !open.get(*i).copied().unwrap_or(false)).map(|(_, r)| r);
            let Some((x, z)) = self.blocks.iter().chain(shut).find_map(|r| r.push(self.x, self.z)) else {
                break;
            };
            (self.x, self.z) = (x, z);
        }
        self.x = self.x.clamp(self.deck.x0 + BODY, self.deck.x1 - BODY);
        self.z = self.z.clamp(self.deck.z0 + BODY, self.deck.z1 - BODY);
    }
}

#[cfg(test)]
#[path = "crew_tests.rs"]
mod tests;

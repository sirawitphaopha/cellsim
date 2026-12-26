//! การทำ ATP ของไมโทคอนเดรียแบบย่อสำหรับเล่น
//!
//! ต้องมีทั้งไพรูเวตและออกซิเจน ลูกโซ่ขนส่งอิเล็กตรอนถึงสูบโปรตอนออกไปเก็บไว้
//! โปรตอนไหลกลับผ่านเครื่องทำ ATP เครื่องจึงหมุน ขาดอย่างใดอย่างหนึ่งเครื่องค่อย ๆ หยุด

/// จำนวน ATP ที่ครบภารกิจ
pub const GOAL: u32 = 30;
const PORTION: f32 = 0.34;
const BURN: f32 = 0.085;
const PUMP: f32 = 0.55;
const LEAK: f32 = 0.32;
const RATE: f32 = 3.4;

/// สถานะของโรงงาน
#[derive(Clone, Copy, Debug, Default)]
pub struct Energy {
    oxygen: f32,
    fuel: f32,
    gradient: f32,
    part: f32,
    made: u32,
}

impl Energy {
    /// ออกซิเจนที่เหลือ 0 ถึง 1
    #[must_use]
    pub fn oxygen(&self) -> f32 {
        self.oxygen
    }

    /// ไพรูเวตที่เหลือ 0 ถึง 1
    #[must_use]
    pub fn fuel(&self) -> f32 {
        self.fuel
    }

    /// แรงดันโปรตอน 0 ถึง 1 ใช้เป็นความเร็วหมุนของเครื่องด้วย
    #[must_use]
    pub fn gradient(&self) -> f32 {
        self.gradient
    }

    /// จำนวน ATP ที่ทำแล้วทั้งหมด
    #[must_use]
    pub fn made(&self) -> u32 {
        self.made
    }

    /// ส่งออกซิเจนเข้าไปหนึ่งส่วน
    pub fn add_oxygen(&mut self) {
        self.oxygen = (self.oxygen + PORTION).min(1.0);
    }

    /// ส่งไพรูเวตเข้าไปหนึ่งส่วน
    pub fn add_fuel(&mut self) {
        self.fuel = (self.fuel + PORTION).min(1.0);
    }

    /// เดินเวลาไป `dt` วินาที คืนจำนวน ATP ที่เพิ่งทำได้ในช่วงนี้
    pub fn step(&mut self, dt: f32) -> u32 {
        let dt = if dt.is_finite() { dt.clamp(0.0, 0.1) } else { 0.0 };
        if self.oxygen > 0.0 && self.fuel > 0.0 {
            self.oxygen = (self.oxygen - BURN * dt).max(0.0);
            self.fuel = (self.fuel - BURN * dt).max(0.0);
            self.gradient += PUMP * dt * (1.0 - self.gradient);
        }
        self.gradient = (self.gradient - LEAK * dt * self.gradient * self.gradient).clamp(0.0, 1.0);
        if self.oxygen <= 0.0 || self.fuel <= 0.0 {
            self.gradient = (self.gradient - 0.16 * dt).max(0.0);
        }
        self.part += RATE * self.gradient * dt;
        let whole = self.part.floor();
        self.part -= whole;
        self.made = self.made.saturating_add(whole as u32);
        whole as u32
    }
}

#[cfg(test)]
#[path = "energy_tests.rs"]
mod tests;

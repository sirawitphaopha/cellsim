//! ระบบในยานดำน้ำ เครื่องยนต์ เชื้อเพลิง ไฟฟ้า อากาศ อับเฉา และห้องปรับแรงดัน
//!
//! ปุ่ม คันโยก และวาล์วทุกตัวเป็นช่องหนึ่งใน [`Control`] หน้าปัดทุกตัวเป็นช่องหนึ่งใน [`Gauge`]
//! ไม่มีทางแพ้ เชื้อเพลิงหมดยังเดินด้วยไฟฟ้า ไฟฟ้าหมดยังหมุนมือไปได้ช้า ๆ

/// ของที่คนในยานกด โยก หรือหมุนได้ ลำดับต้องตรงกับ `src/ship/controls.ts`
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[repr(usize)]
pub enum Control {
    /// ไฟหน้า
    HeadLamp,
    /// ไฟเพดานห้องโดยสาร
    CabinLight,
    /// ไฟแดงสำหรับเดินเรือตอนมืด
    RedLight,
    /// ไฟอ่านแผนที่แถวหลัง
    ReadingLamp,
    /// จอโซนาร์
    Sonar,
    /// ปั๊มน้ำอับเฉา
    BallastPump,
    /// ปรับแรงดันห้องออกน้ำอัตโนมัติ เปิดคือเติมน้ำ ปิดคือระบายน้ำ
    Equalize,
    /// ประตูจากห้องโดยสารไปห้องปรับแรงดัน
    InnerDoor,
    /// ประตูออกน้ำ
    OuterDoor,
    /// ประตูห้องเครื่อง
    EngineDoor,
    /// แขนกลซ้าย
    ArmLeft,
    /// แขนกลขวา
    ArmRight,
    /// แตรสัญญาณ
    Horn,
    /// เครื่องยนต์
    Engine,
    /// ปล่อยน้ำอับเฉาทั้งหมด ยานลอยขึ้น
    BlowBallast,
    /// ฉุกเฉิน
    Emergency,
    /// พัดลมฟอกอากาศ
    Fan,
    /// วาล์วออกซิเจน
    Oxygen,
    /// วาล์วเพิ่มแรงดันด้วยมือ
    RaisePressure,
    /// วาล์วลดแรงดันด้วยมือ
    LowerPressure,
    /// วาล์วถังเชื้อเพลิงซ้าย
    TankLeft,
    /// วาล์วถังเชื้อเพลิงขวา
    TankRight,
    /// ปั๊มเติมเชื้อเพลิง
    Refuel,
    /// คันเร่ง ลบหนึ่งถึงหนึ่ง
    Throttle,
    /// คันใบพัดข้าง ลบหนึ่งถึงหนึ่ง
    SideFan,
    /// คันอับเฉา ลบหนึ่งคือจม หนึ่งคือลอย
    Ballast,
    /// คันเงยหัว ลบหนึ่งถึงหนึ่ง
    Trim,
}

/// จำนวนช่องควบคุม
pub const CONTROLS: usize = Control::Trim as usize + 1;

const ALL: [Control; CONTROLS] = [
    Control::HeadLamp,
    Control::CabinLight,
    Control::RedLight,
    Control::ReadingLamp,
    Control::Sonar,
    Control::BallastPump,
    Control::Equalize,
    Control::InnerDoor,
    Control::OuterDoor,
    Control::EngineDoor,
    Control::ArmLeft,
    Control::ArmRight,
    Control::Horn,
    Control::Engine,
    Control::BlowBallast,
    Control::Emergency,
    Control::Fan,
    Control::Oxygen,
    Control::RaisePressure,
    Control::LowerPressure,
    Control::TankLeft,
    Control::TankRight,
    Control::Refuel,
    Control::Throttle,
    Control::SideFan,
    Control::Ballast,
    Control::Trim,
];

impl Control {
    /// หาจากลำดับ
    #[must_use]
    pub fn from_index(i: usize) -> Option<Self> {
        ALL.get(i).copied()
    }

    /// เป็นคันโยกที่ตั้งค่าต่อเนื่องได้
    #[must_use]
    pub fn is_lever(self) -> bool {
        matches!(self, Self::Throttle | Self::SideFan | Self::Ballast | Self::Trim)
    }
}

/// ค่าที่หน้าปัดแสดง ลำดับต้องตรงกับ `src/ship/controls.ts`
#[derive(Clone, Copy, Debug, Default, PartialEq)]
#[repr(C)]
pub struct Gauge {
    /// ความลึก เมตร
    pub depth: f32,
    /// ความเร็ว เมตรต่อวินาที
    pub speed: f32,
    /// ทิศหัวเรือ องศา
    pub heading: f32,
    /// มุมเงย องศา
    pub pitch: f32,
    /// อุณหภูมิน้ำ องศาเซลเซียส
    pub water_temp: f32,
    /// แรงดันน้ำข้างนอก บรรยากาศ
    pub outside: f32,
    /// แรงดันในห้องโดยสาร บรรยากาศ
    pub cabin: f32,
    /// แรงดันในห้องปรับแรงดัน บรรยากาศ
    pub lock: f32,
    /// ระดับน้ำในห้องปรับแรงดัน ร้อยละ
    pub lock_water: f32,
    /// ออกซิเจนในอากาศ ร้อยละ
    pub oxygen: f32,
    /// คาร์บอนไดออกไซด์ในอากาศ ร้อยละ
    pub carbon: f32,
    /// เชื้อเพลิงถังซ้าย ร้อยละ
    pub fuel_left: f32,
    /// เชื้อเพลิงถังขวา ร้อยละ
    pub fuel_right: f32,
    /// แบตเตอรี่ ร้อยละ
    pub battery: f32,
    /// รอบเครื่องยนต์ ต่อนาที
    pub rpm: f32,
    /// อุณหภูมิน้ำมันเครื่อง องศาเซลเซียส
    pub oil: f32,
    /// น้ำในถังอับเฉา ร้อยละ
    pub ballast: f32,
    /// ประตูในเปิดแค่ไหน 0 ถึง 1
    pub inner_door: f32,
    /// ประตูออกน้ำเปิดแค่ไหน
    pub outer_door: f32,
    /// ประตูห้องเครื่องเปิดแค่ไหน
    pub engine_door: f32,
    /// แขนกลซ้ายยื่นแค่ไหน
    pub arm_left: f32,
    /// แขนกลขวายื่นแค่ไหน
    pub arm_right: f32,
    /// มุมสะสมของเพลาเครื่อง เรเดียน
    pub crank: f32,
}

/// เหตุผลที่ระบบไม่ยอมทำตามคำสั่ง ลำดับต้องตรงกับ `src/ship/controls.ts`
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[repr(u8)]
pub enum Refusal {
    /// ประตูในยังเปิดอยู่
    CloseInner = 1,
    /// ประตูออกน้ำยังเปิดอยู่
    CloseOuter,
    /// แรงดันสองข้างประตูไม่เท่ากัน
    Unequal,
    /// ยังมีน้ำในห้อง
    Flooded,
    /// คนในห้องยังไม่สวมชุดดำน้ำ
    NoSuit,
    /// ไม่มีเชื้อเพลิงไหลเข้าเครื่อง
    NoFuel,
    /// ต้องดับเครื่องก่อนเติมเชื้อเพลิง
    EngineHot,
    /// ไฟฟ้าหมด
    NoPower,
}

/// สิ่งที่ระบบต้องรู้จากตัวยานในจังหวะนี้
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Around {
    /// ความลึก เมตร
    pub depth: f32,
    /// ความเร็ว เมตรต่อวินาที
    pub speed: f32,
    /// มุมหัน เรเดียน
    pub yaw: f32,
    /// มุมเงย เรเดียน
    pub pitch: f32,
    /// แรงขับที่คนขับสั่ง ลบหนึ่งถึงหนึ่ง
    pub thrust: f32,
    /// เร่งเครื่อง
    pub boost: bool,
    /// มีคนอยู่ในห้องปรับแรงดัน
    pub crew_in_lock: bool,
    /// คนนั้นสวมชุดดำน้ำแล้ว
    pub suited: bool,
}

/// แรงดันอากาศที่คนหายใจสบาย
const ROOM: f32 = 1.0;
const DOOR_SPEED: f32 = 0.7;

/// ระบบทั้งลำ
#[derive(Clone, Debug)]
pub struct Systems {
    set: [f32; CONTROLS],
    now: Gauge,
    refusal: Option<Refusal>,
}

impl Default for Systems {
    fn default() -> Self {
        let mut set = [0.0; CONTROLS];
        for c in [Control::HeadLamp, Control::CabinLight, Control::Sonar, Control::BallastPump, Control::Engine, Control::Fan] {
            set[c as usize] = 1.0;
        }
        for c in [Control::Oxygen, Control::TankLeft, Control::TankRight] {
            set[c as usize] = 1.0;
        }
        let now = Gauge {
            water_temp: 37.0,
            outside: ROOM,
            cabin: ROOM,
            lock: ROOM,
            oxygen: 20.9,
            carbon: 0.05,
            fuel_left: 86.0,
            fuel_right: 82.0,
            battery: 92.0,
            rpm: 520.0,
            oil: 78.0,
            ballast: 50.0,
            ..Gauge::default()
        };
        Self { set, now, refusal: None }
    }
}

/// ค่อย ๆ ขยับเข้าหาเป้าไม่เกินก้าวละ `step`
fn toward(v: f32, goal: f32, step: f32) -> f32 {
    v + (goal - v).clamp(-step, step)
}

impl Systems {
    /// ค่าของช่องควบคุมตอนนี้
    #[must_use]
    pub fn get(&self, c: Control) -> f32 {
        self.set[c as usize]
    }

    /// เปิดอยู่
    #[must_use]
    pub fn on(&self, c: Control) -> bool {
        self.get(c) > 0.5
    }

    /// ทุกช่องควบคุมตามลำดับ
    #[must_use]
    pub fn controls(&self) -> &[f32; CONTROLS] {
        &self.set
    }

    /// หน้าปัดทุกตัว
    #[must_use]
    pub fn gauge(&self) -> Gauge {
        self.now
    }

    /// เหตุผลที่คำสั่งล่าสุดไม่ผ่าน อ่านแล้วล้าง
    pub fn take_refusal(&mut self) -> Option<Refusal> {
        self.refusal.take()
    }

    fn put(&mut self, c: Control, on: bool) {
        self.set[c as usize] = f32::from(u8::from(on));
    }

    /// มีไฟฟ้าให้ใช้
    #[must_use]
    pub fn powered(&self) -> bool {
        self.now.battery > 0.5 || self.running()
    }

    /// เครื่องยนต์ติดอยู่จริง
    #[must_use]
    pub fn running(&self) -> bool {
        self.on(Control::Engine) && self.fuel_flows()
    }

    fn fuel_flows(&self) -> bool {
        (self.on(Control::TankLeft) && self.now.fuel_left > 0.0) || (self.on(Control::TankRight) && self.now.fuel_right > 0.0)
    }

    /// แรงขับที่ใช้ได้เทียบกับเต็มกำลัง เครื่องดับใช้มอเตอร์ไฟฟ้า ไฟหมดใช้มือหมุน
    #[must_use]
    pub fn drive(&self) -> f32 {
        if self.running() {
            1.0
        } else if self.now.battery > 0.5 {
            0.35
        } else {
            0.1
        }
    }

    /// แรงลอยจากถังอับเฉา ลบหนึ่งถึงหนึ่ง น้ำครึ่งถังคือลอยนิ่ง
    #[must_use]
    pub fn lift(&self) -> f32 {
        ((50.0 - self.now.ballast) / 50.0).clamp(-1.0, 1.0)
    }

    /// คนในยานตั้งค่า ปุ่มใช้ 0 หรือ 1 คันโยกใช้ลบหนึ่งถึงหนึ่ง คืนจริงเมื่อระบบยอมทำ
    pub fn command(&mut self, c: Control, value: f32, around: Around) -> bool {
        if !value.is_finite() {
            return false;
        }
        if c.is_lever() {
            self.set[c as usize] = value.clamp(-1.0, 1.0);
            return true;
        }
        let on = value > 0.5;
        if let Some(why) = self.refuses(c, on, around) {
            self.refusal = Some(why);
            return false;
        }
        self.put(c, on);
        match c {
            Control::Equalize if on => self.put(Control::LowerPressure, false),
            Control::Equalize => self.put(Control::RaisePressure, false),
            Control::RaisePressure if on => self.put(Control::LowerPressure, false),
            Control::LowerPressure if on => self.put(Control::RaisePressure, false),
            Control::Emergency => {
                self.put(Control::BlowBallast, on);
                self.put(Control::RedLight, on);
                self.put(Control::Horn, on);
                if on {
                    self.set[Control::Throttle as usize] = 0.0;
                }
            }
            _ => {}
        }
        true
    }

    /// กฎความปลอดภัยของประตูกับแรงดัน
    fn refuses(&self, c: Control, on: bool, around: Around) -> Option<Refusal> {
        let g = &self.now;
        match c {
            Control::InnerDoor if on => {
                if g.outer_door > 0.01 || self.on(Control::OuterDoor) {
                    Some(Refusal::CloseOuter)
                } else if g.lock_water > 1.0 {
                    Some(Refusal::Flooded)
                } else if (g.lock - g.cabin).abs() > 0.15 {
                    Some(Refusal::Unequal)
                } else {
                    None
                }
            }
            Control::OuterDoor if on => {
                if g.inner_door > 0.01 || self.on(Control::InnerDoor) {
                    Some(Refusal::CloseInner)
                } else if (g.lock - g.outside).abs() > 0.3 || g.lock_water < 99.0 {
                    Some(Refusal::Unequal)
                } else {
                    None
                }
            }
            Control::Equalize | Control::RaisePressure if on => {
                if g.inner_door > 0.01 || self.on(Control::InnerDoor) {
                    Some(Refusal::CloseInner)
                } else if around.crew_in_lock && !around.suited {
                    Some(Refusal::NoSuit)
                } else {
                    None
                }
            }
            Control::Equalize if g.outer_door > 0.01 || self.on(Control::OuterDoor) => Some(Refusal::CloseOuter),
            Control::LowerPressure if on && (g.outer_door > 0.01 || self.on(Control::OuterDoor)) => Some(Refusal::CloseOuter),
            Control::Engine if on && !self.fuel_flows() => Some(Refusal::NoFuel),
            Control::Refuel if on && self.on(Control::Engine) => Some(Refusal::EngineHot),
            Control::HeadLamp | Control::CabinLight | Control::Sonar if on && !self.powered() => Some(Refusal::NoPower),
            _ => None,
        }
    }

    /// เดินเวลาไป `dt` วินาที
    pub fn step(&mut self, dt: f32, around: Around) {
        if !dt.is_finite() || dt <= 0.0 {
            return;
        }
        let dt = dt.min(0.25);
        let g = &mut self.now;
        g.depth = around.depth.max(0.0);
        g.speed = around.speed;
        g.heading = (90.0 - around.yaw.to_degrees()).rem_euclid(360.0);
        g.pitch = around.pitch.to_degrees();
        // น้ำลึกสิบเมตรกดเพิ่มหนึ่งบรรยากาศ
        g.outside = ROOM + g.depth / 10.0;
        self.engine(dt, around);
        self.electric(dt, around);
        self.air(dt);
        self.tanks(dt);
        self.chamber(dt);
        for (c, v) in [
            (Control::ArmLeft, &mut self.now.arm_left),
            (Control::ArmRight, &mut self.now.arm_right),
            (Control::InnerDoor, &mut self.now.inner_door),
            (Control::OuterDoor, &mut self.now.outer_door),
            (Control::EngineDoor, &mut self.now.engine_door),
        ] {
            *v = toward(*v, self.set[c as usize], DOOR_SPEED * dt);
        }
    }

    fn engine(&mut self, dt: f32, around: Around) {
        if self.on(Control::Engine) && !self.fuel_flows() {
            self.put(Control::Engine, false);
            self.refusal = Some(Refusal::NoFuel);
        }
        let running = self.running();
        let work = around.thrust.abs().min(1.0);
        let goal = if running { 520.0 + work * if around.boost { 1080.0 } else { 680.0 } } else { 0.0 };
        let g = &mut self.now;
        g.rpm = toward(g.rpm, goal, 620.0 * dt);
        g.crank = (g.crank + g.rpm * std::f32::consts::TAU / 60.0 * dt) % (std::f32::consts::TAU * 1000.0);
        let warm = if running { 74.0 + g.rpm * 0.018 } else { 37.0 };
        g.oil += (warm - g.oil) * (0.03 * dt).min(1.0);
        if !running {
            return;
        }
        let open = [self.on(Control::TankLeft) && self.now.fuel_left > 0.0, self.on(Control::TankRight) && self.now.fuel_right > 0.0];
        let burn = self.now.rpm / 1200.0 * 0.03 * dt / if open[0] && open[1] { 2.0 } else { 1.0 };
        if open[0] {
            self.now.fuel_left = (self.now.fuel_left - burn).max(0.0);
        }
        if open[1] {
            self.now.fuel_right = (self.now.fuel_right - burn).max(0.0);
        }
    }

    fn electric(&mut self, dt: f32, around: Around) {
        let mut load = 0.0;
        for (c, w) in [
            (Control::HeadLamp, 0.02),
            (Control::CabinLight, 0.008),
            (Control::RedLight, 0.003),
            (Control::ReadingLamp, 0.002),
            (Control::Sonar, 0.008),
            (Control::BallastPump, 0.004),
            (Control::Fan, 0.006),
        ] {
            load += w * self.get(c);
        }
        if self.running() {
            load -= 0.25;
        } else {
            load += 0.09 * around.thrust.abs().min(1.0);
        }
        self.now.battery = (self.now.battery - load * dt).clamp(0.0, 100.0);
        if !self.powered() {
            for c in [Control::HeadLamp, Control::CabinLight, Control::RedLight, Control::ReadingLamp, Control::Sonar, Control::BallastPump, Control::Fan] {
                self.put(c, false);
            }
        }
        if self.on(Control::Refuel) {
            let g = &mut self.now;
            g.fuel_left = (g.fuel_left + 4.0 * dt).min(100.0);
            g.fuel_right = (g.fuel_right + 4.0 * dt).min(100.0);
            if g.fuel_left >= 100.0 && g.fuel_right >= 100.0 {
                self.put(Control::Refuel, false);
            }
        }
    }

    /// อากาศในห้องโดยสาร เสียช้า ๆ เมื่อปิดออกซิเจนหรือพัดลม แต่ไม่ต่ำจนอันตราย
    fn air(&mut self, dt: f32) {
        let (valve, fan) = (self.on(Control::Oxygen), self.on(Control::Fan));
        let g = &mut self.now;
        g.oxygen = toward(g.oxygen, if valve { 20.9 } else { 17.0 }, if valve { 0.12 } else { 0.01 } * dt);
        g.carbon = toward(g.carbon, if fan { 0.05 } else { 2.0 }, if fan { 0.05 } else { 0.006 } * dt);
    }

    fn tanks(&mut self, dt: f32) {
        if self.on(Control::BlowBallast) {
            self.now.ballast = toward(self.now.ballast, 0.0, 18.0 * dt);
        } else if self.on(Control::BallastPump) {
            let goal = 50.0 - 50.0 * self.get(Control::Ballast);
            self.now.ballast = toward(self.now.ballast, goal, 12.0 * dt);
        }
    }

    /// ห้องปรับแรงดัน น้ำกับแรงดันไปด้วยกัน
    fn chamber(&mut self, dt: f32) {
        let (fill, raise, lower) = (self.on(Control::Equalize), self.on(Control::RaisePressure), self.on(Control::LowerPressure));
        let g = &mut self.now;
        if g.outer_door > 0.01 {
            g.lock = g.outside;
            g.lock_water = 100.0;
            return;
        }
        if g.inner_door > 0.01 {
            g.lock = g.cabin;
            g.lock_water = 0.0;
            return;
        }
        let up = fill || raise;
        let goal = if up {
            g.outside
        } else if lower || !fill {
            g.cabin
        } else {
            g.lock
        };
        // ยิ่งต่างกันมากยิ่งไหลเร็ว ใช้เวลาราวสิบวินาทีทุกความลึก
        let rate = ((goal - g.lock).abs() * 0.5).max(0.25);
        g.lock = toward(g.lock, goal, rate * dt);
        g.lock_water = toward(g.lock_water, if up { 100.0 } else { 0.0 }, 11.0 * dt);
    }
}

#[cfg(test)]
#[path = "systems_tests.rs"]
mod tests;

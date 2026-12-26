use super::*;

fn run(e: &mut Energy, seconds: f32) -> u32 {
    (0..(seconds / 0.05) as u32).map(|_| e.step(0.05)).sum()
}

#[test]
fn needs_both_oxygen_and_fuel() {
    let mut e = Energy::default();
    e.add_oxygen();
    assert_eq!(run(&mut e, 20.0), 0, "มีแต่ออกซิเจนต้องไม่ได้ ATP");
    let mut e = Energy::default();
    e.add_fuel();
    assert_eq!(run(&mut e, 20.0), 0, "มีแต่ไพรูเวตต้องไม่ได้ ATP");
    e.add_oxygen();
    assert!(run(&mut e, 4.0) > 0);
}

#[test]
fn stops_when_supplies_run_out() {
    let mut e = Energy::default();
    e.add_oxygen();
    e.add_fuel();
    run(&mut e, 30.0);
    assert!(e.gradient() < 1e-3 && e.oxygen() <= 0.0);
    assert_eq!(run(&mut e, 10.0), 0, "ของหมดแล้วยังทำ ATP ได้");
}

#[test]
fn goal_is_reachable_in_a_short_play() {
    let mut e = Energy::default();
    for _ in 0..3 {
        e.add_oxygen();
        e.add_fuel();
    }
    assert!(run(&mut e, 30.0) >= GOAL / 2, "เติมเต็มหนึ่งรอบได้น้อยเกินไป");
    assert_eq!(run(&mut e, 0.0), 0);
}

#[test]
fn mashing_buttons_and_bad_time_stay_in_range() {
    let mut e = Energy::default();
    for _ in 0..500 {
        e.add_oxygen();
        e.add_fuel();
        e.step(f32::NAN);
        e.step(-5.0);
        e.step(1e9);
        for v in [e.oxygen(), e.fuel(), e.gradient()] {
            assert!((0.0..=1.0).contains(&v));
        }
    }
}

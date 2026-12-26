use super::*;

const DEEP: Around = Around { depth: 120.0, speed: 0.0, yaw: 0.0, pitch: 0.0, thrust: 0.0, boost: false, crew_in_lock: false, suited: false };

fn run(s: &mut Systems, seconds: f32, a: Around) {
    for _ in 0..(seconds * 20.0) as u32 {
        s.step(0.05, a);
    }
}

#[test]
fn control_order_matches_its_index() {
    for i in 0..CONTROLS {
        assert_eq!(Control::from_index(i).map(|c| c as usize), Some(i));
    }
    assert_eq!(Control::from_index(CONTROLS), None);
}

#[test]
fn outer_door_opens_only_after_pressure_is_equal() {
    let mut s = Systems::default();
    run(&mut s, 0.1, DEEP);
    assert!(!s.command(Control::OuterDoor, 1.0, DEEP));
    assert_eq!(s.take_refusal(), Some(Refusal::Unequal));
    assert!(s.command(Control::Equalize, 1.0, DEEP));
    run(&mut s, 25.0, DEEP);
    assert!((s.gauge().lock - 13.0).abs() < 0.05, "{:?}", s.gauge());
    assert!(s.command(Control::OuterDoor, 1.0, DEEP));
    run(&mut s, 2.0, DEEP);
    assert!(s.gauge().outer_door > 0.99);
}

#[test]
fn both_doors_are_never_open_together() {
    let mut s = Systems::default();
    run(&mut s, 0.1, DEEP);
    assert!(s.command(Control::InnerDoor, 1.0, DEEP));
    run(&mut s, 2.0, DEEP);
    assert!(!s.command(Control::Equalize, 1.0, DEEP));
    assert_eq!(s.take_refusal(), Some(Refusal::CloseInner));
    assert!(!s.command(Control::OuterDoor, 1.0, DEEP));
    assert!(s.gauge().outer_door < 0.01);
}

#[test]
fn flooding_with_an_unsuited_person_inside_is_refused() {
    let mut s = Systems::default();
    let inside = Around { crew_in_lock: true, ..DEEP };
    assert!(!s.command(Control::Equalize, 1.0, inside));
    assert_eq!(s.take_refusal(), Some(Refusal::NoSuit));
    assert!(s.command(Control::Equalize, 1.0, Around { suited: true, ..inside }));
}

#[test]
fn engine_stops_when_both_tank_valves_close_and_the_motor_still_drives() {
    let mut s = Systems::default();
    s.command(Control::TankLeft, 0.0, DEEP);
    s.command(Control::TankRight, 0.0, DEEP);
    run(&mut s, 3.0, DEEP);
    assert!(!s.on(Control::Engine) && s.gauge().rpm < 1.0, "{:?}", s.gauge());
    assert_eq!(s.take_refusal(), Some(Refusal::NoFuel));
    assert!((s.drive() - 0.35).abs() < 1e-6);
}

#[test]
fn one_closed_valve_drains_the_other_tank_only() {
    let mut s = Systems::default();
    s.command(Control::TankLeft, 0.0, DEEP);
    let was = s.gauge();
    run(&mut s, 60.0, Around { thrust: 1.0, ..DEEP });
    assert_eq!(s.gauge().fuel_left, was.fuel_left);
    assert!(s.gauge().fuel_right < was.fuel_right);
}

#[test]
fn ballast_lever_moves_the_water_and_the_lift() {
    let mut s = Systems::default();
    assert!(s.lift().abs() < 1e-6);
    s.command(Control::Ballast, 1.0, DEEP);
    run(&mut s, 6.0, DEEP);
    assert!((s.lift() - 1.0).abs() < 1e-3);
    s.command(Control::Ballast, -9.0, DEEP);
    assert!((s.get(Control::Ballast) + 1.0).abs() < 1e-6);
}

#[test]
fn bad_numbers_are_ignored() {
    let mut s = Systems::default();
    let was = s.gauge();
    s.step(f32::NAN, DEEP);
    assert!(!s.command(Control::Throttle, f32::INFINITY, DEEP));
    assert_eq!(s.gauge(), was);
}

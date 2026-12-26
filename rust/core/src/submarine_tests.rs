use super::*;

const AHEAD: Helm = Helm { thrust: 1.0, strafe: 0.0, lift: 0.0, yaw: 0.0, pitch: 0.0, boost: false };

fn sail(s: &mut Submarine, seconds: f32, helm: Helm) {
    for _ in 0..(seconds * 60.0) as u32 {
        s.step(1.0 / 60.0, helm);
    }
}

fn open_water() -> Submarine {
    Submarine::new(Vec3::ZERO, v3(1.0, 0.0, 0.0), vec![])
}

#[test]
fn starts_facing_the_target() {
    let s = Submarine::new(v3(1.0, 2.0, 3.0), v3(4.0, 6.0, -5.0), vec![]);
    let want = v3(3.0, 4.0, -8.0).unit();
    assert!((s.forward() - want).len() < 1e-3, "{:?}", s.forward());
}

#[test]
fn settles_at_cruise_speed_and_boost_is_faster() {
    let mut s = open_water();
    sail(&mut s, 6.0, AHEAD);
    assert!((s.speed() - CRUISE).abs() < 0.05, "{}", s.speed());
    sail(&mut s, 6.0, Helm { boost: true, ..AHEAD });
    assert!((s.speed() - CRUISE * BOOST).abs() < 0.1, "{}", s.speed());
}

#[test]
fn coasts_to_a_stop_when_released() {
    let mut s = open_water();
    sail(&mut s, 3.0, AHEAD);
    sail(&mut s, 6.0, Helm::default());
    assert!(s.speed() < 0.01, "{}", s.speed());
}

#[test]
fn right_strafe_goes_to_the_right_of_the_nose() {
    let mut s = open_water();
    sail(&mut s, 1.0, Helm { strafe: 1.0, ..Helm::default() });
    // หัวชี้ +x ด้านบน +y ขวามือคือ +z
    assert!(s.pos().z > 0.5 && s.pos().x.abs() < 1e-3, "{:?}", s.pos());
}

#[test]
fn never_enters_a_sphere_even_at_full_boost() {
    let ball = Solid::Capsule { a: v3(12.0, 0.1, 0.0), b: v3(12.0, 0.1, 0.0), r: 1.2, up: v3(0.0, 1.0, 0.0), cut: 99.0 };
    let mut s = Submarine::new(Vec3::ZERO, v3(1.0, 0.0, 0.0), vec![ball]);
    for _ in 0..600 {
        s.step(0.2, Helm { boost: true, ..AHEAD });
        assert!(ball.distance(s.pos()).0 > GIRTH - 0.02, "{:?}", s.pos());
    }
}

#[test]
fn cut_open_capsule_can_be_entered_from_above_only() {
    let hull = Solid::Capsule { a: v3(-3.4, 0.0, 0.0), b: v3(3.4, 0.0, 0.0), r: 1.7, up: v3(0.0, 1.0, 0.0), cut: 0.45 };
    assert!(hull.distance(v3(0.0, 3.0, 0.0)).0 > GIRTH, "เหนือช่องเปิดต้องว่าง");
    assert!(hull.distance(v3(0.0, 0.0, 0.0)).0 < 0.0, "ในท้องเรือต้องเป็นเนื้อ");
    let (d, out) = hull.distance(v3(0.0, -2.0, 0.0));
    assert!((d - 0.3).abs() < 1e-4 && out.y < -0.99, "{d} {out:?}");
}

#[test]
fn shell_lets_the_sub_in_through_the_hole_only() {
    let shell = Solid::Shell { c: Vec3::ZERO, inner: 11.3, outer: 12.2, axis: v3(1.0, 0.0, 0.0), cos: 0.74, hole: true };
    let mut s = Submarine::new(v3(20.0, 0.0, 0.0), Vec3::ZERO, vec![shell]);
    sail(&mut s, 14.0 / CRUISE, AHEAD);
    assert!(s.pos().len() < 11.0, "เข้าทางช่องเปิดไม่ได้ {:?}", s.pos());
    let mut s = Submarine::new(v3(-20.0, 0.0, 0.0), Vec3::ZERO, vec![shell]);
    sail(&mut s, 8.0, AHEAD);
    assert!(s.pos().len() > 12.2 + GIRTH - 0.02, "ทะลุเปลือกด้านหลัง {:?}", s.pos());
}

#[test]
fn one_sided_shell_is_solid_only_inside_its_cone() {
    let sheet = Solid::Shell { c: Vec3::ZERO, inner: 13.0, outer: 17.0, axis: v3(-1.0, 0.0, 0.0), cos: 0.64, hole: false };
    assert!(sheet.distance(v3(-15.0, 0.0, 0.0)).0 < 0.0);
    assert!(sheet.distance(v3(15.0, 0.0, 0.0)).0 > 10.0);
}

#[test]
fn stays_inside_the_cell() {
    let wall = Solid::Wall { c: Vec3::ZERO, r: 32.0 };
    let mut s = Submarine::new(Vec3::ZERO, v3(1.0, 0.3, 0.2), vec![wall]);
    sail(&mut s, 30.0, Helm { boost: true, ..AHEAD });
    assert!(s.pos().len() <= 32.0 - GIRTH + 0.02, "{:?}", s.pos());
}

#[test]
fn bad_numbers_change_nothing() {
    let mut s = open_water();
    s.step(f32::NAN, AHEAD);
    s.step(-1.0, AHEAD);
    s.turn(f32::NAN, 0.0);
    assert_eq!(s.pos(), Vec3::ZERO);
    s.step(0.1, Helm { thrust: f32::NAN, yaw: f32::INFINITY, ..Helm::default() });
    assert_eq!(s.pos(), Vec3::ZERO);
    let mut n = [0.0; 13];
    n[7] = f32::NAN;
    assert_eq!(Solid::parse(&n), None);
    n[7] = 1.0;
    n[0] = 9.0;
    assert_eq!(Solid::parse(&n), None);
}

#[test]
fn long_pause_does_not_teleport() {
    let mut s = open_water();
    sail(&mut s, 3.0, AHEAD);
    let was = s.pos();
    s.step(30.0, AHEAD);
    assert!((s.pos() - was).len() < CRUISE * 0.3);
}

#[test]
fn pitch_never_flips_over() {
    let mut s = open_water();
    sail(&mut s, 10.0, Helm { pitch: 1.0, ..Helm::default() });
    assert!(s.attitude().1 <= MAX_PITCH);
    s.turn(0.0, -99.0);
    assert!(s.attitude().1 >= -MAX_PITCH);
}

#[test]
fn the_nose_touches_first_when_driving_straight_in() {
    let ball = Solid::Capsule { a: v3(20.0, 0.0, 0.0), b: v3(20.0, 0.0, 0.0), r: 2.0, up: v3(0.0, 1.0, 0.0), cut: 99.0 };
    let mut s = Submarine::new(Vec3::ZERO, v3(1.0, 0.0, 0.0), vec![ball]);
    sail(&mut s, 5.0, AHEAD);
    let (along, r) = HULL[1];
    assert!(ball.distance(s.pos() + s.forward() * along).0 > r - 0.02);
}

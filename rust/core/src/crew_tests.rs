use super::*;

const DECK: Rect = Rect { x0: -4.0, z0: -1.0, x1: 3.0, z1: 1.0 };
const DOOR: Rect = Rect { x0: -0.6, z0: -1.0, x1: -0.55, z1: 1.0 };

fn walk(c: &mut Crew, seconds: f32, dx: f32, dz: f32, open: &[bool]) {
    for _ in 0..(seconds * 30.0) as u32 {
        c.step(1.0 / 30.0, dx, dz, open);
    }
}

#[test]
fn a_shut_door_stops_the_walker_and_an_open_one_does_not() {
    let mut c = Crew::new(1.0, 0.0, DECK, vec![], vec![DOOR]);
    walk(&mut c, 4.0, -1.0, 0.0, &[false]);
    assert!((c.at().0 - (DOOR.x1 + BODY)).abs() < 1e-3, "{:?}", c.at());
    walk(&mut c, 4.0, -1.0, 0.0, &[true]);
    assert!((c.at().0 - (DECK.x0 + BODY)).abs() < 1e-3, "{:?}", c.at());
}

#[test]
fn slides_along_furniture_instead_of_sticking() {
    let seat = Rect { x0: 0.0, z0: 0.3, x1: 0.6, z1: 1.0 };
    let mut c = Crew::new(-0.5, 0.0, DECK, vec![seat], vec![]);
    walk(&mut c, 2.0, 1.0, 0.6, &[]);
    assert!(c.at().0 > 0.6, "{:?}", c.at());
}

#[test]
fn diagonal_steps_are_not_faster() {
    let mut c = Crew::new(-3.0, -0.5, DECK, vec![], vec![]);
    c.step(0.2, 1.0, 1.0, &[]);
    let (x, z) = c.at();
    assert!((x + 3.0).hypot(z + 0.5) <= PACE * 0.2 + 1e-4);
}

#[test]
fn bad_numbers_do_not_move_anyone() {
    let mut c = Crew::new(0.0, 0.0, DECK, vec![], vec![]);
    c.step(f32::NAN, 1.0, 0.0, &[]);
    c.step(0.1, f32::INFINITY, 0.0, &[]);
    c.stand(f32::NAN, 0.0);
    assert_eq!(c.at(), (0.0, 0.0));
    assert_eq!(Rect::parse(&[1.0, 0.0, 0.0, 1.0]), None);
}

use super::*;
use crate::vec3::v3;

fn gate() -> Membrane {
    Membrane::new(v3(0.3, 0.2, 1.0))
}

/// ทิศที่ห่างจากจุดพาของเข้า `s` บนผิว
fn at(m: &Membrane, s: f32) -> Vec3 {
    let a = s / RADIUS;
    m.gate * a.cos() + m.axis_u * a.sin()
}

#[test]
fn flat_membrane_sits_on_the_cell_shape() {
    let m = gate();
    for i in 0..200 {
        let d = fibonacci(i, 200);
        let p = m.place(d, Pit::default());
        assert!((p.pos.len() - shape(d)).abs() < 0.02, "จุดที่ {i} หลุดจากผิวเซลล์");
        assert!(p.out.dot(d) > 0.999, "จุดที่ {i} ไม่ได้หันออกนอกเซลล์");
    }
}

#[test]
fn closed_pit_becomes_a_round_vesicle() {
    let m = gate();
    let pit = Pit { close: 1.0, sink: 1.0 };
    let c = m.vesicle_center(pit);
    for i in 1..20 {
        let s = PATCH * i as f32 / 20.0;
        let r = (m.place(at(&m, s), pit).pos - c).len();
        assert!((r - VESICLE).abs() < 0.2, "ถุงไม่กลม ระยะ {s} ได้รัศมี {r}");
    }
}

#[test]
fn outer_face_points_into_the_vesicle() {
    let m = gate();
    let pit = Pit { close: 1.0, sink: 1.0 };
    let c = m.vesicle_center(pit);
    for i in 1..18 {
        let p = m.place(at(&m, PATCH * i as f32 / 20.0), pit);
        assert!(p.out.dot((c - p.pos).unit()) > 0.9, "ผิวด้านนอกต้องหันเข้ากลางถุง");
    }
}

#[test]
fn membrane_closes_over_the_vesicle() {
    let m = gate();
    let p = m.place(at(&m, PATCH + 0.001), Pit { close: 1.0, sink: 2.0 });
    let top = m.gate * shape(m.gate);
    assert!((p.pos - top).len() < 0.1, "เยื่อหุ้มเหลือรูเปิดหลังถุงหลุดเข้าไป");
}

#[test]
fn far_side_never_moves() {
    let m = gate();
    for s in [REACH + 0.1, 14.0, 28.0] {
        let (a, b) = (m.place(at(&m, s), Pit::default()), m.place(at(&m, s), Pit { close: 1.0, sink: 3.0 }));
        assert!((a.pos - b.pos).len() < 1e-4, "ระยะ {s} ไม่ควรขยับ");
    }
}

#[test]
fn heads_are_split_without_loss() {
    let (near, rest) = gate().heads(3000);
    assert_eq!(near.len() + rest.len(), 3000);
    assert!(near.len() > 200 && rest.len() > 2000);
}

#[test]
fn the_lip_of_the_pit_bends_smoothly() {
    let m = gate();
    for close in [0.2, 0.5, 0.8] {
        let pit = Pit { close, sink: 0.0 };
        let (a, b) = (m.place(at(&m, PATCH - 0.02), pit), m.place(at(&m, PATCH + 0.02), pit));
        assert!(a.out.dot(b.out) > 0.98, "ปากหลุมหักเป็นมุมที่ {close}");
    }
}

use super::*;

const NONE: [u32; 3] = [6, 60, 60];

#[test]
fn flow_never_pushes_into_the_cell() {
    for i in 0..300 {
        let n = crate::vec3::fibonacci(i, 300);
        let r = WALL;
        let k = 0.5 * (WALL / r).powi(3);
        let main = FLOW + (FLOW - n * (3.0 * FLOW.dot(n))) * k;
        assert!(main.dot(n).abs() < 1e-3, "กระแสหลักพุ่งเข้าผิวเซลล์ที่ทิศ {i}");
    }
}

#[test]
fn drifters_stay_outside_the_closed_cell() {
    let mut w = Water::new(&NONE, vec![], 7);
    for _ in 0..2400 {
        w.step(0.03);
        for d in w.drifters() {
            assert!(d.pos.len() >= shape(d.pos.unit()) + 0.49, "โมเลกุลทะลุเยื่อหุ้มโดยไม่มีช่อง");
        }
    }
}

#[test]
fn only_the_matching_kind_uses_a_port() {
    let out = v3(-1.0, 0.0, 0.0);
    let port = Port { pos: out * (shape(out) + 0.6), out, kind: 1 };
    let mut w = Water::new(&NONE, vec![port], 7);
    let mut passed = 0;
    for _ in 0..6000 {
        w.step(0.03);
        for d in w.drifters() {
            if d.passing.is_some() {
                assert_eq!(d.kind, 1, "ชนิดที่ไม่ตรงกับช่องผ่านเข้าไปได้");
                passed += 1;
            }
        }
    }
    assert!(passed > 0, "ไม่มีโมเลกุลผ่านช่องเลย");
}

#[test]
fn a_passing_molecule_goes_down_the_middle_of_the_hole() {
    let out = v3(-1.0, 0.0, 0.0);
    let port = Port { pos: out * (shape(out) + 0.6), out, kind: 1 };
    let mut w = Water::new(&NONE, vec![port], 7);
    let mut deepest = 0.0_f32;
    for _ in 0..6000 {
        w.step(0.03);
        for d in w.drifters().iter().filter(|d| d.passing.is_some_and(|p| p.time > LINE_UP)) {
            let along = (d.pos - port.pos).dot(out);
            let off = (d.pos - port.pos - out * along).len();
            assert!(off < 1e-3, "หลุดจากแกนรู {off}");
            if d.size > 0.95 {
                deepest = deepest.min(along);
            }
        }
    }
    assert!(deepest < -1.2, "โมเลกุลหายไปก่อนลอดพ้นช่อง ลึกแค่ {deepest}");
}

#[test]
fn hidden_tab_and_bad_time_do_not_break_the_water() {
    let mut w = Water::new(&NONE, vec![], 3);
    let before: Vec<_> = w.drifters().iter().map(|d| d.pos).collect();
    w.step(600.0);
    for (d, b) in w.drifters().iter().zip(&before) {
        assert!((d.pos - *b).len() < 1.0 || d.size == 0.0, "โมเลกุลกระโดดหลังกลับมาเปิดหน้า");
    }
    w.step(f32::NAN);
    assert!(w.drifters().iter().all(|d| d.pos.len().is_finite()));
}

#[test]
fn a_hand_can_carry_a_molecule_to_its_port_but_not_through_the_wall() {
    let out = v3(-1.0, 0.0, 0.0);
    let port = Port { pos: out * (shape(out) + 0.6), out, kind: 1 };
    let mut w = Water::new(&NONE, vec![port], 7);
    let i = NONE[0] as usize;
    w.hold(i, Vec3::ZERO);
    assert!(w.drifters()[i].pos.len() > RADIUS - 1.0, "มือลากโมเลกุลทะลุเยื่อหุ้มได้");
    w.hold(i, port.pos + v3(0.0, 0.4, 0.0));
    w.step(0.03);
    assert!((w.drifters()[i].pos - port.pos).len() < 0.5, "โมเลกุลหลุดมือทั้งที่ยังจับอยู่");
    w.release();
    let done = (0..400).find_map(|_| {
        w.step(0.03);
        w.take_delivered()
    });
    assert_eq!(done, Some(1));
    assert_eq!(w.take_delivered(), None);
    w.hold(9999, port.pos);
}

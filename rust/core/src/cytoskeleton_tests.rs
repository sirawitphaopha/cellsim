use super::*;
use crate::vec3::v3;

const KEEP: Keep = Keep { core: Beam { a: v3(-3.0, 0.0, 0.0), b: v3(3.0, 0.0, 0.0) }, radius: 2.6 };

#[test]
fn microtubules_avoid_the_organelle_and_the_membrane() {
    let beams = microtubules(24, v3(0.0, -5.0, -3.0), KEEP, 4);
    assert!(beams.len() > 12, "เหลือเสาน้อยเกินไป {}", beams.len());
    for b in beams {
        for i in 0..=200 {
            let p = b.a + (b.b - b.a) * (i as f32 / 200.0);
            assert!(!KEEP.blocks(p) || i % 200 == 0 || (p - b.a).len() < 0.2, "เสาทะลุออร์แกเนลล์");
            assert!(p.len() < shape(p.unit()), "เสาทะลุเยื่อหุ้ม");
        }
    }
}

#[test]
fn asking_for_the_impossible_ends() {
    let wall = Keep { radius: 50.0, ..KEEP };
    assert!(microtubules(10, v3(0.0, 0.0, 0.0), wall, 1).is_empty());
    assert!(ropes(5, wall, 1).is_empty());
}

#[test]
fn actin_hugs_the_membrane_from_inside() {
    let net = actin(300, 2);
    assert!(net.len() > 600);
    for b in net {
        for p in [b.a, b.b] {
            let gap = shape(p.unit()) - p.len();
            assert!((1.3..1.9).contains(&gap), "แอกทินห่างเยื่อหุ้ม {gap}");
        }
    }
}

#[test]
fn ropes_follow_the_wall_and_never_cross_the_hall() {
    let r = ropes(16, KEEP, 8);
    assert!(r.len() > 200, "ได้เส้นใยน้อยเกินไป {}", r.len());
    for b in r {
        assert!(b.a.len() > 6.8, "เส้นใยพาดผ่านกลางโถง {}", b.a.len());
        assert!((b.b - b.a).len() < 1.6, "เส้นใยขาดเป็นช่วง");
    }
}

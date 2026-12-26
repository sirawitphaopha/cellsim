use super::*;

fn world() -> Crowd {
    Crowd {
        wall: 40.0,
        edge: 60.0,
        nucleus: v3(-10.0, 0.0, 0.0),
        nucleus_r: 12.0,
        density: [0.2, 0.2, 0.1],
        solids: vec![Solid::Capsule { a: v3(20.0, 0.0, 0.0), b: v3(20.0, 0.0, 0.0), r: 5.0, up: v3(0.0, 1.0, 0.0), cut: 99.0 }],
        shares: [vec![3.0, 0.0, 1.0], vec![1.0], vec![1.0, 1.0]],
    }
}

fn all(w: &Crowd) -> Vec<Drifter> {
    let mut out = Vec::new();
    for x in -8..8 {
        for y in -8..8 {
            for z in -8..8 {
                out.extend(w.cell(x, y, z, 8.0));
            }
        }
    }
    out
}

#[test]
fn every_kind_stays_in_its_own_zone() {
    let w = world();
    let list = all(&w);
    assert!(list.len() > 50_000, "{}", list.len());
    for d in &list {
        let (r, n) = (d.pos.len(), (d.pos - w.nucleus).len());
        match d.kind {
            0 | 2 => assert!(r < 40.0 - SKIN && n >= 12.0, "{:?}", d.pos),
            3 => assert!(r > 40.0 + SKIN && r <= 60.0, "{:?}", d.pos),
            4 | 5 => assert!(n < 12.0, "{:?}", d.pos),
            k => assert!(k < 6 && k != 1, "ชนิด {k} ไม่ควรมี"),
        }
    }
}

#[test]
fn nothing_lands_inside_an_organelle() {
    let w = world();
    assert!(all(&w).iter().all(|d| (d.pos - v3(20.0, 0.0, 0.0)).len() > 5.0 + MARGIN - 1e-3));
}

#[test]
fn fills_at_the_asked_density() {
    let w = Crowd { solids: vec![], ..world() };
    let out = all(&w).iter().filter(|d| d.kind == 3).count() as f32;
    let volume = 4.0 / 3.0 * std::f32::consts::PI * (60.0f32.powi(3) - (40.0 + SKIN).powi(3));
    assert!((out / volume - 0.2).abs() < 0.01, "{}", out / volume);
    // เขตนิวเคลียสตั้งไว้ครึ่งเดียว
    let inner = all(&w).iter().filter(|d| d.kind > 3).count() as f32 / (4.0 / 3.0 * std::f32::consts::PI * 12.0f32.powi(3));
    assert!((inner - 0.1).abs() < 0.02, "{inner}");
}

#[test]
fn same_cell_is_the_same_every_time_and_neighbours_differ() {
    let w = world();
    assert_eq!(w.cell(1, 2, 3, 8.0), w.cell(1, 2, 3, 8.0));
    let shift = |x: i32| w.cell(x, 0, 2, 8.0).first().map(|d| d.pos - v3(x as f32, 0.0, 2.0) * 8.0);
    assert_ne!(shift(0), shift(1));
}

#[test]
fn choose_follows_shares_and_skips_bad_ones() {
    assert_eq!(choose(&[1.0, 0.0, 1.0], 0.49), Some(0));
    assert_eq!(choose(&[1.0, 0.0, 1.0], 0.51), Some(2));
    assert_eq!(choose(&[f32::NAN, -3.0, 2.0], 0.0), Some(2));
    assert_eq!(choose(&[1.0, 1.0], 1.0), Some(1));
    assert_eq!(choose(&[], 0.3), None);
    assert_eq!(choose(&[0.0], 0.3), None);
}

#[test]
fn turns_are_unit_quaternions_and_bad_size_is_harmless() {
    let w = world();
    for d in w.cell(0, 0, 0, 8.0) {
        assert!((d.turn.iter().map(|v| v * v).sum::<f32>() - 1.0).abs() < 1e-4);
    }
    assert!(w.cell(0, 0, 0, f32::NAN).is_empty() && w.cell(0, 0, 0, -1.0).is_empty());
}

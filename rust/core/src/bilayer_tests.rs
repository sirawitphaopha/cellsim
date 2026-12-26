use super::*;

fn skin() -> Bilayer {
    Bilayer { radius: 140.0, spacing: 0.053, girth: 0.24, holes: vec![(v3(1.0, 0.0, 0.0), 0.8)], shares: vec![1.0, 1.0] }
}

#[test]
fn tiles_near_the_eye_cover_the_ground_around_it() {
    let s = skin();
    let eye = v3(30.0, 60.0, 122.0).unit() * 141.0;
    let seats: Vec<Vec3> = s.near(eye, 5.0).into_iter().flat_map(|(r, c)| s.tile(r, c)).map(|p| p.out * 140.0).collect();
    let (u, v) = eye.unit().frame();
    for k in 0..60 {
        let a = k as f32 * 2.4;
        let ground = (eye.unit() * 140.0 + (u * a.cos() + v * a.sin()) * (k as f32 / 60.0 * 3.5)).unit() * 140.0;
        let gap = seats.iter().map(|q| (*q - ground).len()).fold(f32::MAX, f32::min);
        // ห่างได้ไม่เกินช่องของโปรตีนหนึ่งตัว
        assert!(gap < 0.26, "รูโหว่กว้าง {gap}");
    }
}

#[test]
fn heads_keep_their_distance() {
    let s = skin();
    let (row, col) = s.near(v3(20.0, 90.0, 105.0).unit() * 140.0, 0.5)[0];
    let fats: Vec<Vec3> = s.tile(row, col).iter().filter(|p| p.kind.is_none()).map(|p| p.out * 140.0).collect();
    assert!(fats.len() > 1500, "{}", fats.len());
    for (i, a) in fats.iter().enumerate().step_by(37) {
        let near = fats.iter().enumerate().filter(|(j, _)| *j != i).map(|(_, b)| (*a - *b).len()).fold(f32::MAX, f32::min);
        assert!(near > 0.03 && near < 0.075, "{near}");
    }
}

#[test]
fn holes_and_proteins_push_the_fat_away() {
    let s = skin();
    let mut met = 0;
    for (r, c) in s.near(v3(140.0, 0.0, 0.0), 4.0) {
        let tile = s.tile(r, c);
        for p in &tile {
            assert!((p.out - v3(1.0, 0.0, 0.0)).len() * 140.0 > 0.8 - 1e-3);
        }
        for a in tile.iter().filter(|p| p.kind.is_some()) {
            met += 1;
            assert!(tile.iter().filter(|p| p.kind.is_none()).all(|b| (a.out - b.out).len() * 140.0 > 0.19));
        }
    }
    assert!(met > 3, "ไม่มีโปรตีนให้ตรวจ {met}");
}

#[test]
fn far_away_or_bad_input_gives_nothing() {
    let s = skin();
    assert!(s.near(v3(20.0, 0.0, 0.0), 5.0).is_empty());
    assert!(s.near(v3(f32::NAN, 0.0, 0.0), 5.0).is_empty());
    assert!(s.tile(-1, 0).is_empty() && s.tile(3, 9999).is_empty());
    assert!(Bilayer::default().tile(0, 0).is_empty());
}

#[test]
fn same_tile_same_fat() {
    let s = skin();
    assert_eq!(s.tile(40, 12), s.tile(40, 12));
}

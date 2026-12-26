//! ผิวสามเหลี่ยมที่ส่งไปให้หน้าจอวาด

use crate::vec3::Vec3;

/// ผิวสามเหลี่ยมหนึ่งชิ้น
#[derive(Clone, Debug, Default)]
pub struct Mesh {
    /// ตำแหน่งจุด
    pub pos: Vec<Vec3>,
    /// ทิศที่ผิวหันออก
    pub normal: Vec<Vec3>,
    /// ตำแหน่งบนลายผิว
    pub uv: Vec<[f32; 2]>,
    /// ความสว่างของจุด 0 ถึง 1 ใช้ทำเงาในร่องกับแยกสีชิ้นส่วน
    pub shade: Vec<f32>,
    /// ลำดับจุดของสามเหลี่ยม
    pub index: Vec<u32>,
}

impl Mesh {
    /// ผิวตาราง `nu` คูณ `nv` ช่อง `f` รับสัดส่วน 0 ถึง 1 สองแกน คืนตำแหน่งกับตำแหน่งบนลาย
    pub fn grid(nu: usize, nv: usize, shade: f32, f: impl Fn(f32, f32) -> (Vec3, [f32; 2])) -> Self {
        let mut m = Self::default();
        for j in 0..=nv {
            for i in 0..=nu {
                let (p, uv) = f(i as f32 / nu.max(1) as f32, j as f32 / nv.max(1) as f32);
                m.pos.push(p);
                m.uv.push(uv);
                m.shade.push(shade);
            }
        }
        m.index = grid_index(nu, nv);
        m.normal = normals(&m.pos, &m.index);
        m
    }

    /// ต่อผิวอีกชิ้นเข้ามา
    pub fn append(&mut self, o: &Self) {
        let base = self.pos.len() as u32;
        self.pos.extend_from_slice(&o.pos);
        self.normal.extend_from_slice(&o.normal);
        self.uv.extend_from_slice(&o.uv);
        self.shade.extend_from_slice(&o.shade);
        self.index.extend(o.index.iter().map(|i| i + base));
    }
}

/// ลำดับสามเหลี่ยมของผิวตาราง
#[must_use]
pub fn grid_index(nu: usize, nv: usize) -> Vec<u32> {
    let w = nu + 1;
    let mut out = Vec::with_capacity(nu * nv * 6);
    for j in 0..nv {
        for i in 0..nu {
            let a = (j * w + i) as u32;
            let (b, c) = (a + 1, a + w as u32);
            out.extend([a, c, b, b, c, c + 1]);
        }
    }
    out
}

/// ทิศผิวของทุกจุด เฉลี่ยจากสามเหลี่ยมที่ใช้จุดนั้น
#[must_use]
pub fn normals(pos: &[Vec3], index: &[u32]) -> Vec<Vec3> {
    let mut acc = vec![Vec3::ZERO; pos.len()];
    for t in index.as_chunks::<3>().0 {
        let (a, b, c) = (t[0] as usize, t[1] as usize, t[2] as usize);
        let n = (pos[b] - pos[a]).cross(pos[c] - pos[a]);
        for i in [a, b, c] {
            acc[i] += n;
        }
    }
    acc.into_iter().map(Vec3::unit).collect()
}

/// เกลี่ยทิศผิวตรงรอยต่อของตารางที่ม้วนรอบแกน `u` จนชนกัน ไม่ให้เห็นเป็นเส้น
pub fn weld_seam(normal: &mut [Vec3], nu: usize) {
    for row in normal.chunks_exact_mut(nu + 1) {
        let n = (row[0] + row[nu]).unit();
        row[0] = n;
        row[nu] = n;
    }
}

import { Group, type Material, Mesh, Object3D, Quaternion, SpotLight, Vector3 } from "three";
import type { Skin } from "./skin.ts";

export interface RigPart {
  kind: string;
  at: [number, number, number];
  axis: [number, number, number];
  /** รอบหมุนเทียบกับใบพัดหลัก */
  rate: number;
}

const UP = new Vector3(0, 1, 0);

/** ตัวยาน ใบพัดกับเฟืองหมุนตามเครื่องจริง มีโคมส่องหน้า */
export class SubModel {
  readonly root = new Group();
  private readonly tilt = new Group();
  private readonly dome: Group;
  private readonly turning: { spin: Object3D; rate: number }[] = [];
  private readonly lamp = new SpotLight("#fff0cf", 60, 22, 0.55, 0.7, 1.4);

  constructor(skins: ReadonlyMap<string, Skin>, rig: RigPart[], solid: Material, film: Material) {
    const make = (kind: string): Group => {
      const s = skins.get(kind);
      const g = new Group();
      if (s?.solid) g.add(new Mesh(s.solid, solid));
      if (s?.film) g.add(new Mesh(s.film, film));
      return g;
    };
    this.root.rotation.order = "YZX";
    this.root.add(this.tilt);
    this.dome = make("SubGlass");
    this.tilt.add(make("Sub"), this.dome);
    for (const part of rig) {
      const mount = new Object3D();
      mount.position.fromArray(part.at);
      mount.quaternion.copy(new Quaternion().setFromUnitVectors(UP, new Vector3().fromArray(part.axis)));
      const spin = make(part.kind);
      mount.add(spin);
      this.tilt.add(mount);
      this.turning.push({ spin, rate: part.rate });
    }
    this.lamp.position.set(0.7, 0.55, 0);
    this.lamp.target.position.set(8, 0, 0);
    this.tilt.add(this.lamp, this.lamp.target);
  }

  /** นั่งในยานไม่วาดกระจก สีข้างนอกจึงไม่เพี้ยน */
  set glass(on: boolean) {
    this.dome.visible = on;
  }

  set light(on: boolean) {
    this.lamp.visible = on;
  }

  pose(s: Float32Array): void {
    this.root.position.set(s[0]!, s[1]!, s[2]!);
    this.root.rotation.set(0, s[3]!, s[4]!);
    this.tilt.rotation.x = s[5]!;
    for (const { spin, rate } of this.turning) spin.rotation.y = s[6]! * rate;
  }
}

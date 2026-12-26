import {
  BackSide,
  CanvasTexture,
  Color,
  DirectionalLight,
  Fog,
  HemisphereLight,
  Mesh,
  MeshStandardMaterial,
  NeutralToneMapping,
  PMREMGenerator,
  RepeatWrapping,
  Scene,
  SphereGeometry,
  SRGBColorSpace,
  WebGLRenderer,
} from "three";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";

const WATER = "#f3dfae";

/** ลายหัวไขมันกลมเรียงชิดกันบนผนังเซลล์ */
function beads(): CanvasTexture {
  const c = document.createElement("canvas");
  const n = 8;
  const w = 32;
  c.width = n * w;
  c.height = n * w;
  const g = c.getContext("2d")!;
  g.fillStyle = "#c98f68";
  g.fillRect(0, 0, c.width, c.height);
  for (let y = -1; y <= n; y++)
    for (let x = -1; x <= n; x++) {
      const [cx, cy] = [(x + (y % 2 ? 0.5 : 0) + 0.5) * w, (y + 0.5) * w];
      const shade = g.createRadialGradient(cx - 5, cy - 6, 1, cx, cy, w * 0.52);
      shade.addColorStop(0, "#fff1df");
      shade.addColorStop(0.45, "#f2bf98");
      shade.addColorStop(1, "#d99a70");
      g.fillStyle = shade;
      g.beginPath();
      g.arc(cx, cy, w * 0.49, 0, Math.PI * 2);
      g.fill();
    }
  const t = new CanvasTexture(c);
  t.colorSpace = SRGBColorSpace;
  t.wrapS = t.wrapT = RepeatWrapping;
  t.anisotropy = 4;
  return t;
}

export class Stage {
  readonly scene = new Scene();
  readonly renderer: WebGLRenderer;
  private ratio = Math.min(window.devicePixelRatio, 1.25);

  constructor(canvas: HTMLCanvasElement, wall: number) {
    this.renderer = new WebGLRenderer({
      canvas,
      antialias: true,
      powerPreference: "high-performance",
    });
    this.renderer.toneMapping = NeutralToneMapping;
    this.renderer.setPixelRatio(this.ratio);
    this.scene.background = new Color(WATER);
    this.scene.fog = new Fog(WATER, 14, 64);
    const gen = new PMREMGenerator(this.renderer);
    this.scene.environment = gen.fromScene(new RoomEnvironment(), 0.04).texture;
    this.scene.environmentIntensity = 0.55;
    gen.dispose();
    const key = new DirectionalLight("#fff2da", 2.1);
    key.position.set(10, 30, 22);
    this.scene.add(new HemisphereLight("#fff8e6", "#c9a77c", 1.1), key);
    const map = beads();
    map.repeat.set(260, 130);
    this.scene.add(
      new Mesh(new SphereGeometry(wall, 96, 64), new MeshStandardMaterial({ map, side: BackSide, roughness: 0.6 })),
    );
  }

  resize(w: number, h: number): void {
    this.renderer.setSize(w, h, false);
  }

  /** เครื่องวาดไม่ทัน ลดความละเอียดลงหนึ่งขั้น */
  relax(): boolean {
    if (this.ratio <= 0.7) return false;
    this.ratio = Math.max(0.7, this.ratio - 0.15);
    this.renderer.setPixelRatio(this.ratio);
    return true;
  }
}

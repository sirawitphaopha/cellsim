import {
  AdditiveBlending,
  BackSide,
  type Camera,
  CanvasTexture,
  Color,
  DirectionalLight,
  Fog,
  FrontSide,
  HemisphereLight,
  Mesh,
  MeshStandardMaterial,
  NeutralToneMapping,
  PointLight,
  PMREMGenerator,
  RepeatWrapping,
  Scene,
  SphereGeometry,
  Sprite,
  SpriteMaterial,
  SRGBColorSpace,
  WebGLRenderer,
} from "three";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
import { Bloom } from "../cell/bloom.ts";
import { detail, night, vessel } from "../cell/material.ts";
import { CARPET } from "./carpet.ts";

/** น้ำในเซลล์กับพลาสมานอกเซลล์ ขุ่นเหลืองคนละเฉด */
const INSIDE = new Color("#f3dfae");
const OUTSIDE = new Color("#f0cf86");
/** ความมืดแบบอวกาศ */
const DARK = new Color("#02040c");
const STAR = new Color("#ffcf8a");
const [NOON, SAND, MOON] = [new Color("#fff8e6"), new Color("#c9a77c"), new Color("#6f93d8")];

/** รัศมีฟุ้งรอบดาว จางออกเป็นวง */
function halo(): CanvasTexture {
  const c = document.createElement("canvas");
  c.width = c.height = 256;
  const g = c.getContext("2d")!;
  const shade = g.createRadialGradient(128, 128, 0, 128, 128, 128);
  for (const [at, a] of [
    [0, 0.95],
    [0.12, 0.5],
    [0.3, 0.2],
    [0.6, 0.06],
    [1, 0],
  ] as const)
    shade.addColorStop(at, `rgba(255,255,255,${a})`);
  g.fillStyle = shade;
  g.fillRect(0, 0, 256, 256);
  return new CanvasTexture(c);
}

/** ลายหัวไขมันกลมเรียงชิดกัน ใช้กับผืนไกล */
function beads(): CanvasTexture {
  const c = document.createElement("canvas");
  const n = 8;
  const w = 32;
  c.width = n * w;
  c.height = n * w;
  const g = c.getContext("2d")!;
  g.fillStyle = "#dca473";
  g.fillRect(0, 0, c.width, c.height);
  for (let y = -1; y <= n; y++)
    for (let x = -1; x <= n; x++) {
      const [cx, cy] = [(x + (y % 2 ? 0.5 : 0) + 0.5) * w, (y + 0.5) * w];
      const shade = g.createRadialGradient(cx - 5, cy - 6, 1, cx, cy, w * 0.52);
      shade.addColorStop(0, "#fff6ea");
      shade.addColorStop(0.5, "#f7cfa8");
      shade.addColorStop(1, "#e8b07e");
      g.fillStyle = shade;
      g.beginPath();
      g.arc(cx, cy, w * 0.49, 0, Math.PI * 2);
      g.fill();
    }
  const t = new CanvasTexture(c);
  t.colorSpace = SRGBColorSpace;
  t.wrapS = t.wrapT = RepeatWrapping;
  t.anisotropy = 8;
  return t;
}

/** ผืนเยื่อระยะไกล เว้นรูรอบยานไว้ให้ไขมันตัวจริง */
function sheet(map: CanvasTexture, side: typeof BackSide | typeof FrontSide): MeshStandardMaterial {
  const m = new MeshStandardMaterial({ map, side, roughness: 0.6 });
  m.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, { uVessel: vessel, uDetail: detail, uNight: night });
    shader.vertexShader = shader.vertexShader
      .replace("#include <common>", "#include <common>\nvarying vec3 vSpot;")
      .replace("#include <begin_vertex>", "#include <begin_vertex>\nvSpot = position;");
    shader.fragmentShader = shader.fragmentShader
      .replace(
        "#include <common>",
        "#include <common>\nvarying vec3 vSpot;\nuniform vec3 uVessel;\nuniform float uDetail, uNight;",
      )
      .replace(
        "#include <map_fragment>",
        `#include <map_fragment>
        // ขอบรูแหว่งไม่เท่ากันเป็นหย่อมเล็ก รอยต่อกับไขมันตัวจริงจึงกลืนกัน
        float bit_ = fract(sin(dot(floor(vSpot * 14.0), vec3(12.9898, 78.233, 37.719))) * 43758.5453);
        if (distance(vSpot, uVessel) < ${CARPET.toFixed(2)} * uDetail * (0.6 + 0.37 * bit_)) discard;
        // ตอนมืดผืนไกลดำสนิทแบบอวกาศ เหลือสว่างเฉพาะรอบยานที่ไฟหน้าส่องถึง
        diffuseColor.rgb *= 1.0 - uNight * (0.35 + 0.63 * smoothstep(5.0, 16.0, distance(vSpot, uVessel)));`,
      );
  };
  return m;
}

export class Stage {
  readonly scene = new Scene();
  readonly renderer: WebGLRenderer;
  private readonly fog = new Fog(INSIDE, 45, 250);
  private readonly back = new Color(INSIDE);
  private readonly key = new DirectionalLight("#fff2da", 2.1);
  private readonly sky = new HemisphereLight("#fff8e6", "#c9a77c", 1.1);
  /** นิวเคลียสตอนมืด ไฟจุดเดียวที่ส่องไปทั้งเซลล์กับรัศมีฟุ้ง */
  private readonly star = new PointLight(STAR, 0, 0, 1.15);
  private readonly halo = new Sprite(
    new SpriteMaterial({ map: halo(), color: STAR, blending: AdditiveBlending, depthWrite: false, fog: false }),
  );
  private readonly bloom: Bloom;
  private dark = false;
  private ratio = Math.min(window.devicePixelRatio, 1.5);

  constructor(
    canvas: HTMLCanvasElement,
    private readonly wall: number,
    nucleus: readonly number[],
    camera: Camera,
  ) {
    this.renderer = new WebGLRenderer({ canvas, antialias: true, powerPreference: "high-performance" });
    this.renderer.toneMapping = NeutralToneMapping;
    // ตอนมืดวาดหลายรอบต่อเฟรม นับยอดรวมเอง
    this.renderer.info.autoReset = false;
    this.renderer.setPixelRatio(this.ratio);
    this.scene.background = this.back;
    this.scene.fog = this.fog;
    const gen = new PMREMGenerator(this.renderer);
    this.scene.environment = gen.fromScene(new RoomEnvironment(), 0.04).texture;
    this.scene.environmentIntensity = 0.55;
    gen.dispose();
    this.key.position.set(10, 30, 22);
    this.star.position.fromArray(nucleus);
    this.halo.position.fromArray(nucleus);
    this.halo.scale.setScalar(nucleus[3]! * 4.2);
    this.scene.add(this.sky, this.key, this.star, this.halo);
    this.bloom = new Bloom(this.renderer, this.scene, camera);
    this.shade();
    const map = beads();
    map.repeat.set(2090, 1045);
    const ball = (r: number, side: typeof BackSide | typeof FrontSide): Mesh =>
      new Mesh(new SphereGeometry(r, 256, 160), sheet(map, side));
    this.scene.add(ball(wall - 0.16, BackSide), ball(wall + 0.16, FrontSide));
  }

  /** สลับกลางวันกับความมืด ค่อย ๆ เปลี่ยนภายในหนึ่งวินาทีครึ่ง */
  set night(on: boolean) {
    this.dark = on;
  }

  /** ไฟทุกดวงตามความมืดตอนนี้ */
  private shade(): void {
    const n = night.value;
    const day = 1 - n;
    this.scene.environmentIntensity = 0.55 * day + 0.018 * n;
    this.key.intensity = 2.1 * day + 0.05 * n;
    this.sky.intensity = 1.1 * day + 0.035 * n;
    this.star.intensity = 11 * n;
    this.sky.color.lerpColors(NOON, MOON, n);
    this.sky.groundColor.lerpColors(SAND, DARK, n);
    this.halo.material.opacity = 0.95 * n;
    this.halo.visible = n > 0.01;
    this.fog.near = 45 + 15 * n;
    this.fog.far = 250 + 110 * n;
  }

  /** สีน้ำเปลี่ยนตอนผ่านเยื่อและตอนมืด */
  water(r: number, dt: number): void {
    const goal = this.dark ? 1 : 0;
    if (night.value !== goal) {
      const step = dt / 1.5;
      night.value = goal ? Math.min(1, night.value + step) : Math.max(0, night.value - step);
      this.shade();
    }
    const k = Math.min(1, Math.max(0, (r - this.wall + 2) / 4));
    this.back.lerpColors(INSIDE, OUTSIDE, k).lerp(DARK, night.value);
    this.fog.color.copy(this.back);
  }

  render(): void {
    this.renderer.info.reset();
    this.bloom.render(night.value);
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

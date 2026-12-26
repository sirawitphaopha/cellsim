import {
  BackSide,
  Color,
  DirectionalLight,
  Fog,
  HemisphereLight,
  Mesh,
  NeutralToneMapping,
  PCFShadowMap,
  PMREMGenerator,
  Scene,
  ShaderMaterial,
  SphereGeometry,
  WebGLRenderer,
} from "three";

/** เวลาของทั้งฉาก ลายแสงบนผิวใช้ร่วมกัน */
export const clock = { value: 0 };

interface Mood {
  top: string;
  low: string;
  fog: string;
  near: number;
  far: number;
  sky: string;
  ground: string;
  key: number;
}

const OUTSIDE: Mood = {
  top: "#fbedc4",
  low: "#dfc27f",
  fog: "#efdba4",
  near: 20,
  far: 50,
  sky: "#fff8e6",
  ground: "#e2d6b6",
  key: 2.2,
};
const INSIDE: Mood = {
  top: "#fffaf1",
  low: "#f3d3bd",
  fog: "#fbe9da",
  near: 5,
  far: 24,
  sky: "#fffdf8",
  ground: "#f0c9b0",
  key: 1.9,
};

function backdrop(): ShaderMaterial {
  return new ShaderMaterial({
    side: BackSide,
    depthWrite: false,
    fog: false,
    uniforms: { top: { value: new Color() }, low: { value: new Color() }, time: clock, rays: { value: 1 } },
    vertexShader: `varying vec3 d; void main(){ d = position; vec4 p = projectionMatrix * mat4(mat3(modelViewMatrix)) * vec4(position, 1.0); gl_Position = p.xyww; }`,
    fragmentShader: `
      uniform vec3 top, low; uniform float time, rays; varying vec3 d;
      void main(){
        vec3 n = normalize(d);
        vec3 c = mix(low, top, smoothstep(-0.75, 0.8, n.y));
        float a = atan(n.x, n.z);
        float beam = pow(0.5 + 0.5 * sin(a * 9.0 + time * 0.12 + sin(a * 4.0 - time * 0.07) * 1.6), 6.0);
        // ความขุ่นเป็นปื้นลอยช้า ๆ แบบพลาสมา
        float haze = sin(n.x * 3.1 + time * 0.05 + sin(n.y * 4.0)) * sin(n.y * 3.7 - time * 0.04 + n.z * 2.0);
        c *= 1.0 + haze * 0.045;
        c += rays * beam * vec3(0.05, 0.045, 0.025) * smoothstep(-0.2, 0.9, n.y);
        gl_FragColor = vec4(c, 1.0);
        #include <colorspace_fragment>
      }`,
  });
}

export class World {
  readonly scene = new Scene();
  readonly renderer: WebGLRenderer;
  private readonly back = backdrop();
  private readonly hemi = new HemisphereLight("#fff", "#ccc", 1.15);
  readonly key = new DirectionalLight("#fff3e0", 2.3);
  private ratio = Math.min(window.devicePixelRatio, 1.25);

  constructor(canvas: HTMLCanvasElement) {
    this.renderer = new WebGLRenderer({ canvas, antialias: true, powerPreference: "high-performance" });
    this.renderer.toneMapping = NeutralToneMapping;
    this.renderer.toneMappingExposure = 1.02;
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = PCFShadowMap;
    this.renderer.shadowMap.autoUpdate = false;
    this.renderer.setPixelRatio(this.ratio);
    const dome = new Mesh(new SphereGeometry(1, 32, 24), this.back);
    dome.frustumCulled = false;
    dome.renderOrder = -10;
    this.scene.add(dome, this.hemi, this.key, this.key.target);
    this.key.position.set(9, 17, 15);
    this.key.castShadow = true;
    this.key.shadow.mapSize.set(2048, 2048);
    this.key.shadow.bias = -0.0006;
    this.key.shadow.normalBias = 0.04;
    this.key.shadow.intensity = 0.55;
    const cam = this.key.shadow.camera;
    [cam.left, cam.right, cam.top, cam.bottom, cam.near, cam.far] = [-12.5, 12.5, 12.5, -12.5, 4, 40];
    this.setMood(false);
    this.scene.environment = this.reflection();
    this.scene.environmentIntensity = 0.5;
  }

  /** แสงสะท้อนอ่อนจากท้องน้ำ โลหะกับผิวมันจึงไม่ดำ */
  private reflection(): Scene["environment"] {
    const s = new Scene();
    const m = backdrop();
    m.uniforms["top"]!.value.set("#ffffff");
    m.uniforms["low"]!.value.set("#d8cdb2");
    s.add(new Mesh(new SphereGeometry(1, 32, 24), m));
    const gen = new PMREMGenerator(this.renderer);
    const t = gen.fromScene(s, 0.02).texture;
    gen.dispose();
    return t;
  }

  setMood(inside: boolean): void {
    const m = inside ? INSIDE : OUTSIDE;
    this.back.uniforms["top"]!.value.set(m.top);
    this.back.uniforms["low"]!.value.set(m.low);
    this.back.uniforms["rays"]!.value = inside ? 0.35 : 1;
    this.scene.fog = new Fog(m.fog, m.near, m.far);
    this.hemi.color.set(m.sky);
    this.hemi.groundColor.set(m.ground);
    this.key.intensity = m.key;
    this.shadows();
  }

  /** วาดเงาใหม่หนึ่งครั้ง เงาไม่ขยับเองจึงไม่ต้องวาดทุกเฟรม */
  shadows(): void {
    this.renderer.shadowMap.needsUpdate = true;
  }

  /** หมอกเริ่มหลังชิ้นที่กำลังดู ของใกล้จึงคมเสมอ ของไกลจมหายไปในหมอก */
  mist(distance: number): void {
    const fog = this.scene.fog as Fog;
    fog.near = Math.max(4, distance - 9);
    fog.far = distance + 19;
  }

  resize(w: number, h: number): void {
    this.renderer.setSize(w, h, false);
  }

  /** เครื่องวาดไม่ทัน ลดความละเอียดลงหนึ่งขั้น */
  relax(): boolean {
    if (this.ratio <= 0.75) return false;
    this.ratio = Math.max(0.75, this.ratio - 0.2);
    this.renderer.setPixelRatio(this.ratio);
    return true;
  }
}

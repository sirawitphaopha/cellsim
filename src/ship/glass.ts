import {
  type CubeCamera,
  CubeCamera as Camera6,
  CustomBlending,
  DoubleSide,
  HalfFloatType,
  LinearMipmapLinearFilter,
  Object3D,
  OneFactor,
  OneMinusSrcAlphaFactor,
  type PerspectiveCamera,
  type Scene,
  ShaderMaterial,
  Vector3,
  WebGLCubeRenderTarget,
  type WebGLRenderer,
} from "three";
import { night } from "../cell/material.ts";

/** กระจกจริง ยิ่งมองเฉียงยิ่งสะท้อนมาก ภาพที่สะท้อนถ่ายจากฉากรอบยานตอนนั้น
 *  ข้างนอกเห็นเซลล์บนผิวโดม ข้างในเห็นแสงห้องกับหน้าปัดซ้อนกับวิว */
export class Glass {
  readonly material: ShaderMaterial;
  private readonly target = new WebGLCubeRenderTarget(384, {
    type: HalfFloatType,
    generateMipmaps: true,
    minFilter: LinearMipmapLinearFilter,
  });
  private readonly six: CubeCamera = new Camera6(0.08, 260, this.target);
  private readonly sun = new Vector3(10, 30, 22).normalize();
  private face = 0;
  private wait = 0;
  private first = true;

  constructor() {
    this.material = new ShaderMaterial({
      uniforms: {
        uCube: { value: this.target.texture },
        uSun: { value: this.sun },
        uNight: night,
        uInside: { value: 0 },
      },
      vertexShader: `
        varying vec3 vAt, vN;
        void main() {
          vec4 w = modelMatrix * vec4(position, 1.0);
          vAt = w.xyz;
          vN = mat3(modelMatrix) * normal;
          gl_Position = projectionMatrix * viewMatrix * w;
        }`,
      fragmentShader: `
        varying vec3 vAt, vN;
        uniform samplerCube uCube;
        uniform vec3 uSun;
        uniform float uNight, uInside;
        void main() {
          vec3 v = normalize(cameraPosition - vAt);
          vec3 n = normalize(vN);
          if (dot(n, v) < 0.0) n = -n;
          float c = dot(n, v);
          // กระจกสองผิว ค่าสะท้อนตรงหน้าราวร้อยละแปด เฉียงมากใกล้เต็ม
          float f = 0.1 + 0.9 * pow(1.0 - c, 4.2);
          vec3 r = reflect(-v, n);
          vec3 seen = textureLod(uCube, r, mix(1.7, 0.8, uInside)).rgb;
          // ข้างในกลางวันวิวสว่างกว่าห้อง เงาห้องจึงจาง ตอนมืดเงาห้องชัดขึ้น
          float strength = mix(1.35, mix(0.32, 0.8, uNight), uInside);
          float a = clamp(f * strength, 0.0, 0.92);
          vec3 sun = vec3(1.0, 0.95, 0.82) * pow(max(dot(r, uSun), 0.0), 900.0) * 7.0 * (1.0 - uNight) * (1.0 - uInside);
          sun += vec3(1.0, 0.95, 0.82) * pow(max(dot(r, uSun), 0.0), 40.0) * 0.12 * (1.0 - uNight) * (1.0 - uInside);
          // แสงสว่างผืนใหญ่จากด้านบนสะท้อนเป็นแถบโค้งบนกระจก มีซี่คั่นเหมือนบานหน้าต่าง
          float up = r.y;
          float turn = atan(r.z, r.x);
          float band = smoothstep(0.34, 0.42, up) * (1.0 - smoothstep(0.72, 0.82, up));
          float bars = smoothstep(0.03, 0.06, abs(fract(turn * 1.2732) - 0.5) * 2.0 - 0.18);
          float low = smoothstep(-0.32, -0.27, up) * (1.0 - smoothstep(-0.2, -0.12, up)) * 0.35;
          sun += vec3(1.0, 0.98, 0.93) * (band * bars + low) * (0.24 + f) * 0.85 * (1.0 - uNight * 0.93) * (1.0 - uInside);
          // เนื้อกระจกหนาย้อมเขียวน้ำทะเลจาง ๆ ตามระยะที่แสงผ่าน
          float body = (0.03 + 0.09 * (1.0 - c)) * (1.0 - 0.7 * uNight);
          vec3 tint = vec3(0.62, 0.86, 0.8) * body;
          gl_FragColor = vec4(seen * a + tint + sun, clamp(a + body + sun.r * 0.4, 0.0, 1.0));
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }`,
      transparent: true,
      depthWrite: false,
      side: DoubleSide,
      blending: CustomBlending,
      blendSrc: OneFactor,
      blendDst: OneMinusSrcAlphaFactor,
    });
  }

  /** ถ่ายภาพรอบตัวทีละด้าน ครบหกด้านแล้ววนใหม่ `hide` คือของที่ต้องไม่ติดในภาพ */
  look(renderer: WebGLRenderer, scene: Scene, at: Vector3, inside: boolean, hide: readonly Object3D[]): void {
    const was = this.material.uniforms["uInside"]!.value as number;
    const now = inside ? 1 : 0;
    this.material.uniforms["uInside"]!.value = now;
    const all = this.first || was !== now;
    if (!all && ++this.wait % 4) return;
    this.first = false;
    this.six.position.copy(at);
    if (this.six.coordinateSystem !== renderer.coordinateSystem) {
      this.six.coordinateSystem = renderer.coordinateSystem;
      this.six.updateCoordinateSystem();
    }
    this.six.updateMatrixWorld();
    const kept = hide.map((o) => o.visible);
    for (const o of hide) o.visible = false;
    const mips = this.target.texture.generateMipmaps;
    for (let k = 0; k < (all ? 6 : 1); k++) {
      this.target.texture.generateMipmaps = mips && (all ? k === 5 : true);
      renderer.setRenderTarget(this.target, this.face);
      renderer.clear();
      renderer.render(scene, this.six.children[this.face] as PerspectiveCamera);
      this.face = (this.face + 1) % 6;
    }
    this.target.texture.generateMipmaps = mips;
    renderer.setRenderTarget(null);
    hide.forEach((o, i) => (o.visible = kept[i]!));
  }

  dispose(): void {
    this.target.dispose();
    this.material.dispose();
  }
}

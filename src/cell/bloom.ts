import { type Camera, HalfFloatType, type Scene, Vector2, type WebGLRenderer, WebGLRenderTarget } from "three";
import { EffectComposer } from "three/addons/postprocessing/EffectComposer.js";
import { OutputPass } from "three/addons/postprocessing/OutputPass.js";
import { RenderPass } from "three/addons/postprocessing/RenderPass.js";
import { UnrealBloomPass } from "three/addons/postprocessing/UnrealBloomPass.js";

/** แสงฟุ้งรอบจุดสว่าง ใช้เฉพาะตอนมืด กลางวันวาดตรง ๆ */
export class Bloom {
  private composer: EffectComposer | null = null;
  private haze: UnrealBloomPass | null = null;
  private readonly size = new Vector2();

  constructor(
    private readonly renderer: WebGLRenderer,
    private readonly scene: Scene,
    private readonly camera: Camera,
  ) {}

  private build(): EffectComposer {
    this.renderer.getDrawingBufferSize(this.size);
    const target = new WebGLRenderTarget(this.size.x, this.size.y, { type: HalfFloatType, samples: 4 });
    const c = new EffectComposer(this.renderer, target);
    c.setPixelRatio(1);
    c.setSize(this.size.x, this.size.y);
    this.haze = new UnrealBloomPass(this.size.clone().multiplyScalar(0.5), 0.8, 0.5, 0.75);
    c.addPass(new RenderPass(this.scene, this.camera));
    c.addPass(this.haze);
    c.addPass(new OutputPass());
    return c;
  }

  render(night: number): void {
    if (night < 0.02) {
      this.renderer.render(this.scene, this.camera);
      return;
    }
    this.composer ??= this.build();
    const now = this.renderer.getDrawingBufferSize(new Vector2());
    if (!now.equals(this.size)) {
      this.size.copy(now);
      this.composer.setSize(now.x, now.y);
    }
    if (this.haze) this.haze.strength = 0.62 * night;
    this.composer.render();
  }

  dispose(): void {
    this.composer?.dispose();
    this.haze?.dispose();
  }
}

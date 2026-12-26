import { DoubleSide, MeshStandardMaterial, Vector3, type WebGLProgramParametersWithUniforms } from "three";

/** เวลาของโลกขับยาน เฟืองทุกตัวกับไฟฟ้าใช้ร่วมกัน */
export const time = { value: 0 };
/** ตำแหน่งตา กับตัวคูณระยะเห็นรายละเอียด */
export const eye = { value: new Vector3() };
export const detail = { value: 1 };

/** ผิวหนึ่งชนิดใช้กับทุกชิ้น ความด้าน ความเป็นโลหะ และแสงเรืองอยู่ในข้อมูลรายจุด
 *  การหมุนคิดบนการ์ดจอทั้งหมด เฟืองย่อยมีเพลากับอัตราทดของตัวเองอยู่รายจุด ทั้งชิ้นหมุนรอบแกน y ตามค่ารายชิ้น */
function patch(shader: WebGLProgramParametersWithUniforms): void {
  Object.assign(shader.uniforms, { uTime: time, uEye: eye, uDetail: detail });
  shader.vertexShader = shader.vertexShader
    .replace(
      "#include <common>",
      `#include <common>
      attribute vec3 surf;
      attribute vec3 gear;
      varying vec3 vSurf;
      uniform float uTime;
      #ifdef USE_INSTANCING
      attribute float spin;
      // เห็นเมื่อห่างตาอยู่ในช่วงนี้ ศูนย์ทั้งคู่คือเห็นเสมอ
      attribute vec2 gate;
      uniform vec3 uEye;
      uniform float uDetail;
      #endif
      mat2 whirl(float rate) {
        float a = mod(rate * uTime, 6.2831853);
        return mat2(cos(a), -sin(a), sin(a), cos(a));
      }
      // เฟืองย่อยหมุนรอบเพลาของตัวเองก่อน แล้วทั้งชิ้นจึงหมุน
      vec2 turned(vec2 p, vec2 pivot) {
        if (gear.z != 0.0) p = whirl(gear.z) * (p - pivot) + pivot;
        #ifdef USE_INSTANCING
        if (spin != 0.0) p = whirl(spin) * p;
        #endif
        return p;
      }`,
    )
    .replace(
      "#include <beginnormal_vertex>",
      `#include <beginnormal_vertex>\nobjectNormal.xz = turned(objectNormal.xz, vec2(0.0));`,
    )
    .replace(
      "#include <begin_vertex>",
      `#include <begin_vertex>\ntransformed.xz = turned(transformed.xz, gear.xy);\nvSurf = surf;
      #ifdef USE_INSTANCING
      if (gate.y > 0.0) {
        float away = distance(instanceMatrix[3].xyz, uEye);
        if (away < gate.x * uDetail || away >= gate.y * uDetail) transformed = vec3(0.0);
      }
      #endif`,
    );
  shader.fragmentShader = shader.fragmentShader
    .replace("#include <common>", `#include <common>\nvarying vec3 vSurf;\nuniform float uTime;`)
    .replace("#include <roughnessmap_fragment>", "float roughnessFactor = vSurf.x;")
    .replace("#include <metalnessmap_fragment>", "float metalnessFactor = vSurf.y;")
    .replace(
      "#include <emissivemap_fragment>",
      `// ไฟฟ้ากะพริบเร็วไม่เท่ากันตามตำแหน่ง
      totalEmissiveRadiance += diffuseColor.rgb * vSurf.z * (0.8 + 0.2 * sin(uTime * 9.0 + vViewPosition.x * 3.0));`,
    );
}

export function solidMaterial(): MeshStandardMaterial {
  const m = new MeshStandardMaterial({ vertexColors: true, side: DoubleSide });
  m.onBeforeCompile = patch;
  m.customProgramCacheKey = () => "dive";
  return m;
}

/** เยื่อโปร่งขึงบนโครง ความโปร่งของแต่ละเยื่ออยู่ในสีรายจุด */
export function filmMaterial(): MeshStandardMaterial {
  const m = solidMaterial();
  m.transparent = true;
  m.depthWrite = false;
  return m;
}

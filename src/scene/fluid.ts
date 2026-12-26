import { MeshDepthMaterial, type Material, RGBADepthPacking, type Vector3 } from "three";
import { clock } from "./environment.ts";

/** ความแรงของการไหล 1 คือปกติ ลดลงตอนเยื่อหุ้มกำลังเว้าเป็นถุง */
export const flowing = { value: 1 };
/** จุดที่ฟอสโฟลิพิดยกตัวขึ้นให้ดู x y z และความสูง */
export const lifted = { value: { x: 0, y: 0, z: 0, w: 0 } };

const LIFT_RADIUS = 1.5;

/*
 * การไหลของเยื่อหุ้ม (fluid mosaic) เขียนสองภาษาคู่กัน การ์ดจอใช้ขยับไขมันกับตัวรับ
 * ฝั่งหน้าเว็บใช้หาว่าตัวรับกับปากช่องอยู่ตรงไหนแล้ว แก้ที่หนึ่งต้องแก้อีกที่ให้ตรงกัน
 */
const GLSL = `
  uniform float uTime, uFlow;
  vec3 drift(vec3 p) {
    vec3 n = normalize(p);
    vec3 q = n * 5.5;
    float t = uTime;
    vec3 w = vec3(
      sin(q.y * 1.7 + t * 0.62) + sin(q.z * 1.1 - t * 0.43),
      sin(q.z * 1.6 - t * 0.53) + sin(q.x * 1.2 + t * 0.47),
      sin(q.x * 1.8 + t * 0.57) + sin(q.y * 1.05 - t * 0.4));
    w -= n * dot(w, n);
    float h = sin(q.x * 1.3 + t * 0.9) * sin(q.y * 1.5 - t * 0.7 + q.z);
    return (w * 0.19 + n * h * 0.13) * uFlow;
  }`;

const PROJECT = `#ifdef USE_INSTANCING
    vec4 mvPosition = instanceMatrix * vec4(transformed, 1.0);
    mvPosition.xyz += drift(instanceMatrix[3].xyz);
  #else
    vec4 mvPosition = vec4(transformed + drift(transformed), 1.0);
  #endif
  mvPosition = modelViewMatrix * mvPosition;
  gl_Position = projectionMatrix * mvPosition;`;

/** วัสดุวาดเงาของชิ้นที่ไหล ไม่งั้นเงาค้างอยู่ที่เดิม */
export function fluidShadow(): MeshDepthMaterial {
  const m = new MeshDepthMaterial({ depthPacking: RGBADepthPacking });
  m.onBeforeCompile = (s) => {
    s.uniforms["uTime"] = clock;
    s.uniforms["uFlow"] = flowing;
    s.vertexShader = s.vertexShader
      .replace("#include <common>", `#include <common>\n${GLSL}`)
      .replace("#include <project_vertex>", PROJECT);
  };
  return m;
}

/** ตำแหน่งที่ไหลไปของจุดบนเยื่อหุ้ม ณ เวลานี้ เขียนทับลงใน `out` */
export function drift(p: Vector3, out: Vector3): Vector3 {
  const len = p.length() || 1;
  const [nx, ny, nz] = [p.x / len, p.y / len, p.z / len];
  const [x, y, z] = [nx * 5.5, ny * 5.5, nz * 5.5];
  const t = clock.value;
  const wx = Math.sin(y * 1.7 + t * 0.62) + Math.sin(z * 1.1 - t * 0.43);
  const wy = Math.sin(z * 1.6 - t * 0.53) + Math.sin(x * 1.2 + t * 0.47);
  const wz = Math.sin(x * 1.8 + t * 0.57) + Math.sin(y * 1.05 - t * 0.4);
  const d = wx * nx + wy * ny + wz * nz;
  const h = Math.sin(x * 1.3 + t * 0.9) * Math.sin(y * 1.5 - t * 0.7 + z) * 0.13;
  const f = flowing.value;
  return out.set(
    p.x + ((wx - nx * d) * 0.19 + nx * h) * f,
    p.y + ((wy - ny * d) * 0.19 + ny * h) * f,
    p.z + ((wz - nz * d) * 0.19 + nz * h) * f,
  );
}

interface Look {
  /** ผิวแก้ว แสงรวมตัวฝั่งตรงข้ามกับแสง ขอบสว่าง จุดสะท้อนคม */
  glass?: boolean;
  /** ขาไขมันแกว่ง และยกตัวขึ้นที่จุดที่กด */
  lipid?: boolean;
}

/** ให้วัสดุนี้ไหลไปกับเยื่อหุ้ม */
export function makeFluid(mat: Material, look: Look = {}): void {
  mat.onBeforeCompile = (s) => {
    s.uniforms["uTime"] = clock;
    s.uniforms["uFlow"] = flowing;
    s.uniforms["uLift"] = lifted;
    s.vertexShader = s.vertexShader
      .replace(
        "#include <common>",
        `#include <common>\n${GLSL}\nuniform vec4 uLift;\n${look.glass ? "attribute float bead;\nvarying float vBead;\nvarying float vTop;" : ""}`,
      )
      .replace(
        "#include <begin_vertex>",
        `#include <begin_vertex>
        ${look.glass ? "vBead = bead; vTop = position.y;" : ""}
        ${
          look.lipid
            ? `{
          vec3 root = instanceMatrix[3].xyz;
          float own = fract(sin(dot(floor(root * 40.0), vec3(12.9, 78.2, 37.7))) * 43758.5);
          float tail = max(0.0, -transformed.y - 0.6);
          transformed.x += sin(uTime * 2.3 + own * 40.0 + transformed.y) * tail * 0.13;
          transformed.z += cos(uTime * 1.9 + own * 63.0 + transformed.y) * tail * 0.13;
          float near = 1.0 - smoothstep(${(LIFT_RADIUS * 0.35).toFixed(2)}, ${LIFT_RADIUS.toFixed(2)}, distance(root, uLift.xyz));
          transformed.y += uLift.w * near / length(instanceMatrix[1].xyz);
          // ลูกที่ยกตัวพ้นเพื่อนแล้วไม่มีร่องมาบังแสง
          vTop = mix(vTop, 1.0, near * min(1.0, uLift.w));
        }`
            : ""
        }`,
      )
      .replace("#include <project_vertex>", PROJECT);

    if (!look.glass) return;
    s.fragmentShader = s.fragmentShader
      .replace("#include <common>", "#include <common>\nvarying float vBead;\nvarying float vTop;")
      .replace(
        "#include <emissivemap_fragment>",
        `#include <emissivemap_fragment>
        #if NUM_DIR_LIGHTS > 0
        {
          vec3 toEye = normalize(vViewPosition);
          vec3 toSun = directionalLights[0].direction;
          float gather = pow(max(dot(normal, normalize(toEye * 1.1 - toSun)), 0.0), 2.4);
          float rim = pow(1.0 - max(dot(normal, toEye), 0.0), 2.6);
          float spark = smoothstep(0.972, 0.99, dot(normal, normalize(toEye * 0.9 + toSun)));
          // ร่องระหว่างลูกแก้วมืดลง มองไกลจึงยังเห็นเป็นลูกเรียงกัน
          float crevice = mix(1.0, mix(0.4, 1.0, smoothstep(-0.25, 0.72, vTop)), vBead);
          diffuseColor.rgb *= crevice;
          vec3 deep = diffuseColor.rgb * diffuseColor.rgb;
          totalEmissiveRadiance += vBead * (diffuseColor.rgb * gather * 0.42 + vec3(1.0) * spark * 0.8 + mix(diffuseColor.rgb, vec3(1.0), 0.45) * rim * 0.26 * crevice);
          diffuseColor.rgb = mix(diffuseColor.rgb, deep * 1.05, vBead * 0.55);
        }
        #endif`,
      );
  };
  // วัสดุคนละแบบต้องได้โปรแกรมคนละตัว ไม่งั้น three หยิบของอีกแบบมาใช้
  mat.customProgramCacheKey = () => `fluid-${look.glass ? 1 : 0}${look.lipid ? 1 : 0}`;
}

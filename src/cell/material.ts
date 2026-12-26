import {
  Color,
  type DataTexture,
  Matrix4,
  DoubleSide,
  MeshStandardMaterial,
  Vector2,
  Vector3,
  type WebGLProgramParametersWithUniforms,
} from "three";
import { HUES } from "./energy.ts";

/** ค่าที่ทุกชิ้นในโลกใช้ร่วมกัน เวลา ตำแหน่งตา ตัวคูณระยะเห็นรายละเอียด และตำแหน่งยาน */
export const time = { value: 0 };
export const eye = { value: new Vector3() };
export const detail = { value: 1 };
/** พิกัดโลกไปพิกัดยาน ของที่ลอยผ่านจึงไม่ทะลุเข้ามาในห้อง */
export const hull = { value: new Matrix4().makeTranslation(0, 1e6, 0) };
export const vessel = { value: new Vector3(0, 1e6, 0) };
/** ความมืด 0 กลางวัน 1 มืดสนิท กับความแรงของแสงพลังงาน */
export const night = { value: 0 };
export const glow = { value: 1 };
/** พลังงานของชิ้นที่เปิดในหน้าแยกชิ้น ความแรงกับสี */
export const power = { value: new Vector2() };
const hues = { value: HUES.map((c) => new Color(c)) };
/** หน้าแยกชิ้น กางออกจากจุดกลางกี่เท่า จุดกลาง และที่อยู่ของตัวที่เลือก */
export const burst = { value: 0 };
export const core = { value: new Vector3() };
export const chosen = { value: new Vector3(0, 1e6, 0) };

const HEAD = `
  attribute vec3 surf;
  // เพลาของเฟืองย่อยสองค่ากับอัตราหมุน
  attribute vec3 gear;
  // ระยะแกว่ง จังหวะเริ่ม และลำดับการงอก
  attribute vec3 move;
  // ตำแหน่งในกล่องของชิ้น กับระยะตามด้านยาวสุด
  attribute vec4 grain;
  varying vec4 vGrain;
  // ความแรงของพลังงาน สี และจังหวะเฉพาะตัว
  varying vec3 vPower;
  varying vec3 vHull;
  uniform mat4 uHull;
  varying vec3 vSurf;
  uniform float uTime;
  mat2 whirl(float a) { a = mod(a, 6.2831853); return mat2(cos(a), -sin(a), sin(a), cos(a)); }
  #ifdef USE_INSTANCING
  // อัตราหมุน ความเร็วสายพาน ระยะสายพาน
  attribute vec3 drive;
  // สองค่าแรก เห็นเมื่อห่างตาอยู่ในช่วงนี้ ค่าลบคือระยะตายตัวไม่หดตามแรงเครื่อง ศูนย์ทั้งคู่คือเห็นเสมอ
  // สองค่าหลัง ความแรงกับสีของพลังงาน
  attribute vec4 gate;
  uniform vec3 uEye;
  uniform vec3 uVessel;
  uniform float uDetail;
  float reach(float g) { return g < 0.0 ? -g : g * uDetail; }
  uniform float uBurst;
  uniform vec3 uCore;
  uniform vec3 uChosen;
  varying float vChosen;
  #endif
  #ifdef PICK
  flat varying float vId;
  #endif
  // เฟืองย่อยหมุนรอบเพลาของตัวเองก่อน แล้วทั้งชิ้นจึงหมุน
  vec3 turned(vec3 p, vec2 pivot) {
    if (move.x != 0.0) p.xy = whirl(move.x * sin(gear.z * uTime + move.y)) * (p.xy - pivot) + pivot;
    else if (gear.z != 0.0) p.xz = whirl(gear.z * uTime) * (p.xz - pivot) + pivot;
    #ifdef USE_INSTANCING
    if (drive.x != 0.0) p.xz = whirl(drive.x * uTime) * p.xz;
    #endif
    return p;
  }
  #ifdef PARTS
  // หน้าแยกชิ้น ตำแหน่งที่ถูกดึงออกกับสถานะของแต่ละชิ้นอยู่ในภาพข้อมูล
  attribute float part;
  uniform vec2 uPower;
  uniform sampler2D uParts;
  uniform float uWide;
  varying float vState;
  vec4 partData() { return texelFetch(uParts, ivec2(int(mod(part, uWide)), int(floor(part / uWide))), 0); }
  #endif
`;

const BODY = `
  vSurf = surf;
  vGrain = grain;
  transformed = turned(transformed, gear.xy);
  float seed = 0.0;
  #ifdef USE_INSTANCING
  seed = fract(dot(instanceMatrix[3].xyz, vec3(0.137, 0.271, 0.193)));
  float tall = length(instanceMatrix[1].xyz);
  float ride = drive.z > 0.0 ? mod(uTime * drive.y, drive.z) : 0.0;
  transformed.y += ride / tall;
  vChosen = distance(instanceMatrix[3].xyz, uChosen) < 0.002 ? 1.0 : 0.0;
  #ifdef PICK
  vId = float(gl_InstanceID);
  #endif
  if (gate.y != 0.0) {
    #ifdef CARPET
    float away = distance(instanceMatrix[3].xyz, uVessel);
    #else
    vec3 now = instanceMatrix[3].xyz + instanceMatrix[1].xyz / tall * ride;
    float away = distance(now + (now - uCore) * uBurst, uEye);
    #endif
    vec3 aboard = (uHull * vec4(instanceMatrix[3].xyz, 1.0)).xyz;
    aboard.x -= clamp(aboard.x, -5.6, 3.4);
    if (dot(aboard, aboard) < 3.4) transformed = vec3(0.0);
    if (away < reach(gate.x) || away >= reach(gate.y)) transformed = vec3(0.0);
  }
  #endif
  #ifdef USE_INSTANCING
  vPower = vec3(gate.zw, seed);
  #elif defined(PARTS)
  vPower = vec3(uPower, 0.0);
  #else
  vPower = vec3(0.0);
  #endif
  // สายที่กำลังสร้างงอกทีละข้อ ครบสายแล้วเริ่มสายใหม่
  if (move.z > 0.0 && move.z > fract(uTime * 0.055 + seed) * 1.12) transformed = vec3(0.0);
  #ifdef PARTS
  vec4 info = partData();
  vState = info.w;
  #ifdef PICK
  vId = part;
  #endif
  transformed = info.w < 0.0 ? vec3(0.0) : transformed + info.xyz;
  #endif`;

const CARPET = `
  vHull = (uHull * modelMatrix *
  #ifdef USE_INSTANCING
    instanceMatrix *
  #endif
    vec4(transformed, 1.0)).xyz;
  #ifdef USE_INSTANCING
  if (uBurst > 0.0) {
    mvPosition.xyz += (viewMatrix * vec4((instanceMatrix[3].xyz - uCore) * uBurst, 0.0)).xyz;
    gl_Position = projectionMatrix * mvPosition;
  }
  #endif
  #ifdef CARPET
  // ไขมันไหลไปมาเล็กน้อย และแหวกออกเมื่อยานผ่าน แล้วปิดกลับเอง
  vec3 spot = instanceMatrix[3].xyz;
  vec3 up = normalize(spot);
  vec3 off = spot - uVessel;
  vec3 flat_ = off - up * dot(off, up);
  float far_ = length(flat_);
  float height = abs(dot(off, up));
  float push = (1.0 - smoothstep(2.2, 4.4, height)) * max(0.0, 4.2 - far_ * 0.7);
  vec3 drift = vec3(sin(uTime * 0.9 + spot.y * 3.1), sin(uTime * 0.7 + spot.z * 2.7), sin(uTime * 0.8 + spot.x * 2.9)) * 0.012;
  vec3 world_ = flat_ / max(far_, 0.05) * push + drift;
  mvPosition.xyz += (viewMatrix * vec4(world_, 0.0)).xyz;
  gl_Position = projectionMatrix * mvPosition;
  #endif`;

function patch(shader: WebGLProgramParametersWithUniforms): void {
  Object.assign(shader.uniforms, {
    uTime: time,
    uEye: eye,
    uDetail: detail,
    uVessel: vessel,
    uBurst: burst,
    uCore: core,
    uChosen: chosen,
    uNight: night,
    uGlow: glow,
    uHues: hues,
    uHull: hull,
    uPower: power,
  });
  shader.vertexShader = shader.vertexShader
    .replace("#include <common>", `#include <common>${HEAD}`)
    .replace(
      "#include <beginnormal_vertex>",
      `#include <beginnormal_vertex>\nobjectNormal = turned(objectNormal, vec2(0.0));`,
    )
    .replace("#include <begin_vertex>", `#include <begin_vertex>${BODY}`)
    .replace("#include <project_vertex>", `#include <project_vertex>${CARPET}`);
  shader.fragmentShader = shader.fragmentShader
    .replace(
      "#include <common>",
      `#include <common>
      varying vec3 vSurf;
      varying vec4 vGrain;
      varying vec3 vPower;
      varying vec3 vHull;
      uniform float uTime, uNight, uGlow;
      uniform vec3 uHues[5];
      // เส้นไฟฟ้าแตกแขนงบนผิว เกิดตรงที่คลื่นสองชุดตัดกัน
      float veins(vec3 p, float t) {
        float a = sin(p.x * 11.0 + sin(p.y * 9.0 + t * 1.7) * 1.6 + t) + sin(p.z * 13.0 - t * 1.3);
        float b = sin(p.y * 12.0 + sin(p.z * 8.0 - t * 1.9) * 1.7 - t * 0.7) + sin(p.x * 10.0 + t * 1.1);
        return pow(max(0.0, 1.0 - abs(a - b) * 0.55), 14.0);
      }
      #ifdef PARTS
      varying float vState;
      #endif
      #ifdef USE_INSTANCING
      varying float vChosen;
      #endif
      #ifdef PICK
      flat varying float vId;
      uniform float uMesh;
      #endif`,
    )
    .replace(
      "#include <clipping_planes_fragment>",
      `#include <clipping_planes_fragment>
      if (vHull.x > -6.0 && vHull.x < 4.5) {
        float end_ = vHull.x < 0.0 ? clamp((-3.2 - vHull.x) / 3.15, 0.0, 0.99) : clamp((vHull.x - 3.1) / 1.42, 0.0, 0.99);
        if (dot(vHull.yz, vHull.yz) < 1.98 * (1.0 - end_ * end_)) discard;
      }`,
    )
    .replace("#include <roughnessmap_fragment>", "float roughnessFactor = vSurf.x;")
    .replace("#include <metalnessmap_fragment>", "float metalnessFactor = vSurf.y;")
    .replace(
      "#include <emissivemap_fragment>",
      `totalEmissiveRadiance += diffuseColor.rgb * vSurf.z * (0.8 + 0.2 * sin(uTime * 9.0 + vViewPosition.x * 3.0)) * (1.0 + uNight * 2.2 * uGlow);
      if (vPower.x > 0.0 && uNight > 0.0) {
        // กระแสวิ่งเป็นลูกตามความยาวของชิ้น มีเส้นไฟฟ้าแตกแขนง และขอบเรือง
        vec3 tone = uHues[int(vPower.y + 0.5)];
        float t = uTime + vPower.z * 40.0;
        float wave = fract(vGrain.w * 1.6 - t * 0.55);
        float pulse = smoothstep(0.55, 0.97, wave) * (1.0 - smoothstep(0.97, 1.0, wave));
        float rim = pow(1.0 - abs(dot(normalize(vViewPosition), normal)), 2.5);
        float beat = 0.75 + 0.25 * sin(t * 2.3);
        float shine = 0.07 + rim * 0.55 + pulse * 0.9 + veins(vGrain.xyz * 1.7 + vPower.z * 9.0, t * 1.5) * 1.5;
        totalEmissiveRadiance += mix(tone, vec3(1.0), pulse * 0.35) * shine * beat * vPower.x * uNight * uGlow;
      }
      #ifdef PARTS
      // ชิ้นที่เลือกอยู่เรืองส้ม
      if (vState > 0.5) totalEmissiveRadiance += vec3(1.0, 0.34, 0.05) * (0.45 + 0.2 * sin(uTime * 5.0));
      #endif
      #ifdef USE_INSTANCING
      if (vChosen > 0.5) totalEmissiveRadiance += vec3(1.0, 0.34, 0.05) * (0.45 + 0.2 * sin(uTime * 5.0));
      #endif`,
    )
    .replace(
      "#include <opaque_fragment>",
      `#include <opaque_fragment>
      #ifndef OPAQUE
      if (vSurf.x < 0.12) {
        vec3 seen_ = reflectedLight.directSpecular + reflectedLight.indirectSpecular * (1.0 + 9.0 * pow(1.0 - abs(dot(normalize(vViewPosition), normal)), 4.0));
        gl_FragColor = vec4(gl_FragColor.rgb * gl_FragColor.a + seen_, 1.0);
        gl_FragColor.a = clamp(diffuseColor.a + dot(seen_, vec3(0.4)), 0.0, 1.0);
        gl_FragColor.rgb /= max(gl_FragColor.a, 0.02);
      }
      #endif`,
    )
    .replace(
      "#include <dithering_fragment>",
      `#include <dithering_fragment>
      #ifdef PICK
      // รหัสสองส่วน ผิวไหน กับชิ้นที่เท่าไร
      float a_ = floor(uMesh / 256.0), b_ = floor(vId / 256.0);
      gl_FragColor = vec4(a_, uMesh - a_ * 256.0, b_, vId - b_ * 256.0) / 255.0;
      #endif`,
    );
}

type Kind = "world" | "carpet" | "parts";

/** ผิวหนึ่งชนิดใช้กับทุกชิ้น ความด้าน ความเป็นโลหะ และแสงเรืองอยู่ในข้อมูลรายจุด การเคลื่อนไหวคิดบนการ์ดจอทั้งหมด */
export function solidMaterial(kind: Kind = "world"): MeshStandardMaterial {
  const m = new MeshStandardMaterial({ vertexColors: true, side: DoubleSide });
  if (kind === "carpet") m.defines = { ...m.defines, CARPET: 1 };
  if (kind === "parts") m.defines = { ...m.defines, PARTS: 1 };
  m.onBeforeCompile = patch;
  m.customProgramCacheKey = () => kind;
  return m;
}

/** เยื่อโปร่งขึงบนโครง ความโปร่งของแต่ละเยื่ออยู่ในสีรายจุด */
export function filmMaterial(kind: Kind = "world"): MeshStandardMaterial {
  const m = solidMaterial(kind);
  m.transparent = true;
  m.depthWrite = false;
  return m;
}

/** วัสดุที่วาดเป็นรหัสแทนสี ใช้ถามว่าเมาส์ชี้ชิ้นไหน */
export function pickMaterial(mesh: number, extra?: Record<string, { value: unknown }>): MeshStandardMaterial {
  const m = solidMaterial(extra ? "parts" : "world");
  m.defines = { ...m.defines, PICK: 1 };
  m.fog = false;
  m.onBeforeCompile = (shader) => {
    patch(shader);
    Object.assign(shader.uniforms, { uMesh: { value: mesh }, ...extra });
  };
  m.customProgramCacheKey = () => (extra ? "pick-parts" : "pick");
  return m;
}

/** วัสดุของหน้าแยกชิ้น ผูกกับภาพข้อมูลของชิ้นที่เปิดอยู่ */
export function partMaterials(table: { value: DataTexture | null }, wide: { value: number }) {
  return [solidMaterial("parts"), filmMaterial("parts")].map((m) => {
    m.onBeforeCompile = (shader) => {
      patch(shader);
      Object.assign(shader.uniforms, { uParts: table, uWide: wide });
    };
    return m;
  }) as [MeshStandardMaterial, MeshStandardMaterial];
}

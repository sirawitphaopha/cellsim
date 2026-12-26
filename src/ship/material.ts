import { type CanvasTexture, Color, DoubleSide, Matrix4, MeshStandardMaterial, Vector3, Vector4 } from "three";
import { night } from "../cell/material.ts";

/** โคมในลำ ตำแหน่งในพิกัดยาน สี่ช่องหลังคือห้อง 0 โดยสาร 1 ปรับแรงดัน 2 เครื่อง */
export const LAMPS: readonly { at: [number, number, number]; by: "CabinLight" | "RedLight" | "ReadingLamp" }[] = [
  { at: [-0.1, 1.2, 0], by: "CabinLight" },
  { at: [0.82, 1.2, 0], by: "CabinLight" },
  { at: [-1.2, 1.2, 0], by: "CabinLight" },
  { at: [-2.45, 1.2, 0], by: "CabinLight" },
  { at: [-3.35, 1.2, 0], by: "CabinLight" },
  { at: [-4.2, 1.08, 0], by: "CabinLight" },
  { at: [0.8, 1.22, 0], by: "RedLight" },
  { at: [-1.4, 1.22, 0], by: "RedLight" },
  { at: [1.34, 0.14, -1.05], by: "ReadingLamp" },
];

const inverse = { value: new Matrix4() };
const ports = { value: Array.from({ length: 8 }, () => new Vector3()) };
export const cutPorts = (list: readonly [number, number, number][]): void =>
  list.slice(0, 8).forEach((p, i) => ports.value[i]!.set(...p));
const lampAt = { value: LAMPS.map((l) => new Vector3(...l.at)) };
const lampColor = { value: LAMPS.map(() => new Color(0, 0, 0)) };

/** จุดเริ่มของยานกับแสงของโคมทุกดวง ปรับทุกเฟรม */
export function lightShip(world: Matrix4, on: (by: (typeof LAMPS)[number]["by"]) => number): void {
  inverse.value.copy(world).invert();
  LAMPS.forEach((l, i) => {
    const c = lampColor.value[i]!;
    if (l.by === "RedLight") c.setRGB(1, 0.05, 0.03).multiplyScalar(on(l.by) * 0.75);
    else if (l.by === "ReadingLamp") c.setRGB(1, 0.72, 0.38).multiplyScalar(on(l.by) * 0.32);
    else c.setRGB(1, 0.74, 0.44).multiplyScalar(on(l.by) * (0.95 - 0.5 * night.value));
  });
}

const VERTEX = `
  attribute vec4 surf;
  varying vec4 vSurf;
  varying vec3 vOwn, vOwnN, vShip, vShipN;
  uniform mat4 uShip;`;

const NOISE = `
  varying vec4 vSurf;
  varying vec3 vOwn, vOwnN, vShip, vShipN;
  uniform float uLit, uGlow, uNight;
  // ช่องหน้าต่างกลมบนตัวถัง ตำแหน่งตามยาวกับทิศ และช่องกระจกบนบานประตู จุดกลางกับรัศมี
  uniform vec3 uPorts[8];
  uniform vec4 uHole;
  uniform vec3 uHoleAxis;
  uniform vec3 uLampAt[${LAMPS.length}];
  uniform vec3 uLampColor[${LAMPS.length}];
  float hash3(vec3 p) { p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
  float noise3(vec3 x) {
    vec3 i = floor(x), f = fract(x);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(mix(hash3(i), hash3(i + vec3(1, 0, 0)), f.x), mix(hash3(i + vec3(0, 1, 0)), hash3(i + vec3(1, 1, 0)), f.x), f.y),
      mix(mix(hash3(i + vec3(0, 0, 1)), hash3(i + vec3(1, 0, 1)), f.x), mix(hash3(i + vec3(0, 1, 1)), hash3(i + vec3(1, 1, 1)), f.x), f.y), f.z);
  }
  // รอยย่นหนัง ระยะถึงขอบเม็ดที่ใกล้สุด
  float cells(vec3 x) {
    vec3 i = floor(x), f = fract(x);
    float a = 9.0, b = 9.0;
    for (int u = -1; u <= 1; u++) for (int v = -1; v <= 1; v++) for (int w = -1; w <= 1; w++) {
      vec3 g = vec3(u, v, w);
      vec3 o = vec3(hash3(i + g), hash3(i + g + 7.3), hash3(i + g + 13.7));
      float d = dot(g + o - f, g + o - f);
      if (d < a) { b = a; a = d; } else if (d < b) b = d;
    }
    return sqrt(b) - sqrt(a);
  }
  // เนื้อวัสดุ คืน สูงต่ำของผิว ความเข้มสี และความด้านที่เพิ่ม
  vec3 stuff(int kind, vec3 p, vec3 n) {
    vec3 r = vec3(0.0, 1.0, 0.0);
    if (kind == 1) {
      float c = smoothstep(0.0, 0.35, cells(p * 210.0));
      float wear = noise3(p * 9.0);
      r = vec3(c * 0.00045, 0.78 + 0.2 * c + 0.12 * wear, 0.12 * (1.0 - c) - 0.12 * wear);
    } else if (kind == 2) {
      float thin = abs(n.y) > 0.7 ? p.z : p.y;
      float other = abs(n.y) > 0.7 ? p.y : p.z;
      vec3 q = vec3(p.x * 1.6 + other * 0.7, thin * 26.0, other * 1.6);
      float bend = noise3(q * vec3(1.0, 0.16, 1.0)) * 5.0;
      float ring = 0.5 + 0.5 * sin((q.y + bend) * 2.4);
      float pore = noise3(vec3(p.x * 14.0, thin * 620.0, other * 14.0));
      r = vec3(-pore * 0.0001, 0.68 + 0.34 * ring + 0.16 * pore, 0.1 * pore);
    } else if (kind == 3) {
      vec3 q = p * 1100.0;
      float w = sin(q.x) * sin(q.y) + sin(q.y) * sin(q.z) + sin(q.z) * sin(q.x);
      r = vec3(w * 0.0002, 0.86 + 0.1 * w + 0.12 * noise3(p * 14.0), 0.0);
    } else if (kind == 4 || kind == 5) {
      // รอยปัดเงากับคราบหมองตามซอก
      float brush = noise3(vec3(p.x * 30.0, p.y * 900.0, p.z * 900.0));
      float dull = noise3(p * 16.0) * 0.6 + noise3(p * 61.0) * 0.4;
      r = vec3(brush * 0.00005, (kind == 5 ? 0.78 : 0.88) + 0.28 * dull, (dull - 0.35) * 0.22 + brush * 0.08);
    } else if (kind == 6) r = vec3(noise3(p * 160.0) * 0.00016, 0.95 + 0.07 * noise3(p * 5.0), 0.05 * noise3(p * 40.0));
    else r = vec3(noise3(p * 420.0) * 0.0002, 0.92 + 0.12 * noise3(p * 30.0), 0.0);
    return r;
  }`;

interface Look {
  lit?: { value: number };
  glow?: { value: number };
  /** ช่องกระจกบนบาน จุดกลางกับรัศมีในพิกัดของชิ้น และแกนที่มองทะลุ */
  hole?: Vector4;
  axis?: Vector3;
}

/** ผิวของยาน มีลายหนัง ไม้ ผ้า โลหะปัดเงา คิดแสงโคมในลำเอง และตัวเรือบังแดด */
export function shipMaterial(look: Look = {}, film = false, map?: CanvasTexture): MeshStandardMaterial {
  const m = new MeshStandardMaterial({
    vertexColors: true,
    side: DoubleSide,
    transparent: film,
    depthWrite: !film,
    ...(map && { map }),
  });
  const uniforms = {
    uLit: look.lit ?? { value: 1 },
    uGlow: look.glow ?? { value: 0 },
    uNight: night,
    uShip: inverse,
    uLampAt: lampAt,
    uLampColor: lampColor,
    uPorts: ports,
    uHole: { value: look.hole ?? new Vector4(0, 0, 0, 0) },
    uHoleAxis: { value: look.axis ?? new Vector3(0, 1, 0) },
  };
  m.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, uniforms);
    shader.vertexShader = shader.vertexShader.replace("#include <common>", `#include <common>${VERTEX}`).replace(
      "#include <begin_vertex>",
      `#include <begin_vertex>
      vSurf = surf;
      vOwn = position;
      vOwnN = normal;
      mat4 toShip = uShip * modelMatrix;
      vShip = (toShip * vec4(position, 1.0)).xyz;
      vShipN = mat3(toShip) * normal;`,
    );
    shader.fragmentShader = shader.fragmentShader
      .replace("#include <common>", `#include <common>${NOISE}`)
      .replace(
        "#include <color_fragment>",
        `#include <color_fragment>
        int kind_ = int(vSurf.w * 255.0 / 20.0 + 0.5);
        if (kind_ == 6) {
          for (int i = 0; i < 8; i++) {
            vec3 q = vShip - vec3(uPorts[i].x, 0.0, 0.0), u = vec3(0.0, uPorts[i].yz);
            float along = dot(q, u);
            if (along > 0.7 && length(q - u * along) < 0.152) discard;
          }
          // ช่องประตูออกน้ำบนเปลือกนอก บานประตูเองไม่ถูกเจาะ
          float side_ = 1.42 * atan(vShip.y, -vShip.z) - 0.02;
          if (uHole.w == 0.0 && vShip.z < 0.0 && length(vShip.yz) > 1.40 && pow(abs(vShip.x + 1.825) / 0.395, 3.6) + pow(abs(side_) / 0.83, 3.6) < 1.0) discard;
          vec3 h = vOwn - uHole.xyz;
          if (length(h - uHoleAxis * dot(h, uHoleAxis)) < uHole.w) discard;
        }
        float near_ = 1.0 - smoothstep(1.5, 7.0, length(vViewPosition));
        vec3 made_ = kind_ > 0 && near_ > 0.0 ? stuff(kind_, vOwn, normalize(vOwnN)) : vec3(0.0, 1.0, 0.0);
        diffuseColor.rgb *= mix(1.0, made_.y, near_);`,
      )
      .replace(
        "#include <roughnessmap_fragment>",
        "float roughnessFactor = clamp(vSurf.x + made_.z * near_, 0.05, 1.0);",
      )
      .replace("#include <metalnessmap_fragment>", "float metalnessFactor = vSurf.y;")
      .replace(
        "#include <normal_fragment_maps>",
        `if (kind_ > 0 && near_ > 0.0) {
          vec3 px = dFdx(vViewPosition), py = dFdy(vViewPosition);
          vec3 r1 = cross(py, normal), r2 = cross(normal, px);
          float det = dot(px, r1);
          vec3 grad = sign(det) * (dFdx(made_.x) * r1 + dFdy(made_.x) * r2);
          normal = normalize(abs(det) * normal + grad * near_ * (gl_FrontFacing ? 1.0 : -1.0));
        }`,
      )
      .replace(
        "#include <emissivemap_fragment>",
        `totalEmissiveRadiance += diffuseColor.rgb * (vSurf.z * uLit * (1.3 + uNight * 0.1) + uGlow);`,
      )
      .replace(
        "#include <opaque_fragment>",
        `
        // ในตัวเรือแดดส่องถึงแค่ทางกระจก ห้องปรับแรงดันกับห้องเครื่องจึงต้องเปิดไฟ
        float taper_ = clamp((-3.2 - vShip.x) / 3.15, 0.0, 0.98);
        vec3 seat_ = (uShip * vec4(cameraPosition, 1.0)).xyz;
        // มองจากข้างใน ผิวในของเปลือกนอกก็อยู่ในร่มด้วย
        float in_ = step(length(seat_.yz), 1.36) * step(-5.0, seat_.x) * step(seat_.x, 4.3);
        float deep_ = 1.0 - smoothstep(1.355 + in_ * 0.1, 1.40 + in_ * 0.1, length(vShip.yz) / sqrt(1.0 - taper_ * taper_));
        deep_ *= smoothstep(-5.0, -4.9, vShip.x) * (1.0 - smoothstep(3.0, 4.2, vShip.x));
        float day_ = vShip.x > -0.57 ? 0.62 : vShip.x > -3.04 ? 0.06 : 0.2;
        float open_ = mix(1.0, day_, deep_);
        reflectedLight.directDiffuse *= open_;
        reflectedLight.indirectDiffuse *= open_;
        reflectedLight.directSpecular *= open_;
        vec3 lamp_ = vec3(0.0), shine_ = vec3(0.0);
        if (deep_ > 0.0) {
          int room_ = vShip.x > -0.57 ? 0 : vShip.x > -3.04 ? 1 : 2;
          vec3 n_ = normalize(vShipN);
          vec3 eye_ = normalize((uShip_() * vec4(cameraPosition, 1.0)).xyz - vShip);
          if (dot(n_, eye_) < 0.0) n_ = -n_;
          for (int i = 0; i < ${LAMPS.length}; i++) {
            vec3 at = uLampAt[i];
            int own = at.x > -0.57 ? 0 : at.x > -3.04 ? 1 : 2;
            if (own != room_) continue;
            vec3 l = at - vShip;
            float d2 = dot(l, l);
            l /= sqrt(d2);
            // ส่วนที่สะท้อนผนังกลับมา ทำให้ใต้โต๊ะไม่ดำสนิท
            // แผงบังคับหน้าคนขับไม่ให้โคมส่องตรง เหลือแค่แสงนุ่มที่สะท้อนมา
            float dash_ = smoothstep(2.05, 2.3, vShip.x);
            vec3 c = uLampColor[i] / (d2 + 0.12) * (1.0 - 0.45 * dash_);
            lamp_ += c * (max(dot(n_, l), 0.0) + 0.16);
            float gloss = mix(260.0, 6.0, roughnessFactor);
            shine_ += (1.0 - dash_) * c * pow(max(dot(n_, normalize(l + eye_)), 0.0), gloss) * (1.1 - roughnessFactor) * step(0.0, dot(n_, l));
          }
        }
        lamp_ *= deep_;
        shine_ *= deep_;
        reflectedLight.directDiffuse += diffuseColor.rgb * lamp_ * (1.0 - metalnessFactor * 0.55);
        reflectedLight.directSpecular += shine_ * mix(vec3(0.35), diffuseColor.rgb * 1.6, metalnessFactor);
        // โลหะในห้องสะท้อนความสว่างของห้อง ไม่ใช่ท้องฟ้า
        float room_l = dot(lamp_, vec3(0.33));
        reflectedLight.indirectSpecular *= mix(1.0, clamp(day_ * (1.0 - uNight) + room_l * 1.1, 0.03, 1.2), deep_);
        outgoingLight = reflectedLight.directDiffuse + reflectedLight.indirectDiffuse + reflectedLight.directSpecular + reflectedLight.indirectSpecular + totalEmissiveRadiance;
        #include <opaque_fragment>`,
      )
      .replaceAll("uShip_()", "uShip")
      .replace("varying vec4 vSurf;", "varying vec4 vSurf;\n  uniform mat4 uShip;");
  };
  m.customProgramCacheKey = () => `ship${film ? "-film" : ""}${map ? "-map" : ""}`;
  return m;
}

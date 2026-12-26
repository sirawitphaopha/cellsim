import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import initWasm, { crowd } from "../wasm/pkg/cell_wasm.js";
import { filmMaterial, solidMaterial } from "./material.ts";
import { type Skin, skin } from "./skin.ts";
import { Stage } from "./stage.ts";
import { type RigPart, SubModel } from "./sub.ts";
import { expand, type KindData, STRIDE, Swarm } from "./swarm.ts";

export interface Sight {
  name: string;
  size: string;
  at: [number, number, number];
  reach: number;
}

type Block = [first: number, count: number];

export interface World {
  wall: number;
  start: [number, number, number];
  /** ช่วงแถวในไฟล์ที่วางของ แถวแรกกับจำนวน */
  kinds: Record<string, KindData & { at: Block }>;
  /** ออร์แกเนลล์ที่มีหลายลำ ชิ้นส่วนชุดเดียววางซ้ำทุกลำ */
  groups: { parts: Record<string, Block>; at: Block }[];
  crowd: { kind: string; share: number }[];
  solids: number[];
  sights: Sight[];
  rig: RigPart[];
}

/** เครื่องลอยที่โปรยทั้งเซลล์ ตัวที่ตกในออร์แกเนลล์ถูกทิ้ง */
const CROWD = 90_000;

async function grab(url: string): Promise<Response> {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`โหลด ${url} ไม่ได้ รหัส ${r.status}`);
  return r;
}

export interface Loaded {
  world: World;
  stage: Stage;
  swarm: Swarm;
  model: SubModel;
}

/** โหลดโมเดล ผัง และที่วางของ แล้วประกอบเป็นฉาก */
export async function loadWorld(canvas: HTMLCanvasElement): Promise<Loaded> {
  const base = `${import.meta.env.BASE_URL}models/`;
  const [, gltf, world, places] = await Promise.all([
    initWasm(),
    new GLTFLoader().loadAsync(`${base}dive.glb`),
    grab(`${base}dive.json`).then((r) => r.json() as Promise<World>),
    grab(`${base}dive.bin`).then(async (r) => new Float32Array(await r.arrayBuffer())),
  ]);
  const skins = new Map<string, Skin>();
  for (const node of [...gltf.scene.children]) skins.set(node.name, skin(node));
  const [solid, film] = [solidMaterial(), filmMaterial()];
  const stage = new Stage(canvas, world.wall);
  const swarm = new Swarm(skins, solid, film);
  const rows = ([first, count]: Block): Float32Array => places.subarray(first * STRIDE, (first + count) * STRIDE);
  for (const [name, data] of Object.entries(world.kinds)) if (data.at[1]) swarm.add(name, data, rows(data.at));
  for (const g of world.groups)
    for (const [name, part] of Object.entries(g.parts)) {
      const data = world.kinds[name];
      if (data) swarm.add(name, data, expand(rows(part), rows(g.at)));
    }
  const shares = Float32Array.from(world.crowd, (c) => c.share);
  swarm.addCrowd(
    world.crowd.map((c) => c.kind),
    crowd(CROWD, world.wall - 1.2, Float32Array.from(world.solids), shares, 20261226),
  );
  const model = new SubModel(skins, world.rig, solid, film);
  stage.scene.add(swarm.root, model.root);
  return { world, stage, swarm, model };
}

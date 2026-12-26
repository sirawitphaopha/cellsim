import type { Camera } from "three";
import { type Atlas, type Block, loadAtlas } from "../cell/atlas.ts";
import { filmMaterial, solidMaterial } from "../cell/material.ts";
import { loadSkin, type Skin } from "../cell/skin.ts";
import { expand, STRIDE, Swarm } from "../cell/swarm.ts";
import initWasm from "../wasm/pkg/cell_wasm.js";
import { Carpet, type SkinWorld } from "./carpet.ts";
import { setHud } from "./hud.ts";
import { Stage } from "./stage.ts";
import { type CrowdWorld, Stream } from "./stream.ts";
import { ShipModel } from "../ship/model.ts";
import { kindsOf, loadPlan, type ShipPlan } from "../ship/plan.ts";

export type World = Atlas & CrowdWorld & { skin: SkinWorld };

export interface Loaded {
  world: World;
  stage: Stage;
  swarm: Swarm;
  stream: Stream;
  carpet: Carpet;
  plan: ShipPlan;
  model: ShipModel;
}

/** โหลดโมเดลทีละแบบพร้อมกันไม่เกินแปดไฟล์ */
async function loadSkins(names: string[]): Promise<Map<string, Skin>> {
  const skins = new Map<string, Skin>();
  const queue = [...names];
  const worker = async (): Promise<void> => {
    for (let name = queue.pop(); name; name = queue.pop()) {
      skins.set(name, await loadSkin(name));
      setHud({ loaded: skins.size / names.length });
    }
  };
  await Promise.all(Array.from({ length: 8 }, worker));
  return skins;
}

/** โหลดโมเดล ผัง และที่วางของ แล้วประกอบเป็นฉาก */
export async function loadWorld(canvas: HTMLCanvasElement, camera: Camera): Promise<Loaded> {
  const [, { atlas: world, places }, plan] = await Promise.all([initWasm(), loadAtlas<World>(), loadPlan()]);
  const skins = await loadSkins([...new Set([...Object.keys(world.kinds), ...kindsOf(plan)])]);
  const materials = [solidMaterial(), filmMaterial()] as const;
  const stage = new Stage(canvas, world.wall, world.nucleus, camera);
  const swarm = new Swarm(skins, materials);
  const rows = ([first, count]: Block): Float32Array => places.subarray(first * STRIDE, (first + count) * STRIDE);
  for (const [name, data] of Object.entries(world.kinds)) if (data.at[1]) swarm.add(name, data, rows(data.at));
  for (const g of world.groups)
    for (const [name, part] of Object.entries(g.parts)) {
      const data = world.kinds[name];
      if (data) swarm.add(name, data, expand(rows(part), rows(g.at)));
    }
  const stream = new Stream(swarm, world);
  const carpet = new Carpet(swarm, world.wall, world.skin);
  const model = await ShipModel.create(plan, skins, world.sights);
  stage.scene.add(swarm.root, stream.root, carpet.root, model.root);
  return { world, stage, swarm, stream, carpet, plan, model };
}

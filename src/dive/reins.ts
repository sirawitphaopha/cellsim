import type { DiveGame } from "./game.ts";
import type { Hooks } from "./helm.ts";
import { getHud, setHud } from "./hud.ts";

const TURN = 0.0042;
const LOOK = 0.0038;

/** เมาส์กับแป้นทำอะไร ข้างนอกลากคือหันยาน ข้างในลากคือหันมอง หรือโยกของที่จับอยู่ */
export function reins(g: DiveGame): Hooks {
  let holding = false;
  const inside = (): boolean => getHud().cockpit;
  return {
    press: (x, y) => (holding = inside() && g.captain.press(g.under(x, y))),
    turn: (dx, dy) => {
      if (holding) g.captain.pull(dx, dy);
      else if (inside()) {
        const slow = (LOOK * g.eye.sight) / 72;
        g.captain.turn(dx * slow, dy * slow);
        setHud({ hover: "" });
      } else g.swing(-dx * TURN, -dy * TURN);
    },
    release: (tap, x, y) => {
      holding = false;
      g.captain.release();
      if (tap && inside()) g.captain.tap(g.under(x, y));
    },
    hover: (x, y) => inside() && setHud({ hover: g.captain.describe(g.under(x, y)) }),
    stand: () => g.stand(),
    zoom: (k) => g.eye.zoom(k, inside()),
    view: () => g.toggleView(),
    lamp: () => g.toggleLamp(),
    night: () => g.toggleNight(),
  };
}

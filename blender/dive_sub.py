"""ยานดำน้ำ รวมทุกห้องแล้วส่งผังให้เว็บ public/models/ship.json"""
from ship import cabin, engine, hull, lock
from ship.kit import *  # noqa: F403


def build_sub():
    small_parts()
    hull.build()
    cabin.build()
    lock.build()
    engine.build()
    return {
        "fixtures": FIX, "dials": DIALS, "labels": LABELS, "blocks": BLOCKS, "doors": DOORS,
        "deck": [BAY[0], -1.04, 2.36, 1.04], "lock": [*LOCK], "floor": F, "sit": EYE_SIT, "stand": EYE_STAND,
        "chart": {"at": spot((1.08, 1.06, F + 0.756)), "turn": quat(facing((1.08, 1.06, F + 0.756), Z, (0, 1, 0))), "w": 0.25, "h": 0.13},
        "ports": [[x, round(math.cos(a), 5), round(-math.sin(a), 5)] for x, a in hull.PORTHOLES],
        "seats": [[x, -y] for x, y in SEATS],
    }

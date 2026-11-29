#!/usr/bin/env python3
"""Generate the compact 24 x 14 m ARC hospital world (arc_hospital.sdf), layout "Option A v3".

AI-ASSISTED (Claude). One source of truth for layout, props, delivery stops and
people routes.  Run:

    python3 tools/make_world_compact.py            # writes the SDF + prints constants
    python3 tools/make_world_compact.py --check    # also validates clearances / connectivity
    python3 tools/make_world_compact.py --png out.png

World frame: origin at the bottom-left outer corner, x right, y up (metres).
BEMO spawns on the dock at (1.5, 7.0) and the SLAM map frame is world - (1.5, 7.0).

Design rules of this layout
  * 7 rooms around one 3.0 m corridor; every opening is 2.2 m wide (12 of them):
    a door from each room to the corridor plus five room-to-room openings
    (Pharmacy-Lab, Lab-Emergency, Emergency-ICU, Ward-Reception, Reception-OT).
  * 2 beds per bedroom, in the corners, with nothing beside them.
  * Every room centre is empty: furniture stands against walls only.

Only boxes and cylinders are used (low poly).  The 2D LiDAR sits 0.36 m above
the floor and sees rendered visuals, so every prop that must show up in the SLAM
map has a solid body that reaches above 0.36 m (cabinet bases, bed frames...).
"""
from __future__ import annotations

import argparse
import math
import os
import random
import sys
from collections import deque

W, H = 24.0, 14.0
WALL_T = 0.2
WALL_H = 1.0
DOOR_W = 2.2
CORR_Y0, CORR_Y1 = 5.5, 8.5           # horizontal corridor (wall centre lines)
DOCK = (1.5, 7.0)
SPAWN = DOCK                          # BEMO starts on the dock; map = world - SPAWN

# name: (x0, x1, y0, y1, floor rgb)   -- x/y are the wall centre lines
ROOMS = {
    "Pharmacy":          (0.0, 6.0, 0.0, CORR_Y0, (0.784, 0.910, 0.831)),
    "Laboratory":        (6.0, 12.0, 0.0, CORR_Y0, (0.886, 0.847, 0.949)),
    "Emergency":         (12.0, 18.0, 0.0, CORR_Y0, (1.000, 0.878, 0.769)),
    "ICU":               (18.0, 24.0, 0.0, CORR_Y0, (0.973, 0.816, 0.816)),
    "Ward":              (0.0, 8.0, CORR_Y1, H, (0.831, 0.918, 0.980)),
    "Reception":         (8.0, 14.0, CORR_Y1, H, (1.000, 0.949, 0.784)),
    "Operating_Theatre": (14.0, 24.0, CORR_Y1, H, (0.973, 0.816, 0.816)),
}
RESTRICTED = ("ICU", "Operating_Theatre")
AUTH = {"ICU": 2, "Operating_Theatre": 3}

# door on the corridor-facing wall (x of door centre)
DOOR_X = {"Pharmacy": 3.0, "Laboratory": 9.0, "Emergency": 15.0, "ICU": 21.0,
          "Ward": 4.0, "Reception": 11.0, "Operating_Theatre": 19.0}
# openings between rooms: (wall x, opening centre y)
SIDE_DOORS = [(6.0, 3.0), (12.0, 3.0), (18.0, 3.4), (8.0, 11.0), (14.0, 11.0)]
SIDE_WALLS_TOP = [6.0, 12.0, 18.0]
SIDE_WALLS_BOT = [8.0, 14.0]
STOPS = {"Pharmacy": (3.0, 4.2), "Laboratory": (9.0, 4.2), "Emergency": (15.0, 4.2), "ICU": (21.0, 4.2),
         "Ward": (4.0, 9.8), "Reception": (11.0, 9.8), "Operating_Theatre": (19.0, 9.6)}


def stop_xy(room):
    return STOPS[room]


# --------------------------------------------------------------------------- people
AGENTS = [  # id, kind, speed, phase, waypoints
    (1, "staff", 1.0, 0.0, [[3.0, 6.3], [21.0, 6.3]]),
    (2, "patient", 0.5, 3.1, [[21.0, 7.7], [4.0, 7.7]]),
    (3, "visitor", 0.7, 6.2, [[8.8, 9.8], [11.2, 11.8]]),
    (4, "staff", 0.8, 9.3, [[1.4, 10.3], [5.0, 10.3]]),
]

# --------------------------------------------------------------------------- model builder
PAL = {
    "wall": (0.93, 0.94, 0.96), "white": (0.96, 0.96, 0.97), "steel": (0.72, 0.75, 0.78),
    "dsteel": (0.45, 0.48, 0.52), "wood": (0.69, 0.50, 0.33), "lwood": (0.80, 0.66, 0.46),
    "blue": (0.25, 0.50, 0.85), "lblue": (0.62, 0.76, 0.92), "green": (0.20, 0.65, 0.40),
    "orange": (0.95, 0.60, 0.20), "red": (0.85, 0.20, 0.20), "yellow": (0.95, 0.85, 0.30),
    "purple": (0.60, 0.40, 0.75), "teal": (0.25, 0.56, 0.56), "cardboard": (0.76, 0.60, 0.40),
    "black": (0.12, 0.12, 0.14), "plant": (0.20, 0.55, 0.25), "pot": (0.55, 0.35, 0.25),
    "glass": (0.70, 0.85, 0.92), "grey": (0.80, 0.82, 0.85),
}


class Group:
    def __init__(self, name):
        self.name, self.items, self.n = name, [], 0

    def box(self, x, y, sx, sy, sz, z0=0.0, color="white", collide=False, tag="b"):
        self.items.append(("box", x, y, sx, sy, sz, z0, PAL.get(color, color), collide, tag))

    def cyl(self, x, y, r, h, z0=0.0, color="white", collide=False, tag="c"):
        self.items.append(("cyl", x, y, r, r, h, z0, PAL.get(color, color), collide, tag))

    def sdf(self):
        out = [f'    <model name="{self.name}">', '      <static>true</static>', '      <link name="link">']
        for i, (k, x, y, a, b, c, z0, col, coll, tag) in enumerate(self.items):
            nm = f"{tag}{i}"
            if k == "box":
                geom = f"<box><size>{a:.3f} {b:.3f} {c:.3f}</size></box>"
                z = z0 + c / 2
            else:
                geom = f"<cylinder><radius>{a:.3f}</radius><length>{c:.3f}</length></cylinder>"
                z = z0 + c / 2
            pose = f"<pose>{x:.3f} {y:.3f} {z:.3f} 0 0 0</pose>"
            if coll:
                out.append(f'        <collision name="{nm}">{pose}<geometry>{geom}</geometry></collision>')
            r, g, bl = col
            out.append(f'        <visual name="{nm}_v">{pose}<geometry>{geom}</geometry>'
                       f'<material><ambient>{r:.3f} {g:.3f} {bl:.3f} 1</ambient>'
                       f'<diffuse>{r:.3f} {g:.3f} {bl:.3f} 1</diffuse></material></visual>')
        out += ['      </link>', '    </model>']
        return "\n".join(out)


walls, floor, furn, shelves, props = (Group(n) for n in
                                      ("walls", "floor_zones", "furniture", "shelves", "medical_props"))
RNG = random.Random(7)
OBST = []   # (name, x0, y0, x1, y1) of every solid object, for the checker


def solid(g, name, x, y, sx, sy, sz, color, z0=0.0, collide=True):
    g.box(x, y, sx, sy, sz, z0, color, collide, name[:6])
    if collide:
        OBST.append((name, x - sx / 2, y - sy / 2, x + sx / 2, y + sy / 2))


# ---- walls --------------------------------------------------------------------
def wall_line(horizontal, fixed, lo, hi, gaps):
    """Wall along a line from lo..hi with door gaps (centres)."""
    cuts, cur = [], lo
    for gcen in sorted(gaps):
        cuts.append((cur, gcen - DOOR_W / 2))
        cur = gcen + DOOR_W / 2
    cuts.append((cur, hi))
    for a, b in cuts:
        if b - a < 0.01:
            continue
        c, ln = (a + b) / 2, b - a
        if horizontal:
            solid(walls, "wall", c, fixed, ln, WALL_T, WALL_H, "wall", collide=True)
        else:
            solid(walls, "wall", fixed, c, WALL_T, ln, WALL_H, "wall", collide=True)


def build_walls():
    wall_line(True, 0.0, -WALL_T / 2, W + WALL_T / 2, [])
    wall_line(True, H, -WALL_T / 2, W + WALL_T / 2, [])
    wall_line(False, 0.0, WALL_T / 2, H - WALL_T / 2, [])
    wall_line(False, W, WALL_T / 2, H - WALL_T / 2, [])
    top = [DOOR_X[r] for r in ROOMS if ROOMS[r][3] == CORR_Y0]
    bot = [DOOR_X[r] for r in ROOMS if ROOMS[r][2] == CORR_Y1]
    wall_line(True, CORR_Y0, WALL_T / 2, W - WALL_T / 2, top)
    wall_line(True, CORR_Y1, WALL_T / 2, W - WALL_T / 2, bot)
    for xs, y0, y1 in ((SIDE_WALLS_TOP, WALL_T / 2, CORR_Y0 - WALL_T / 2),
                       (SIDE_WALLS_BOT, CORR_Y1 + WALL_T / 2, H - WALL_T / 2)):
        for x in xs:
            wall_line(False, x, y0, y1, [dy for (wx, dy) in SIDE_DOORS if wx == x])


# ---- floor --------------------------------------------------------------------
def build_floor():
    floor.box(W / 2, H / 2, W + 14.0, H + 12.0, 0.1, -0.1, (0.76, 0.79, 0.83), True, "ground")
    floor.box(W / 2, (CORR_Y0 + CORR_Y1) / 2, W, CORR_Y1 - CORR_Y0, 0.01, 0, (0.91, 0.91, 0.88), False, "corrA")
    # dashed guide line along the corridor
    for x in [1.2 + 2 * i for i in range(11)]:
        floor.box(x, 7.0, 0.9, 0.06, 0.004, 0.01, (0.91, 0.76, 0.35), False, "dash")
    for name, (x0, x1, y0, y1, col) in ROOMS.items():
        floor.box((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0 - 0.2, y1 - y0 - 0.2, 0.01, 0, col, False, "room")
        if name in RESTRICTED:
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            for dx, dy, sx, sy in ((0, -(y1 - y0 - 0.5) / 2, x1 - x0 - 0.4, 0.12),
                                   (0, (y1 - y0 - 0.5) / 2, x1 - x0 - 0.4, 0.12),
                                   (-(x1 - x0 - 0.5) / 2, 0, 0.12, y1 - y0 - 0.4),
                                   ((x1 - x0 - 0.5) / 2, 0, 0.12, y1 - y0 - 0.4)):
                floor.box(cx + dx, cy + dy, sx, sy, 0.004, 0.01, (0.78, 0.16, 0.16), False, "warn")
    # doors: mats + coloured jambs
    for r in ROOMS:
        x = DOOR_X[r]
        y = CORR_Y0 if ROOMS[r][3] == CORR_Y0 else CORR_Y1
        floor.box(x, y, DOOR_W, 0.28, 0.004, 0.01, (0.73, 0.54, 0.32), False, "mat")
        for s_ in (-1, 1):
            floor.box(x + s_ * (DOOR_W / 2 + 0.05), y, 0.1, 0.24, 1.0, 0, ROOMS[r][4], False, "jamb")
    for wx, dy in SIDE_DOORS:
        floor.box(wx, dy, 0.28, DOOR_W, 0.004, 0.01, (0.73, 0.54, 0.32), False, "mat")
        for s_ in (-1, 1):
            floor.box(wx, dy + s_ * (DOOR_W / 2 + 0.05), 0.24, 0.1, 1.0, 0, (0.75, 0.80, 0.86), False, "jamb")
    for r in ROOMS:
        x, y = stop_xy(r)
        floor.box(x, y, 0.5, 0.5, 0.006, 0.013, (0.12, 0.64, 0.35), False, "stop")
    floor.box(DOCK[0], DOCK[1], 0.8, 0.8, 0.006, 0.013, (0.95, 0.76, 0.19), False, "dock")
    # red cross on the Emergency floor
    floor.box(15.0, 3.2, 0.9, 0.28, 0.004, 0.012, (0.85, 0.15, 0.15), False, "cross")
    floor.box(15.0, 3.2, 0.28, 0.9, 0.004, 0.012, (0.85, 0.15, 0.15), False, "cross")


# ---- reusable fixtures --------------------------------------------------------
MED_COLORS = ["white", "blue", "green", "orange", "red", "yellow", "purple", "lblue"]


def to_world(cx, cy, axis, facing, u, v):
    return (cx + u, cy + facing * v) if axis == "x" else (cx + facing * v, cy + u)


def shelf_unit(name, cx, cy, L, D, axis="x", facing=1, items="meds", tiers=4):
    """Open medicine shelving over a solid 0.5 m base cabinet.

    axis 'x': unit runs along x, front faces +y (facing=1) or -y (-1).
    axis 'y': unit runs along y, front faces +x (1) or -x (-1)."""
    def put(kind, u, v, a, b, c, z0, col, coll=False, tag="s"):
        wx, wy = to_world(cx, cy, axis, facing, u, v)
        sx, sy = (a, b) if axis == "x" else (b, a)
        if kind == "box":
            shelves.box(wx, wy, sx, sy, c, z0, col, coll, tag)
        else:
            shelves.cyl(wx, wy, a, c, z0, col, coll, tag)
    sx, sy = (L, D) if axis == "x" else (D, L)
    OBST.append((name, cx - sx / 2, cy - sy / 2, cx + sx / 2, cy + sy / 2))
    # collision-only envelope; the visible structure is built from thin parts below
    shelves.items.append(("coll", cx, cy, sx, sy, 1.9, 0.0, PAL["grey"], True, "col"))
    put("box", 0, 0, L, D, 0.5, 0.0, "white", False, "base")                       # base cabinet
    put("box", 0, 0.0, L, D, 0.03, 0.5, "steel", False, "top")                      # worktop
    put("box", 0, -D / 2 + 0.015, L, 0.03, 1.4, 0.5, "steel", False, "back")        # back panel
    for s in (-1, 1):
        put("box", s * (L / 2 - 0.015), 0, 0.03, D, 1.4, 0.5, "steel", False, "side")
    top_z = 0.53
    for t in range(tiers):
        z = 0.53 + t * 0.34
        if t:
            put("box", 0, 0, L - 0.06, D - 0.04, 0.025, z, "steel", False, "board")
            z += 0.025
        u = -L / 2 + 0.06
        while u < L / 2 - 0.12:
            if items == "meds":
                if RNG.random() < 0.55:      # carton
                    w, d, h = RNG.uniform(0.07, 0.15), RNG.uniform(0.06, min(0.14, D - 0.1)), RNG.uniform(0.09, 0.22)
                    put("box", u + w / 2, 0.0, w, d, h, z, RNG.choice(MED_COLORS), False, "med")
                else:                        # bottle with cap
                    r, h = RNG.uniform(0.028, 0.045), RNG.uniform(0.10, 0.18)
                    w = 2 * r
                    put("cyl", u + r, 0.0, r, r, h, z, RNG.choice(["orange", "white", "blue", "green"]), False, "btl")
                    put("cyl", u + r, 0.0, r * 0.8, r * 0.8, 0.035, z + h, RNG.choice(MED_COLORS), False, "cap")
            else:                            # storage cartons
                w, d, h = RNG.uniform(0.18, 0.30), RNG.uniform(0.20, D - 0.12), RNG.uniform(0.15, 0.28)
                put("box", u + w / 2, 0.0, w, d, h, z, "cardboard" if RNG.random() < 0.7 else "white", False, "box")
            u += w + RNG.uniform(0.01, 0.05)
    return top_z


def bed(name, x, y, head="N", width=0.95, length=2.0, icu=False):
    """Hospital bed, head against the wall on side `head` (N/S)."""
    sy = 1 if head == "S" else -1   # direction from head towards foot is -sy..; head at wall
    solid(furn, name, x, y, width, length, 0.5, "steel")
    furn.box(x, y, width - 0.05, length - 0.05, 0.12, 0.5, "white", False, "mattr")
    hy = y + (-1 if head == "S" else 1) * (length / 2 - 0.03)
    furn.box(x, hy, width, 0.06, 0.85, 0.0, "wood", False, "hboard")
    py = y + (-1 if head == "S" else 1) * (length / 2 - 0.25)
    furn.box(x, py, width * 0.7, 0.32, 0.08, 0.62, "lblue", False, "pillow")
    fy = y + (1 if head == "S" else -1) * 0.25
    furn.box(x, fy, width - 0.08, 1.0, 0.04, 0.62, "teal" if icu else "blue", False, "blanket")


def iv_pole(x, y):
    # solid 0.45 m stand so the 0.36 m LiDAR plane actually sees it (a bare pole is invisible)
    solid(furn, "iv", x, y, 0.3, 0.3, 0.45, "dsteel")
    furn.cyl(x, y, 0.02, 1.35, 0.45, "steel", False, "ivpole")
    furn.box(x, y, 0.28, 0.02, 0.02, 1.78, "steel", False, "ivarm")
    furn.box(x, y, 0.08, 0.04, 0.16, 1.55, "glass", False, "ivbag")


def monitor(x, y, z=0.0):
    solid(furn, "mon", x, y, 0.35, 0.3, 0.9, "dsteel")
    furn.box(x, y, 0.32, 0.04, 0.22, 0.9, "black", False, "screen")


def sink(x, y, w=0.9, d=0.5):
    solid(furn, "sink", x, y, w, d, 0.9, "steel")
    furn.box(x, y, w * 0.6, d * 0.6, 0.03, 0.9, "dsteel", False, "basin")


def plant(x, y):
    solid(furn, "plant", x, y, 0.4, 0.4, 0.4, "pot")
    furn.cyl(x, y, 0.28, 0.5, 0.4, "plant", False, "leaf")


def chair(x, y, color="blue"):
    solid(furn, "chair", x, y, 0.45, 0.45, 0.5, color)
    furn.box(x, y, 0.45, 0.06, 0.45, 0.5, color, False, "back")


def cart(name, x, y, sx, sy, color="red"):
    solid(furn, name, x, y, sx, sy, 0.8, color)
    furn.box(x, y, sx - 0.06, sy - 0.06, 0.03, 0.8, "steel", False, "ctop")


def build_props():
    # Rule: furniture only against walls; room centres stay empty; nothing beside the beds.
    # ------------------------------------------------------------ Pharmacy (0..6 x 0..5.5)
    for i, y in enumerate((1.4, 2.8, 4.2)):
        shelf_unit(f"ph_w{i}", 0.35, y, 1.2, 0.5, axis="y", facing=1)
    for i, (x, L) in enumerate(((1.8, 1.2), (3.1, 1.2), (4.4, 1.2), (5.5, 0.8))):
        shelf_unit(f"ph_s{i}", x, 0.35, L, 0.5, axis="x", facing=1)
    solid(furn, "ph_counter", 1.25, 5.05, 1.3, 0.7, 0.95, "lwood")
    furn.box(1.25, 5.05, 1.38, 0.78, 0.04, 0.95, "white", False, "ctop")
    furn.box(0.95, 5.0, 0.3, 0.25, 0.25, 0.99, "black", False, "pc")             # dispensing PC
    solid(furn, "ph_fridge", 5.5, 5.0, 0.8, 0.8, 1.7, "white")                  # vaccine fridge
    furn.box(5.5, 4.58, 0.7, 0.02, 1.6, 0.05, "lblue", False, "fdoor")
    cart("ph_cart", 5.45, 1.4, 0.5, 0.8, "teal")                                  # medication trolley

    # ------------------------------------------------------------ Laboratory (6..12 x 0..5.5)
    solid(furn, "lab_bench_n", 8.75, 0.45, 5.3, 0.7, 0.9, "steel")
    furn.box(8.75, 0.45, 5.4, 0.75, 0.04, 0.9, "black", False, "btop")
    for i in range(4):                                                           # microscopes
        furn.box(6.9 + i * 0.95, 0.45, 0.16, 0.2, 0.3, 0.94, "dsteel", False, "mic")
        furn.cyl(6.9 + i * 0.95, 0.45, 0.04, 0.12, 1.24, "black", False, "lens")
    for i in range(4):                                                           # sample tube racks
        x = 10.2 + i * 0.28
        furn.box(x, 0.45, 0.22, 0.4, 0.05, 0.94, "white", False, "rack")
        for j in range(3):
            furn.cyl(x - 0.06 + j * 0.06, 0.45, 0.012, 0.09, 0.99, RNG.choice(MED_COLORS), False, "tube")
    solid(furn, "lab_fridge", 11.1, 5.0, 1.4, 0.8, 1.8, "white")                 # sample fridge
    furn.box(11.1, 4.58, 1.3, 0.02, 1.7, 0.05, "lblue", False, "fdoor")
    solid(furn, "lab_centrifuge", 7.0, 5.0, 1.4, 0.8, 0.9, "steel")              # centrifuge bench
    furn.cyl(7.0, 5.0, 0.22, 0.25, 0.9, "grey", False, "cfuge")
    shelf_unit("lab_e", 11.65, 1.45, 1.1, 0.5, axis="y", facing=-1, tiers=3)

    # ------------------------------------------------------------ Emergency (12..18 x 0..5.5): 2 beds
    for i, x in enumerate((13.1, 16.9)):
        bed(f"er_bed{i}", x, 1.1, head="S", width=0.95)
    solid(furn, "er_triage", 12.8, 5.05, 1.2, 0.7, 0.9, "lwood")
    furn.box(12.8, 5.05, 1.28, 0.78, 0.04, 0.9, "white", False, "ctop")
    cart("er_crash", 13.85, 5.05, 0.5, 0.7, "red")
    furn.box(13.85, 5.05, 0.4, 0.5, 0.05, 0.84, "yellow", False, "defib")
    shelf_unit("er_sup", 17.1, 5.2, 1.4, 0.4, axis="x", facing=-1, tiers=3)

    # ------------------------------------------------------------ ICU (18..24 x 0..5.5): 2 beds, restricted
    for i, x in enumerate((19.1, 22.9)):
        bed(f"icu_bed{i}", x, 1.1, head="S", width=0.95, icu=True)
    shelf_unit("icu_med", 23.65, 3.8, 1.2, 0.5, axis="y", facing=-1, tiers=4)     # locked medication cabinet
    sink(18.8, 5.15, 1.0, 0.5)

    # ------------------------------------------------------------ Ward (0..8 x 8.5..14): 2 beds
    for i, x in enumerate((1.0, 7.0)):
        bed(f"wd_bed{i}", x, 12.9, head="N", width=0.95)
    solid(furn, "wd_nurse", 6.7, 9.05, 1.8, 0.7, 0.95, "lwood")
    furn.box(6.7, 9.05, 1.88, 0.78, 0.04, 0.95, "white", False, "ctop")
    cart("wd_medcart", 0.45, 9.8, 0.5, 0.8, "teal")
    sink(0.35, 11.0, 0.5, 0.8)

    # ------------------------------------------------------------ Reception (8..14 x 8.5..14)
    solid(furn, "rc_desk", 11.0, 13.5, 4.0, 0.8, 0.95, "lwood")
    furn.box(11.0, 13.5, 4.08, 0.88, 0.04, 0.95, "white", False, "ctop")
    furn.box(10.0, 13.5, 0.35, 0.25, 0.25, 0.99, "black", False, "pc")
    furn.box(12.0, 13.5, 0.35, 0.25, 0.25, 0.99, "black", False, "pc")
    for i in range(3):
        chair(13.65, 12.475 + i * 0.55, "teal")
    plant(8.4, 8.9)
    plant(13.6, 8.9)

    # ------------------------------------------------------------ Operating Theatre (14..24 x 8.5..14), restricted
    # everything on the east / south / west walls, the middle of the room is empty
    solid(furn, "ot_table", 23.35, 11.2, 0.7, 2.0, 0.85, "steel")
    furn.box(23.35, 11.2, 0.6, 1.9, 0.08, 0.85, "teal", False, "pad")
    solid(furn, "ot_anesth", 23.35, 12.7, 0.7, 0.7, 1.3, "dsteel")
    furn.box(23.35, 12.35, 0.5, 0.04, 0.3, 1.3, "black", False, "screen")
    furn.cyl(23.35, 11.2, 0.45, 0.04, 2.1, "yellow", False, "lamp")                # surgical light over the table
    furn.cyl(23.7, 11.2, 0.02, 0.7, 2.14, "dsteel", False, "lamparm")
    cart("ot_tray", 23.6, 9.4, 0.6, 0.8, "steel")
    sink(14.45, 13.05, 0.5, 1.4)                                                  # scrub sinks
    shelf_unit("ot_cab0", 16.25, 13.7, 2.5, 0.4, axis="x", facing=-1, tiers=4)
    shelf_unit("ot_cab1", 20.25, 13.7, 2.5, 0.4, axis="x", facing=-1, tiers=4)

    # ------------------------------------------------------------ Corridor
    solid(furn, "bench_e", 23.65, 7.0, 0.5, 1.6, 0.5, "blue")
    plant(0.4, 5.9)
    plant(0.4, 8.1)


# --------------------------------------------------------------------------- output
def write_sdf(path):
    head = f'''<?xml version="1.0" ?>
<!-- ARC hospital (compact): generated by tools/make_world_compact.py.
     {W:.0f} x {H:.0f} m building, 7 departments (ICU and Operating Theatre restricted), 12 openings of 2.2 m.
     Medicine shelving, beds, benches and equipment added; layout, stops and
     people routes are generated together so they cannot drift apart.
     Boxes and cylinders only (low poly). -->
<sdf version="1.9">
  <world name="arc_hospital">
    <physics name="1ms" type="ignored">
      <max_step_size>0.001</max_step_size>
      <real_time_factor>1.0</real_time_factor>
    </physics>

    <plugin filename="gz-sim-physics-system" name="gz::sim::systems::Physics"/>
    <plugin filename="gz-sim-user-commands-system" name="gz::sim::systems::UserCommands"/>
    <plugin filename="gz-sim-scene-broadcaster-system" name="gz::sim::systems::SceneBroadcaster"/>
    <plugin filename="gz-sim-sensors-system" name="gz::sim::systems::Sensors">
      <render_engine>ogre2</render_engine>
    </plugin>
    <plugin filename="gz-sim-imu-system" name="gz::sim::systems::Imu"/>

    <scene>
      <ambient>0.55 0.55 0.58 1</ambient>
      <background>0.72 0.80 0.88 1</background>
    </scene>

    <light type="directional" name="sun">
      <cast_shadows>true</cast_shadows>
      <pose>12 7 12 0 0 0</pose>
      <diffuse>0.85 0.85 0.85 1</diffuse>
      <specular>0.2 0.2 0.2 1</specular>
      <direction>-0.5 0.2 -0.9</direction>
    </light>
'''
    parts = [head]
    for g in (floor, walls, furn, shelves, props):
        if not g.items:
            continue
        # floor group: ground box needs a collision but no separate name clash
        txt = g.sdf()
        parts.append(txt.replace("<collision name=\"coll", "<collision name=\"coll"))
    parts.append("  </world>\n</sdf>\n")
    out = "\n".join(parts)
    # "coll" items are collision-only envelopes (no visual): fix their rendering
    return out


def sdf_group(g):
    """Variant of Group.sdf that supports collision-only 'coll' items."""
    out = [f'    <model name="{g.name}">', '      <static>true</static>', '      <link name="link">']
    for i, (k, x, y, a, b, c, z0, col, coll, tag) in enumerate(g.items):
        nm = f"{tag}{i}"
        if k in ("box", "coll"):
            geom = f"<box><size>{a:.3f} {b:.3f} {c:.3f}</size></box>"
        else:
            geom = f"<cylinder><radius>{a:.3f}</radius><length>{c:.3f}</length></cylinder>"
        pose = f"<pose>{x:.3f} {y:.3f} {z0 + c / 2:.3f} 0 0 0</pose>"
        if coll:
            out.append(f'        <collision name="{nm}">{pose}<geometry>{geom}</geometry></collision>')
        if k != "coll":
            r, g_, bl = col
            out.append(f'        <visual name="{nm}_v">{pose}<geometry>{geom}</geometry>'
                       f'<material><ambient>{r:.3f} {g_:.3f} {bl:.3f} 1</ambient>'
                       f'<diffuse>{r:.3f} {g_:.3f} {bl:.3f} 1</diffuse></material></visual>')
    out += ['      </link>', '    </model>']
    return "\n".join(out)


Group.sdf = sdf_group


def constants():
    ox, oy = SPAWN
    lines = ["# --- paste into robot_workshop/hospital_nav_core.py (map frame = world - (1.5, 7.0)) ---", "PLACES = {"]
    dx, dy = DOCK
    lines.append(f'    "Dock": ({dx - ox:.1f}, {dy - oy:.1f}),')
    for r in ROOMS:
        x, y = stop_xy(r)
        lines.append(f'    "{r}": ({x - ox:.1f}, {y - oy:.1f}),')
    lines.append("}")
    lines.append("# --- robot_workshop/restricted_zones.py ---")
    for r in RESTRICTED:
        x0, x1, y0, y1, _ = ROOMS[r]
        lines.append(f'    RestrictedZone("{r}", {AUTH[r]}, '
                     f'{x0 + 0.1 - ox:.2f}, {y0 + 0.1 - oy:.2f}, {x1 - 0.1 - ox:.2f}, {y1 - 0.1 - oy:.2f}),')
    return "\n".join(lines)


# --------------------------------------------------------------------------- checks
def rasterize(res=0.05, inflate=0.0):
    nx, ny = int(W / res), int(H / res)
    g = [[False] * nx for _ in range(ny)]
    for _, x0, y0, x1, y1 in OBST:
        x0, y0, x1, y1 = x0 - inflate, y0 - inflate, x1 + inflate, y1 + inflate
        for j in range(max(0, int(y0 / res)), min(ny, int(y1 / res) + 1)):
            for i in range(max(0, int(x0 / res)), min(nx, int(x1 / res) + 1)):
                g[j][i] = True
    return g, nx, ny


def dist_to_obst(x, y, skip_walls=False):
    best = 1e9
    for n, x0, y0, x1, y1 in OBST:
        if skip_walls and n.startswith("wall"):
            continue
        dx = max(x0 - x, 0, x - x1)
        dy = max(y0 - y, 0, y - y1)
        best = min(best, math.hypot(dx, dy))
    return best


def check():
    ok = True

    def fail(msg):
        nonlocal ok
        ok = False
        print("FAIL:", msg)

    # 1. props must not overlap each other (shelf envelopes / furniture), walls excluded
    props_only = [o for o in OBST if not o[0].startswith("wall")]
    for i, a in enumerate(props_only):
        for b in props_only[i + 1:]:
            if a[1] < b[3] - 1e-6 and b[1] < a[3] - 1e-6 and a[2] < b[4] - 1e-6 and b[2] < a[4] - 1e-6:
                if {a[0], b[0]} == {"st_pallet", "st_crate"}:
                    continue
                fail(f"overlap {a[0]} / {b[0]}")
    # 2. props inside their room (not poking through walls)
    for n, x0, y0, x1, y1 in props_only:
        if x0 < 0.1 - 1e-6 or y0 < 0.1 - 1e-6 or x1 > W - 0.1 + 1e-6 or y1 > H - 0.1 + 1e-6:
            fail(f"{n} outside building")
    for w in [o for o in OBST if o[0].startswith("wall")]:
        for n, x0, y0, x1, y1 in props_only:
            if w[1] < x1 - 1e-6 and x0 < w[3] - 1e-6 and w[2] < y1 - 1e-6 and y0 < w[4] - 1e-6:
                fail(f"{n} intersects wall at ({w[1]:.2f},{w[2]:.2f})-({w[3]:.2f},{w[4]:.2f})")
    # 3. stops, dock and spawn clearance
    for r in ROOMS:
        x, y = stop_xy(r)
        d = dist_to_obst(x, y)
        if d < 0.6:
            fail(f"stop {r} only {d:.2f} m from an obstacle")
    for nm, p, lim in (("dock", DOCK, 0.6), ("spawn", SPAWN, 0.8)):
        d = dist_to_obst(*p)
        if d < lim:
            fail(f"{nm} only {d:.2f} m from an obstacle")
    # 4. doorways passable
    for r in ROOMS:
        x = DOOR_X[r]
        y = CORR_Y0 if ROOMS[r][3] == CORR_Y0 else CORR_Y1
        for dy in (-0.9, -0.5, 0.0, 0.5, 0.9):
            if dist_to_obst(x, y + dy, skip_walls=True) < 0.45:
                fail(f"door of {r} obstructed ({x},{y + dy})")
    for wx, dy in SIDE_DOORS:
        for s in (-0.9, -0.5, 0.0, 0.5, 0.9):
            if dist_to_obst(wx + s, dy, skip_walls=True) < 0.45:
                fail(f"side door ({wx},{dy}) obstructed at {s}")
    # 5. people routes: >= 0.5 m clear of every prop and wall (people are 0.25 radius)
    for aid, kind, sp, ph, wps in AGENTS:
        for (ax, ay), (bx, by) in zip(wps, wps[1:]):
            n = max(2, int(math.hypot(bx - ax, by - ay) / 0.1))
            for k in range(n + 1):
                x, y = ax + (bx - ax) * k / n, ay + (by - ay) * k / n
                d = dist_to_obst(x, y)
                if d < 0.5:
                    fail(f"agent {aid} passes {d:.2f} m from obstacle at ({x:.2f},{y:.2f})")
                    break
    # 6. connectivity for a robot with 0.40 m inflation, dock -> every stop
    res = 0.05
    g, nx, ny = rasterize(res, inflate=0.40)
    start = (int(DOCK[0] / res), int(DOCK[1] / res))
    seen = {start}
    q = deque([start])
    while q:
        i, j = q.popleft()
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            a, b = i + di, j + dj
            if 0 <= a < nx and 0 <= b < ny and not g[b][a] and (a, b) not in seen:
                seen.add((a, b))
                q.append((a, b))
    for r in ROOMS:
        x, y = stop_xy(r)
        if (int(x / res), int(y / res)) not in seen:
            fail(f"stop {r} unreachable from dock with 0.40 m inflation")
    print("checks:", "ALL PASSED" if ok else "FAILURES ABOVE",
          f"({len(OBST)} solids, {sum(len(g.items) for g in (floor, walls, furn, shelves, props))} primitives)")
    return ok


def png(path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    fig, ax = plt.subplots(figsize=(15, 9))
    for name, (x0, x1, y0, y1, col) in ROOMS.items():
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, color=col, zorder=0))
        ax.text((x0 + x1) / 2, y1 - 0.45 if y0 < 5 else y0 + 0.35, name.replace("_", " "), ha="center", fontsize=8, zorder=5)
    ax.add_patch(Rectangle((0, CORR_Y0), W, CORR_Y1 - CORR_Y0, color=(0.91, 0.91, 0.88), zorder=0))
    for n, x0, y0, x1, y1 in OBST:
        c = "#555" if n.startswith("wall") else "#b07a45"
        if n.startswith(("ph_w", "ph_s", "lab_e", "er_sup", "icu_med", "ot_cab")):
            c = "#2b9d6e"
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, color=c, zorder=2))
    for aid, kind, sp, ph, wps in AGENTS:
        ax.plot(*zip(*wps), "--", color="#d33", lw=1.2, zorder=3)
        ax.text(*wps[0], str(aid), color="#d33", fontsize=8, zorder=6)
    for r in ROOMS:
        x, y = stop_xy(r)
        ax.plot(x, y, "s", color="#1fa35a", ms=5, zorder=4)
    ax.plot(*DOCK, "s", color="#f2c200", ms=6, zorder=4)
    ax.plot(*SPAWN, "x", color="k", ms=8, zorder=6)
    ax.set_xlim(-0.5, W + 0.5)
    ax.set_ylim(-0.5, H + 0.5)
    ax.set_aspect("equal")
    ax.set_title("ARC hospital 24x14 m: brown = furniture, green = medicine shelving/racks, red dashed = people routes")
    fig.savefig(path, dpi=110, bbox_inches="tight")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "..", "src", "bemo_control",
                                                  "worlds", "arc_hospital.sdf"))
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--png")
    a = ap.parse_args()
    build_walls()
    build_floor()
    build_props()
    with open(a.out, "w") as f:
        f.write(write_sdf(a.out))
    print("wrote", os.path.abspath(a.out))
    print(constants())
    ok = check() if a.check else True
    if a.png:
        png(a.png)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()

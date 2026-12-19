#!/usr/bin/env python3
"""
Gravity Teaser: week-2 formats (Dec 2026).

Box videos use a NARROWER box than box.py (user: the wide box hid under the
TikTok like/comment buttons). Height stays the same.

  mega    "CAN 1 BALL SNAP 1,000 STRINGS?"  x2 -> x5 zone -> MEGA BALL (snaps 6 per hit) -> 3 steel
  timer   "400 STRINGS IN 60 SECONDS?"      big countdown, x3 at 30s left, x10 for the last 10s
  core    "CAN 1 BALL DROP THE CORE?"        circle: gold core hangs on 360 strings (spokes),
                                             balls cut the spokes from the bottom up, last 3 are steel,
                                             the core falls and smashes

  python3 box2.py --video timer --scan --range 1,60
  python3 box2.py --video timer --seed 7 --palette ice --out ../videos/w2/timer.mp4
"""
import argparse, math, random

import numpy as np
import box as bx
from box import (W, H, FPS, SUB, DT, YEL, WHITE, GOLD, RED, GREY, Zone, Parts, Climb, Show, text, render)
import cpbase as cb
import pygame

BOX_S1 = (200, 880, 345, 1640)  # 20 Dec samples: 680 wide (box.py was 1000)
BOXN = (170, 910, 395, 1595)    # user 20 Dec: a little wider, a little shorter (740 x 1200)
TUNE = {}


def draw_labels(self, surf, font, t):
    """zone labels stacked upward when two zones overlap (the narrow box makes that common)"""
    placed = []
    for z in self.zones:
        if not z.on or z.kind == "lava":
            continue
        a, b = z.span(t, self.x0, self.x1)
        c = (a + b) / 2
        y = self.y1 - 34
        while any(abs(c - pc) < 80 and abs(y - py) < 40 for pc, py in placed):
            y -= 46
        placed.append((c, y))
        text(surf, font, f"x{z.mult}", 40 if z.mult < 5 else 52, z.col, (c, y), shadow=False)
    for k in range(max(self.cur, self.n - self.ns), self.n):
        if k == self.cur:
            text(surf, font, f"STEEL: {self.hp[k]} HITS", 40, WHITE, ((self.x0 + self.x1) / 2, self.sy[k] + 34))


Climb.draw_labels = draw_labels


# ------------------------------------------------------------------ 1) mega ball
class Mega(Show):
    hook = "CAN 1 BALL SNAP 1,000 STRINGS?"

    def __init__(self, seed, palette):
        super().__init__(seed, palette)
        th = self.theme
        r = self.rng
        colfn = (lambda f: cb.hue_col(0.8 * (1 - f) + th.h0 * 0.2, 0.85, 1.0)) if th.rainbow else \
            (lambda f: th.grad(1 - f))
        T = TUNE
        self.zone2 = Zone(2, T.get("z2", 70), r.uniform(0.45, 0.65), r.random() * 6.28, th.accent)
        self.zone5 = Zone(5, T.get("z5", 40), r.uniform(0.8, 1.0), r.random() * 6.28, (255, 70, 220))
        n = self.n = int(T.get("n", 1000))
        self.hook = (f"CAN 1 BALL SNAP {n:,} STRINGS?", f"1 BALL vs {n:,} STRINGS")[int(T.get("hook", 0))]
        self.box = Climb(self, BOXN, n, int(T.get("wall", 470)), colfn, seed * 7 + 3, br=13, zones=[self.zone2],
                         steel=T.get("steel", (30, 45, 70)), gain=T.get("gain", 1.025), add=T.get("add", 10),
                         damp=T.get("damp", 0.3), maxb=55)
        self.r2, self.r3 = T.get("r2", 20.0), T.get("r3", 40.0)
        self.round = 1
        self.mega = None
        self.mr = 40
        self.mk = int(T.get("mk", 6))

    def step(self, dt):
        b = self.box
        b.step(dt)
        if self.round == 1 and self.t >= self.r2:
            self.round = 2
            b.zones.append(self.zone5)
            self.popup("ROUND 2:  x5 ZONE!", (255, 90, 230), 1.6, 80)
            self.audio.add(self.t, "double", self.sfx.note(14), 1.0)
            self.log.append(("r2", round(self.t, 2)))
        elif self.round == 2 and self.t >= self.r3:
            self.round = 3
            self.mega = np.array([(b.x0 + b.x1) / 2, b.y1 - 200, b.rng.uniform(-250, 250), -b.vmax * 0.6])
            self.popup("ROUND 3:  MEGA BALL!", (60, 255, 160), 1.6, 80)
            self.audio.add(self.t, "double", self.sfx.note(16), 1.1)
            self.flash = 0.6
            self.log.append(("r3", round(self.t, 2), b.left()))
        if self.mega is not None:
            self.step_mega(dt)
        if self.round == 3 and b.left() == 3 and not getattr(self, "steel_said", False):
            self.steel_said = True
            self.popup("3 STEEL STRINGS LEFT!", (220, 230, 255), 1.6, 72)
            self.log.append(("steel", round(self.t, 2)))
        if b.done() and self.win_t is None:
            self.win(f"ALL {self.n:,} SNAPPED!")
            self.zone2.on = self.zone5.on = False
            self.mega = None

    def step_mega(self, dt):
        b, m, R = self.box, self.mega, self.mr
        m[3] += b.g * dt
        m[0] += m[2] * dt
        m[1] += m[3] * dt
        if m[0] < b.x0 + R or m[0] > b.x1 - R:
            m[0] = min(max(m[0], b.x0 + R), b.x1 - R)
            m[2] = -m[2]
        if m[1] > b.y1 - R:
            m[1] = b.y1 - R
            m[3] = -b.vmax * 0.98
            self.audio.add(self.t, "bounce", self.sfx.note(1, -1), 0.5, b.pan(m[0]))
        if b.cur < b.n and m[3] < 0 and m[1] - R <= b.sy[b.cur]:
            if b.hp[b.cur] > 1:
                b.hp[b.cur] = max(1, b.hp[b.cur] - 3)
                b.steel_fx = 1.0
                self.audio.add(self.t, "hit", self.sfx.note(13), 1.0, b.pan(m[0]))
                self.shake = max(self.shake, 0.25)
                self.on_steel(b)
            else:
                k = min(self.mk, b.n - b.ns - b.cur) if b.cur < b.n - b.ns else 1
                for j in range(k):
                    b.snap(b.cur, m[0] + b.rng.uniform(-60, 60), m[3], ropes=(j == 0))
                    b.cur += 1
                self.shake = max(self.shake, 0.15)
            m[1] = b.sy[min(b.cur, b.n - 1)] + R
            m[3] = abs(m[3]) * 0.35
            m[2] += b.rng.uniform(-120, 120)

    def on_steel(self, box):
        if box.left() == 1 and box.hp[box.cur] in (9, 3):
            self.popup("SO CLOSE!", RED, 0.9, 100)

    def draw_world(self, surf):
        b = self.box
        b.draw(surf, self.t)
        if self.mega is not None:
            p = self.mega[:2]
            c = cb.hue_col(self.t * 0.3, 0.7, 1.0)
            pygame.draw.circle(surf, c, p, self.mr)
            pygame.draw.circle(surf, (255, 255, 255), p, self.mr * 0.55)
        b.draw_frame(surf)

    def draw_crisp(self, surf, font):
        self.box.draw_labels(surf, font, self.t)
        if self.mega is not None and self.t - self.r3 < 3:
            text(surf, font, f"x{self.mk}", 34, (0, 0, 0), self.mega[:2], shadow=False)

    def hud(self, surf, font):
        b = self.box
        text(surf, font, self.hook, 70, YEL, (W // 2, 140))
        self.counter(surf, font, 250, b.nb() + (self.mega is not None), "BALLS", self.cpop)
        text(surf, font, f"ROUND {self.round}/3", 44, WHITE, (W // 2, 238))
        self.counter(surf, font, 830, b.left(), "STRINGS LEFT")
        self.bar(surf, 1 - b.left() / b.n)


# ------------------------------------------------------------------ 2) 60 second timer
class Timer(Show):
    hook = "400 STRINGS IN 60 SECONDS?"
    LIMIT = 60.0

    def __init__(self, seed, palette):
        super().__init__(seed, palette)
        th = self.theme
        r = self.rng
        colfn = (lambda f: cb.hue_col(0.75 * f + th.h0, 0.85, 1.0)) if th.rainbow else (lambda f: th.grad(f))
        T = TUNE
        self.zone2 = Zone(2, T.get("z2", 75), r.uniform(0.5, 0.7), r.random() * 6.28, th.accent)
        self.zone3 = Zone(3, T.get("z3", 55), r.uniform(0.8, 1.0), r.random() * 6.28, (80, 200, 255))
        self.zone10 = Zone(10, T.get("z10", 60), r.uniform(1.1, 1.3), r.random() * 6.28, (60, 255, 140))
        # 400 strings spread over a tall 620 px wall, so each one is a visible rubber band
        n = int(T.get("n", 400))
        self.hook = (f"{n} STRINGS IN 60 SECONDS?", "CAN 1 BALL BEAT THE CLOCK?")[int(T.get("hook", 0))]
        self.box = Climb(self, BOXN, n, int(T.get("wall", 580)), colfn, seed * 11 + 2, br=13, zones=[self.zone2],
                         gain=T.get("gain", 1.02), add=T.get("add", 8), damp=T.get("damp", 0.35),
                         maxb=int(T.get("maxb", 45)))
        self.stage = 0
        self.lost = False
        self.tick = 0

    def remain(self):
        return max(0.0, self.LIMIT - self.t)

    def step(self, dt):
        b = self.box
        if self.win_t is None and not self.lost:
            b.step(dt)
        else:
            b.ropes.step(dt)
            b.parts.step(dt)
        rem = self.remain()
        if self.stage == 0 and rem <= 30:
            self.stage = 1
            b.zones.append(self.zone3)
            self.popup("30 SECONDS LEFT:  x3 ZONE!", (80, 200, 255), 1.6, 70)
            self.audio.add(self.t, "double", self.sfx.note(13), 1.0)
            self.log.append(("x3", round(self.t, 2), b.left()))
        elif self.stage == 1 and rem <= 10:
            self.stage = 2
            b.zones.append(self.zone10)
            self.popup("LAST 10 SECONDS:  x10!", (60, 255, 140), 1.6, 76)
            self.audio.add(self.t, "double", self.sfx.note(16), 1.1)
            self.flash = 0.5
            self.log.append(("x10", round(self.t, 2), b.left()))
        if self.win_t is None and rem <= 10 and int(rem) < self.tick - 0 and rem > 0:
            pass
        sec = int(math.ceil(rem))
        if self.win_t is None and sec != self.tick:
            self.tick = sec
            if sec <= 10:
                self.audio.add(self.t, "hit", self.sfx.note(14 if sec <= 3 else 11), 0.55)
        if b.done() and self.win_t is None:
            self.win(f"DONE WITH {rem:.1f}s LEFT!")
            self.log.append(("left", round(rem, 2)))
            for z in b.zones:
                z.on = False
        elif rem <= 0 and self.win_t is None and not self.lost:
            self.lost = True
            self.log.append(("lost", b.left()))
            self.done = True

    def draw_world(self, surf):
        self.box.draw(surf, self.t)
        rem = self.remain() if self.win_t is None else self.LIMIT - self.win_t
        col = (70, 75, 100) if rem > 10 or self.win_t is not None else \
            cb.lerp_col((90, 20, 30), (255, 40, 60), 0.5 + 0.5 * math.cos(self.t * 12))
        self.box.draw_frame(surf, col)

    def draw_crisp(self, surf, font):
        self.box.draw_labels(surf, font, self.t)

    def hud(self, surf, font):
        b = self.box
        text(surf, font, self.hook, 70, YEL, (W // 2, 140))
        self.counter(surf, font, 200, b.nb(), "BALLS", self.cpop, size=80)
        rem = self.remain() if self.win_t is None else self.LIMIT - self.win_t
        col = WHITE if rem > 10 else (RED if rem > 3 or int(self.t * 8) % 2 else (255, 160, 170))
        pulse = 0.0
        if rem <= 10 and self.win_t is None:
            pulse = max(0.0, 1 - (math.ceil(rem) - rem) * 4) if False else (1 - (rem % 1.0)) * 0.0
        text(surf, font, f"{rem:.1f}", int(104 * (1 + pulse)), col, (W // 2, 238))
        text(surf, font, "SECONDS", 26, GREY, (W // 2, 300), shadow=False)
        self.counter(surf, font, 880, b.left(), "STRINGS LEFT", size=80)
        self.bar(surf, 1 - b.left() / b.n)


# ------------------------------------------------------------------ 3) circle core
class Core(Show):
    hook = "CAN 1 BALL DROP THE CORE?"
    CX, CY, R, RC = 540, 1000, 395, 78

    def __init__(self, seed, palette):
        super().__init__(seed, palette)
        th = self.theme
        r = self.rng
        T = TUNE
        self.N = int(T.get("n", 360))
        hk = int(T.get("hook", 0))
        self.hook, self.win_msg = [("CAN 1 BALL DROP THE CORE?", "THE CORE FELL!"),
                                   ("WILL THE GOLD STAR FALL?", "THE STAR FELL!"),
                                   (f"CAN IT CUT ALL {self.N} STRINGS?", f"ALL {self.N} CUT!"),
                                   (f"1 BALL vs {self.N} STRINGS", "THE CORE FELL!")][hk]
        gap = math.radians(T.get("gap", 34))
        down = math.pi / 2
        # spokes sorted by angle, spanning the circle except a small gap at the bottom
        self.ang = np.linspace(down + gap / 2, down + 2 * math.pi - gap / 2, self.N)
        self.col = [cb.hue_col(th.h0 + 0.9 * k / self.N, 0.85, 1.0) if th.rainbow else
                    th.grad(abs(k / self.N * 2 - 1)) for k in range(self.N)]
        self.hp = np.ones(self.N, int)
        self.iL, self.iR = 0, self.N - 1           # lowest uncut spoke on each side
        # cleared region: (ang[iR]-2pi, ang[iL]) i.e. around 'down'
        self.g = r.uniform(1500, 1650)
        self.br = 14
        self.gain, self.add = T.get("gain", 1.06), T.get("add", 15)
        self.vmax = T.get("vmax", 1750)
        a = down + r.uniform(-0.15, 0.15)
        p0 = (self.CX + math.cos(a) * 300, self.CY + math.sin(a) * 300)
        self.balls = np.array([[p0[0], p0[1], r.uniform(-200, 200), -200.0]])
        self.bhue = np.array([r.random()])
        self.trail = [self.balls[:, :2].copy()]
        self.zones = []          # rim arcs: [mult, centre angle, half width, speed, col, on]
        self.maxb = int(T.get("maxb", 40))
        self.round = 1
        self.r2, self.r3 = T.get("r2", 20.0), T.get("r3", 40.0)
        self.pieces = []         # snapped halves: [pivot x, y, angle, angvel, length, col, age]
        self.parts = Parts()
        self.steel = False
        self.core = None         # falling core [x, y, vx, vy]
        self.sway = 0.0
        self.cut = 0
        self.steel_fx = 0.0

    def left(self):
        return self.iR - self.iL + 1

    def pan(self, x):
        return (x - W / 2) / (W / 2) * 0.8

    # --- events
    def cut_spoke(self, k, bx_, by_):
        a = self.ang[k]
        ca, sa = math.cos(a), math.sin(a)
        rho = min(max((bx_ - self.CX) * ca + (by_ - self.CY) * sa, self.RC + 10), self.R - 10)
        c = self.col[k]
        if not self.dry:
            # inner half hangs from the core, outer half from the rim
            self.pieces.append([self.CX + ca * self.RC, self.CY + sa * self.RC, a, 0.0, rho - self.RC, c, 0.0])
            self.pieces.append([self.CX + ca * self.R, self.CY + sa * self.R, a + math.pi, 0.0, self.R - rho, c, 0.0])
            self.audio.add(self.t, "snap", self.sfx.note(int(self.cut / self.N * 14) + 2), 0.7, self.pan(bx_))
        self.cut += 1
        self.sway += 0.02

    def on_mult(self, mult, x):
        self.cpop = 1.0
        if mult >= 5 or self.rng.random() < 0.3:
            self.audio.add(self.t, "double", self.sfx.note(10 + min(mult, 10)), 0.6 + 0.04 * mult, self.pan(x))

    def add_balls(self, i, k):
        k = min(k, self.maxb - len(self.balls))
        if k <= 0:
            return
        b = self.balls[i]
        new = np.repeat(b[None, :], k, 0)
        for j in range(k):
            a = self.rng.uniform(0, 6.283)
            new[j, 2] = b[2] * 0.5 + math.cos(a) * 350
            new[j, 3] = b[3] - abs(math.sin(a)) * 150
        self.balls = np.vstack([self.balls, new])
        self.bhue = np.concatenate([self.bhue, [(self.bhue[i] + 0.37 * (j + 1)) % 1 for j in range(k)]])
        self.trail = [np.vstack([tr, np.repeat(tr[i:i + 1], k, 0)]) for tr in self.trail]

    # --- physics
    def step(self, dt):
        self.parts.step(dt)
        for p in self.pieces:
            # pendulum: angle measured like screen angle; gravity pulls toward pi/2
            p[3] += (math.cos(p[2]) * 9.0 - p[3] * 0.6) * dt * 1.0
            p[2] += p[3] * dt
            p[6] += dt
        self.pieces = [p for p in self.pieces if p[6] < 1.6]
        self.sway *= (1 - dt * 1.5)
        if self.core is not None:
            self.step_core(dt)
            return
        if self.win_t is not None:
            return
        t = self.t
        if self.round == 1 and t >= self.r2:
            self.round = 2
            self.maxb = int(TUNE.get("mb2", 7))
            self.zones.append([2, math.pi / 2, TUNE.get("z2", 0.26), self.rng.uniform(0.5, 0.7),
                               self.theme.accent, True, self.rng.random() * 6.28])
            self.popup("ROUND 2:  x2 RIM!", self.theme.accent, 1.6, 80)
            self.audio.add(t, "double", self.sfx.note(14), 1.0)
            self.log.append(("r2", round(t, 2), self.left()))
        elif self.round == 2 and t >= self.r3:
            self.round = 3
            self.maxb = int(TUNE.get("mb3", 18))
            self.zones.append([5, math.pi / 2, TUNE.get("z5", 0.13), self.rng.uniform(0.9, 1.1),
                               (255, 70, 220), True, self.rng.random() * 6.28])
            self.popup("ROUND 3:  x5 RIM!", (255, 90, 230), 1.6, 80)
            self.audio.add(t, "double", self.sfx.note(16), 1.0)
            self.log.append(("r3", round(t, 2), self.left()))
        B = self.balls
        r = self.br
        B[:, 3] += self.g * dt
        B[:, 0] += B[:, 2] * dt
        B[:, 1] += B[:, 3] * dt
        for i in range(len(B)):
            self.collide(i, B[i], r)
        if self.iL > self.iR:
            self.log.append(("free", round(t, 2)))
            self.core = np.array([self.CX, self.CY, 0.0, 0.0])
            self.popup("IT'S FALLING!", GOLD, 1.0, 96)
            self.audio.add(t, "double", self.sfx.note(16), 1.0)

    def collide(self, i, b, r):
        cx, cy = self.CX, self.CY
        dx, dy = b[0] - cx, b[1] - cy
        rho = math.hypot(dx, dy) + 1e-9
        ux, uy = dx / rho, dy / rho
        # rim
        if rho > self.R - r:
            b[0], b[1] = cx + ux * (self.R - r), cy + uy * (self.R - r)
            vn = b[2] * ux + b[3] * uy
            if vn > 0:
                b[2] -= 2 * vn * ux
                b[3] -= 2 * vn * uy
                sp = math.hypot(b[2], b[3])
                ns = min(sp * self.gain + self.add, self.vmax)
                b[2] *= ns / sp
                b[3] *= ns / sp
                phi = math.atan2(uy, ux)
                hit = None
                for z in self.zones:
                    if z[5] and abs((phi - self.zone_c(z) + math.pi) % (2 * math.pi) - math.pi) < z[2]:
                        hit = z
                        break
                if hit is not None:
                    self.add_balls(i, hit[0] - 1)
                    self.on_mult(hit[0], b[0])
                elif not self.dry:
                    self.audio.add(self.t, "bounce", self.sfx.note(3), 0.2, self.pan(b[0]))
        # core
        if rho < self.RC + r:
            b[0], b[1] = cx + ux * (self.RC + r), cy + uy * (self.RC + r)
            vn = b[2] * ux + b[3] * uy
            if vn < 0:
                b[2] -= 1.9 * vn * ux
                b[3] -= 1.9 * vn * uy
        if self.iL > self.iR:
            return
        # boundary spokes (walls until they snap)
        for side in (0, 1):
            k = self.iL if side == 0 else self.iR
            if k > self.iR or k < self.iL:
                continue
            a = self.ang[k]
            ca, sa = math.cos(a), math.sin(a)
            nx, ny = -sa, ca
            d = dx * nx + dy * ny          # = rho*sin(phi - a)
            along = dx * ca + dy * sa
            if along < self.RC - r or along > self.R + r:
                continue
            vn = b[2] * nx + b[3] * ny
            if abs(d) >= r:
                continue
            # region sits on the d<0 side of iL (smaller angles) and the d>0 side of iR
            if side == 0 and vn > 0:
                b[0] -= nx * (r + d)
                b[1] -= ny * (r + d)
            elif side == 1 and vn < 0:
                b[0] += nx * (r - d)
                b[1] += ny * (r - d)
            else:
                continue
            b[2] -= 2 * vn * nx
            b[3] -= 2 * vn * ny
            if abs(vn) < TUNE.get("vmin", 160):
                return
            if self.hp[k] > 1:
                self.hp[k] -= 1
                self.steel_fx = 1.0
                self.audio.add(self.t, "hit", self.sfx.note(12 + self.left()), 0.9, self.pan(b[0]))
                self.parts.burst(b[0], b[1], (220, 230, 255), 6, self.rng, (100, 400), 100)
                if self.left() == 1 and self.hp[k] in (8, 3):
                    self.popup("SO CLOSE!", RED, 0.9, 100)
            else:
                self.cut_spoke(k, b[0], b[1])
                if side == 0:
                    self.iL += 1
                else:
                    self.iR -= 1
                self.check_steel()
            return

    def check_steel(self):
        if self.left() <= 3 and not self.steel:
            self.steel = True
            hp = (12, 18, 24)
            for j, k in enumerate(range(self.iL, self.iR + 1)):
                self.hp[k] = hp[j % 3]
            self.popup("LAST 3 ARE STEEL!", (220, 230, 255), 1.6, 76)
            self.log.append(("steel", round(self.t, 2)))

    def zone_c(self, z):
        # rim arcs swing around the lower half of the circle
        return math.pi / 2 + math.sin(self.t * z[3] + z[6]) * 1.05

    def step_core(self, dt):
        c = self.core
        c[3] += self.g * 1.4 * dt
        c[1] += c[3] * dt
        if c[1] > self.CY + self.R - self.RC and self.win_t is None:
            c[1] = self.CY + self.R - self.RC
            x, y = c[0], c[1] + self.RC * 0.6
            for col in ((255, 210, 60), (255, 255, 200), (255, 150, 30)):
                self.parts.burst(x, y, col, 70, self.rng, (250, 1100), 500)
            self.win(self.win_msg)
            self.core_gone = True
        B = self.balls
        B[:, 3] += self.g * dt
        B[:, 0] += B[:, 2] * dt
        B[:, 1] += B[:, 3] * dt
        for i in range(len(B)):
            self.collide(i, B[i], self.br)

    # --- drawing
    def draw_world(self, surf):
        cx, cy, R, RC = self.CX, self.CY, self.R, self.RC
        t = self.t
        sw = math.sin(t * 9) * min(6, self.sway * 20)
        ccx, ccy = cx + sw, cy
        if self.core is not None:
            ccx, ccy = self.core[0], self.core[1]
        # spokes
        steel_col = (215, 225, 255)
        for k in range(self.iL, self.iR + 1):
            a = self.ang[k]
            ca, sa = math.cos(a), math.sin(a)
            st = self.hp[k] > 1 or (self.steel and True)
            col = steel_col if st else self.col[k]
            pygame.draw.line(surf, col, (ccx + ca * RC, ccy + sa * RC), (cx + ca * R, cy + sa * R), 5 if st else 2)
        for px, py, a, w, L, col, age in self.pieces:
            f = 1.0 if age < 0.8 else max(0.0, (1.6 - age) / 0.8)
            ex, ey = px + math.cos(a) * L, py + math.sin(a) * L
            for _ in range(2):
                dd = math.hypot(ex - cx, ey - cy)
                if dd > R - 3:
                    # pull the end back inside the wheel
                    k2 = 0.5
                    ex, ey = px + (ex - px) * k2, py + (ey - py) * k2
            if math.hypot(ex - cx, ey - cy) > R - 3:
                continue
            pygame.draw.line(surf, cb.scale_col(col, f), (px, py), (ex, ey), 2)
        # rim
        pygame.draw.circle(surf, (90, 95, 130), (cx, cy), R + 6, 5)
        for z in self.zones:
            if not z[5]:
                continue
            c = self.zone_c(z)
            rect = (cx - R - 8, cy - R - 8, 2 * R + 16, 2 * R + 16)
            # pygame arcs run counter-clockwise with y up, so flip the angle
            pygame.draw.arc(surf, z[4], rect, -(c + z[2]), -(c - z[2]), 12)
        # core
        if not getattr(self, "core_gone", False):
            glow = 0.75 + 0.25 * math.sin(t * 4)
            pygame.draw.circle(surf, cb.scale_col(GOLD, glow), (ccx, ccy), RC)
            pygame.draw.circle(surf, (255, 240, 170), (ccx, ccy), RC * 0.72)
            star = []
            for j in range(10):
                rr = RC * (0.55 if j % 2 == 0 else 0.24)
                aa = -math.pi / 2 + j * math.pi / 5
                star.append((ccx + math.cos(aa) * rr, ccy + math.sin(aa) * rr))
            pygame.draw.polygon(surf, (255, 170, 20), star)
        # balls
        cols = [self.theme.ball(self.bhue[i], t) for i in range(len(self.balls))]
        self.trail.append(self.balls[:, :2].copy())
        self.trail = self.trail[-(6 if len(self.balls) < 30 else 3):]
        cb.draw_balls(surf, self.balls, self.trail, cols, self.br, "core")
        self.parts.draw(surf)

    def draw_crisp(self, surf, font):
        cx, cy, R = self.CX, self.CY, self.R
        for z in self.zones:
            if z[5]:
                c = self.zone_c(z)
                text(surf, font, f"x{z[0]}", 40 if z[0] < 5 else 50, z[4],
                     (cx + math.cos(c) * (R + 50), cy + math.sin(c) * (R + 50)), shadow=False)
        if self.steel and self.iL <= self.iR:
            k = self.iL
            text(surf, font, f"STEEL: {int(self.hp[self.iL:self.iR + 1].sum())} HITS", 40, WHITE, (W // 2, cy + R + 95))

    def hud(self, surf, font):
        text(surf, font, self.hook, 72, YEL, (W // 2, 140))
        self.counter(surf, font, 230, len(self.balls), "BALLS", self.cpop)
        text(surf, font, f"ROUND {self.round}/3", 44, WHITE, (W // 2, 238))
        self.counter(surf, font, 850, max(0, self.left()), "STRINGS LEFT")
        self.bar(surf, 1 - max(0, self.left()) / self.N)


# ------------------------------------------------------------------ run
def make(video, seed, palette):
    return {"mega": Mega, "timer": Timer, "core": Core}[video](seed, palette)


def dry(video, seed, palette="rainbow", cap=75.0):
    Parts.off = True
    s = make(video, seed, palette)
    s.dry = True
    while not s.done and s.t < cap:
        for _ in range(SUB):
            s.step(DT)
            s.t += DT
        if s.win_t is not None and s.t > s.win_t + 0.05:
            break
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True, choices=["mega", "timer", "core"])
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--palette", default="rainbow")
    ap.add_argument("--scan", action="store_true")
    ap.add_argument("--range", default="1,40")
    ap.add_argument("--tune", default="", help="k=v,k=v overrides (floats)")
    ap.add_argument("--out")
    ap.add_argument("--preset", default="medium")
    a = ap.parse_args()
    for kv in filter(None, a.tune.split(",")):
        k, v = kv.split("=")
        TUNE[k] = float(v)
    if a.scan:
        lo, hi = map(int, a.range.split(","))
        for sd in range(lo, hi):
            s = dry(a.video, sd, a.palette)
            print(sd, round(s.t, 1), s.log, flush=True)
        return
    Parts.off = False
    show = make(a.video, a.seed, a.palette)
    dur = render(show, a.out, a.preset)
    print("duration", round(dur, 2), show.log)


if __name__ == "__main__":
    main()

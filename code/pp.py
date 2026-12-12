#!/usr/bin/env python3
"""
Gravity Teaser: "Which ball makes it?" (counter / tries format).

A trophy sits in the core. Gravity pulls every ball toward it. Rotating neon
rings with one gap each stand in the way. Touching a RED part of a ring kills
the ball, and the dead ball plugs that red spot (it becomes part of the ring).
So every ball gets a little deeper, until one ball reaches the trophy.
Twist at the end: every dead ball comes back to life and flies into the trophy.

1080x1920, 60 fps, own synthesized sound (reuses the ChillPill audio engine).

  python3 pp.py --cut short --out short.mp4          # one round, ~32 s
  python3 pp.py --cut long  --out long.mp4           # 3 rounds, 61-66 s
  python3 pp.py --scan 6 --lo 24 --hi 28             # find seeds for a round
"""
import argparse, math, os, random, subprocess, sys, tempfile

import numpy as np
import cpbase as cb
import pygame
import pygame.freetype as ft

W, H, FPS = 1080, 1920, 60
SUB = 4
DT = 1.0 / (FPS * SUB)
CX, CY = W // 2, 1010
NC = 180                       # angular cells per ring (2 deg each)
BALL_R = 17
TH = 14                        # ring thickness
G = 2300.0                     # radial gravity px/s^2
RED = (255, 40, 70)
YEL = (255, 222, 40)
WHITE = (255, 255, 255)
GOLD = (255, 200, 40)
FONT = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
HANDLE = "@gravityteaser"


def wrap(a):
    return a % (2 * math.pi)


class Ring:
    def __init__(self, R, rng, speed, col):
        self.R = R
        self.col = col
        self.phi = rng.uniform(0, 2 * math.pi)
        self.om = speed * rng.choice([-1, 1])
        self.cells = np.zeros(NC, np.int8)            # 0 solid, 1 red, 2 gap
        cell = 2 * math.pi / NC
        gap = max(math.radians(48), 3.0 * BALL_R / R + math.radians(18))
        g0 = rng.uniform(0, 2 * math.pi)
        self._set(g0, gap, 2)
        # red arcs: total length in px, 1-2 arcs, never over the gap
        total = min(rng.uniform(1.3, 2.3) * 220.0, 0.45 * 2 * math.pi * R)
        n = 1
        for k in range(n):
            ln = total / n / R
            start = g0 + gap / 2 + math.radians(10) + k * (2 * math.pi - gap) / n
            self._set(start + ln / 2, ln, 1, keep_gap=True)
        self.flash = 0.0
        self.plugs = []                                  # local angles of dead balls
        self.alive = True

    def _set(self, center, width, val, keep_gap=False):
        cell = 2 * math.pi / NC
        n = max(1, int(round(width / cell)))
        c0 = int(round(wrap(center) / cell)) - n // 2
        for i in range(c0, c0 + n):
            j = i % NC
            if keep_gap and self.cells[j] == 2:
                continue
            self.cells[j] = val

    def local(self, theta):
        return wrap(theta - self.phi)

    def cell_at(self, theta):
        return int(self.local(theta) / (2 * math.pi / NC)) % NC

    def is_gap(self, theta, half):
        for o in (-half, 0, half):
            if self.cells[self.cell_at(theta + o)] != 2:
                return False
        return True

    def plug(self, theta):
        loc = self.local(theta)
        self.plugs.append(loc)
        w = max(220.0 / self.R, math.radians(40))                      # each dead ball cleans ~95 px of red
        cell = 2 * math.pi / NC
        n = int(w / cell)
        c = int(loc / cell)
        for i in range(c - n // 2, c + n // 2 + 1):
            if self.cells[i % NC] == 1:
                self.cells[i % NC] = 0

    def step(self, dt):
        self.phi = wrap(self.phi + self.om * dt)
        self.flash = max(0.0, self.flash - dt * 2.5)


class Round:
    """One full attempt sequence: balls until one reaches the trophy."""

    def __init__(self, seed, nrings, speed=2.2, ramp=0.012, theme=None):
        self.seed = seed
        self.rng = random.Random(seed)
        self.theme = theme
        rmax, rmin = 480, 150
        self.rings = []
        for k in range(nrings):
            R = rmax - (rmax - rmin) * k / max(1, nrings - 1)
            t = k / max(1, nrings - 1)
            col = theme.grad(t) if theme else (80, 200, 255)
            self.rings.append(Ring(R, self.rng, speed * (1 + 0.25 * t) * self.rng.uniform(0.85, 1.15), col))
        self.core_r = 72
        self.ramp = ramp
        self.n = len(self.rings)
        self.ball_no = 0
        self.ball = None
        self.dead = []          # (ring index, ) handled via ring.plugs
        self.best = 0
        self.t = 0.0
        self.won = False
        self.win_t = None
        self.wait = 0.25
        self.events = []        # (t, kind, data)
        self.trail = []
        self.particles = []

    def spawn(self):
        self.ball_no += 1
        a = self.rng.uniform(0, 2 * math.pi)
        d = 520
        p = np.array([math.cos(a) * d, math.sin(a) * d])
        tang = np.array([-math.sin(a), math.cos(a)]) * self.rng.uniform(-160, 160)
        self.ball = {"p": p, "v": -p / d * 120 + tang, "z": 0, "age": 0.0, "deep": 0}
        self.trail = []
        self.events.append((self.t, "spawn", self.ball_no))
        # pace speeds up a little with every ball
        for r in self.rings:
            r.om *= 1 + self.ramp

    def kill(self, ring_i, theta):
        b = self.ball
        r = self.rings[ring_i]
        r.plug(theta)
        r.flash = 1.0
        self.events.append((self.t, "die", (ring_i, b["p"].copy())))
        for _ in range(18):
            a = self.rng.uniform(0, 2 * math.pi)
            s = self.rng.uniform(150, 600)
            self.particles.append([b["p"][0], b["p"][1], math.cos(a) * s, math.sin(a) * s, 0.6, RED])
        self.ball = None
        self.wait = max(0.12, 0.42 - 0.02 * self.ball_no)

    def step_ball(self, dt):
        b = self.ball
        p, v = b["p"], b["v"]
        d = float(np.hypot(*p))
        n = p / d
        v += -n * G * dt
        p += v * dt
        b["age"] += dt
        d = float(np.hypot(*p))
        n = p / d
        theta = math.atan2(p[1], p[0])
        z = b["z"]
        vn = float(v @ n)
        # inner ring of the zone
        if z < self.n:
            r = self.rings[z]
            half = BALL_R / r.R
            if d - BALL_R < r.R + TH / 2 and d > r.R - TH / 2 - BALL_R:
                if r.is_gap(theta, half * 0.9):
                    if d < r.R:
                        b["z"] = z + 1
                        if b["z"] > self.best:
                            self.best = b["z"]
                        self.events.append((self.t, "pass", z))
                        r.flash = 1.0
                elif vn < 0 and d > r.R:
                    c = r.cells[r.cell_at(theta)]
                    if c == 1:
                        self.kill(z, theta)
                        return
                    # bounce
                    vt = v - vn * n
                    out = min(max(-vn * 0.8, 260.0), 340.0)
                    surf = r.om * r.R * np.array([-n[1], n[0]])
                    vt = vt * 0.5 + np.array([-n[1], n[0]]) * self.rng.uniform(-110, 110)
                    sp = float(np.hypot(*vt))
                    if sp > 420:
                        vt *= 420 / sp
                    b["v"] = n * out + vt
                    b["p"] = n * (r.R + TH / 2 + BALL_R)
                    self.events.append((self.t, "bounce", z))
        else:
            if d < self.core_r + BALL_R:
                self.won = True
                self.win_t = self.t
                self.events.append((self.t, "win", self.ball_no))
                return
        # outer wall of the zone
        if z > 0:
            r = self.rings[z - 1]
            if d + BALL_R > r.R - TH / 2 and vn > 0:
                half = BALL_R / r.R
                if r.is_gap(theta, half * 0.9):
                    if d > r.R:
                        b["z"] = z - 1
                else:
                    b["v"] = v - 2 * vn * n * 0.9
                    b["p"] = n * (r.R - TH / 2 - BALL_R)
        else:
            if d + BALL_R > 540 and vn > 0:
                b["v"] = v - 2 * vn * n * 0.9
        if b["age"] > 7.0:              # safety: never let one ball drag
            self.kill(min(b["z"], self.n - 1), theta)

    def frame(self):
        """advance one video frame"""
        for _ in range(SUB):
            self.t += DT
            for r in self.rings:
                r.step(DT)
            if self.won:
                continue
            if self.ball is None:
                self.wait -= DT
                if self.wait <= 0:
                    self.spawn()
            else:
                self.step_ball(DT)
        if self.ball is not None:
            self.trail.append(self.ball["p"].copy())
            self.trail = self.trail[-10:]
        for pt in self.particles:
            pt[0] += pt[2] / FPS
            pt[1] += pt[3] / FPS
            pt[2] *= 0.93
            pt[3] *= 0.93
            pt[4] -= 1 / FPS
        self.particles = [p for p in self.particles if p[4] > 0]


def dry(seed, nrings, cap=60.0, **kw):
    r = Round(seed, nrings, **kw)
    while not r.won and r.t < cap:
        r.frame()
    return (r.win_t if r.won else None), r.ball_no


# ------------------------------------------------------------------ drawing
def arc_pts(R, a0, a1, step=0.02):
    n = max(2, int((a1 - a0) / step) + 1)
    a = np.linspace(a0, a1, n)
    return np.stack([CX + R * np.cos(a), CY + R * np.sin(a)], 1)


def draw_ring(surf, r, alpha=1.0, off=(0, 0)):
    cell = 2 * math.pi / NC
    runs = []
    i0 = 0
    for i in range(1, NC + 1):
        if i == NC or r.cells[i] != r.cells[i0]:
            runs.append((r.cells[i0], i0, i))
            i0 = i
    fl = r.flash
    for val, a, b in runs:
        if val == 2:
            continue
        a0 = r.phi + a * cell
        a1 = r.phi + b * cell
        if val == 1:
            pulse = 0.75 + 0.25 * math.sin(pygame.time.get_ticks())
            col = cb.scale_col(RED, alpha)
            w = TH + 4
        else:
            base = cb.lerp_col(r.col, WHITE, fl * 0.6)
            col = cb.scale_col(base, alpha)
            w = TH - 2
        pts = arc_pts(r.R, a0, a1) + np.array(off)
        pygame.draw.lines(surf, col, False, pts.tolist(), w)
        for q in (pts[0], pts[-1]):
            pygame.draw.circle(surf, col, q, w // 2)
    for loc in r.plugs:
        a = r.phi + loc
        q = (CX + off[0] + r.R * math.cos(a), CY + off[1] + r.R * math.sin(a))
        pygame.draw.circle(surf, cb.scale_col((150, 150, 170), alpha), q, BALL_R)
        pygame.draw.circle(surf, cb.scale_col((60, 60, 75), alpha), q, int(BALL_R * 0.55))


def draw_trophy(surf, scale=1.0, glow=0.0, cx=CX, cy=CY):
    s = scale
    col = cb.lerp_col(GOLD, WHITE, glow * 0.5)
    dark = (150, 95, 10)
    # cup
    cup = [(-34, -36), (34, -36), (28, -4), (14, 12), (-14, 12), (-28, -4)]
    pts = [(cx + x * s, cy + y * s) for x, y in cup]
    pygame.draw.polygon(surf, col, pts)
    # handles
    for sx in (-1, 1):
        pygame.draw.circle(surf, col, (cx + sx * 34 * s, cy - 22 * s), int(13 * s), max(2, int(5 * s)))
    # stem and base
    pygame.draw.rect(surf, col, (cx - 6 * s, cy + 10 * s, 12 * s, 18 * s))
    pygame.draw.rect(surf, col, (cx - 24 * s, cy + 26 * s, 48 * s, 10 * s), border_radius=int(3 * s))
    pygame.draw.polygon(surf, dark, [(cx - 8 * s, cy - 30 * s), (cx + 2 * s, cy - 30 * s), (cx - 6 * s, cy + 2 * s)])
    pygame.draw.circle(surf, WHITE, (cx + 16 * s, cy - 26 * s), max(2, int(4 * s)))


GOAL = "trophy"


def draw_star(surf, scale=1.0, glow=0.0, cx=CX, cy=CY):
    s = scale
    col = cb.lerp_col(GOLD, WHITE, 0.2 + glow * 0.5)
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        r = (40 if i % 2 == 0 else 17) * s
        pts.append((cx + r * math.cos(a), cy + 4 * s + r * math.sin(a)))
    pygame.draw.polygon(surf, col, pts)
    pygame.draw.circle(surf, WHITE, (cx - 8 * s, cy - 4 * s), max(2, int(4 * s)))


def draw_goal(surf, scale=1.0, glow=0.0, cx=CX, cy=CY):
    if GOAL == "star":
        draw_star(surf, scale, glow, cx, cy)
    else:
        draw_trophy(surf, scale, glow, cx, cy)


def text(surf, font, s, size, col, center, alpha=255):
    return cb.text(surf, font, s, size, col, center, alpha=alpha)


def ball_col(theme, k):
    return theme.ball(k * 0.137, 0, 0) if theme else (80, 255, 200)


# ------------------------------------------------------------------ video
class Show:
    """Runs one or more rounds and draws every frame (with HUD and payoffs)."""

    def __init__(self, plan, hook, seed, audio_seed, palette="toxic"):
        self.theme = cb.Theme(seed, palette)
        self.pop = None          # (text, colour, time left)
        self.theme.bg = (0, 0, 0)
        self.sfx = cb.SoundStyle(audio_seed)
        self.audio = cb.Audio(self.sfx)
        self.plan = plan          # list of (seed, nrings, label, final)
        self.hook = hook
        self.ri = 0
        self.round = None
        self.t = 0.0
        self.state = "play"
        self.st = 0.0
        self.frags = []
        self.revive = []
        self.saved = 0
        self.flash = 0.0
        self.done = False
        self.shake = 0.0
        self.total_balls = 0
        self.new_round()

    def new_round(self):
        seed, nr, label, final = self.plan[self.ri]
        self.round = Round(seed, nr, theme=self.theme)
        self.label = label
        self.final = final
        self.rec_shown = 0
        self.ev_i = 0
        self.state = "play"
        self.st = 0.0
        self.saved = 0

    def note(self, step, octave=0):
        return self.sfx.note(step, octave)

    def pan(self, x):
        return max(-0.8, min(0.8, x / 540 * 0.7))

    def sounds(self):
        r = self.round
        while self.ev_i < len(r.events):
            t, kind, data = r.events[self.ev_i]
            self.ev_i += 1
            at = self.t0 + t
            if kind == "bounce":
                self.audio.add(at, "hit", self.note(data * 2 + 2), 0.55 + 0.05 * data,
                               self.pan(r.ball["p"][0]) if r.ball is not None else 0)
            elif kind == "pass":
                self.audio.add(at, "double", self.note(data * 2 + 5, 0), 0.9)
                if data + 1 == r.best and data + 1 > getattr(self, "rec_shown", 0) and data + 1 < r.n and data >= 1:
                    self.rec_shown = data + 1
                    self.pop = ("NEW RECORD!", YEL, 0.9)
                self.flash = max(self.flash, 0.25)
            elif kind == "die":
                ri, p = data
                self.audio.add(at, "snap", self.note(ri, -1), 1.0, self.pan(p[0]))
                self.shake = 0.35
                if ri >= r.n - 1:
                    self.pop = ("SO CLOSE!", RED, 1.0)
            elif kind == "spawn":
                self.audio.add(at, "bounce", self.note(data + 4), 0.35)
            elif kind == "win":
                self.audio.add(at, "win", 0, 1.3)
                self.audio.add(at, "shatter", self.note(4, 0), 1.2)
                self.flash = 1.0

    def frame(self):
        r = self.round
        self.t0 = self.t - r.t
        if self.state == "play":
            r.frame()
            self.sounds()
            if r.won:
                self.state = "payoff"
                self.st = 0.0
                self.total_balls += r.ball_no
                self.start_payoff()
        else:
            r.frame()
            self.st += 1 / FPS
            self.payoff_frame()
        self.t += 1 / FPS
        self.flash = max(0.0, self.flash - 1.8 / FPS)
        self.shake = max(0.0, self.shake - 2.5 / FPS)
        if self.pop:
            self.pop = (self.pop[0], self.pop[1], self.pop[2] - 1 / FPS)
            if self.pop[2] <= 0 or self.state != "play":
                self.pop = None

    def start_payoff(self):
        r = self.round
        # rings shatter from inside out
        for k, ring in enumerate(reversed(r.rings)):
            ring.die_at = 0.1 + 0.09 * k
        if self.final:
            self.revive = []
            for k, ring in enumerate(r.rings):
                for loc in ring.plugs:
                    a = ring.phi + loc
                    p = np.array([ring.R * math.cos(a), ring.R * math.sin(a)])
                    self.revive.append({"p": p, "v": np.zeros(2), "delay": 0.0, "in": False})
            self.rng = random.Random(5)
            self.rng.shuffle(self.revive)
            for i, b in enumerate(self.revive):
                b["delay"] = 1.0 + i * max(0.08, 1.4 / max(1, len(self.revive)))

    def payoff_frame(self):
        r = self.round
        at = self.t
        for ring in r.rings:
            if ring.alive and self.st >= ring.die_at:
                ring.alive = False
                self.audio.add(at, "shatter", self.note(int(ring.R / 60), 0), 0.6)
                cell = 2 * math.pi / NC
                for i in range(0, NC, 3):
                    if ring.cells[i] == 2:
                        continue
                    a = ring.phi + i * cell
                    p = np.array([ring.R * math.cos(a), ring.R * math.sin(a)])
                    n = p / ring.R
                    sp = random.uniform(300, 900)
                    col = RED if ring.cells[i] == 1 else ring.col
                    self.frags.append([p, n * sp + np.random.randn(2) * 120, 1.2, col])
        for f in self.frags:
            f[0] = f[0] + f[1] / FPS
            f[1] = f[1] * 0.96
            f[2] -= 1 / FPS
        self.frags = [f for f in self.frags if f[2] > 0]
        if self.final:
            for b in self.revive:
                if b["in"] or self.st < b["delay"]:
                    continue
                d = float(np.hypot(*b["p"]))
                n = b["p"] / max(d, 1)
                b["v"] = b["v"] - n * 2600 / FPS
                b["p"] = b["p"] + b["v"] / FPS
                if float(np.hypot(*b["p"])) < r.core_r:
                    b["in"] = True
                    self.saved += 1
                    self.audio.add(at, "hit", self.note(self.saved + 3), 0.9)
                    self.flash = max(self.flash, 0.3)
            last = max([b["delay"] for b in self.revive] + [0])
            end = (last + 1.0 if self.revive else 2.0) + 2.4
            if self.st > end:
                self.done = True
        else:
            if self.st > 2.6:
                self.ri += 1
                self.new_round()

    # -------------------------------------------------------------- draw
    def draw(self, font):
        r = self.round
        surf = pygame.Surface((W, H))
        surf.fill((0, 0, 0))
        ox = oy = 0
        if self.shake > 0:
            ox = random.uniform(-1, 1) * 10 * self.shake
            oy = random.uniform(-1, 1) * 10 * self.shake
        off = (ox, oy)
        # arena
        pygame.draw.circle(surf, (28, 28, 40), (CX + ox, CY + oy), 545, 3)
        for ring in r.rings:
            if ring.alive:
                draw_ring(surf, ring, 1.0, off)
        for f in self.frags:
            q = (CX + f[0][0], CY + f[0][1])
            pygame.draw.circle(surf, cb.scale_col(f[3], min(1, f[2])), q, 6)
        glow = 0.0
        sc = 1.0
        if self.state == "payoff":
            glow = min(1, self.st * 2)
            sc = 1.0 + 0.25 * min(1, self.st * 3) + (0.05 * self.saved if self.final else 0)
            sc = min(sc, 2.2)
            pygame.draw.circle(surf, (90, 60, 0), (CX, CY), int(r.core_r * sc * 1.25))
        else:
            pygame.draw.circle(surf, (40, 30, 0), (CX, CY), r.core_r, 0)
            pygame.draw.circle(surf, (120, 90, 10), (CX, CY), r.core_r, 3)
        draw_goal(surf, sc * 1.25, glow)
        # live ball
        if r.ball is not None:
            col = ball_col(self.theme, r.ball_no)
            for k, q in enumerate(r.trail[:-1]):
                f = (k + 1) / len(r.trail)
                pygame.draw.circle(surf, cb.scale_col(col, f * 0.7), (CX + q[0] + ox, CY + q[1] + oy), int(BALL_R * f))
            p = r.ball["p"]
            cb.draw_ball(surf, (CX + p[0] + ox, CY + p[1] + oy), BALL_R, col, "core")
        if self.state == "payoff" and not self.final and r.win_t:
            pass
        if self.final and self.state == "payoff":
            for b in self.revive:
                if b["in"]:
                    continue
                q = (CX + b["p"][0], CY + b["p"][1])
                c = GOLD if self.st >= b["delay"] - 0.6 else (150, 150, 170)
                cb.draw_ball(surf, q, BALL_R, c, "core")
        for pt in r.particles:
            pygame.draw.circle(surf, cb.scale_col(pt[5], max(0, pt[4] / 0.6)), (CX + pt[0], CY + pt[1]), 5)
        surf = cb.bloom(surf)
        self.hud(surf, font)
        if self.flash > 0:
            fl = pygame.Surface((W, H))
            v = int(90 * self.flash)
            fl.fill((v, v, v))
            surf.blit(fl, (0, 0), special_flags=pygame.BLEND_ADD)
        return surf

    def hud(self, surf, font):
        r = self.round
        text(surf, font, self.hook, 84, YEL, (W // 2, 200))
        if self.label:
            text(surf, font, self.label, 46, (200, 200, 220), (W // 2, 290))
        n = max(1, r.ball_no)
        if self.state == "play":
            text(surf, font, f"BALL {n}", 96, WHITE, (W // 2, 390))
        else:
            text(surf, font, f"BALL {r.ball_no} MADE IT!", 96, GOLD, (W // 2, 390))
        if self.pop:
            a = int(255 * min(1, self.pop[2] * 4))
            text(surf, font, self.pop[0], 64, self.pop[1], (W // 2, 1525), alpha=a)
        # progress (deepest ring reached)
        bx, by, bw, bh = 190, 1590, 700, 22
        pygame.draw.rect(surf, (40, 40, 55), (bx, by, bw, bh), border_radius=11)
        f = 1.0 if r.won else r.best / (r.n + 1)
        if f > 0:
            pygame.draw.rect(surf, YEL, (bx, by, int(bw * f), bh), border_radius=11)
        text(surf, font, f"RECORD: RING {min(r.best, r.n)}/{r.n}", 36, (210, 210, 225), (W // 2, 1650))
        if self.state == "play" and r.t < 6.5 and self.ri == 0 and not self.pop:
            a = 255 if r.t < 5.5 else int(255 * (6.5 - r.t))
            text(surf, font, "RED = DEAD.  DEAD BALLS BLOCK THE RED", 34, (255, 120, 140), (W // 2, 1525), alpha=a)
        text(surf, font, HANDLE, 30, (95, 95, 115), (W // 2, 1710))
        if self.state == "payoff":
            st = self.st
            if self.final:
                if self.saved > 0:
                    text(surf, font, f"+{self.saved} DEAD BALLS SAVED", 58, WHITE, (W // 2, 1330))
                if self.done or st > (max([b['delay'] for b in self.revive] + [0]) + 1.0):
                    text(surf, font, "DID YOU GUESS RIGHT?", 84, YEL, (W // 2, 1450))
            else:
                if st > 1.0:
                    text(surf, font, "NEXT ROUND: HARDER", 60, WHITE, (W // 2, 1400))


def render(show, out, preset="medium", hold=1.0):
    pygame.font.init()
    ft.init()
    font = ft.Font(FONT, 40)
    tmp = tempfile.mkdtemp()
    vid, wav = os.path.join(tmp, "v.mp4"), os.path.join(tmp, "a.wav")
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264",
                           "-preset", preset, "-crf", "16", "-maxrate", "20M", "-bufsize", "40M",
                           "-pix_fmt", "yuv420p", "-profile:v", "high", vid], stdin=subprocess.PIPE)
    frames = 0
    last = None
    while not show.done:
        show.frame()
        last = show.draw(font)
        ff.stdin.write(pygame.image.tobytes(last, "RGB"))
        frames += 1
        if frames > FPS * 90:
            break
    for _ in range(int(hold * FPS)):           # freeze on the result
        ff.stdin.write(pygame.image.tobytes(last, "RGB"))
        frames += 1
    ff.stdin.close()
    ff.wait()
    dur = frames / FPS
    show.audio.render(dur, wav)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vid, "-i", wav, "-c:v", "copy",
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "44100", "-c:a", "aac",
                    "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], check=True)
    return dur, show.total_balls


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cut", choices=["short", "long"])
    ap.add_argument("--out")
    ap.add_argument("--scan", type=int, help="number of rings to scan seeds for")
    ap.add_argument("--lo", type=float, default=22)
    ap.add_argument("--hi", type=float, default=27)
    ap.add_argument("--seeds", default="")
    ap.add_argument("--theme", type=int, default=11)
    ap.add_argument("--palette", default="toxic")
    ap.add_argument("--preset", default="medium")
    ap.add_argument("--hook", default="WHICH BALL MAKES IT?")
    ap.add_argument("--rings", type=int, default=6, help="rings for the short cut")
    ap.add_argument("--goal", default="trophy", choices=["trophy", "star"])
    ap.add_argument("--long-rings", default="4,5,7")
    a = ap.parse_args()
    if a.scan:
        hits = 0
        for s in range(1, 400):
            t, n = dry(s, a.scan)
            if t and a.lo <= t <= a.hi and 7 <= n <= 16:
                print(s, round(t, 1), n, flush=True)
                hits += 1
                if hits >= 12:
                    break
        return
    global GOAL
    GOAL = a.goal
    seeds = [int(x) for x in a.seeds.split(",")]
    hook = a.hook
    if a.cut == "short":
        plan = [(seeds[0], a.rings, "", True)]
    else:
        lr = [int(x) for x in a.long_rings.split(",")]
        plan = [(seeds[0], lr[0], "ROUND 1/3", False), (seeds[1], lr[1], "ROUND 2/3", False),
                (seeds[2], lr[2], "ROUND 3/3", True)]
    show = Show(plan, hook, a.theme, a.theme, a.palette)
    dur, balls = render(show, a.out, a.preset)
    print("duration", round(dur, 2), "balls", balls)


if __name__ == "__main__":
    main()

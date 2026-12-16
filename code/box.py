#!/usr/bin/env python3
"""
Gravity Teaser: BOX format (big neon box, 1 minute, 3 rounds).

Balls bounce up from the floor and snap the strings (or break the bricks) at the
top of a big box. Floor zones multiply balls (x2 / x5 / x10). Every video has
rounds, a near-miss and a twist at the end.

Videos (one script each, all ~62-66 s, 1080x1920 60 fps):
  strings   "CAN 1 BALL SNAP 500 STRINGS?"  x2 -> x5 zone -> bomb ball -> 3 steel strings
  countries "USA vs UK vs CANADA vs AUSTRALIA" 4 lanes, slowest country out every round
  gold      "CAN IT BREAK THE GOLD BRICK?"  numbered bricks + gold 999 brick, 97%... 99%...
  levels    "1 BALL vs 1,000 STRINGS"        box shrinks every level, lava, last ball hits x10

  python3 box.py --video strings --scan                # print seeds that fit 58-62 s
  python3 box.py --video strings --seed 7 --palette rainbow --out ../videos/030/box.mp4
"""
import argparse, math, os, random, subprocess, tempfile

import numpy as np
import cpbase as cb
cb.FPS = 60                     # audio bucketing + rope kicks use the module FPS
import pygame
import pygame.freetype as ft

W, H, FPS = 1080, 1920, 60
SUB = 4
DT = 1.0 / (FPS * SUB)
FONT = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
HANDLE = "@gravityteaser"
YEL = (255, 222, 40)
WHITE = (255, 255, 255)
GOLD = (255, 200, 40)
RED = (255, 50, 70)
GREY = (165, 170, 195)
BOX = (40, 1040, 345, 1640)     # big box: full width, middle ~68% of the screen
MAXB = 170
TUNE = {}
FXR = random.Random(5)   # effects only, never physics (so dry runs match renders)


def text(surf, font, s, size, col, center, alpha=255, shadow=True):
    return cb.text(surf, font, s, size, col, center, alpha=alpha, shadow=shadow, max_w=1010)


# ------------------------------------------------------------------ flags
W_, R_, B_ = (255, 255, 255), (220, 30, 50), (30, 50, 150)


def flag_surface(code, size):
    s = pygame.Surface((size, size), pygame.SRCALPHA)
    u = size / 10.0
    if code == "USA":
        s.fill(W_)
        for i in range(0, 7, 2):
            pygame.draw.rect(s, R_, (0, i * size / 7, size, size / 7 + 1))
        pygame.draw.rect(s, B_, (0, 0, size * 0.5, size * 4 / 7))
        for x in range(3):
            for y in range(3):
                pygame.draw.circle(s, W_, (u * (1 + 1.5 * x), u * (1 + 1.5 * y)), max(1, u * 0.35))
    elif code == "UK":
        s.fill((20, 40, 120))
        for a, b in (((0, 0), (size, size)), ((0, size), (size, 0))):
            pygame.draw.line(s, W_, a, b, int(u * 2.2))
            pygame.draw.line(s, R_, a, b, int(u * 0.8))
        pygame.draw.rect(s, W_, (size / 2 - u * 1.6, 0, u * 3.2, size))
        pygame.draw.rect(s, W_, (0, size / 2 - u * 1.6, size, u * 3.2))
        pygame.draw.rect(s, R_, (size / 2 - u, 0, u * 2, size))
        pygame.draw.rect(s, R_, (0, size / 2 - u, size, u * 2))
    elif code == "CAN":
        s.fill(W_)
        pygame.draw.rect(s, R_, (0, 0, size * 0.27, size))
        pygame.draw.rect(s, R_, (size * 0.73, 0, size * 0.27, size))
        c = size / 2
        leaf = [(c, c - u * 2.4), (c + u * 0.7, c - u * 0.9), (c + u * 1.9, c - u * 1.3), (c + u * 1.4, c + u * 0.2),
                (c + u * 0.3, c + u * 1.1), (c + u * 0.3, c + u * 2.2), (c - u * 0.3, c + u * 2.2),
                (c - u * 0.3, c + u * 1.1), (c - u * 1.4, c + u * 0.2), (c - u * 1.9, c - u * 1.3),
                (c - u * 0.7, c - u * 0.9)]
        pygame.draw.polygon(s, R_, leaf)
    elif code == "AUS":
        s.fill((20, 40, 130))
        q = size * 0.5
        pygame.draw.line(s, W_, (0, 0), (q, q), int(u * 1.1))
        pygame.draw.line(s, W_, (0, q), (q, 0), int(u * 1.1))
        pygame.draw.rect(s, W_, (q / 2 - u * 0.6, 0, u * 1.2, q))
        pygame.draw.rect(s, W_, (0, q / 2 - u * 0.6, q, u * 1.2))
        pygame.draw.rect(s, R_, (q / 2 - u * 0.3, 0, u * 0.6, q))
        pygame.draw.rect(s, R_, (0, q / 2 - u * 0.3, q, u * 0.6))
        for (x, y, r) in ((2.6, 7.4, 0.9), (7.6, 3.0, 0.55), (8.6, 5.6, 0.55), (6.6, 6.4, 0.5), (7.6, 8.4, 0.6)):
            pygame.draw.circle(s, W_, (u * x, u * y), u * r)
    mask = pygame.Surface((size, size), pygame.SRCALPHA)
    pygame.draw.circle(mask, (255, 255, 255, 255), (size / 2, size / 2), size / 2)
    s.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    pygame.draw.circle(s, (255, 255, 255), (size / 2, size / 2), size / 2, max(2, size // 18))
    return s


_fc = {}


def flag(code, r, grey=False, alpha=255):
    key = (code, int(r), grey, alpha)
    if key not in _fc:
        img = pygame.transform.smoothscale(flag_surface(code, 240), (int(2 * r), int(2 * r)))
        if grey:
            g = pygame.Surface(img.get_size(), pygame.SRCALPHA)
            g.fill((80, 80, 90, 255))
            img.blit(g, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
            img.blit(g, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        if alpha < 255:
            img.set_alpha(alpha)
        _fc[key] = img
    return _fc[key]


NAMES = {"USA": "USA", "UK": "UK", "CAN": "CANADA", "AUS": "AUSTRALIA"}
LANECOL = {"USA": (70, 130, 255), "UK": (255, 60, 90), "CAN": (235, 235, 255), "AUS": (255, 200, 40)}


# ------------------------------------------------------------------ pieces
class Zone:
    """Moving zone on the floor: kind 'mult' (x2/x5/x10) or 'lava' (kills a ball)."""

    def __init__(self, mult, w, speed, phase, col, kind="mult"):
        self.mult, self.w, self.speed, self.phase, self.col, self.kind = mult, w, speed, phase, col, kind
        self.on = True
        self.born = None

    def span(self, t, x0, x1):
        half = max(0, (x1 - x0) / 2 - self.w / 2 - 8)
        c = (x0 + x1) / 2 + math.sin(t * self.speed + self.phase) * half
        return c - self.w / 2, c + self.w / 2


class Parts:
    def __init__(self):
        self.P = np.zeros((0, 8))

    off = False

    def burst(self, x, y, col, k, rng, sp=(150, 600), up=200):
        if Parts.off:
            return
        rng = FXR
        a = np.array([rng.uniform(0, 6.283) for _ in range(k)])
        s = np.array([rng.uniform(*sp) for _ in range(k)])
        p = np.stack([np.full(k, x), np.full(k, y), np.cos(a) * s, np.sin(a) * s - up, np.full(k, 1.0),
                      np.full(k, col[0]), np.full(k, col[1]), np.full(k, col[2])], 1)
        self.P = np.vstack([self.P, p])[-2500:]

    def step(self, dt):
        if len(self.P):
            P = self.P
            P[:, 3] += 1500 * dt
            P[:, 0] += P[:, 2] * dt
            P[:, 1] += P[:, 3] * dt
            P[:, 4] -= dt * 0.9
            self.P = P[P[:, 4] > 0]

    def draw(self, surf, size=7):
        for x, y, vx, vy, life, r, g, b in self.P.tolist():
            f = min(1.0, life * 1.4)
            pygame.draw.rect(surf, (int(r * f), int(g * f), int(b * f)), (x - size / 2, y - size / 2, size, size))


class Climb:
    """One box: strings stacked at the top, balls bounce up from the floor and snap them."""

    def __init__(self, show, rect, nstr, wallh, colfn, seed, br=14, zones=(), steel=(), ballcol=None,
                 gain=1.02, add=8.0, damp=0.96, maxb=MAXB):
        self.show = show
        self.x0, self.x1, self.y0, self.y1 = rect
        r = self.rng = random.Random(seed)
        self.g = r.uniform(2250, 2450)
        self.br = br
        self.gain, self.add, self.damp = gain, add, damp
        self.maxb = maxb
        ns = len(steel)
        n = nstr
        ylo = self.y0 + wallh
        top_norm = self.y0 + 10 + 16 * ns
        sy = list(np.linspace(ylo, top_norm, n - ns)) + [top_norm - 16 * (k + 1) for k in range(ns)]
        self.sy = np.array(sy)
        self.n, self.ns, self.cur = n, ns, 0
        self.hp = np.ones(n, int)
        if ns:
            self.hp[n - ns:] = steel
        self.hp0 = self.hp.copy()
        self.scol = [colfn(i / max(1, n - ns - 1)) for i in range(n)]
        self.zones = list(zones)
        self.ropes = cb.Ropes(self.x0, self.x1, self.y0, self.y1, self.g * 0.12)
        self.parts = Parts()
        w = self.x1 - self.x0
        x = r.uniform(self.x0 + 0.3 * w, self.x1 - 0.3 * w)
        self.balls = np.array([[x, ylo + 40, r.choice([-1, 1]) * r.uniform(160, 300), 0.0]])
        self.bhue = np.array([r.random()])
        self.ballcol = ballcol
        self.trail = [self.balls[:, :2].copy()]
        self.vmax = math.sqrt(2 * self.g * (self.y1 - self.y0 - 2 * br)) * 1.02
        self.bomb = None
        self.steel_fx = 0.0
        self.lava_kill = True
        self.peak = 1
        self.frozen = False
        self.snaps = 0
        # pre-drawn wall of strings
        self.band = pygame.Surface((w, int(ylo - self.y0) + 4))
        self.band.fill((0, 0, 0))
        for i in range(n - ns):
            yy = self.sy[i] - self.y0
            pygame.draw.line(self.band, cb.scale_col(self.scol[i], 0.62), (0, yy), (w, yy), 2)

    # --- state
    def left(self):
        return self.n - self.cur

    def done(self):
        return self.cur >= self.n

    def nb(self):
        return len(self.balls)

    def note(self, i):
        return self.show.sfx.note(int(i / self.n * 14) + 2)

    def pan(self, x):
        return (x - W / 2) / (W / 2) * 0.8

    # --- events
    def snap(self, i, x, vy, ropes=True):
        y = self.sy[i]
        col = self.scol[i]
        x = min(max(x, self.x0 + 20), self.x1 - 20)
        if ropes and not self.show.dry:
            self.ropes.add(self.x0, x, y, col, vy * 0.6)
            self.ropes.add(self.x1, x, y, col, vy * 0.6)
            self.show.audio.add(self.show.t, "snap", self.note(i), 0.75, self.pan(x))
        self.snaps += 1

    def add_balls(self, i, k, spread=320):
        if k <= 0 or len(self.balls) >= self.maxb:
            return
        k = min(k, self.maxb - len(self.balls))
        b = self.balls[i]
        new = np.repeat(b[None, :], k, 0)
        for j in range(k):
            new[j, 2] = self.rng.uniform(-spread, spread) + (-b[2] if j == 0 else 0)
        self.balls = np.vstack([self.balls, new])
        hues = [(self.bhue[i] + 0.37 * (j + 1)) % 1 for j in range(k)]
        self.bhue = np.concatenate([self.bhue, hues])
        self.trail = [np.vstack([tr, np.repeat(tr[i:i + 1], k, 0)]) for tr in self.trail]
        self.peak = max(self.peak, len(self.balls))

    def remove(self, idx):
        keep = np.ones(len(self.balls), bool)
        keep[idx] = False
        self.balls = self.balls[keep]
        self.bhue = self.bhue[keep]
        self.trail = [tr[keep] for tr in self.trail]

    def drop_bomb(self):
        x = (self.x0 + self.x1) / 2
        self.bomb = np.array([x, self.y1 - 300, self.rng.uniform(-200, 200), -self.vmax * 0.97])

    def explode(self, k):
        s = self.show
        x = self.bomb[0]
        k = max(0, min(k, self.n - self.ns - self.cur))
        for j in range(k):
            self.snap(self.cur, x + self.rng.uniform(-300, 300), -900, ropes=(j % 5 == 0))
            self.cur += 1
        y = self.sy[min(self.cur, self.n - 1)]
        for c in ((255, 120, 40), (255, 220, 80), (255, 60, 60)):
            self.parts.burst(x, y, c, 40, self.rng, (200, 900), 0)
        s.audio.add(s.t, "shatter", s.sfx.note(2), 1.4, self.pan(x))
        s.audio.add(s.t, "snap", s.sfx.note(9), 1.0, self.pan(x))
        s.flash = 1.0
        s.shake = 1.0
        s.popup(f"BOOM!  -{k}", (255, 140, 40), 1.4, 110)
        self.bomb = None

    # --- physics
    def step(self, dt):
        self.ropes.step(dt)
        self.parts.step(dt)
        self.steel_fx = max(0, self.steel_fx - dt * 4)
        if self.frozen:
            return
        s = self.show
        t = s.t
        B = self.balls
        r = self.br
        B[:, 3] += self.g * dt
        B[:, 0] += B[:, 2] * dt
        B[:, 1] += B[:, 3] * dt
        m = B[:, 0] < self.x0 + r
        B[m, 0] = self.x0 + r
        B[m, 2] = np.abs(B[m, 2])
        m = B[:, 0] > self.x1 - r
        B[m, 0] = self.x1 - r
        B[m, 2] = -np.abs(B[m, 2])
        m = B[:, 1] < self.y0 + r
        B[m, 1] = self.y0 + r
        B[m, 3] = np.abs(B[m, 3])
        if self.cur < self.n:
            hit = np.where((B[:, 3] < 0) & (B[:, 1] - r <= self.sy[self.cur]))[0]
            for i in hit:
                if self.cur >= self.n:
                    break
                y = self.sy[self.cur]
                if self.hp[self.cur] > 1:
                    self.hp[self.cur] -= 1
                    self.steel_fx = 1.0
                    s.audio.add(t, "hit", s.sfx.note(12 + (self.n - self.cur)), 0.9, self.pan(B[i, 0]))
                    self.parts.burst(B[i, 0], y, (220, 230, 255), 6, self.rng, (100, 400), 100)
                    s.on_steel(self)
                else:
                    self.snap(self.cur, B[i, 0], B[i, 3])
                    self.cur += 1
                B[i, 1] = y + r
                B[i, 3] = abs(B[i, 3]) * self.damp
                B[i, 2] += self.rng.uniform(-70, 70)
        # floor
        splits, dead = [], []
        for i in np.where(B[:, 1] > self.y1 - r)[0]:
            B[i, 1] = self.y1 - r
            B[i, 3] = -min(abs(B[i, 3]) * self.gain + self.add, self.vmax)
            x = B[i, 0]
            hit = None
            for z in self.zones:
                if not z.on:
                    continue
                a, b = z.span(t, self.x0, self.x1)
                if a <= x <= b:
                    hit = z
                    break
            if hit is None:
                s.audio.add(t, "bounce", s.sfx.note(3), 0.22, self.pan(x))
            elif hit.kind == "lava":
                if self.lava_kill and len(B) - len(dead) > 1:
                    dead.append(i)
                else:
                    B[i, 3] = -self.vmax * 0.9
            else:
                splits.append((i, hit.mult))
        for i, mult in splits:
            self.add_balls(i, mult - 1)
            s.on_mult(self, mult, B[i, 0])
        if dead:
            for i in dead:
                self.parts.burst(B[i, 0], self.y1 - 10, (255, 60, 40), 18, self.rng, (150, 500), 300)
            s.audio.add(t, "shatter", s.sfx.note(0, -1), 0.7, self.pan(B[dead[0], 0]))
            self.remove(dead)
            s.on_dead(self, len(dead))
        # bomb ball
        if self.bomb is not None:
            bb = self.bomb
            bb[3] += self.g * dt
            bb[0] += bb[2] * dt
            bb[1] += bb[3] * dt
            if bb[0] < self.x0 + 26 or bb[0] > self.x1 - 26:
                bb[2] = -bb[2]
                bb[0] = min(max(bb[0], self.x0 + 26), self.x1 - 26)
            if bb[1] > self.y1 - 26:
                bb[1] = self.y1 - 26
                bb[3] = -self.vmax
            if self.cur < self.n and bb[1] - 26 <= self.sy[self.cur]:
                self.explode(s.bomb_k)

    # --- drawing
    def draw(self, surf, t, dim=1.0):
        x0, x1, y0, y1 = int(self.x0), int(self.x1), int(self.y0), int(self.y1)
        w = x1 - x0
        if self.cur < self.n - self.ns:
            h = int(self.sy[self.cur] - y0) + 1
            surf.blit(self.band, (x0, y0), (0, 0, w, h))
        if self.cur < self.n:
            y = self.sy[self.cur]
            c = self.scol[self.cur] if self.hp0[self.cur] == 1 else (230, 235, 255)
            pygame.draw.line(surf, c, (x0, y), (x1, y), 4)
        for k in range(max(self.cur, self.n - self.ns), self.n):
            y = self.sy[k]
            c = cb.lerp_col((150, 160, 190), (255, 255, 255), self.steel_fx if k == self.cur else 0)
            pygame.draw.line(surf, c, (x0, y), (x1, y), 7)
        self.ropes.draw(surf, 3)
        for z in self.zones:
            if not z.on:
                continue
            a, b = z.span(t, self.x0, self.x1)
            pygame.draw.line(surf, z.col, (a, y1 + 3), (b, y1 + 3), 11)
            if z.kind == "lava":
                g = pygame.Surface((int(b - a), 40), pygame.SRCALPHA)
                g.fill((255, 40, 20, 50))
                surf.blit(g, (a, y1 - 40))
        if self.ballcol:
            cols = [self.ballcol] * len(self.balls)
        else:
            cols = [self.show.theme.ball(self.bhue[i], t) for i in range(len(self.balls))]
        self.trail.append(self.balls[:, :2].copy())
        self.trail = self.trail[-(6 if len(self.balls) < 80 else 3):]
        cb.draw_balls(surf, self.balls, self.trail, cols, self.br, "core")
        if self.bomb is not None:
            p = self.bomb[:2]
            pygame.draw.circle(surf, (255, 70, 30), p, 30)
            pygame.draw.circle(surf, (60, 10, 10), p, 24)
            pygame.draw.circle(surf, (255, 220, 90), (p[0] + 12, p[1] - 22), 7 + 3 * math.sin(t * 30))
        self.parts.draw(surf)

    def draw_frame(self, surf, col=(70, 75, 100)):
        pygame.draw.rect(surf, col, (self.x0 - 4, self.y0 - 4, self.x1 - self.x0 + 8, self.y1 - self.y0 + 8), 4,
                         border_radius=8)

    def draw_labels(self, surf, font, t):
        """crisp text after bloom: zone labels and steel hp"""
        for z in self.zones:
            if not z.on or z.kind == "lava":
                continue
            a, b = z.span(t, self.x0, self.x1)
            size = 40 if z.mult < 5 else 52
            text(surf, font, f"x{z.mult}", size, z.col, ((a + b) / 2, self.y1 - 34), shadow=False)
        for k in range(max(self.cur, self.n - self.ns), self.n):
            y = self.sy[k]
            if k == self.cur:
                text(surf, font, f"STEEL: {self.hp[k]} HITS", 40, WHITE, ((self.x0 + self.x1) / 2, y + 34))


# ------------------------------------------------------------------ bricks
class Bricks:
    """Numbered bricks + a big GOLD brick at the top. Balls move at constant speed."""

    def __init__(self, show, rect, seed, rows=18, cols=10, bh=28):
        self.show = show
        self.x0, self.x1, self.y0, self.y1 = rect
        r = self.rng = random.Random(seed)
        self.rows, self.cols, self.bh = rows, cols, bh
        self.cw = (self.x1 - self.x0) / cols
        self.top = self.y0 + 8
        self.hp = np.zeros((rows, cols), int)
        for i in range(rows):
            for j in range(cols):
                hi = 1 + int(TUNE.get("hpk", 4) * (1 - i / rows))
                self.hp[i, j] = r.randint(1, hi)
        self.gold = np.zeros((rows, cols), bool)
        self.g0 = rows - 4
        self.gold[self.g0:rows, 3:7] = True
        self.gcx = self.x0 + 5 * self.cw
        self.gcy = self.top + (self.g0 + 2) * bh
        self.hp[self.gold] = 1
        self.total = int((~self.gold).sum())
        self.speed = r.uniform(1050, 1200)
        self.br = 12
        a = math.radians(r.uniform(-115, -65))
        self.balls = np.array([[r.uniform(350, 730), self.y1 - 200, math.cos(a) * self.speed,
                                math.sin(a) * self.speed]])
        self.bhue = np.array([r.random()])
        self.trail = [self.balls[:, :2].copy()]
        self.zones = [Zone(2, r.randint(110, 130), r.uniform(0.35, 0.55), r.random() * 6.28, show.theme.accent)]
        self.parts = Parts()
        self.gold_hits = 0
        self.gold_on = True
        self.rowcol = [show.theme.grad(i / (rows - 1)) for i in range(rows)]
        self.cracks = []
        cx, cy = self.gcx, self.gcy
        for k in range(40):
            a = r.uniform(0, 6.28)
            L = r.uniform(40, 200)
            pts = [(cx + r.uniform(-150, 150), cy + r.uniform(-40, 40))]
            for _ in range(4):
                a += r.uniform(-0.8, 0.8)
                p = pts[-1]
                pts.append((p[0] + math.cos(a) * L / 4, p[1] + math.sin(a) * L / 4))
            self.cracks.append(pts)

    def left(self):
        return int(((self.hp > 0) & ~self.gold).sum())

    def nb(self):
        return len(self.balls)

    def pan(self, x):
        return (x - W / 2) / (W / 2) * 0.8

    def cell(self, x, y):
        row = int((y - self.top) // self.bh)
        col = int((x - self.x0) // self.cw)
        if 0 <= row < self.rows and 0 <= col < self.cols and self.hp[row, col] > 0:
            return row, col
        return None

    def hit(self, row, col):
        s = self.show
        cx = self.x0 + (col + 0.5) * self.cw
        cy = self.top + (row + 0.5) * self.bh
        if self.gold[row, col]:
            self.gold_hits += 1
            s.on_gold_hit(self, cx, cy)
            return
        self.hp[row, col] -= 1
        if self.hp[row, col] <= 0:
            self.parts.burst(cx, cy, self.rowcol[row], 5, self.rng, (120, 420), 150)
            s.audio.add(s.t, "hit", s.sfx.note(int((self.rows - row) / self.rows * 12) + 2), 0.7, self.pan(cx))
        else:
            s.audio.add(s.t, "bounce", s.sfx.note(int((self.rows - row) / self.rows * 12) + 4), 0.35,
                        self.pan(cx))

    def break_gold(self):
        s = self.show
        self.gold_on = False
        for i, j in zip(*np.nonzero(self.gold)):
            self.hp[i, j] = 0
            cx = self.x0 + (j + 0.5) * self.cw
            cy = self.top + (i + 0.5) * self.bh
            self.parts.burst(cx, cy, GOLD, 22, self.rng, (200, 1100), 300)
            self.parts.burst(cx, cy, (255, 255, 200), 10, self.rng, (200, 900), 300)
        self.sweep = 0.0

    def step(self, dt):
        s = self.show
        self.parts.step(dt)
        if not self.gold_on:      # after the gold breaks, every other brick shatters in a wave
            self.sweep += dt * 700
            cxg, cyg = self.gcx, self.gcy
            for i, j in zip(*np.nonzero(self.hp > 0)):
                cx = self.x0 + (j + 0.5) * self.cw
                cy = self.top + (i + 0.5) * self.bh
                if math.hypot(cx - cxg, cy - cyg) < self.sweep:
                    self.hp[i, j] = 0
                    self.parts.burst(cx, cy, self.rowcol[i], 4, self.rng, (200, 600), 200)
        B = self.balls
        r = self.br
        B[:, 0] += B[:, 2] * dt
        B[:, 1] += B[:, 3] * dt
        m = B[:, 0] < self.x0 + r
        B[m, 0] = self.x0 + r
        B[m, 2] = np.abs(B[m, 2])
        m = B[:, 0] > self.x1 - r
        B[m, 0] = self.x1 - r
        B[m, 2] = -np.abs(B[m, 2])
        m = B[:, 1] < self.y0 + r
        B[m, 1] = self.y0 + r
        B[m, 3] = np.abs(B[m, 3])
        wall_bot = self.top + self.rows * self.bh
        for i in np.where(B[:, 1] - r < wall_bot)[0]:
            x, y, vx, vy = B[i]
            hv = self.cell(x, y + math.copysign(r, vy))
            if hv:
                self.hit(*hv)
                B[i, 3] = -vy
                B[i, 1] += -math.copysign(2, vy)
                continue
            hh = self.cell(x + math.copysign(r, vx), y)
            if hh:
                self.hit(*hh)
                B[i, 2] = -vx
        splits = []
        for i in np.where(B[:, 1] > self.y1 - r)[0]:
            B[i, 1] = self.y1 - r
            B[i, 3] = -abs(B[i, 3])
            B[i, 2] += self.rng.uniform(-60, 60)
            a, b = self.zones[0].span(s.t, self.x0, self.x1)
            if a <= B[i, 0] <= b:
                splits.append(i)
            else:
                s.audio.add(s.t, "bounce", s.sfx.note(3), 0.2, self.pan(B[i, 0]))
        for i in splits:
            if len(self.balls) < 150:
                b = self.balls[i].copy()
                b[2] = -b[2] + self.rng.uniform(-120, 120)
                self.balls = np.vstack([self.balls, b])
                self.bhue = np.append(self.bhue, (self.bhue[i] + 0.37) % 1)
                self.trail = [np.vstack([tr, tr[i:i + 1]]) for tr in self.trail]
                s.on_mult(self, 2, b[0])
        B = self.balls
        sp = np.sqrt(B[:, 2] ** 2 + B[:, 3] ** 2) + 1e-6
        B[:, 2:4] *= (self.speed / sp)[:, None]
        flat = np.abs(B[:, 3]) < self.speed * 0.35
        if flat.any():
            B[flat, 3] = np.sign(B[flat, 3] + 1e-6) * self.speed * 0.35
            B[flat, 2] = np.sign(B[flat, 2] + 1e-6) * math.sqrt(self.speed ** 2 * (1 - 0.35 ** 2))

    def draw(self, surf, t, p):
        x0, top = self.x0, self.top
        for i, j in zip(*np.nonzero((self.hp > 0) & ~self.gold)):
            c = self.rowcol[i]
            f = 0.55 + 0.15 * self.hp[i, j]
            pygame.draw.rect(surf, cb.scale_col(c, min(1, f)),
                             (x0 + j * self.cw + 3, top + i * self.bh + 3, self.cw - 6, self.bh - 6), border_radius=4)
        if self.gold_on:
            gx, gy = x0 + 3 * self.cw + 3, top + self.g0 * self.bh + 3
            gw, gh = 4 * self.cw - 6, 4 * self.bh - 6
            hot = min(1, p * 1.05)
            c = cb.lerp_col((255, 190, 30), (255, 250, 200), 0.3 * math.sin(t * 8) ** 2 * hot)
            pygame.draw.rect(surf, c, (gx, gy, gw, gh), border_radius=10)
            pygame.draw.rect(surf, (255, 240, 160), (gx, gy, gw, gh), 4, border_radius=10)
            nshow = int(len(self.cracks) * p)
            for pts in self.cracks[:nshow]:
                pts2 = [(min(max(px, gx + 6), gx + gw - 6), min(max(py, gy + 6), gy + gh - 6)) for px, py in pts]
                pygame.draw.lines(surf, (120, 70, 0), False, pts2, 3)
        a, b = self.zones[0].span(t, self.x0, self.x1)
        pygame.draw.line(surf, self.zones[0].col, (a, self.y1 + 3), (b, self.y1 + 3), 11)
        self.trail.append(self.balls[:, :2].copy())
        self.trail = self.trail[-(6 if len(self.balls) < 70 else 3):]
        cols = [self.show.theme.ball(self.bhue[i], t) for i in range(len(self.balls))]
        cb.draw_balls(surf, self.balls, self.trail, cols, self.br, "core")
        self.parts.draw(surf)

    def draw_labels(self, surf, font, t, hp_disp, digits):
        x0, top = self.x0, self.top
        for i, j in zip(*np.nonzero((self.hp > 1) & ~self.gold)):
            img = digits[self.hp[i, j]]
            surf.blit(img, img.get_rect(center=(x0 + (j + 0.5) * self.cw, top + (i + 0.5) * self.bh)))
        if self.gold_on:
            cx, cy = self.gcx, self.gcy
            text(surf, font, f"{hp_disp}", 70, (90, 45, 0), (cx, cy + 2), shadow=False)
        a, b = self.zones[0].span(t, self.x0, self.x1)
        text(surf, font, "x2", 40, self.zones[0].col, ((a + b) / 2, self.y1 - 34), shadow=False)


# ------------------------------------------------------------------ show base
class Show:
    hook = ""
    end_q = "DID YOU GUESS RIGHT?"

    def __init__(self, seed, palette):
        self.seed = seed
        self.rng = random.Random(f"show-{seed}")
        self.theme = cb.Theme(seed, palette)
        self.theme.bg = (0, 0, 0)
        self.sfx = cb.SoundStyle(seed)
        self.sfx.pad = True
        self.audio = cb.Audio(self.sfx)
        self.t = 0.0
        self.flash = 0.0
        self.shake = 0.0
        self.pops = []         # [text, col, life, size, age]
        self.win_t = None
        self.win_text = ""
        self.done = False
        self.cpop = 0.0
        self.bomb_k = 40
        self.log = []
        self.dry = False

    def popup(self, s, col, life=1.2, size=86):
        self.pops = [[s, col, life, size, 0.0]]     # one message at a time, never stacked

    # hooks the boxes call
    def on_mult(self, box, mult, x):
        self.cpop = 1.0
        if mult >= 5 or self.rng.random() < 0.25:
            self.audio.add(self.t, "double", self.sfx.note(10 + min(mult, 10)), 0.6 + 0.04 * mult, box.pan(x))

    def on_steel(self, box):
        pass

    def on_dead(self, box, k):
        pass

    def on_gold_hit(self, box, x, y):
        pass

    def win(self, s):
        self.win_t = self.t
        self.win_text = s
        self.pops = []
        self.flash = 1.0
        self.shake = 0.8
        self.audio.add(self.t, "win", 0, 1.3)
        self.audio.add(self.t, "shatter", self.sfx.note(4), 1.1)
        self.log.append(("win", round(self.t, 2)))

    def frame(self):
        for _ in range(SUB):
            self.step(DT)
            self.t += DT
        for p in self.pops:
            p[2] -= 1 / FPS
            p[4] += 1 / FPS
        self.pops = [p for p in self.pops if p[2] > 0]
        self.flash = max(0, self.flash - 2.2 / FPS)
        self.shake = max(0, self.shake - 2.5 / FPS)
        self.cpop = max(0, self.cpop - 4 / FPS)
        if self.win_t is not None and self.t > self.win_t + 3.4:
            self.done = True

    # drawing helpers
    def offset(self):
        if self.shake <= 0:
            return 0, 0
        return (random.uniform(-1, 1) * 14 * self.shake, random.uniform(-1, 1) * 14 * self.shake)

    def draw(self, font):
        surf = pygame.Surface((W, H))
        surf.fill((0, 0, 0))
        self.draw_world(surf)
        ox, oy = self.offset()
        if ox or oy:
            s2 = pygame.Surface((W, H))
            s2.fill((0, 0, 0))
            s2.blit(surf, (ox, oy))
            surf = s2
        surf = cb.bloom(surf)
        self.draw_crisp(surf, font)
        self.hud(surf, font)
        self.draw_pops(surf, font)
        self.draw_end(surf, font)
        text(surf, font, HANDLE, 30, (105, 105, 130), (W // 2, 1722), shadow=False)
        if self.flash > 0:
            fl = pygame.Surface((W, H))
            v = int(80 * self.flash)
            fl.fill((v, v, v))
            surf.blit(fl, (0, 0), special_flags=pygame.BLEND_ADD)
        return surf

    def draw_crisp(self, surf, font):
        pass

    def counter(self, surf, font, x, val, label, pop=0.0, col=WHITE, size=88):
        text(surf, font, f"{val}", int(size * (1 + 0.22 * pop)), col, (x, 238))
        text(surf, font, label, 26, GREY, (x, 300), shadow=False)

    def bar(self, surf, f, col=YEL):
        bx, by, bw, bh = 190, 1668, 700, 16
        pygame.draw.rect(surf, (40, 40, 55), (bx, by, bw, bh), border_radius=8)
        if f > 0:
            pygame.draw.rect(surf, col, (bx, by, max(bh, int(bw * min(1, f))), bh), border_radius=8)

    def draw_pops(self, surf, font):
        for s, col, life, size, age in self.pops:
            k = min(1.0, age / 0.12)
            sz = int(size * (1.35 - 0.35 * k))
            a = int(255 * min(1, life * 3))
            text(surf, font, s, sz, col, (W // 2, 1080), alpha=a)

    def draw_end(self, surf, font):
        if self.win_t is None:
            return
        st = self.t - self.win_t
        k = min(1, st / 0.15)
        cb.text(surf, font, self.win_text, int(92 * (1.3 - 0.3 * k)), GOLD, (W // 2, 930), max_w=940)
        if st > 1.3:
            a = int(255 * min(1, (st - 1.3) / 0.25))
            v = pygame.Surface((W, 150), pygame.SRCALPHA)
            v.fill((0, 0, 0, int(170 * a / 255)))
            surf.blit(v, (0, 1035))
            text(surf, font, self.end_q, 74, YEL, (W // 2, 1110), alpha=a)


# ------------------------------------------------------------------ 1) 500 strings
class Strings500(Show):
    hook = "CAN 1 BALL SNAP 500 STRINGS?"

    def __init__(self, seed, palette):
        super().__init__(seed, palette)
        th = self.theme
        r = self.rng
        colfn = (lambda f: cb.hue_col(0.78 * (1 - f) + th.h0 * 0.1, 0.85, 1.0)) if th.rainbow else \
            (lambda f: th.grad(1 - f))
        T = TUNE
        self.zone2 = Zone(2, T.get("z2", 80), r.uniform(0.45, 0.65), r.random() * 6.28, th.accent)
        self.zone5 = Zone(5, T.get("z5", 45), r.uniform(0.8, 1.0), r.random() * 6.28, (255, 70, 220))
        self.box = Climb(self, BOX, 500, 470, colfn, seed * 7 + 1, br=14, zones=[self.zone2],
                         steel=T.get("steel", (35, 55, 80)), gain=T.get("gain", 1.025), add=T.get("add", 10),
                         damp=T.get("damp", 0.3), maxb=60)
        self.r2, self.r3 = T.get("r2", 20.0), T.get("r3", 40.0)
        self.round = 1

    def step(self, dt):
        b = self.box
        b.step(dt)
        left = b.left()
        if self.round == 1 and self.t >= self.r2:
            self.round = 2
            b.zones.append(self.zone5)
            self.popup("ROUND 2:  x5 ZONE!", (255, 90, 230), 1.6, 80)
            self.audio.add(self.t, "double", self.sfx.note(14), 1.0)
            self.log.append(("r2", round(self.t, 2)))
        elif self.round == 2 and self.t >= self.r3:
            self.round = 3
            b.drop_bomb()
            self.popup("ROUND 3:  BOMB BALL!", (255, 120, 40), 1.6, 80)
            self.log.append(("r3", round(self.t, 2)))
        if self.round == 3 and left == 3 and not getattr(self, "steel_said", False):
            self.steel_said = True
            self.popup("3 STEEL STRINGS LEFT!", (220, 230, 255), 1.6, 72)
            self.log.append(("steel", round(self.t, 2)))
        if b.done() and self.win_t is None:
            self.win("ALL 500 SNAPPED!")
            self.zone2.on = self.zone5.on = False

    def on_steel(self, box):
        if box.left() == 1 and box.hp[box.cur] in (12, 4):
            self.popup("SO CLOSE!", RED, 0.9, 100)

    def draw_world(self, surf):
        self.box.draw(surf, self.t)
        self.box.draw_frame(surf)

    def draw_crisp(self, surf, font):
        self.box.draw_labels(surf, font, self.t)

    def hud(self, surf, font):
        b = self.box
        text(surf, font, self.hook, 70, YEL, (W // 2, 140))
        self.counter(surf, font, 250, b.nb(), "BALLS", self.cpop)
        text(surf, font, f"ROUND {self.round}/3", 44, WHITE, (W // 2, 238))
        self.counter(surf, font, 830, b.left(), "STRINGS LEFT")
        self.bar(surf, 1 - b.left() / b.n)


# ------------------------------------------------------------------ 2) countries
class Countries(Show):
    hook = "USA vs UK vs CANADA vs AUSTRALIA"
    end_q = "DID YOUR COUNTRY WIN?"
    PLAN = [(4, 95), (3, 120), (2, 150)]

    def __init__(self, seed, palette, order=None):
        super().__init__(seed, palette)
        self.alive = list(order or ["USA", "UK", "CAN", "AUS"])
        self.ri = 0
        self.state = "play"
        self.st = 0.0
        self.result = None
        self.new_round()

    def new_round(self):
        k, n = self.PLAN[self.ri]
        x0, x1, y0, y1 = BOX
        gap = 16
        lw = (x1 - x0 - gap * (k - 1)) / k
        self.lanes = []
        br = {4: 11, 3: 12, 2: 13}[k]
        for j, c in enumerate(self.alive):
            a = x0 + j * (lw + gap)
            col = LANECOL[c]
            colfn = (lambda f, col=col: cb.lerp_col(cb.scale_col(col, 0.45), col, 1 - f))
            zw = {4: 60, 3: 70, 2: 85}[k]
            z = Zone(2, zw, self.rng.uniform(0.6, 0.9), self.rng.random() * 6.28, YEL)
            ln = Climb(self, (a, a + lw, y0, y1), n, 430, colfn, self.seed * 100 + self.ri * 10 + j, br=br,
                       zones=[z], ballcol=cb.lerp_col(col, WHITE, 0.25), gain=1.02, add=8, damp=0.96)
            ln.code = c
            self.lanes.append(ln)
        self.state = "play"
        self.st = 0.0
        self.out = None
        self.first = None
        self.close_said = False

    def lane_of(self, c):
        for ln in self.lanes:
            if ln.code == c:
                return ln

    def step(self, dt):
        self.st += dt
        for ln in self.lanes:
            ln.step(dt)
        if self.state == "play":
            final = self.ri == len(self.PLAN) - 1
            done = [ln for ln in self.lanes if ln.done()]
            if final and not self.close_said:
                ls = sorted(ln.left() for ln in self.lanes)
                if ls[0] <= 12 and ls[1] <= 18:
                    self.close_said = True
                    self.popup("NECK AND NECK!", YEL, 1.2, 84)
            if done:
                win = done[0]
                for ln in self.lanes:
                    ln.frozen = True
                if final:
                    lose = [ln for ln in self.lanes if ln is not win][0]
                    self.log.append(("final", round(self.t, 2), win.code, lose.left()))
                    self.win(f"{NAMES[win.code]} WINS!")
                    self.champ = win.code
                    if lose.left() <= 10:
                        self.popup(f"{NAMES[lose.code]}: ONLY {lose.left()} LEFT!", RED, 1.2, 64)
                    self.state = "end"
                else:
                    others = [ln for ln in self.lanes if ln is not win]
                    out = max(others, key=lambda ln: (ln.left(), -ln.nb()))
                    self.first, self.out = win, out
                    self.log.append(("round", self.ri + 1, round(self.t, 2), win.code, out.code, out.left()))
                    self.audio.add(self.t, "win", 0, 0.8)
                    self.audio.add(self.t + 0.9, "shatter", self.sfx.note(0, -1), 1.0)
                    self.popup(f"{NAMES[out.code]} IS OUT!", RED, 2.0, 84)
                    self.state = "pause"
                    self.st = 0.0
        elif self.state == "pause" and self.st > 2.4:
            self.alive.remove(self.out.code)
            self.ri += 1
            self.new_round()
            self.popup("FINAL!" if self.ri == 2 else f"ROUND {self.ri + 1}", YEL, 1.2, 110)

    def draw_world(self, surf):
        for ln in self.lanes:
            mid = (ln.sy[0] + ln.y1) / 2 + 40
            r = min(80, (ln.x1 - ln.x0) / 2 - 20)
            img = flag(ln.code, r, grey=(ln is self.out), alpha=55)
            surf.blit(img, img.get_rect(center=((ln.x0 + ln.x1) / 2, mid)))
            ln.draw(surf, self.t)
            col = (70, 75, 100)
            if self.state in ("pause", "end") and ln is (self.first if self.state == "pause" else None):
                col = GOLD
            ln.draw_frame(surf, col)

    def draw_crisp(self, surf, font):
        for ln in self.lanes:
            ln.draw_labels(surf, font, self.t)
            cx = (ln.x0 + ln.x1) / 2
            if ln is self.out and self.state == "pause":
                v = pygame.Surface((int(ln.x1 - ln.x0), int(ln.y1 - ln.y0)), pygame.SRCALPHA)
                v.fill((0, 0, 0, 150))
                surf.blit(v, (ln.x0, ln.y0))
                text(surf, font, "OUT", 80, RED, (cx, 1300))
            if self.state == "pause" and ln is self.first:
                text(surf, font, "1ST", 64, GOLD, (cx, 1300))
            text(surf, font, f"{ln.nb()} balls", 28, GREY, (cx, ln.y1 - 80), shadow=False)

    def hud(self, surf, font):
        text(surf, font, self.hook, 58, YEL, (W // 2, 130))
        lab = "FINAL" if self.ri == 2 else f"ROUND {self.ri + 1}/3"
        text(surf, font, f"{lab}  ·  FIRST TO THE TOP", 34, WHITE, (W // 2, 192), shadow=False)
        for ln in self.lanes:
            cx = (ln.x0 + ln.x1) / 2
            k = len(self.lanes)
            fr = {4: 26, 3: 30, 2: 34}[k]
            img = flag(ln.code, fr, grey=(ln is self.out))
            surf.blit(img, img.get_rect(center=(cx - (52 if k == 4 else 70), 268)))
            text(surf, font, f"{ln.left()}", 62 if k == 4 else 72, WHITE, (cx + (22 if k == 4 else 30), 264))
            text(surf, font, "STRINGS LEFT", 20, GREY, (cx, 318), shadow=False)
        best = 1 - min(ln.left() / ln.n for ln in self.lanes)
        self.bar(surf, best)

    def draw_end(self, surf, font):
        super().draw_end(surf, font)
        if self.win_t is not None:
            st = self.t - self.win_t
            img = flag(self.champ, 90)
            k = min(1, st / 0.2)
            img = pygame.transform.smoothscale(img, (int(180 * (0.5 + 0.5 * k)),) * 2)
            surf.blit(img, img.get_rect(center=(W // 2, 780)))


# ------------------------------------------------------------------ 3) gold brick
class GoldBrick(Show):
    hook = "CAN IT BREAK THE GOLD BRICK?"

    def __init__(self, seed, palette, H=None, hit_times=None, T=58.5):
        super().__init__(seed, palette)
        self.box = Bricks(self, BOX, seed * 13 + 5)
        self.H = H or 10 ** 9
        self.ptab = None
        if hit_times:
            self.ptab = schedule(hit_times[:self.H], T)
        self.hit_times = []
        self.p = 0.0
        self.said = set()
        ft.init()
        bf = ft.Font(FONT, 22)
        self.digits = {k: bf.render(str(k), (15, 15, 25), size=22)[0] for k in range(2, 6)}

    def on_gold_hit(self, box, x, y):
        self.hit_times.append(self.t)
        h = box.gold_hits
        if self.ptab is not None:
            self.p = self.ptab[min(h, len(self.ptab) - 1)]
        self.audio.add(self.t, "hit", self.sfx.note(1, -1), 0.8, box.pan(x))
        box.parts.burst(x, y + 40, GOLD, 3, box.rng, (100, 350), 100)
        for m, s, c in ((0.9, "90%!", WHITE), (0.97, "97%...", YEL), (0.99, "99%... SO CLOSE!", RED)):
            if self.p >= m and m not in self.said:
                self.said.add(m)
                self.popup(s, c, 1.3, 90)
        if h >= self.H and box.gold_on:
            box.break_gold()
            self.p = 1.0
            self.win("GOLD BRICK BROKEN!")

    def step(self, dt):
        self.box.step(dt)

    def hp_disp(self):
        return max(0, int(math.ceil(999 * (1 - self.p))))

    def draw_world(self, surf):
        self.box.draw(surf, self.t, self.p)
        pygame.draw.rect(surf, (70, 75, 100), (BOX[0] - 4, BOX[2] - 4, BOX[1] - BOX[0] + 8, BOX[3] - BOX[2] + 8), 4,
                         border_radius=8)

    def draw_crisp(self, surf, font):
        self.box.draw_labels(surf, font, self.t, self.hp_disp(), self.digits)

    def hud(self, surf, font):
        b = self.box
        text(surf, font, self.hook, 70, YEL, (W // 2, 140))
        self.counter(surf, font, 200, b.nb(), "BALLS", self.cpop)
        self.counter(surf, font, W // 2, f"{int(self.p * 100)}%", "GOLD BROKEN", col=GOLD)
        self.counter(surf, font, 880, b.left(), "BRICKS LEFT")
        self.bar(surf, self.p, GOLD)


def schedule(hits, T):
    """map gold hit number -> shown % so it climbs steadily and hangs at 97-99% near the end"""
    tf = hits[0]
    out = [0.0]
    for t in hits:
        if t < T - 7:
            p = 0.96 * ((t - tf) / max(1, T - 7 - tf)) ** 0.85
        elif t < T - 3:
            p = 0.96 + 0.03 * (t - (T - 7)) / 4
        else:
            p = 0.99 + 0.009 * (t - (T - 3)) / 3
        out.append(min(p, 0.999))
    return out


# ------------------------------------------------------------------ 4) shrinking levels
class Levels(Show):
    hook = "1 BALL vs 1,000 STRINGS"
    LV = [((40, 1040, 345, 1640), 400, 440, 110),
          ((150, 930, 395, 1600), 300, 390, 70),
          ((250, 830, 445, 1560), 300, 340, 70)]

    def __init__(self, seed, palette):
        super().__init__(seed, palette)
        self.li = 0
        self.state = "play"
        self.st = 0.0
        self.total = 1000
        self.armed = False
        self.rescued = False
        self.prev_rect = None
        self.carry = 1
        self.new_level()

    def new_level(self):
        rect, n, wallh, zw = self.LV[self.li]
        th = self.theme
        T = TUNE
        zw = T.get("zw", (200, 130, 60))[self.li]
        off = self.li * 0.33
        colfn = (lambda f: cb.hue_col(off + 0.75 * (1 - f), 0.85, 1.0)) if th.rainbow else \
            (lambda f: th.grad((1 - f + off) % 1.0))
        zones = [Zone(2, zw, self.rng.uniform(0.5, 0.7), self.rng.random() * 6.28, th.accent)]
        if self.li == 2:
            zones.append(Zone(0, T.get("lava1", 170), self.rng.uniform(0.9, 1.1), self.rng.random() * 6.28,
                              (255, 40, 30), "lava"))
            zones.append(Zone(0, T.get("lava2", 140), self.rng.uniform(1.2, 1.5), self.rng.random() * 6.28,
                              (255, 40, 30), "lava"))
        b = Climb(self, rect, n, wallh, colfn, self.seed * 31 + self.li, br=14 - self.li, zones=zones,
                  gain=T.get("gain", 1.03), add=T.get("add", 10), damp=T.get("damp", 0.9),
                  maxb=T.get("maxb", 60))
        # the balls from the last level drop into the smaller box
        for j in range(self.carry - 1):
            x = b.rng.uniform(b.x0 + 20, b.x1 - 20)
            nb = np.array([[x, b.y1 - b.rng.uniform(100, 500), b.rng.uniform(-300, 300),
                            -b.vmax * b.rng.uniform(0.5, 0.9)]])
            b.balls = np.vstack([b.balls, nb])
            b.bhue = np.append(b.bhue, b.rng.random())
            b.trail = [np.vstack([tr, nb[:, :2]]) for tr in b.trail]
        b.peak = len(b.balls)
        self.box = b
        self.state = "play"
        self.st = 0.0

    def left(self):
        rest = sum(n for _, n, _, _ in self.LV[self.li + 1:])
        return self.box.left() + rest

    def on_dead(self, box, k):
        if box.nb() <= 3:
            self.popup(f"ONLY {box.nb()} BALL{'S' if box.nb() > 1 else ''} LEFT!", RED, 1.0, 80)

    def step(self, dt):
        self.st += dt
        b = self.box
        if self.state == "shrink":
            if self.st > 1.6:
                self.new_level()
                if self.li == 2:
                    self.popup("LEVEL 3: LAVA FLOOR!", (255, 80, 50), 1.8, 80)
                else:
                    self.popup(f"LEVEL {self.li + 1}: SMALLER BOX", YEL, 1.6, 76)
            return
        b.step(dt)
        if self.li == 2 and not self.rescued:
            if b.peak >= 5 or self.st > 3:
                self.armed = True
            if self.armed and b.nb() == 1:
                self.rescued = True
                for z in b.zones:
                    if z.kind == "lava":
                        z.on = False
                b.zones.append(Zone(10, 150, 0.7, self.rng.random() * 6.28, (60, 255, 140)))
                self.popup("LAST BALL!  x10 ZONE!", (60, 255, 140), 1.8, 80)
                self.audio.add(self.t, "double", self.sfx.note(16), 1.0)
                self.log.append(("last", round(self.t, 2), b.left()))
        if b.done():
            if self.li == 2:
                if self.win_t is None:
                    self.win("ALL 1,000 SNAPPED!")
                    for z in b.zones:
                        z.on = False
                return
            self.log.append(("level", self.li + 1, round(self.t, 2), b.nb()))
            self.prev_rect = (b.x0, b.x1, b.y0, b.y1)
            self.carry = b.nb()
            self.audio.add(self.t, "win", 0, 0.8)
            self.popup(f"LEVEL {self.li + 1} CLEAR!", GOLD, 1.4, 90)
            self.li += 1
            self.state = "shrink"
            self.st = 0.0
            self.flash = 0.6

    def on_mult(self, box, mult, x):
        super().on_mult(box, mult, x)
        if mult == 10:
            if getattr(self, "x10_done", False):
                return
            self.x10_done = True
            for z in box.zones:
                if z.mult == 10:
                    z.on = False
                elif z.mult == 2:
                    z.w = TUNE.get("zfin", 150)
            self.popup("x10 !!!", (60, 255, 140), 1.4, 130)
            self.flash = 0.8
            self.shake = 0.6
            self.log.append(("x10", round(self.t, 2)))

    def draw_world(self, surf):
        if self.state == "shrink":
            a = self.prev_rect
            bnew = self.LV[self.li][0]
            k = min(1, max(0, (self.st - 0.6) / 0.9))
            k = k * k * (3 - 2 * k)
            x0, x1, y0, y1 = [a[i] + (bnew[i] - a[i]) * k for i in range(4)]
            self.box.ropes.draw(surf, 3)
            self.box.parts.draw(surf)
            pygame.draw.rect(surf, (90, 95, 125), (x0 - 4, y0 - 4, x1 - x0 + 8, y1 - y0 + 8), 4, border_radius=8)
            return
        self.box.draw(surf, self.t)
        self.box.draw_frame(surf)

    def draw_crisp(self, surf, font):
        if self.state != "shrink":
            self.box.draw_labels(surf, font, self.t)

    def hud(self, surf, font):
        b = self.box
        text(surf, font, self.hook, 72, YEL, (W // 2, 140))
        self.counter(surf, font, 230, b.nb() if self.state != "shrink" else self.carry, "BALLS", self.cpop)
        text(surf, font, f"LEVEL {self.li + 1}/3", 44, WHITE, (W // 2, 238))
        self.counter(surf, font, 850, self.left(), "STRINGS LEFT")
        self.bar(surf, 1 - self.left() / self.total)


# ------------------------------------------------------------------ run
def make(video, seed, palette, **kw):
    return {"strings": Strings500, "countries": Countries, "gold": GoldBrick, "levels": Levels}[video](
        seed, palette, **kw)


def dry(video, seed, palette="rainbow", cap=75.0, **kw):
    Parts.off = True
    s = make(video, seed, palette, **kw)
    s.dry = True
    while not s.done and s.t < cap:
        for _ in range(SUB):
            s.step(DT)
            s.t += DT
        if s.win_t is not None and s.t > s.win_t + 0.05:
            break
    return s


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
    while not show.done and frames < FPS * 80:
        show.frame()
        last = show.draw(font)
        ff.stdin.write(pygame.image.tobytes(last, "RGB"))
        frames += 1
    for _ in range(int(hold * FPS)):
        ff.stdin.write(pygame.image.tobytes(last, "RGB"))
        frames += 1
    ff.stdin.close()
    ff.wait()
    dur = frames / FPS
    show.audio.render(dur, wav)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vid, "-i", wav, "-c:v", "copy",
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "44100", "-c:a", "aac",
                    "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], check=True)
    return dur


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True, choices=["strings", "countries", "gold", "levels"])
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--palette", default="rainbow")
    ap.add_argument("--scan", action="store_true")
    ap.add_argument("--range", default="1,40")
    ap.add_argument("--out")
    ap.add_argument("--preset", default="medium")
    ap.add_argument("--order", default="", help="countries lane order, e.g. CAN,UK,AUS,USA")
    a = ap.parse_args()
    if a.scan:
        lo, hi = map(int, a.range.split(","))
        for sd in range(lo, hi):
            s = dry(a.video, sd, a.palette)
            print(sd, round(s.t, 1), s.log, flush=True)
        return
    kw = {}
    if a.video == "countries" and a.order:
        kw = dict(order=a.order.split(","))
    if a.video == "gold":
        s = dry("gold", a.seed, a.palette, cap=58.5)
        ht = s.hit_times
        kw = dict(H=len(ht), hit_times=ht, T=58.5)
        print("gold hits", len(ht), "first", round(ht[0], 1) if ht else None)
    show = make(a.video, a.seed, a.palette, **kw)
    dur = render(show, a.out, a.preset)
    print("duration", round(dur, 2), show.log)


if __name__ == "__main__":
    main()

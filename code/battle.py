#!/usr/bin/env python3
"""
Gravity Teaser: "Which country wins?" (country battle format).

8 country balls (flag balls) drop at once toward the trophy core. Rotating neon
rings with one gap each stand in the way. Touching RED = that country is OUT,
and its ball plugs the red spot. First country to reach the trophy wins.
Twist: pick seeds where the leader dies on the last ring and an underdog wins.

  python3 battle.py --scan 7 --lo 26 --hi 32          # find good seeds
  python3 battle.py --seed 12 --rings 7 --theme 31 --palette sunset --out short.mp4
"""
import argparse, math, os, random, subprocess, tempfile

import numpy as np
import pygame
import pygame.freetype as ft
import cpbase as cb
import pp

BR = 24
pp.BALL_R = BR
W, H, FPS, SUB, DT = pp.W, pp.H, pp.FPS, pp.SUB, pp.DT
CX, CY, TH, G = pp.CX, pp.CY, pp.TH, 2100.0
YEL, WHITE, GOLD, RED = pp.YEL, pp.WHITE, pp.GOLD, pp.RED

R_, W_, B_ = (220, 30, 50), (255, 255, 255), (30, 60, 170)


COLORS = {"BLUE": (40, 110, 255), "GREEN": (40, 230, 90), "PINK": (255, 90, 200), "CYAN": (40, 235, 255),
          "ORANGE": (255, 150, 20), "PURPLE": (160, 70, 255), "WHITE": (235, 235, 245), "LIME": (190, 255, 40),
          "GOLD": (255, 205, 40), "TEAL": (20, 190, 160)}


def flag_surface(code, size):
    s = pygame.Surface((size, size), pygame.SRCALPHA)
    u = size / 10.0
    if code in COLORS:
        c = COLORS[code]
        s.fill(c)
        pygame.draw.circle(s, cb.lerp_col(c, (255, 255, 255), 0.55), (size * 0.36, size * 0.34), size * 0.16)
    elif code == "USA":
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
    elif code == "GER":
        for i, c in enumerate(((20, 20, 20), (220, 20, 30), (255, 205, 0))):
            pygame.draw.rect(s, c, (0, i * size / 3, size, size / 3 + 1))
    elif code == "BRA":
        s.fill((0, 155, 60))
        c = size / 2
        pygame.draw.polygon(s, (255, 220, 0), [(c, u * 1.2), (size - u * 0.6, c), (c, size - u * 1.2), (u * 0.6, c)])
        pygame.draw.circle(s, (20, 40, 140), (c, c), u * 2.2)
    elif code == "JPN":
        s.fill(W_)
        pygame.draw.circle(s, (210, 0, 40), (size / 2, size / 2), u * 3)
    elif code == "FRA":
        for i, c in enumerate(((20, 50, 170), W_, (230, 30, 50))):
            pygame.draw.rect(s, c, (i * size / 3, 0, size / 3 + 1, size))
    elif code == "MEX":
        for i, c in enumerate(((0, 120, 70), W_, (210, 20, 40))):
            pygame.draw.rect(s, c, (i * size / 3, 0, size / 3 + 1, size))
        pygame.draw.circle(s, (140, 90, 40), (size / 2, size / 2), u * 1.1)
    mask = pygame.Surface((size, size), pygame.SRCALPHA)
    pygame.draw.circle(mask, (255, 255, 255, 255), (size / 2, size / 2), size / 2)
    s.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    pygame.draw.circle(s, (255, 255, 255), (size / 2, size / 2), size / 2, max(2, size // 18))
    return s


_cache = {}


def flag(code, r, grey=False):
    key = (code, int(r), grey)
    if key not in _cache:
        big = flag_surface(code, 240)
        img = pygame.transform.smoothscale(big, (int(2 * r), int(2 * r)))
        if grey:
            g = pygame.Surface(img.get_size(), pygame.SRCALPHA)
            g.fill((90, 90, 100, 255))
            img.blit(g, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
            img.blit(g, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        _cache[key] = img
    return _cache[key]


RED_PX = (80, 140)
GRACE = 1.2
COUNTRIES = ["USA", "UK", "CAN", "AUS", "GER", "BRA", "JPN", "FRA"]


class Battle:
    def __init__(self, seed, nrings, theme, countries, speed=2.0, ramp=0.010):
        self.rng = random.Random(seed * 7919 + 3)
        rmax, rmin = 480, 150
        self.rings = []
        for k in range(nrings):
            R = rmax - (rmax - rmin) * k / max(1, nrings - 1)
            t = k / max(1, nrings - 1)
            ring = pp.Ring(R, self.rng, speed * (1 + 0.25 * t) * self.rng.uniform(0.85, 1.15), theme.grad(t))
            # smaller red arc than the single-ball format: 8 balls hit it far more often
            ring.cells[ring.cells == 1] = 0
            gap_c = np.where(ring.cells == 2)[0]
            cell = 2 * math.pi / pp.NC
            g_mid = math.atan2(np.sin(gap_c * cell).mean(), np.cos(gap_c * cell).mean())
            ln = self.rng.uniform(*RED_PX) / R
            ring._set(g_mid + math.pi + self.rng.uniform(-0.8, 0.8), ln, 1, keep_gap=True)
            self.rings.append(ring)
        self.n = nrings
        self.core_r = 72
        self.ramp = ramp
        self.t = 0.0
        self.won = None
        self.win_t = None
        self.events = []
        self.particles = []
        self.balls = []
        order = list(countries)
        self.rng.shuffle(order)
        a0 = self.rng.uniform(0, 2 * math.pi)
        for i, c in enumerate(order):
            a = a0 + i * 2 * math.pi / len(order)
            p = np.array([math.cos(a), math.sin(a)]) * 515
            tang = np.array([-math.sin(a), math.cos(a)]) * self.rng.uniform(-200, 200)
            self.balls.append({"c": c, "p": p, "v": -p / 515 * 60 + tang, "z": 0, "alive": True,
                               "trail": [], "best": 0, "out_t": None, "out_ring": None})
        self.leader_hist = []

    def alive(self):
        return [b for b in self.balls if b["alive"]]

    def best(self):
        return max(b["z"] for b in self.balls)

    def leader(self):
        al = self.alive()
        if not al:
            return None
        return max(al, key=lambda b: (b["z"], -float(np.hypot(*b["p"]))))

    def kill(self, b, ring_i, theta):
        r = self.rings[ring_i]
        r.plug(theta)
        r.flash = 1.0
        b["alive"] = False
        b["out_t"] = self.t
        b["out_ring"] = ring_i
        b["plug"] = (ring_i, r.local(theta))
        self.events.append((self.t, "die", (ring_i, b["c"], b["p"].copy())))
        for _ in range(18):
            a = self.rng.uniform(0, 2 * math.pi)
            s = self.rng.uniform(150, 600)
            self.particles.append([b["p"][0], b["p"][1], math.cos(a) * s, math.sin(a) * s, 0.6, RED])

    def step_ball(self, b, dt):
        p, v = b["p"], b["v"]
        d = float(np.hypot(*p))
        n = p / d
        v += -n * G * dt
        p += v * dt
        d = float(np.hypot(*p))
        n = p / d
        theta = math.atan2(p[1], p[0])
        z = b["z"]
        vn = float(v @ n)
        if z < self.n:
            r = self.rings[z]
            half = BR / r.R
            if d - BR < r.R + TH / 2 and d > r.R - TH / 2 - BR:
                if r.is_gap(theta, half * 0.9):
                    if d < r.R:
                        b["z"] = z + 1
                        if b["z"] > b["best"]:
                            b["best"] = b["z"]
                        self.events.append((self.t, "pass", (z, b["c"])))
                        r.flash = 1.0
                elif vn < 0 and d > r.R:
                    if r.cells[r.cell_at(theta)] == 1 and self.t > GRACE:
                        self.kill(b, z, theta)
                        return
                    vt = v - vn * n
                    out = min(max(-vn * 0.8, 260.0), 340.0)
                    vt = vt * 0.5 + np.array([-n[1], n[0]]) * self.rng.uniform(-110, 110)
                    sp = float(np.hypot(*vt))
                    if sp > 420:
                        vt *= 420 / sp
                    b["v"] = n * out + vt
                    b["p"] = n * (r.R + TH / 2 + BR)
                    self.events.append((self.t, "bounce", (z, float(p[0]))))
        else:
            if d < self.core_r + BR:
                self.won = b
                self.win_t = self.t
                self.events.append((self.t, "win", b["c"]))
                return
        if z > 0:
            r = self.rings[z - 1]
            if d + BR > r.R - TH / 2 and vn > 0:
                if r.is_gap(theta, BR / r.R * 0.9):
                    if d > r.R:
                        b["z"] = z - 1
                else:
                    b["v"] = v - 2 * vn * n * 0.9
                    b["p"] = n * (r.R - TH / 2 - BR)
        else:
            if d + BR > 540 and vn > 0:
                b["v"] = v - 2 * vn * n * 0.9

    def collide(self):
        al = self.alive()
        for i in range(len(al)):
            for j in range(i + 1, len(al)):
                a, b = al[i], al[j]
                d = b["p"] - a["p"]
                dist = float(np.hypot(*d))
                if 0 < dist < 2 * BR:
                    n = d / dist
                    ov = 2 * BR - dist
                    a["p"] -= n * ov / 2
                    b["p"] += n * ov / 2
                    rel = float((a["v"] - b["v"]) @ n)
                    if rel > 0:
                        a["v"] -= n * rel * 0.9
                        b["v"] += n * rel * 0.9

    def frame(self):
        for _ in range(SUB):
            self.t += DT
            for r in self.rings:
                r.step(DT)
                r.om *= 1 + self.ramp * DT
            if self.won:
                continue
            for b in self.alive():
                self.step_ball(b, DT)
                if self.won:
                    break
            self.collide()
        for b in self.balls:
            if b["alive"]:
                b["trail"].append(b["p"].copy())
                b["trail"] = b["trail"][-8:]
        L = self.leader()
        self.leader_hist.append((self.t, L["c"] if L else None))
        for pt in self.particles:
            pt[0] += pt[2] / FPS
            pt[1] += pt[3] / FPS
            pt[2] *= 0.93
            pt[3] *= 0.93
            pt[4] -= 1 / FPS
        self.particles = [p for p in self.particles if p[4] > 0]

    def leader_at(self, t):
        best = None
        for tt, c in self.leader_hist:
            if tt <= t:
                best = c
        return best


def dry(seed, nrings, theme, cap=45.0, names=None):
    bt = Battle(seed, nrings, theme, names or COUNTRIES)
    while not bt.won and bt.t < cap and bt.alive():
        bt.frame()
    if not bt.won:
        return None
    outs = [b for b in bt.balls if not b["alive"]]
    close = [b for b in outs if b["out_ring"] >= nrings - 2]
    lead5 = bt.leader_at(bt.win_t - 5)
    return {"t": round(bt.win_t, 1), "winner": bt.won["c"], "out": len(outs), "close": len(close),
            "comeback": lead5 != bt.won["c"], "lead5": lead5}


class Show:
    def __init__(self, seed, nrings, hook, theme_seed, palette, audio_seed, names=None, label="", final=True,
                 hint="TOUCH RED = OUT.  PICK ONE NOW!"):
        self.theme = cb.Theme(theme_seed, palette)
        self.sfx = cb.SoundStyle(audio_seed)
        self.audio = cb.Audio(self.sfx)
        self.names = names or COUNTRIES
        self.label = label
        self.final = final
        self.hint = hint
        self.bt = Battle(seed, nrings, self.theme, self.names)
        self.hook = hook
        self.t = 0.0
        self.state = "play"
        self.st = 0.0
        self.frags = []
        self.flash = 0.0
        self.shake = 0.0
        self.pop = None
        self.ev_i = 0
        self.done = False
        self.last_bounce = -1
        self.comeback = False

    def note(self, s, o=0):
        return self.sfx.note(s, o)

    def sounds(self):
        bt = self.bt
        while self.ev_i < len(bt.events):
            t, kind, data = bt.events[self.ev_i]
            self.ev_i += 1
            if kind == "bounce":
                if t - self.last_bounce < 0.07:
                    continue
                self.last_bounce = t
                z, x = data
                self.audio.add(t, "hit", self.note(z * 2 + 2), 0.35 + 0.04 * z, max(-0.8, min(0.8, x / 540 * 0.7)))
            elif kind == "pass":
                z, c = data
                self.audio.add(t, "double", self.note(z * 2 + 5, 0), 0.8)
                self.flash = max(self.flash, 0.2)
            elif kind == "die":
                ri, c, p = data
                self.audio.add(t, "snap", self.note(ri, -1), 1.0, max(-0.8, min(0.8, p[0] / 540 * 0.7)))
                self.shake = 0.35
                if ri >= bt.n - 2:
                    self.pop = (f"{c} SO CLOSE!", RED, 1.1)
                else:
                    self.pop = (f"{c} IS OUT!", RED, 0.9)
            elif kind == "win":
                self.audio.add(t, "win", 0, 1.3)
                self.audio.add(t, "shatter", self.note(4, 0), 1.2)
                self.flash = 1.0

    def frame(self):
        bt = self.bt
        bt.frame()
        if self.state == "play":
            self.sounds()
            if bt.won:
                self.state = "payoff"
                self.st = 0.0
                self.comeback = bt.leader_at(bt.win_t - 5) != bt.won["c"]
                for k, ring in enumerate(reversed(bt.rings)):
                    ring.die_at = 0.1 + 0.09 * k
        else:
            self.st += 1 / FPS
            for ring in bt.rings:
                if ring.alive and self.st >= ring.die_at:
                    ring.alive = False
                    self.audio.add(self.t, "shatter", self.note(int(ring.R / 60), 0), 0.6)
                    cell = 2 * math.pi / pp.NC
                    for i in range(0, pp.NC, 3):
                        if ring.cells[i] == 2:
                            continue
                        a = ring.phi + i * cell
                        p = np.array([ring.R * math.cos(a), ring.R * math.sin(a)])
                        sp = random.uniform(300, 900)
                        col = RED if ring.cells[i] == 1 else ring.col
                        self.frags.append([p, p / ring.R * sp + np.random.randn(2) * 120, 1.2, col])
            for f in self.frags:
                f[0] = f[0] + f[1] / FPS
                f[1] = f[1] * 0.96
                f[2] -= 1 / FPS
            self.frags = [f for f in self.frags if f[2] > 0]
            if self.st > (4.2 if self.final else 3.0):
                self.done = True
        self.t += 1 / FPS
        self.flash = max(0.0, self.flash - 1.8 / FPS)
        self.shake = max(0.0, self.shake - 2.5 / FPS)
        if self.pop:
            self.pop = (self.pop[0], self.pop[1], self.pop[2] - 1 / FPS)
            if self.pop[2] <= 0 or self.state != "play":
                self.pop = None

    def draw(self, font):
        bt = self.bt
        surf = pygame.Surface((W, H))
        surf.fill((0, 0, 0))
        ox = oy = 0
        if self.shake > 0:
            ox = random.uniform(-1, 1) * 10 * self.shake
            oy = random.uniform(-1, 1) * 10 * self.shake
        off = (ox, oy)
        pygame.draw.circle(surf, (28, 28, 40), (CX + ox, CY + oy), 545, 3)
        for ring in bt.rings:
            if ring.alive:
                pp.draw_ring(surf, ring, 1.0, off)
        for f in self.frags:
            pygame.draw.circle(surf, cb.scale_col(f[3], min(1, f[2])), (CX + f[0][0], CY + f[0][1]), 6)
        if self.state == "payoff":
            g = min(1, self.st * 2)
            pygame.draw.circle(surf, (90, 60, 0), (CX, CY), int(bt.core_r * (1.3 + 0.4 * g)))
            pp.draw_trophy(surf, 1.25 + 0.3 * g, g)
        else:
            pygame.draw.circle(surf, (40, 30, 0), (CX, CY), bt.core_r, 0)
            pygame.draw.circle(surf, (120, 90, 10), (CX, CY), bt.core_r, 3)
            pp.draw_trophy(surf, 1.25, 0)
        for b in bt.balls:
            if not b["alive"]:
                continue
            if self.state == "payoff" and b is not bt.won:
                continue
            tr = b["trail"]
            for k, q in enumerate(tr[:-1]):
                f = (k + 1) / len(tr)
                pygame.draw.circle(surf, cb.scale_col((200, 200, 220), f * 0.35), (CX + q[0] + ox, CY + q[1] + oy), int(BR * f * 0.8))
        for pt in bt.particles:
            pygame.draw.circle(surf, cb.scale_col(pt[5], max(0, pt[4] / 0.6)), (CX + pt[0], CY + pt[1]), 5)
        surf = cb.bloom(surf)
        # flags drawn after bloom so they stay crisp
        for b in bt.balls:
            if not b["alive"]:
                ring = bt.rings[b["out_ring"]]
                if not ring.alive:
                    continue
                a = ring.phi + b["plug"][1]
                q = (CX + ox + ring.R * math.cos(a), CY + oy + ring.R * math.sin(a))
                img = flag(b["c"], BR, grey=True)
                surf.blit(img, img.get_rect(center=q))
                continue
            if self.state == "payoff" and b is not bt.won:
                continue
            if self.state == "payoff":
                s = min(1, self.st * 2.5)
                q = (CX, CY - 250 * s)
                r = BR * (1 + 2.6 * s)
            else:
                q = (CX + b["p"][0] + ox, CY + b["p"][1] + oy)
                r = BR
            img = flag(b["c"], r)
            surf.blit(img, img.get_rect(center=q))
            if self.state == "play":
                cb.text(surf, font, b["c"], 26, WHITE, (q[0], q[1] - BR - 18))
        self.hud(surf, font)
        if self.flash > 0:
            fl = pygame.Surface((W, H))
            v = int(90 * self.flash)
            fl.fill((v, v, v))
            surf.blit(fl, (0, 0), special_flags=pygame.BLEND_ADD)
        return surf

    def hud(self, surf, font):
        bt = self.bt
        cb.text(surf, font, self.hook, 84, YEL, (W // 2, 200))
        ly = 0
        if self.label:
            cb.text(surf, font, self.label, 46, (200, 200, 220), (W // 2, 290))
            ly = 60
        al = len(bt.alive())
        if self.state == "play":
            cb.text(surf, font, f"ALIVE {al}/{len(bt.balls)}", 96, WHITE, (W // 2, 330 + ly))
        else:
            cb.text(surf, font, f"{bt.won['c']} WINS!", 110, GOLD, (W // 2, 330 + ly))
        if self.pop:
            a = int(255 * min(1, self.pop[2] * 4))
            cb.text(surf, font, self.pop[0], 64, self.pop[1], (W // 2, 1525), alpha=a)
        elif self.state == "play" and bt.t < 5.0:
            a = 255 if bt.t < 4.0 else int(255 * (5.0 - bt.t))
            cb.text(surf, font, self.hint, 38, (255, 120, 140), (W // 2, 1525), alpha=a)
        # scoreboard: all 8 flags, dead ones grey + red X, leader marked
        L = bt.won if bt.won else bt.leader()
        n = len(bt.balls)
        x0, gap, y = W // 2 - (n - 1) * 115 / 2, 115, 1610
        for i, c in enumerate(self.names):
            b = next(bb for bb in bt.balls if bb["c"] == c)
            x = x0 + i * gap
            img = flag(c, 32, grey=not b["alive"])
            surf.blit(img, img.get_rect(center=(x, y)))
            if not b["alive"]:
                pygame.draw.line(surf, RED, (x - 26, y - 26), (x + 26, y + 26), 7)
                pygame.draw.line(surf, RED, (x - 26, y + 26), (x + 26, y - 26), 7)
            elif L is b:
                pygame.draw.circle(surf, YEL, (x, y), 40, 5)
            cb.text(surf, font, c, 24 if len(c) <= 4 else 19, (210, 210, 225) if b["alive"] else (110, 110, 120), (x, y + 52))
        lead = L["c"] if L else "-"
        cb.text(surf, font, f"LEADER: {lead}  RING {min(bt.best(), bt.n)}/{bt.n}", 38, (210, 210, 225), (W // 2, 1715))
        cb.text(surf, font, pp.HANDLE, 30, (95, 95, 115), (W // 2, 1775))
        if self.state == "payoff":
            if self.comeback and self.st > 0.6:
                cb.text(surf, font, "COMEBACK WIN!", 70, WHITE, (W // 2, 1380))
            if self.st > 1.6:
                if self.final:
                    cb.text(surf, font, "DID YOU GUESS RIGHT?", 84, YEL, (W // 2, 1470))
                else:
                    cb.text(surf, font, "NEXT ROUND: HARDER", 64, WHITE, (W // 2, 1470))


def render(show, out, hold=1.0):
    pygame.font.init()
    ft.init()
    font = ft.Font(pp.FONT, 40)
    tmp = tempfile.mkdtemp()
    vid, wav = os.path.join(tmp, "v.mp4"), os.path.join(tmp, "a.wav")
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264",
                           "-preset", "medium", "-crf", "16", "-maxrate", "20M", "-bufsize", "40M",
                           "-pix_fmt", "yuv420p", "-profile:v", "high", vid], stdin=subprocess.PIPE)
    frames, last = 0, None
    while not show.done and frames < FPS * 90:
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


def concat(parts, out):
    tmp = tempfile.mkdtemp()
    lst = os.path.join(tmp, "l.txt")
    with open(lst, "w") as f:
        for p in parts:
            f.write(f"file '{os.path.abspath(p)}'\n")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy",
                    "-movflags", "+faststart", out], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scan", type=int)
    ap.add_argument("--lo", type=float, default=24)
    ap.add_argument("--hi", type=float, default=31)
    ap.add_argument("--seed", type=int)
    ap.add_argument("--seeds", default="", help="long cut: 3 seeds, one per round")
    ap.add_argument("--rings", default="7", help="rings, or 3 comma values for the long cut")
    ap.add_argument("--theme", type=int, default=31)
    ap.add_argument("--palette", default="sunset")
    ap.add_argument("--hook", default="")
    ap.add_argument("--names", default="", help="comma list: country codes or colour names")
    ap.add_argument("--colors", action="store_true", help="colour race instead of countries")
    ap.add_argument("--out")
    a = ap.parse_args()
    if a.names:
        names = a.names.split(",")
    elif a.colors:
        names = ["BLUE", "GREEN", "PINK", "CYAN", "ORANGE", "PURPLE", "WHITE", "LIME"]
    else:
        names = COUNTRIES
    hook = a.hook or ("WHICH COLOR WINS?" if a.colors else "WHICH COUNTRY WINS?")
    hint = "TOUCH RED = OUT.  PICK A COLOR NOW!" if a.colors else "TOUCH RED = OUT.  PICK ONE NOW!"
    if a.scan:
        th = cb.Theme(a.theme, a.palette)
        for s in range(1, 300):
            r = dry(s, a.scan, th, names=names)
            if r and a.lo <= r["t"] <= a.hi and r["out"] >= 3:
                print(s, r, flush=True)
        return
    if a.seeds:
        seeds = [int(x) for x in a.seeds.split(",")]
        rings = [int(x) for x in a.rings.split(",")]
        parts, total = [], 0.0
        tmp = tempfile.mkdtemp()
        for i, (sd, nr) in enumerate(zip(seeds, rings)):
            show = Show(sd, nr, hook, a.theme + i, a.palette, a.theme + i, names, f"ROUND {i + 1}/3", i == 2, hint)
            p = os.path.join(tmp, f"r{i}.mp4")
            total += render(show, p, hold=1.0 if i == 2 else 0.0)
            print("round", i + 1, "winner", show.bt.won["c"] if show.bt.won else None, flush=True)
            parts.append(p)
        concat(parts, a.out)
        print("duration", round(total, 2))
        return
    show = Show(a.seed, int(a.rings), hook, a.theme, a.palette, a.theme, names, "", True, hint)
    dur = render(show, a.out)
    print("duration", round(dur, 2), "winner", show.bt.won["c"] if show.bt.won else None)


if __name__ == "__main__":
    main()

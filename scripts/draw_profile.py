#!/usr/bin/env python3
"""Draw the animated scenes on my GitHub profile. No dependencies.

Everything is made of voxels in one small isometric engine. In the header, my
name is a building: each pipe is routed through it with A*, and the layout is
checked for clashes before anything is written.

    python scripts/draw_profile.py

Lettering outlines (lettering.json) are set in Archivo, SIL Open Font License.
"""
from __future__ import annotations

import heapq
import json
import math
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
# top, front and end tones for the name, so its front face stands out
CONCRETE = ("#9db4f2", "#ffffff", "#5f79cc")
LETTERING = json.loads((ROOT / "scripts" / "lettering.json").read_text(encoding="utf-8"))
STEPS = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))

COBALT, RED, GREEN, YELLOW = "#1b44b8", "#f0503a", "#17795f", "#f6b820"
PINK, CYAN, INK, PAPER = "#f59ab8", "#2ba9cf", "#1b2238", "#f4f6ff"


def shade(colour, k):
    rgb = [int(colour[i:i + 2], 16) for i in (1, 3, 5)]
    rgb = [c + (255 - c) * (k - 1) if k > 1 else c * k for c in rgb]
    return "#" + "".join(f"{round(c):02x}" for c in rgb)


def add(a, b):
    return tuple(i + j for i, j in zip(a, b))


class Scene:
    """Boxes on a voxel grid, drawn back to front with an orthographic camera."""

    def __init__(self, width, height, ground, yaw, pitch, scale, origin):
        self.size, self.ground, self.scale, self.origin = (width, height), ground, scale, origin
        self.yaw, self.pitch = math.radians(yaw), math.radians(pitch)
        self.colours, self.items, self.css, self.under, self.over = {}, [], [], "", ""

    def project(self, p):
        x, y, z = p
        u = x * math.cos(self.yaw) + y * math.sin(self.yaw)
        d = -x * math.sin(self.yaw) + y * math.cos(self.yaw)
        v = -d * math.sin(self.pitch) - z * math.cos(self.pitch)
        return self.origin[0] + u * self.scale, self.origin[1] + v * self.scale

    def depth(self, p):
        d = -p[0] * math.sin(self.yaw) + p[1] * math.cos(self.yaw)
        return -d * math.cos(self.pitch) + p[2] * math.sin(self.pitch)

    def outline(self, points):
        """A closed path with relative moves, which keeps the files small."""
        pts = [self.project(p) for p in points]
        out = "M%.1f %.1fl" % pts[0]
        return out + " ".join("%.1f %.1f" % (b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])) + "z"

    def colour(self, value):
        return self.colours.setdefault(value, "abcdefghijklmnopqrstuvwxyz"[len(self.colours)])

    def tones(self):
        for c, key in self.colours.items():
            trio = c if isinstance(c, tuple) else [shade(c, k) for k in (1.25, .96, .7)]
            yield from ((key + side, tone) for side, tone in zip("tfe", trio))

    def faces(self, lo, hi, colour, hidden=()):
        (x0, y0, z0), (x1, y1, z1) = lo, hi
        key = self.colour(colour)
        for side, normal, corners in (
            ("t", (0, 0, 1), [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]),
            ("f", (0, -1, 0), [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)]),
            ("e", (1, 0, 0), [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)]),
        ):
            if normal not in hidden:
                yield key + side, self.outline(corners)

    def add(self, centre, faces, attrs=None):
        faces = list(faces)
        if faces:
            self.items.append((self.depth(centre), len(self.items), faces, attrs))

    def solid(self, cells, colour, attrs=None):
        """Unit voxels that hide the faces they share."""
        cells = set(cells)
        for c in sorted(cells):
            hidden = [s for s in STEPS if add(c, s) in cells]
            a = attrs(c) if callable(attrs) else attrs
            self.add(add(c, (.5, .5, .5)), self.faces(c, add(c, (1, 1, 1)), colour, () if a else hidden), a)

    def pipe(self, path_cells, edges, colour, w, h, attrs=None):
        links = {c: set() for c in path_cells}
        for a, b in edges:
            links[a].add(tuple(j - i for i, j in zip(a, b)))
            links[b].add(tuple(i - j for i, j in zip(a, b)))
        for c, joined in links.items():
            mid, half = add(c, (.5, .5, .5)), (w / 2, w / 2, h / 2)
            lo0, hi0 = [m - r for m, r in zip(mid, half)], [m + r for m, r in zip(mid, half)]
            if len(joined) == 2 and not any(map(sum, zip(*joined))):  # straight run
                axis = next(i for i, step in enumerate(zip(*joined)) if any(step))
                lo0[axis], hi0[axis] = c[axis], c[axis] + 1
                parts = [(lo0, hi0, joined)]
            else:
                parts = [(lo0, hi0, joined)]
                for s in joined:
                    lo, hi = list(lo0), list(hi0)
                    axis = next(i for i in range(3) if s[i])
                    if s[axis] > 0:
                        lo[axis], hi[axis] = hi0[axis], c[axis] + 1
                    else:
                        lo[axis], hi[axis] = c[axis], lo0[axis]
                    parts.append((lo, hi, {s, tuple(-i for i in s)}))
                parts.sort(key=lambda b: self.depth([(i + j) / 2 for i, j in zip(b[0], b[1])]))
            faces = [f for lo, hi, hidden in parts for f in self.faces(lo, hi, colour, hidden)]
            self.add(mid, faces, attrs(c) if callable(attrs) else attrs)

    def text(self, value, x, y, size, colour):
        k = size / 100
        self.over += (f'<path transform="translate({x} {y}) scale({k})" fill="{colour}" '
                      f'stroke="none" d="{LETTERING[value]["path"]}"/>')

    def write(self, name, label):
        body, run = "", None
        for _, _, faces, attrs in sorted(self.items, key=lambda i: i[:2]):
            if attrs:
                body += '"/>' if run else ""
                run = None
                body += f"<g {attrs}>" + "".join(f'<path class="{c}" d="{d}"/>' for c, d in faces) + "</g>"
                continue
            for cls, d in faces:
                if cls != run:
                    body += ('"/>' if run else "") + f'<path class="{cls}" d="'
                    run = cls
                body += d
        body += '"/>' if run else ""
        fills = "".join(f".{cls}{{fill:{tone};stroke:{tone}}}" for cls, tone in self.tones())
        motion = "@media (prefers-reduced-motion:no-preference){" + "".join(self.css) + "}" if self.css else ""
        w, h = self.size
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{label}">'
               f"<title>{label}</title><style>path{{stroke-width:.5;stroke-linejoin:round}}{fills}{motion}</style>"
               f'<rect width="{w}" height="{h}" rx="{14 if w > 700 else 10}" fill="{self.ground}"/>'
               f"{self.under}{body}{self.over}</svg>\n")
        (ASSETS / name).write_text(svg, encoding="utf-8")
        print(f"{name:22} {len(svg) / 1024:6.0f} KB")


# ---------------------------------------------------------------- header

GLYPHS = {
    "S": "11111 10000 10000 11111 00001 00001 11111",
    "E": "11111 10000 10000 11110 10000 10000 11111",
    "R": "11110 10001 10001 11110 10010 10001 10001",
    "H": "10001 10001 10001 11111 10001 10001 10001",
    "A": "01110 10001 10001 11111 10001 10001 10001",
    "T": "11111 00100 00100 00100 00100 00100 00100",
}
NAME, X0, Y0, DEEP = "SERHAT", 8, 7, 3
GRID = (86, 17, 17)

# colour, size, and the points each pipe has to pass through, in order.
PIPES = [
    (RED, .92, [(0, 2, 2), (12, 3, 2), (24, 11, 10), (37, 3, 9), (50, 13, 11), (61, 3, 10), (72, 13, 4), (85, 2, 2)]),
    (YELLOW, .92, [(0, 13, 14), (13, 13, 10), (24, 3, 4), (36, 13, 14), (49, 3, 3), (60, 13, 14), (76, 3, 5), (85, 12, 9)]),
    (PINK, .8, [(0, 13, 4), (15, 3, 10), (28, 13, 4), (47, 13, 15), (62, 3, 3), (68, 3, 1), (85, 4, 6)]),
    (CYAN, .8, [(0, 4, 9), (18, 3, 1), (39, 3, 1), (52, 13, 3), (64, 13, 12), (85, 14, 13)]),
    (GREEN, .8, [(0, 14, 9), (30, 14, 8), (43, 3, 15), (55, 14, 8), (67, 3, 15), (85, 9, 15)]),
]


def letters():
    cells = set()
    for i, ch in enumerate(NAME):
        for r, row in enumerate(GLYPHS[ch].split()):
            for c, on in enumerate(row):
                if on == "1":
                    cells |= {(X0 + 12 * i + 2 * c + dx, Y0 + dy, 2 * (6 - r) + dz)
                              for dx in (0, 1) for dy in range(DEEP) for dz in (0, 1)}
    return cells


def astar(start, goal, blocked):
    """Shortest route that avoids bends and stays off the face of the letters."""
    def h(c):
        return sum(abs(a - b) for a, b in zip(c, goal))

    heap, best, parent = [(h(start), 0.0, start, (0, 0, 0))], {(start, (0, 0, 0)): 0.0}, {}
    while heap:
        _, cost, cell, heading = heapq.heappop(heap)
        if cost > best[(cell, heading)]:
            continue
        if cell == goal:
            path, key = [cell], (cell, heading)
            while key in parent:
                key = parent[key]
                path.append(key[0])
            return path[::-1]
        for step in STEPS:
            nxt = add(cell, step)
            if nxt in blocked or not all(0 <= i < n for i, n in zip(nxt, GRID)):
                continue
            new = cost + 1 + (3 if step != heading else 0) + (1.2 if nxt[1] < Y0 else 0)
            if new < best.get((nxt, step), math.inf):
                best[(nxt, step)], parent[(nxt, step)] = new, (cell, heading)
                heapq.heappush(heap, (new + h(nxt), new, nxt, step))
    raise SystemExit(f"no route from {start} to {goal}")


def route(building):
    taken, layout = set(building), []
    points = [set(stops) for *_, stops in PIPES]
    for i, (*_, stops) in enumerate(PIPES):
        others = set().union(*(p for j, p in enumerate(points) if j != i))
        path = [stops[0]]
        for goal in stops[1:]:
            path += astar(path[-1], goal, taken | others | set(path[:-1]) - {goal})[1:]
        taken |= set(path)
        layout.append(path)
    return layout


def validate(building, layout):
    """Independent check: every point reached, no gaps, nothing shared."""
    seen = set(building)
    for (*_, stops), path in zip(PIPES, layout):
        assert set(stops) <= set(path), "a pipe misses one of its points"
        assert all(sum(abs(i - j) for i, j in zip(a, b)) == 1 for a, b in zip(path, path[1:])), "gap in a pipe"
        assert len(path) == len(set(path)) and not seen & set(path), "clash"
        seen |= set(path)


def header():
    building = letters()
    layout = route(building)
    validate(building, layout)
    s = Scene(1200, 480, COBALT, 11, 27, 13.1, (18, 322))
    for x in range(0, GRID[0] + 1, 4):
        s.under += s.outline([(x, 0, 0), (x, GRID[1], 0)])
    for y in range(0, GRID[1] + 1, 4):
        s.under += s.outline([(0, y, 0), (GRID[0], y, 0)])
    s.under = f'<path fill="none" style="stroke:{shade(COBALT, 1.28)};stroke-width:1.2" d="{s.under}"/>'
    s.solid(building, CONCRETE)
    steps = max(map(len, layout))
    for (colour, size, _), path in zip(PIPES, layout):
        order = {c: i for i, c in enumerate(path)}
        s.pipe(path, list(zip(path, path[1:])), colour, size, size, lambda c: f'class="s{order[c]}"')
    s.css.append("@keyframes lay{from{opacity:0}}g{animation:lay .1s backwards}"
                 "g path{animation-duration:7s;animation-iteration-count:4;animation-delay:inherit}")
    for cls, tone in s.tones():
        if cls[0] != s.colour(CONCRETE):  # a pulse of light runs along each pipe
            s.css.append(f"@keyframes {cls}{{0%,7%,to{{fill:{tone};stroke:{tone}}}2%{{fill:#fff;stroke:#fff}}}}"
                         f"g .{cls}{{animation-name:{cls}}}")
    s.css += [f".s{i}{{animation-delay:{i * .022:.2f}s}}" for i in range(steps)]
    line = "AI trainer at micro1, Computer Engineering student"
    s.text(line, 40, 442, 33, PAPER)
    s.write("header.svg", "The name Serhat built from concrete blocks, with five coloured pipes threading through "
                          "the letters. AI trainer at micro1, Computer Engineering student.")


# ---------------------------------------------------------------- project cards

def card(ground, scale=17.0, origin=(150, 270), yaw=28, pitch=30):
    return Scene(600, 400, ground, yaw, pitch, scale, origin)


def block(x, y, z, w=1, d=1, h=1):
    return {(i, j, k) for i in range(x, x + w) for j in range(y, y + d) for k in range(z, z + h)}


def line_path(*stops):
    path = [stops[0]]
    for goal in stops[1:]:
        while path[-1] != goal:
            path.append(tuple(a + (b > a) - (b < a) for a, b in zip(path[-1], goal)))
    return path


def mep():
    """A pipe hits a duct, then is rerouted over it."""
    s = card(RED, 24, (92, 268), 24, 30)
    for y in (0, 6):
        s.solid(block(0, y, 0, 1, 1, 7) | block(15, y, 0, 1, 1, 7), "#fbe3dc")
    s.solid(block(0, 0, 7, 1, 7) | block(15, 0, 7, 1, 7), "#fbe3dc")
    duct = line_path((8, -1, 3), (8, 8, 3))
    s.pipe(duct, list(zip(duct, duct[1:])), INK, 1.0, 1.0)
    left, right = line_path((1, 3, 3), (6, 3, 3)), line_path((10, 3, 3), (14, 3, 3))
    for part in (left, right):
        s.pipe(part, list(zip(part, part[1:])), YELLOW, .62, .62)
    bad = [(7, 3, 3), (9, 3, 3)]
    for c in bad:
        s.pipe([c], [], YELLOW, 1.0, .62, 'class="bad"')
    s.add((8.5, -1, 3.5), s.faces((7.8, 2.7, 2.8), (9.2, 4.3, 4.2), "#ffffff"), 'class="hit"')
    good = line_path((6, 3, 3), (6, 3, 5), (10, 3, 5), (10, 3, 3))[1:-1]
    s.pipe(good, list(zip(good, good[1:])), YELLOW, .62, .62, 'class="good"')
    s.css.append("@keyframes bad{0%,38%{opacity:1}42%,94%{opacity:0}}@keyframes good{0%,42%{opacity:0}46%,92%{opacity:1}96%{opacity:0}}"
                 "@keyframes hit{0%,8%,16%,24%,32%,40%,100%{opacity:0}12%,20%,28%,36%{opacity:1}}"
                 ".bad{animation:bad 7s infinite}.good{animation:good 7s infinite}.hit{animation:hit 7s infinite}")
    s.over = "<style>.bad,.hit{opacity:0}</style>"
    s.text("mep-research", 32, 366, 46, "#fff")
    s.write("mep-research.svg", "mep-research: a pipe clashes with a duct, then is rerouted over it")


def video():
    """A drone flies over a building, which appears as it is filmed."""
    s = card(GREEN, 23, (62, 262), 24, 30)
    s.under = f'<path style="fill:{shade(GREEN, .82)};stroke:none" d="{s.outline([(0, 0, 0), (19, 0, 0), (19, 7, 0), (0, 7, 0)])}"/>'
    tower = block(2, 2, 0, 5, 4, 4) | block(7, 2, 0, 6, 4, 6) | block(13, 2, 0, 4, 4, 3)
    windows = {(x, 2, z) for x in (3, 5, 8, 10, 11, 14, 15) for z in (1, 2, 4) if (x, 2, z) in tower and (x, 2, z + 1) in tower}
    s.solid(tower - windows, "#e9f4ec", lambda c: f'class="b x{c[0]}"')
    s.solid(windows, YELLOW, lambda c: f'class="b x{c[0]}"')
    drone = [((8.2, 3.2, 9), (10.8, 4.8, 9.6), INK)]
    drone += [((8.2 + dx, 3 + dy, 9.6), (9.4 + dx, 3.9 + dy, 9.8), PAPER) for dx in (-1.1, 2.5) for dy in (-.9, 1.6)]
    faces = []
    for lo, hi, colour in sorted(drone, key=lambda b: s.depth(b[0])):
        faces += s.faces(lo, hi, colour)
    beam = s.outline([(9.5, 4, 9), (7.4, 2, 6), (11.6, 2, 6)])
    (ax, ay), (bx, by) = s.project((0, 0, 0)), s.project((8.5, 0, 0))
    dx, dy = bx - ax, by - ay
    shapes = f'<path d="{beam}" fill="#fff" stroke="none" opacity=".35"/>'
    shapes += "".join(f'<path class="{c}" d="{d}"/>' for c, d in faces)
    s.over = f'<g class="d">{shapes}</g>'
    s.css.append(f"@keyframes fly{{0%{{transform:translate({-dx:.0f}px,{-dy:.0f}px)}}45%,70%{{transform:translate({dx:.0f}px,{dy:.0f}px)}}100%{{transform:translate({-dx:.0f}px,{-dy:.0f}px)}}}}"
                 "@keyframes film{0%{opacity:.13}4%,86%{opacity:1}94%,100%{opacity:.13}}"
                 ".d{animation:fly 9s ease-in-out infinite}.b{animation:film 9s backwards infinite}")
    s.css += [f".x{x}{{animation-delay:{.5 + x * .19:.2f}s}}" for x in range(2, 17)]
    s.text("video2sfm", 32, 366, 46, "#fff")
    s.write("video2sfm.svg", "video2sfm: a drone films a building, which appears as it passes")


def schedule():
    """A Gantt chart in blocks. The critical path lights up."""
    s = card(YELLOW, 25, (24, 236), 24, 32)
    bars = [(0, 4, True), (4, 5, True), (2, 4, False), (9, 3, True), (8, 5, False), (12, 6, True)]
    for i, (start, length, critical) in enumerate(bars):
        y = 10 - 2 * i
        ground = [(0, y, 0), (19, y, 0), (19, y + 1, 0), (0, y + 1, 0)]
        s.under += f'<path style="fill:{shade(YELLOW, .9)};stroke:none" d="{s.outline(ground)}"/>'
        height = 2 if critical else 1
        s.solid(block(start, y, 0, length, 1, height), RED if critical else INK, lambda c: f'class="k t{c[0]}"')
    s.css.append("@keyframes grow{0%{opacity:0;transform:translateY(-26px)}4%,90%{opacity:1;transform:none}96%,100%{opacity:0}}"
                 ".k{animation:grow 8s backwards infinite}")
    s.css += [f".t{x}{{animation-delay:{x * .15:.2f}s}}" for x in range(19)]
    s.text("xer_parser", 32, 366, 46, INK)
    s.write("xer_parser.svg", "xer_parser: a project schedule builds up block by block, critical path in red")


def cafe():
    """A cup of coffee with steam."""
    s = card(PINK, 18, (206, 272), 30, 34)
    disc = lambda r, z, cx=5.5, cy=5.5: {(x, y, z) for x in range(-2, 14) for y in range(-2, 14)
                                          if (x + .5 - cx) ** 2 + (y + .5 - cy) ** 2 <= r * r}
    s.solid(disc(6.6, 0), INK)
    cup = set().union(*(disc(3.6 if z == 1 else 4.6, z) for z in range(1, 7)))
    coffee = disc(3.6, 6)
    handle = {(10, 5, 2), (11, 5, 2), (11, 5, 3), (11, 5, 4), (11, 5, 5), (10, 5, 5)}
    s.solid((cup | handle) - coffee, "#fff7f2")
    s.solid({(x, y, 5) for x, y, _ in coffee}, "#7a4630")
    rng = random.Random(4)
    for i in range(9):
        x, y = rng.choice([(4, 5), (6, 4), (5, 7), (7, 6)])
        s.add((x, y, 20 + i), s.faces((x, y, 7), (x + .8, y + .8, 7.8), "#ffffff"), f'class="v v{i}"')
    s.css.append("@keyframes steam{0%{opacity:0;transform:none}25%{opacity:.95}100%{opacity:0;transform:translateY(-105px)}}"
                 ".v{animation:steam 4.5s backwards infinite}")
    s.css += [f".v{i}{{animation-delay:{i * .5:.1f}s}}" for i in range(9)]
    s.text("kafeproje", 32, 366, 46, INK)
    s.write("kafeproje.svg", "kafeproje: a steaming cup of coffee")


def transcript():
    """An equaliser of blocks."""
    s = card(CYAN, 23, (72, 218), 20, 30)
    for x in range(10):
        top = [3, 5, 4, 7, 6, 8, 5, 7, 4, 3][x]
        for z in range(top):
            colour = PAPER if z < top - 1 else RED
            live = z >= 1
            s.add((2 * x + .5, 3, z + .5), s.faces((2 * x, 2, z), (2 * x + 1.3, 3.3, z + .82), colour),
                  f'class="q q{z}" style="animation-duration:{1.1 + (x * 7 % 5) * .17:.2f}s"' if live else None)
    for i, length in enumerate((18, 13)):
        s.solid(block(0, -2 - 2 * i, 0, length), INK)
    s.css.append(".q{animation:lv1 1.4s infinite}")
    s.css += [f".q{z}{{animation-name:lv{z}}}@keyframes lv{z}{{0%,{6 * z}%{{opacity:0}}{6 * z + 1}%,{99 - 6 * z}%{{opacity:1}}{100 - 6 * z}%,100%{{opacity:0}}}}" for z in range(1, 8)]
    s.text("videototext", 32, 366, 46, "#fff")
    s.write("videototext.svg", "videototext: sound levels moving above lines of text")


def message():
    """A speech bubble that falls apart."""
    s = card(INK, 24, (88, 262), 24, 28)
    bubble = block(1, 2, 2, 15, 2, 7) - {(x, y, z) for x in (1, 15) for y in (2, 3) for z in (2, 8)}
    bubble |= block(3, 2, 1, 3, 2) | block(3, 2, 0, 1, 2)
    dots = {(x + dx, 2, z) for x in (4, 8, 12) for dx in (0, 1) for z in (5, 6)}
    rng = random.Random(7)
    attrs = lambda c: f'class="p p{min(29, max(0, int(c[0] * 1.5 + rng.random() * 6)))}"'
    s.solid(bubble - dots, "#8fb0ff", attrs)
    s.solid(dots, PAPER, attrs)
    s.css.append("@keyframes fade{0%,30%{opacity:1;transform:none}42%,78%{opacity:0;transform:translate(26px,-46px)}79%{opacity:0;transform:none}84%,100%{opacity:1;transform:none}}"
                 ".p{animation:fade 8s backwards infinite}")
    s.css += [f".p{i}{{animation-delay:{i * .08:.2f}s}}" for i in range(30)]
    s.text("veil", 32, 366, 46, "#fff")
    s.write("veil.svg", "veil: a message bubble that dissolves after it is read")


if __name__ == "__main__":
    ASSETS.mkdir(exist_ok=True)
    for scene in (header, mep, video, schedule, cafe, transcript, message):
        scene()

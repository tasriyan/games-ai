"""
Turns the light saved by render.html into the pictures of the game.

    python three_lies/art/develop.py <folder with the light> [name ...] [--to three_lies/web/static/pictures]

A picture arrives as two halves of the passes (a and b), plus the plain colour and the slope of what is seen. Light is smoothed with
the colour divided out, and only between points that share a slope, a colour and, within the noise, a brightness. So edges and
lettering stay sharp.

Where a picture of the keeper's room looks out of the window it gets a hole: "hole" says how much of the outside is seen through
each point, "out" how bright it is there. The hole is made so that the picture laid over the live window (web/static/window.js)
looks just as if the two had been drawn together. pictures.json tells the page which part of a picture has the hole in it.
"""
import argparse
import concurrent.futures
import json
import pathlib
import re

import numpy as np
from PIL import Image, ImageFilter

HERE = pathlib.Path(__file__).resolve().parent
STATIC = HERE.parent / "web" / "static"
W = np.array([.2126, .7152, .0722], np.float32)
KERNEL = np.array([1 / 16, 1 / 4, 3 / 8, 1 / 4, 1 / 16], np.float32)
# how a picture is developed. window.js does the same to the view from the window: change both or neither
LOOK = dict(ev=.45, sat=1.12, con=1.05, bloom=.07, vig=.10, hue=.45, grain=.004, sharp=55)
EV = {"room": .3, "flood": .3, "lamp": .3, "outside": .25, "home": .25, "lost": .25, "pointer": .3, "window-pointer": .45, "almanac-pointer": .45, "chair-pointer": .45, "3-outside": .7, "3-lost": .7}


def read(folder, name, tag):
    """The light saved under a name. A picture taken again with other luck, as name-x2, name-x3 and so on, is averaged in."""
    found = [*folder.glob(f"{name}.{tag}_*.f32"), *folder.glob(f"{name}-x*.{tag}_*.f32")]
    if not found:
        return None
    size = lambda f: tuple(map(int, re.search(r"_(\d+)x(\d+)\.f32$", f.name).groups()))
    w, h = size(max(found, key=lambda f: f.stat().st_mtime))       # of a picture that was taken in two sizes the later one counts
    found = [f for f in found if size(f) == (w, h)]
    x = np.mean([np.fromfile(f, np.float32) for f in found], axis=0).reshape(h, w, 3)
    for r, c in np.argwhere(~np.isfinite(x).all(2)):               # a ray that got lost leaves a point that is no number, and the smoothing would spread it
        near = x[max(0, r - 1):r + 2, max(0, c - 1):c + 2].reshape(-1, 3)
        x[r, c] = near[np.isfinite(near).all(1)].mean(0)
    return x


def blur(a, r):
    """A soft wide blur of each channel, by box averages."""
    r = max(1, int(r))
    for axis in (0, 1, 0, 1, 0, 1):
        pad = [(0, 0)] * 3
        pad[axis] = (r + 1, r)
        c = np.cumsum(np.pad(a, pad, mode="edge"), axis=axis, dtype=np.float64)
        n = a.shape[axis]
        a = ((np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis=axis) - np.take(c, np.arange(0, n), axis=axis)) / (2 * r + 1)).astype(np.float32)
    return a


def despeckle(a, k):
    """Pulls lone bright grains back to the middle of their neighbours."""
    p = np.pad(a, ((1, 1), (1, 1), (0, 0)), mode="edge")
    near = np.stack([p[1 + y:p.shape[0] - 1 + y, 1 + x:p.shape[1] - 1 + x] for y in (-1, 0, 1) for x in (-1, 0, 1) if x or y])
    order = np.sort(near @ W, axis=0)
    bad = a @ W > np.maximum(order[6] * (1 + k), (order[3] + order[4]) / 2 * (1 + 2 * k))
    out = a.copy()
    out[bad] = np.median(near[:, bad], axis=0)
    return out


def smooth(a, b, colour, slope, levels=4, strength=2.2):
    """The two halves averaged, and each point with its neighbours at growing distances, as far as they look alike."""
    h, w = colour.shape[:2]
    colour = np.maximum(colour, .03)
    a, b = despeckle(a / colour, .8), despeckle(b / colour, .8)
    c = (a + b) / 2
    noise = blur((((a - b) / 2 @ W) ** 2)[..., None], 2)[..., 0]
    layers = lambda x: [x[..., k] for k in range(3)]
    for i in range(levels):
        r = 2 << i
        wide = lambda x: np.pad(x, r, mode="edge")                 # with its edge repeated, so that a neighbour is only a slice away
        lum = c @ W
        sd = 1 / (np.sqrt(noise) * strength + 1e-3)
        light, bright, still = [wide(x) for x in layers(c)], wide(lum), wide(noise)
        guides = [(wide(x), x, k) for g, k in ((slope, 45), (colour, 160)) for x in layers(g)]
        total, weight, spread = [np.zeros((h, w), np.float32) for _ in range(3)], np.zeros((h, w), np.float32), np.zeros((h, w), np.float32)
        for y in range(-2, 3):
            for x in range(-2, 3):
                at, k = np.s_[r + (y << i):r + (y << i) + h, r + (x << i):r + (x << i) + w], KERNEL[y + 2] * KERNEL[x + 2]
                if x or y:
                    e = np.abs(bright[at] - lum) * sd
                    for far, near, much in guides:
                        d = far[at] - near
                        e += d * d * np.float32(much)
                    k = k * np.exp(-e)
                for t, far in zip(total, light):
                    t += far[at] * k
                spread += still[at] * k * k
                weight += k
        c, noise = np.stack([t / weight for t in total], -1), spread / weight ** 2
    return c * colour


def soften(c, strength=.05, r=3):
    """For the pictures from outside, which come without colour and slope: averages each point with the neighbours that look like it."""
    s = np.sqrt(np.maximum(c, 0))
    guide = blur(s, .9)
    pad = lambda a: np.pad(a, ((r, r), (r, r), (0, 0)), mode="edge")
    ps, pg, (h, w) = pad(s), pad(guide), c.shape[:2]
    total, weight = np.zeros_like(s), np.zeros((h, w, 1), np.float32)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            near = np.s_[r + dy:r + dy + h, r + dx:r + dx + w]
            k = np.exp(-(dx * dx + dy * dy) / (2 * 1.8 ** 2) - ((pg[near] - guide) ** 2).sum(-1, keepdims=True) / (2 * strength ** 2))
            total += ps[near] * k
            weight += k
    return (total / weight) ** 2


curve = lambda x: x * (2.51 * x + .03) / (x * (2.43 * x + .59) + .14)


def tone(c, a):
    """From light to colours on a screen, each point by itself."""
    h, w = c.shape[:2]
    c = c * 2 ** a["ev"]
    lum = np.maximum(c @ W, 1e-6)[..., None]
    kept = c * (curve(lum) / lum)                                  # keeps the hue
    over = np.maximum(kept.max(-1, keepdims=True) - 1, 0)
    kept = np.where(over > 0, 1 - (1 - np.minimum(kept, 1)) / (1 + 2.5 * over), kept)
    c = np.clip(a["hue"] * kept + (1 - a["hue"]) * curve(c), 0, 1) ** (1 / 2.2)
    g = (c @ W)[..., None]
    c = np.clip(.46 + (g + (c - g) * a["sat"] - .46) * a["con"], 0, 1)
    y, x = np.mgrid[0:h, 0:w]
    r2 = ((x / w - .5) ** 2 + (y / h - .5) ** 2) / .5
    return c * (1 - a["vig"] * r2[..., None] ** 1.3 * 1.6)


def develop(c, **given):
    """The whole of it: the glow of bright things, the colours, a little grain, sharp edges. Gives colours from 0 to 1."""
    a = {**LOOK, **given}
    h, w = c.shape[:2]
    c = despeckle(c, a.get("speck", 6))
    if a["bloom"]:
        c = c * (1 - a["bloom"]) + a["bloom"] * (.5 * blur(c, w / 160) + .3 * blur(c, w / 50) + .2 * blur(c, w / 16))
    c = tone(c, a) + np.random.default_rng(3).normal(0, a["grain"], (h, w, 1))
    im = Image.fromarray((np.clip(c, 0, 1) * 255 + .5).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.UnsharpMask(1.1, int(a["sharp"]), 2)) if a["sharp"] else im, np.float32) / 255


def cut(target, hole, sky):
    """The hole. target is the finished picture with an even sky in the window, sky that same sky by itself: what is left over is put on top."""
    need = np.maximum(((target - sky) / np.maximum(1 - sky, .02)).max(-1), (1 - target / np.maximum(sky, .02)).max(-1))
    a = np.clip(np.maximum(1 - hole, need), 0, 1)
    a[hole < .02] = 1
    rgb = np.where(a[..., None] > .004, (target - (1 - a[..., None]) * sky) / np.maximum(a[..., None], .004), target)
    return np.dstack([np.clip(rgb, 0, 1), a])


def pointers():
    """Where the pointers of the tide board belong on their pictures, and how they move."""
    import jobs
    found = {}
    for cam in jobs.POINTERS:
        out, (w, h), _, (x, y, rw, rh), path = jobs.pointer(cam)
        found[out] = {"box": [round(100 * v, 3) for v in (x / w, y / h, rw / w, rh / h)], "path": path}
    return found


def finish(job):
    folder, target, name = pathlib.Path(job[0]), pathlib.Path(job[1]), job[2]
    kind = name.split("-", 1)[1]
    a, b, colour = (read(folder, name, t) for t in ("a", "b", "colour"))
    ev = EV.get(name, EV.get(kind, .45))
    facts = {}
    if colour is None:                                             # from outside the house
        out = develop(soften(despeckle((a + b) / 2, 2.5) * 2 ** ev) / 2 ** ev, ev=ev, bloom=.08, vig=.12, sat=1.1, speck=9)
    else:
        light, hole = smooth(a, b, colour, read(folder, name, "slope")), read(folder, name, "hole")
        hole = np.zeros(light.shape[:2], np.float32) if hole is None else hole[..., 0]
        if kind.endswith("pointer"):
            mask = np.clip(read(folder, name, "pointer")[..., 0] * 1.02, 0, 1)
            out = np.dstack([develop(light, ev=ev, vig=0, bloom=0, grain=0), mask])
            facts.update(pointers()[kind])
        elif kind == "lamp":                                       # no live window behind these panes: the outside belongs to the picture
            out = develop(light + read(folder, name, "out") if hole.any() else light, ev=ev)
        elif (hole > .05).mean() > .002:
            seen, share = blur(read(folder, name, "out"), 14), blur(hole[..., None], 14)
            sky = seen / np.maximum(share, 1e-3)                   # even: the live window brings the details
            whole = light + sky * hole[..., None]
            out = cut(develop(whole, ev=ev), hole, tone(sky, {**LOOK, "ev": ev}))
            y, x = np.where(out[..., 3] < .98)
            h, w = hole.shape
            left, top, right, low = max(0, x.min() - 2), max(0, y.min() - 2), min(w, x.max() + 3), min(h, y.max() + 3)
            facts["box"] = [round(100 * float(v), 3) for v in (left / w, top / h, (right - left) / w, (low - top) / h)]
        else:
            out = develop(light, ev=ev)
    im = Image.fromarray((np.clip(out, 0, 1) * 255 + .5).astype(np.uint8))
    target.mkdir(parents=True, exist_ok=True)
    im.save(target / f"{name}.webp", quality=84, method=6, **({"alpha_quality": 92, "exact": True} if im.mode == "RGBA" else {}))
    return name, {"size": list(im.size), **facts}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Turns the light saved by render.html into the pictures of the game.")
    p.add_argument("folder"), p.add_argument("names", nargs="*"), p.add_argument("--to", default=str(STATIC / "pictures"))
    o = p.parse_args()
    names = o.names or sorted({f.name.split(".")[0].split("-x")[0] for f in pathlib.Path(o.folder).glob("*.a_*.f32")})
    missing = [n for n in names if not any(pathlib.Path(o.folder).glob(f"{n}.a_*.f32"))]
    if missing:
        p.error(f"there is no light for {', '.join(missing)} in {o.folder} yet. Take the picture first: see jobs.py")
    book = pathlib.Path(o.to).parent / "pictures.json"
    facts = json.loads(book.read_text(encoding="utf-8")) if book.exists() else {}
    with concurrent.futures.ProcessPoolExecutor(8) as pool:
        for name, found in pool.map(finish, [(o.folder, o.to, n) for n in names]):
            facts[name] = found
            print(f"  {name} {found}", flush=True)
    book.write_text(json.dumps(dict(sorted(facts.items())), indent=1), encoding="utf-8")

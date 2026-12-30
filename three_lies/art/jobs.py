"""
Writes the lists of pictures to take and prints the addresses that take them, one after the other.

    python three_lies/art/serve.py --out <folder for the light>       serves the renderer and keeps what it draws
    python three_lies/art/jobs.py [--only 1-coats,2-room] [--share .3] [--rest 0]
    python three_lies/art/develop.py <the same folder>                makes the pictures of the game from it

A name is the night and the picture: 2-sill is the window sill on the second night. 0-title is the picture on the first page.
"""
import argparse
import json
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent
ROOM, NEAR, WIDE = (1760, 990), (1280, 720), (1600, 900)
CLOSE = ["window", "coats", "almanac", "clock", "sill", "chair", "seat", "ladder", "cards", "plate", "door", "cat"]
POINTERS = {"main": ("pointer", ROOM, 4), "window": ("window-pointer", NEAR, 5), "almanac": ("almanac-pointer", NEAR, 6), "chair": ("chair-pointer", NEAR, 1)}      # the tide board's pointer, seen from where, and at which step it is drawn


def camera(name):
    text = (HERE.parent / "web/static/cameras.js").read_text(encoding="utf-8")
    line = re.search(rf"^  {name}: (.*)$", text, re.M).group(1)
    many = lambda k: [float(v) for v in re.search(rf"{k}: \[([^\]]*)\]", line).group(1).split(",")] if f"{k}:" in line else [0, 0]
    return many("pos"), many("at"), float(re.search(r"tan: ([\d.]+)", line).group(1)), many("shift")


def on_picture(name, size, p):
    """Where a point of the room lands on the picture taken by this camera, in its pixels, and how many of them go to a metre there."""
    pos, at, tan, shift = camera(name)
    unit = lambda v: [x / sum(y * y for y in v) ** .5 for x in v]
    f = unit([a - b for a, b in zip(at, pos)])
    r = unit([f[2], 0, -f[0]])                                      # right: up x forward
    u = [f[1] * r[2] - f[2] * r[1], f[2] * r[0] - f[0] * r[2], f[0] * r[1] - f[1] * r[0]]
    d = [a - b for a, b in zip(p, pos)]
    x, y, z = (sum(a * b for a, b in zip(d, v)) for v in (r, u, f))
    scale = size[0] / 2 / (z * tan)
    return size[0] / 2 + x * scale - shift[0] * size[0] / 2, size[1] / 2 - y * scale + shift[1] * size[0] / 2, scale


def pointer(cam):
    """The part of the picture around the pointer, and where it goes at each of the eight steps, in hundredths of the picture."""
    out, size, step = POINTERS[cam]
    middle = lambda t: on_picture(cam, size, (-1.111, .46 + .18 * t, 1.952))      # between the float and the knob
    x, y, scale = middle(step)
    w, h = 2 * round(.135 * scale), 2 * round(.075 * scale)
    rect = [round(x - w / 2), round(y - h / 2), w, h]
    path = [[round((a - x) / size[0] * 100, 3), round((b - y) / size[1] * 100, 3), round(c / scale, 4)] for a, b, c in map(middle, range(9))]
    return out, size, step, rect, path


def everything():
    size = lambda s: {"w": s[0], "h": s[1]}
    jobs = {}
    for n in (1, 2, 3):
        room = [{"cam": "main", "out": f"{n}-room", "tide": -1, "spp": 112, **size(ROOM)}]
        room += [{"cam": c, "out": f"{n}-{c}", "tide": -1, "spp": 72, **size(NEAR)} for c in CLOSE]
        for cam in POINTERS:
            out, whole, step, rect, _ = pointer(cam)
            room.append({"cam": cam, "out": f"{n}-{out}", "tide": step, "spp": 120, "rect": rect, "pointer": 1, **size(whole)})
        room += [{"cam": "main", "out": f"{n}-flood", "tide": 9, "flood": 1, "spp": 96, **size(ROOM)}]
        jobs[n, "room"] = room
        jobs[n, "lamp"] = [{"cam": "main", "out": f"{n}-lamp", "tide": 5, "spp": 500, "whole": 1, **size(ROOM)}]
        jobs[n, "outside"] = [{"cam": "main", "out": f"{n}-outside", "spp": 400, **size(WIDE)},
                              {"cam": "main", "out": f"{n}-lost", "tide": 2.6, "spp": 300, **size(WIDE)}]
        jobs[n, "home"] = [{"cam": "main", "out": f"{n}-home", "tide": 1.8, "home": 1, "spp": 300, **size(WIDE)}]
    jobs[0, "outside"] = [{"cam": "main", "out": "0-title", "spp": 300, **size(ROOM)}]
    return jobs


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Writes the lists of pictures to take and prints the addresses that take them.")
    p.add_argument("--port", type=int, default=8801), p.add_argument("--rest", type=float, default=0), p.add_argument("--only"), p.add_argument("--skip", default="")
    p.add_argument("--share", type=float, default=1, help="take this share of the passes"), p.add_argument("--again", type=int, default=1, help="2, 3...: another set, to be averaged with the first")
    p.add_argument("--chain", help="write the addresses to this file too, so that the browser goes from one to the next by itself")
    o = p.parse_args()
    folder, urls = HERE / "lists", []
    folder.mkdir(exist_ok=True)
    for (night, scene), jobs in everything().items():
        jobs = [j for j in jobs if (not o.only or j["out"] in o.only.split(",")) and j["out"] not in o.skip.split(",")]
        for j in jobs:
            j["spp"] = max(8, round(j["spp"] * o.share / 2) * 2)
            j["out"] += f"-x{o.again}" if o.again > 1 else ""
        if jobs:
            (folder / f"{night}-{scene}.json").write_text("[" + ",\n".join(json.dumps(j) for j in jobs) + "]", encoding="utf-8")
            urls.append(f"/art/render.html?scene={'outside' if scene == 'home' else scene}&night={night}&list=lists/{night}-{scene}.json&tile={150 if o.rest else 260}&rest={o.rest:g}&seed={o.again}")
    if o.chain:
        (folder / o.chain).write_text(json.dumps(urls), encoding="utf-8")
        urls = [f"{urls[0]}&chain=lists/{o.chain}&at=0"] if urls else []
    print("\n".join(f"http://127.0.0.1:{o.port}{u}" for u in urls))

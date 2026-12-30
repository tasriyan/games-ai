// Where the things that can be touched are in the room, in its own metres: x from, x to, y from, y to, and how far out to sea (z).
// The page works out from that where they are on the picture. dot: where the dot sits, in hundredths of the thing, if not in its middle.
import { CAMERAS } from './cameras.js';

export const THINGS = {
  door: { at: [1.92, 2.92, 1.92, 2.92, 1.1], dot: [50, 80] },
  ladder: { at: [2.16, 2.68, .2, 1.84, .72] },
  plate: { at: [1.2, 1.62, 1.91, 2.21, 1.99] },
  window: { at: [-.9, .95, 1.02, 2.42, 2.07] },
  jug: { at: [.4, .96, .84, 1.24, 1.88] },
  sill: { at: [-.7, .18, .84, 1.01, 1.88] },
  clock: { at: [-1.62, -1.18, 1.76, 2.2, 1.96], dot: [50, 2] },
  almanac: { at: [-1.56, -1.24, 1.23, 1.66, 1.99], dot: [50, 3] },
  gauge: { at: [-1.22, -1, .44, 1.74, 1.97], dot: [50, 1] },
  coats: { at: [1.05, 2.04, .68, 1.79, 1.9] },
  basin: { at: [1.1, 1.5, 0, .16, 1.75] },
  pipe: { at: [1.8, 2.08, 1.26, 1.62, 1], dot: [4, -28] },
  chair: { at: [-1.42, -.88, .02, .98, .66] },
  stove: { at: [-2.48, -1.88, .42, 1.22, 1.1] },
  cat: { at: [-1.95, -1.48, .02, .28, .9] },
  cards: { at: [-.68, .18, .7, 1.02, .35] },
  seat: { at: [.42, .98, .02, .97, 1.24] },
  lamp: { at: [-.4, -.1, 2.25, 2.58, .45] },
};

const WIDE = 9 / 16;

// A point of the room on the picture of the whole room, in hundredths of its width and height.
export function onPicture(x, y, z, cam = CAMERAS.main) {
  const d = (z - cam.pos[2]) * cam.tan, [sx, sy] = cam.shift || [0, 0];
  return [50 + 50 * ((x - cam.pos[0]) / d - sx), 50 - 50 * ((y - cam.pos[1]) / d - sy) / WIDE];
}

// [left, top, width, height] of a thing on that picture, with a little room around it.
export function boxOf(thing, more = .6) {
  const [x0, x1, y0, y1, z] = THINGS[thing].at, [l, t] = onPicture(x0, y1, z), [r, b] = onPicture(x1, y0, z);
  return [l - more, t - more, r - l + 2 * more, b - t + 2 * more];
}

// The pointer of the tide board on a picture: [left, top, width, height] at a step of the tide. fact: what pictures.json says about its picture.
export function pointerAt({ box: [x, y, w, h], path }, step) {
  const [dx, dy, s] = path[Math.max(0, Math.min(path.length - 1, step))];
  return [x + dx + w * (1 - s) / 2, y + dy + h * (1 - s) / 2, w * s, h * s];
}

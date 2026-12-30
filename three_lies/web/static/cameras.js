// Where each picture was taken from, in the room's own metres: x to the right, y up from the floor, z out to sea.
// tan is half the width of the view at one metre. The renderer takes the pictures from here, and the live window looks out from here.
export const CAMERAS = {
  main: { pos: [.10, 1.50, -2.64], at: [.10, 1.50, 2], tan: .83, shift: [0, -.05] },
  window: { pos: [.00, 1.80, .02], at: [.02, 1.60, 2], tan: .76 },
  coats: { pos: [1.28, 1.12, -.70], at: [1.50, .885, 1.9], tan: .70 },
  sill: { pos: [.00, 1.30, .84], at: [.00, 1.00, 1.9], tan: .72 },
  almanac: { pos: [-1.39, 1.47, 1.20], at: [-1.39, 1.44, 2], tan: .45 },
  seat: { pos: [-.26, 1.24, -.06], at: [.56, .82, 1.60], tan: .60 },
  chair: { pos: [-1.98, 1.12, -.34], at: [-1.14, .55, .68], tan: .52 },
};

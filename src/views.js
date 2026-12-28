/** Nine fixed inspection angles: eight of the kind used for the previous castle plus the widest one, `hero`. Frozen after Phase A: same pose, lens, clock and state before and after. */
const S = { lit: 1, dawn: 1, princess: [44.4, 583.2, 2.9] };
export const VIEWS = {
  hero:     { pos: [27, 14.5, 668], at: [-46, 38, 0], fov: 46, near: 1, ...S },
  front:    { pos: [4, 13, 132], at: [4, 25, 0], fov: 40, near: .5, ...S, princess: [2.6, 43.2, .2] },
  quarter:  { pos: [-88, 17, 108], at: [2, 25, 0], fov: 40, near: .5, ...S, princess: [-8, 48, -.5] },
  back:     { pos: [70, 40, -128], at: [0, 23, 4], fov: 42, near: .5, ...S, princess: [2.6, 43.2, .2] },
  side:     { pos: [150, 13, 40], at: [28, 21, -6], fov: 42, near: .5, ...S, princess: [2.6, 43.2, .2] },
  high:     { pos: [-70, 104, 128], at: [6, 10, -8], fov: 42, near: .5, ...S, princess: [2.6, 43.2, .2] },
  low:      { pos: [13, 2.0, 74], at: [-3, 24, 0], fov: 54, near: .3, ...S, princess: [4.6, 47.5, .1] },
  inside:   { pos: [-11.6, 4.35, 10.2], at: [9, 4.7, 25], fov: 60, near: .1, ...S, princess: [-1.6, 13.4, .9] },
  princess: { pos: [43.55, 1.72, 585.3], at: [43.95, 1.33, 581.4], fov: 41, near: .1, ...S, princess: [44.55, 581.5, -.30], look: [-.05, 0], glide: [-.2, .5] },
};

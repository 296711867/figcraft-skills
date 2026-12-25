// Pure mathematical motion primitives (zero Math.random, zero Date.now, zero mutable state)
export const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
export const clamp01 = (v) => clamp(v, 0, 1);
export const lerp = (a, b, t) => a + (b - a) * t;

export const prog = (f, f0, f1) => {
  if (f1 <= f0) return f >= f1 ? 1 : 0;
  return clamp01((f - f0) / (f1 - f0));
};

// GSAP-compatible power eases (power4 = quintic, power3 = quartic, expo = exponential)
export const power2In = (u) => u * u * u;
export const power2Out = (u) => 1 - (1 - u) ** 3;
export const power3In = (u) => u ** 4;
export const power3Out = (u) => 1 - (1 - u) ** 4;
export const power4In = (u) => u ** 5;
export const power4Out = (u) => 1 - (1 - u) ** 5;

export const expoOut = (u) => (u >= 1 ? 1 : 1 - Math.pow(2, -10 * u));

export const easeInOut = (u) => {
  const x = clamp01(u);
  return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
};

// Cut-the-Curve LEFT seam (±230px, 9 frames exit / 9 frames entry, mirrored quintic velocity match)
export function sceneTransform(f, scene, tl) {
  const { start, end, id } = scene;
  const d = tl.motion.exitFrames; // 9 frames (0.3s @ 30fps)
  const travel = tl.motion.travel; // 230px

  // Frame 0 Golden Poster: ZERO entry motion on Act 01!
  let x = 0;
  let scale = 1;
  let opacity = 1;
  let blur = 0;

  // Entry segment
  if (id === "payoff") {
    // Inverse Zoom Entry at F885..F899 (15 frames): scale 1.25 -> 1.00, blur 10 -> 0, opacity 0.15 -> 1
    const u = prog(f, start, start + 15);
    const e = expoOut(u);
    scale = lerp(1.25, 1.0, e);
    blur = lerp(10, 0, e);
    opacity = lerp(0.15, 1.0, e);
  } else if (start > 0 && f < start + d) {
    const u = prog(f, start, start + d);
    x = travel * (1 - power4Out(u));
    // Light->Dark cut at F615 (skins): start higher (0.80) so dark stage arrives solid without flash
    const entryMinOp = id === "skins" ? 0.80 : 0.58;
    opacity = lerp(entryMinOp, 1.0, power3Out(u));
    blur = lerp(4.5, 0, power3Out(u));
  }

  // Exit segment
  if (id === "overview") {
    // Inverse Zoom Exit at F879..F884 (6 frames): scale 1.00 -> 0.80, blur 0 -> 10, opacity 1 -> 0.15
    if (f >= end - 6) {
      const u = prog(f, end - 6, end);
      scale = lerp(1.0, 0.80, power3In(u));
      blur = lerp(0, 10, power3In(u));
      opacity = lerp(1.0, 0.15, u);
    }
  } else if (end < tl.frames && f >= end - d) {
    const u = prog(f, end - d, end);
    x = -travel * power4In(u);
    // Prevent white washout on C-1 (F614 stays >= 0.75 before dark stage cut; normal cuts >= 0.48)
    const exitMinOp = id === "deck" ? 0.75 : 0.48;
    opacity = lerp(1.0, exitMinOp, power2In(u));
    blur = lerp(0, 4.5, power3In(u));
  }

  return { x, scale, opacity, blur };
}

export function drawRoundedRect(ctx, x, y, w, h, r) {
  const rad = Math.min(r, w / 2, h / 2);
  ctx.beginPath();
  ctx.moveTo(x + rad, y);
  ctx.arcTo(x + w, y, x + w, y + h, rad);
  ctx.arcTo(x + w, y + h, x, y + h, rad);
  ctx.arcTo(x, y + h, x, y, rad);
  ctx.arcTo(x, y, x + w, y, rad);
  ctx.closePath();
}

export function drawContain(ctx, img, dx, dy, dw, dh) {
  const sr = img.naturalWidth / img.naturalHeight;
  const dr = dw / dh;
  let w = dw;
  let h = dh;
  if (sr > dr) {
    h = dw / sr;
  } else {
    w = dh * sr;
  }
  const ox = dx + (dw - w) / 2;
  const oy = dy + (dh - h) / 2;
  ctx.drawImage(img, 0, 0, img.naturalWidth, img.naturalHeight, ox, oy, w, h);
  return { x: ox, y: oy, w, h };
}

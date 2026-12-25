import {
  clamp01,
  drawContain,
  drawRoundedRect,
  easeInOut,
  lerp,
  power3Out,
  prog,
} from "./motion.js";

const COLORS = {
  paper: "#F7F5EF",
  sheet: "#FFFFFF",
  ink: "#14171D",
  inkMuted: "#515965",
  paperLine: "#DCDAD3",
  stage: "#101318",
  surface: "#191D24",
  stageLine: "#343B46",
  light: "#F7F5EF",
  lightMuted: "#AAB4C2",
  inactiveDark: "#8D99AB",
  accent: "#EF542D",
  okGreen: "#3FB950",
};

function drawCardFrame(ctx, x, y, w, h, r, fill, stroke, shadowAlpha = 0.08, lineWidth = 1.5) {
  ctx.save();
  if (shadowAlpha > 0) {
    ctx.shadowColor = `rgba(16, 19, 24, ${shadowAlpha})`;
    ctx.shadowBlur = 32;
    ctx.shadowOffsetY = 12;
  }
  drawRoundedRect(ctx, x, y, w, h, r);
  ctx.fillStyle = fill;
  ctx.fill();
  ctx.restore();

  ctx.save();
  drawRoundedRect(ctx, x, y, w, h, r);
  ctx.strokeStyle = stroke;
  ctx.lineWidth = lineWidth;
  ctx.stroke();
  ctx.restore();
}

function drawSpotlightVeil(ctx, box, hole, veilColor, alpha) {
  if (alpha <= 0.001) return;
  ctx.save();
  ctx.fillStyle = veilColor;
  ctx.globalAlpha = alpha;
  ctx.beginPath();
  ctx.rect(box.x, box.y, box.w, box.h);
  ctx.rect(hole.x, hole.y, hole.w, hole.h);
  ctx.fill("evenodd");
  ctx.restore();
}

function drawFocusBrackets(ctx, x, y, w, h, color, arm = 22, lw = 3.5, alpha = 1) {
  if (alpha <= 0.01) return;
  ctx.save();
  ctx.strokeStyle = color;
  ctx.lineWidth = lw;
  ctx.lineCap = "square";
  ctx.globalAlpha = alpha;
  const pts = [
    [[x, y + arm], [x, y], [x + arm, y]],
    [[x + w - arm, y], [x + w, y], [x + w, y + arm]],
    [[x + w, y + h - arm], [x + w, y + h], [x + w - arm, y + h]],
    [[x + arm, y + h], [x, y + h], [x, y + h - arm]],
  ];
  for (const seg of pts) {
    ctx.beginPath();
    ctx.moveTo(seg[0][0], seg[0][1]);
    ctx.lineTo(seg[1][0], seg[1][1]);
    ctx.lineTo(seg[2][0], seg[2][1]);
    ctx.stroke();
  }
  ctx.restore();
}

function drawDiagonalBeam(ctx, xTop, yTop, xBot, yBot, peakAlpha) {
  if (peakAlpha <= 0.005) return;
  ctx.save();
  const dx = xBot - xTop;
  const dy = yBot - yTop;
  const len = Math.hypot(dx, dy) || 1;
  const nx = -dy / len;
  const ny = dx / len;
  const half = 20;
  const mx = (xTop + xBot) / 2;
  const my = (yTop + yBot) / 2;

  const grad = ctx.createLinearGradient(
    mx - nx * half,
    my - ny * half,
    mx + nx * half,
    my + ny * half
  );
  grad.addColorStop(0.0, "rgba(239, 84, 45, 0)");
  grad.addColorStop(0.5, `rgba(239, 84, 45, ${peakAlpha})`);
  grad.addColorStop(1.0, "rgba(239, 84, 45, 0)");

  ctx.beginPath();
  ctx.moveTo(xTop - nx * half, yTop - ny * half);
  ctx.lineTo(xTop + nx * half, yTop + ny * half);
  ctx.lineTo(xBot + nx * half, yBot + ny * half);
  ctx.lineTo(xBot - nx * half, yBot - ny * half);
  ctx.closePath();
  ctx.fillStyle = grad;
  ctx.fill();

  ctx.beginPath();
  ctx.moveTo(xTop, yTop);
  ctx.lineTo(xBot, yBot);
  ctx.strokeStyle = COLORS.accent;
  ctx.lineWidth = 3;
  ctx.globalAlpha = Math.min(1, peakAlpha * 4.2);
  ctx.stroke();
  ctx.restore();
}

export function renderScene(f, scene, tl, imgs, ctx, svg, dom) {
  ctx.clearRect(0, 0, 1920, 1080);
  ctx.imageSmoothingEnabled = true;
  ctx.imageSmoothingQuality = "high";
  svg.innerHTML = "";

  switch (scene.id) {
    case "hero":
      renderHero(f, imgs, ctx, svg, dom);
      break;
    case "softmax":
      renderSoftmax(f, imgs, ctx, svg, dom);
      break;
    case "slam":
      renderSlam(f, imgs, ctx, svg, dom);
      break;
    case "risk":
      renderRisk(f, imgs, ctx, svg, dom);
      break;
    case "print":
      renderPrint(f, imgs, ctx, svg, dom);
      break;
    case "data":
      renderData(f, imgs, ctx, svg, dom);
      break;
    case "deck":
      renderDeck(f, imgs, ctx, svg, dom);
      break;
    case "skins":
      renderSkins(f, imgs, ctx, svg, dom);
      break;
    case "replica":
      renderReplica(f, imgs, ctx, svg, dom);
      break;
    case "overview":
      renderOverview(f, imgs, ctx, svg, dom);
      break;
    case "payoff":
      renderPayoff(f, imgs, ctx, svg, dom);
      break;
    case "install":
      renderInstall(f, tl, imgs, ctx, svg, dom);
      break;
  }
}

// =========================================================================
// ACT 01 (F0..F104): Golden Poster Frame 0 + Real K/V Path + chat 0.62 Focus
// =========================================================================
function renderHero(f, imgs, ctx, svg, dom) {
  const img = imgs.transformer; // 2880x2020
  const card = { x: 824, y: 128, w: 1000, h: 824 };
  const pad = 22;
  const dst = { x: card.x + pad, y: card.y + pad, w: card.w - 2 * pad, h: card.h - 2 * pad };

  drawCardFrame(ctx, card.x, card.y, card.w, card.h, 16, COLORS.sheet, COLORS.paperLine, 0.08);

  // Source region cleanly excludes Encoder stack border (<1170), top legend (<194), and bottom banner (>1692)
  const baseSrc = { x: 1192, y: 202, w: 1680, h: 1476 };
  // Subtle 1.00 -> 1.020 push preserving full margins on all 4 sides from F0000 through F0072
  const camU = easeInOut(prog(f, 0, 66));
  const zoom = lerp(1.0, 1.020, camU);
  const sw = baseSrc.w / zoom;
  const sh = baseSrc.h / zoom;
  const sx = baseSrc.x + (baseSrc.w - sw) * 0.14;
  const sy = baseSrc.y + (baseSrc.h - sh) * 0.22;

  // Aspect-preserving contain inside dst so ZERO distortion ever occurs
  const srcRatio = sw / sh;
  const dstRatio = dst.w / dst.h;
  let drawW = dst.w;
  let drawH = dst.h;
  if (srcRatio > dstRatio) {
    drawH = dst.w / srcRatio;
  } else {
    drawW = dst.h * srcRatio;
  }
  const drawX = dst.x + (dst.w - drawW) / 2;
  const drawY = dst.y + (dst.h - drawH) / 2;

  ctx.save();
  drawRoundedRect(ctx, dst.x, dst.y, dst.w, dst.h, 10);
  ctx.clip();
  ctx.drawImage(img, sx, sy, sw, sh, drawX, drawY, drawW, drawH);

  const mapX = (px) => drawX + ((px - sx) / sw) * drawW;
  const mapY = (py) => drawY + ((py - sy) / sh) * drawH;

  // F66..F95: Independently illuminate real green `chat 0.62` row {x:2414, y:787, w:396, h:64.6} (+12px margin)
  const focusU = easeInOut(prog(f, 66, 80));
  if (focusU > 0.01) {
    const hole = {
      x: mapX(2402),
      y: mapY(775),
      w: mapX(2822) - mapX(2402),
      h: mapY(864) - mapY(775),
    };
    drawSpotlightVeil(ctx, dst, hole, COLORS.sheet, 0.30 * focusU);
    drawFocusBrackets(ctx, hole.x, hole.y, hole.w, hole.h, COLORS.accent, 14, 3.0, focusU);
  }
  ctx.restore();

  // F36..F64: Trace ONLY the authentic SVG K/V cross-attention routing path (zero fabricated wires!)
  const traceU = easeInOut(prog(f, 36, 62));
  if (traceU > 0.005) {
    const pK = [
      [mapX(1464), mapY(892)],
      [mapX(1516), mapY(892)],
      [mapX(1516), mapY(948)],
      [mapX(1656), mapY(948)],
      [mapX(1656), mapY(924)],
    ];
    const pV = [
      [mapX(1656), mapY(948)],
      [mapX(1736), mapY(948)],
      [mapX(1736), mapY(924)],
    ];
    const pathLen = (pts) => {
      let s = 0;
      for (let i = 1; i < pts.length; i++) s += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
      return s;
    };
    const toD = (pts) => pts.map((p, i) => `${i === 0 ? "M" : "L"} ${p[0].toFixed(1)} ${p[1].toFixed(1)}`).join(" ");
    const lenK = pathLen(pK);
    const lenV = pathLen(pV);
    const vU = clamp01((traceU - 0.55) / 0.45);
    svg.innerHTML = `
      <defs>
        <clipPath id="hero-clip"><rect x="${dst.x}" y="${dst.y}" width="${dst.w}" height="${dst.h}" rx="10"/></clipPath>
      </defs>
      <g clip-path="url(#hero-clip)">
        <path d="${toD(pK)}" fill="none" stroke="${COLORS.accent}" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"
              stroke-dasharray="${lenK.toFixed(1)}" stroke-dashoffset="${((1 - traceU) * lenK).toFixed(1)}"/>
        <path d="${toD(pV)}" fill="none" stroke="${COLORS.accent}" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"
              stroke-dasharray="${lenV.toFixed(1)}" stroke-dashoffset="${((1 - vU) * lenV).toFixed(1)}"/>
      </g>`;
  }

  dom.innerHTML = `
    <div style="position:absolute; left:108px; top:104px; color:${COLORS.inkMuted};" class="eyebrow">
      SCIENTIFIC FIGURES
    </div>
    <div style="position:absolute; left:104px; top:258px; color:${COLORS.ink};" class="brand-mark">
      FigCraft<span class="brand-ver">2.1</span>
    </div>
    <div style="position:absolute; left:104px; top:436px; color:${COLORS.ink};" class="h-hero">
      从论文，<br/>到矢量图。
    </div>
    <div style="position:absolute; left:108px; top:706px; width:64px; height:4px; background:${COLORS.accent}; border-radius:2px;"></div>
    <div style="position:absolute; left:108px; top:742px; color:${COLORS.inkMuted}; font-size:38px; font-weight:400; line-height:1.42;">
      纯矢量科研配图引擎<br/>可编辑 SVG · 180 mm PDF
    </div>
    <div style="position:absolute; left:108px; top:950px; color:${COLORS.inkMuted};" class="eyebrow">
      ONE SKILL &nbsp;·&nbsp; OPEN SOURCE
    </div>
  `;
}

// =========================================================================
// ACT 02 (F105..F194): Softmax Live-Computed Math + Clean 2-Row Optical Loupe
// =========================================================================
function renderSoftmax(f, imgs, ctx, svg, dom) {
  const img = imgs.sketch; // 2592x1476
  const card = { x: 96, y: 214, w: 1212, h: 690 };
  drawCardFrame(ctx, card.x, card.y, card.w, card.h, 14, COLORS.sheet, COLORS.paperLine, 0.07);

  const dst = { x: card.x + 10, y: card.y + 10, w: card.w - 20, h: card.h - 20 };
  ctx.save();
  drawRoundedRect(ctx, dst.x, dst.y, dst.w, dst.h, 8);
  ctx.clip();
  const fit = drawContain(ctx, img, dst.x, dst.y, dst.w, dst.h);

  const mapX = (px) => fit.x + (px / img.naturalWidth) * fit.w;
  const mapY = (py) => fit.y + (py / img.naturalHeight) * fit.h;

  // Focus glides: Orange Score matrix -> Blue Softmax matrix -> exact Row 04 {x:1533.6, y:799.2, w:489.6, h:122.4}
  const slideToSoft = easeInOut(prog(f, 131, 146));
  const tightenRow = easeInOut(prog(f, 150, 162));

  const hx1 = lerp(mapX(805), mapX(1533.6), slideToSoft);
  const hx2 = lerp(mapX(1365), mapX(2023.2), slideToSoft);
  const hy1 = lerp(mapY(428), mapY(799.2), tightenRow);
  const hy2 = lerp(mapY(921.6), mapY(921.6), tightenRow);

  const hole = { x: hx1, y: hy1, w: hx2 - hx1, h: hy2 - hy1 };
  const veilAlpha = 0.28 * prog(f, 112, 122);
  drawSpotlightVeil(ctx, fit, hole, COLORS.paper, veilAlpha);
  drawFocusBrackets(ctx, hole.x, hole.y, hole.w, hole.h, COLORS.accent, 14, 3.0, prog(f, 112, 120));
  ctx.restore();

  // Surgical 2-row optical loupe (NO bottom caption remnant, NO crossing dashed line!)
  const loupeU = easeInOut(prog(f, 148, 160));
  const lx = 1350, ly = 263, lw = 468, lh = 234;
  if (loupeU > 0.01) {
    ctx.save();
    ctx.globalAlpha = loupeU;
    drawCardFrame(ctx, lx - 6, ly - 6, lw + 12, lh + 12, 12, COLORS.sheet, COLORS.paperLine, 0.12);
    ctx.save();
    drawRoundedRect(ctx, lx, ly, lw, lh, 6);
    ctx.clip();
    // Exact 2-row crop (deep + AI rows only): 1533.6, 676.8, 489.6, 244.8
    ctx.drawImage(img, 1533.6, 676.8, 489.6, 244.8, lx, ly, lw, lh);
    // Exact last-row highlight box matching main figure bracket color (visual pairing without crossing wires!)
    ctx.strokeStyle = COLORS.accent;
    ctx.lineWidth = 3.5;
    ctx.strokeRect(lx + 1.5, ly + 117, lw - 3, 115.5);
    ctx.restore();
    drawFocusBrackets(ctx, lx - 6, ly - 6, lw + 12, lh + 12, COLORS.accent, 18, 3.0, 1);
    ctx.restore();
  }

  const s1 = prog(f, 152, 157);
  const s2 = prog(f, 157, 162);
  const s3 = prog(f, 162, 167);
  const s4 = prog(f, 167, 171);
  const sEq = prog(f, 171, 176);

  dom.innerHTML = `
    <div style="position:absolute; left:96px; top:64px; color:${COLORS.inkMuted};" class="eyebrow">
      02 &nbsp;/&nbsp; MECHANISM
    </div>
    <div style="position:absolute; left:96px; top:104px; color:${COLORS.ink};" class="h-chapter">
      连计算，也讲清。
    </div>
    <div style="position:absolute; right:96px; top:136px; color:${COLORS.inkMuted};" class="eyebrow">
      ROW-WISE SOFTMAX
    </div>

    <div style="position:absolute; left:1344px; top:540px; width:480px; opacity:${loupeU.toFixed(2)};">
      <div class="eyebrow" style="color:${COLORS.accent}; font-size:22px;">SOFTMAX &nbsp;·&nbsp; ROW 04</div>
      <div style="margin-top:16px; font-size:34px; color:${COLORS.ink}; font-weight:700; line-height:1.35;">
        每个矩阵数值<br/>均由模型实时算出
      </div>
      <div style="margin-top:14px; font-size:26px; color:${COLORS.inkMuted}; line-height:1.45;">
        自动校验 Softmax 行和<br/>告别 AI 生图算错数
      </div>
    </div>

    <div style="position:absolute; left:96px; top:938px; width:1728px; display:flex; align-items:center; justify-content:space-between; border-top:1.5px solid ${COLORS.paperLine}; padding-top:20px;">
      <div class="math-bar" style="color:${COLORS.ink};">
        <span style="opacity:${s1.toFixed(2)};">0.10</span>
        <span style="opacity:${s2.toFixed(2)}; color:${COLORS.inkMuted};"> + </span><span style="opacity:${s2.toFixed(2)};">0.13</span>
        <span style="opacity:${s3.toFixed(2)}; color:${COLORS.inkMuted};"> + </span><span style="opacity:${s3.toFixed(2)};">0.33</span>
        <span style="opacity:${s4.toFixed(2)}; color:${COLORS.inkMuted};"> + </span><span style="opacity:${s4.toFixed(2)};">0.44</span>
        <span style="opacity:${sEq.toFixed(2)}; color:${COLORS.accent}; font-weight:700;"> &nbsp;= &nbsp;1.00</span>
      </div>
      <div class="badge-pill" style="background:${COLORS.ink}; color:${COLORS.paper}; opacity:${sEq.toFixed(2)};">
        <span style="width:10px; height:10px; border-radius:50%; background:${COLORS.accent};"></span>
        SUM VERIFIED
      </div>
    </div>
  `;
}

// =========================================================================
// ACT 03 (F195..F269): 3DGS-SLAM SCI Method Architecture (Pure White)
// =========================================================================
function renderSlam(f, imgs, ctx, svg, dom) {
  const img = imgs.slam; // 2800x1372
  const box = { x: 96, y: 212, w: 1728, h: 804 };
  drawCardFrame(ctx, box.x, box.y, box.w, box.h, 12, COLORS.sheet, "#E6E3DC", 0.04);

  const dst = { x: box.x + 12, y: box.y + 12, w: box.w - 24, h: box.h - 24 };
  ctx.save();
  drawRoundedRect(ctx, dst.x, dst.y, dst.w, dst.h, 8);
  ctx.clip();
  const fit = drawContain(ctx, img, dst.x, dst.y, dst.w, dst.h);

  const scanP = easeInOut(prog(f, 204, 258));
  const colW = fit.w * 0.252;
  const activeX = lerp(fit.x, fit.x + fit.w - colW, scanP);
  const hole = { x: activeX, y: fit.y, w: colW, h: fit.h };
  const veilA = 0.30 * prog(f, 202, 210);
  drawSpotlightVeil(ctx, fit, hole, COLORS.sheet, veilA);

  ctx.fillStyle = COLORS.accent;
  ctx.fillRect(activeX + 10, fit.y + fit.h - 5, colW - 20, 4);
  ctx.restore();

  const stageNames = ["RGB-D & SE(3) Tracking", "3D Gaussian Primitives", "16×16 Tile Rasterizer", "Joint Map Optimization"];
  const activeIdx = Math.min(3, Math.floor(scanP * 3.99));

  dom.innerHTML = `
    <div style="position:absolute; left:96px; top:62px; color:${COLORS.inkMuted};" class="eyebrow">
      03 &nbsp;/&nbsp; SCI METHOD FIGURES
    </div>
    <div style="position:absolute; left:96px; top:102px; color:${COLORS.ink};" class="h-chapter">
      画出方法。
    </div>
    <div style="position:absolute; right:96px; top:112px; display:flex; align-items:baseline; gap:24px;">
      <span class="eyebrow" style="color:${COLORS.inkMuted};">${stageNames[activeIdx]}</span>
      <span class="eyebrow" style="color:${COLORS.accent}; font-size:32px; letter-spacing:0.08em;">180 mm</span>
    </div>
  `;
}

// =========================================================================
// ACT 04 (F270..F344): Exact Module-Level ROI Tracking + "36 种科学微图元"
// =========================================================================
function renderRisk(f, imgs, ctx, svg, dom) {
  const img = imgs.risk; // 2900x1600
  const box = { x: 528, y: 120, w: 1296, h: 736 };
  drawCardFrame(ctx, box.x, box.y, box.w, box.h, 14, COLORS.sheet, "#E6E3DC", 0.05);

  const dst = { x: box.x + 10, y: box.y + 10, w: box.w - 20, h: box.h - 20 };
  ctx.save();
  drawRoundedRect(ctx, dst.x, dst.y, dst.w, dst.h, 8);
  ctx.clip();
  const fit = drawContain(ctx, img, dst.x, dst.y, dst.w, dst.h);

  // Exact module-level ROI boxes (A1 Waveforms -> B1 Dilated 3D TCN -> B2 Channel Attention -> D3 Rising-Edge Alert)
  const rois = [
    { x: 560,  y: 184, w: 188, h: 272 }, // A1 F278..293
    { x: 1196, y: 184, w: 196, h: 272 }, // B1 F294..310
    { x: 1398, y: 184, w: 196, h: 272 }, // B2 F311..320
    { x: 1598, y: 508, w: 196, h: 278 }, // D3 F321..335
  ];

  let cur = rois[0];
  let bracketAlpha = prog(f, 276, 282);
  let stepIdx = 0;

  if (f >= 292 && f < 310) {
    const t = easeInOut(prog(f, 292, 297));
    cur = { x: lerp(rois[0].x, rois[1].x, t), y: lerp(rois[0].y, rois[1].y, t), w: lerp(rois[0].w, rois[1].w, t), h: lerp(rois[0].h, rois[1].h, t) };
    // Dip bracket opacity during transit so corners never cut harshly across unrelated glyphs
    bracketAlpha = 1 - 0.65 * Math.sin(Math.PI * t);
    stepIdx = 1;
  } else if (f >= 310 && f < 321) {
    const t = easeInOut(prog(f, 310, 314));
    cur = { x: lerp(rois[1].x, rois[2].x, t), y: lerp(rois[1].y, rois[2].y, t), w: lerp(rois[1].w, rois[2].w, t), h: lerp(rois[1].h, rois[2].h, t) };
    bracketAlpha = 1 - 0.50 * Math.sin(Math.PI * t);
    stepIdx = 2;
  } else if (f >= 321) {
    const t = easeInOut(prog(f, 321, 326));
    cur = { x: lerp(rois[2].x, rois[3].x, t), y: lerp(rois[2].y, rois[3].y, t), w: lerp(rois[2].w, rois[3].w, t), h: lerp(rois[2].h, rois[3].h, t) };
    bracketAlpha = 1 - 0.65 * Math.sin(Math.PI * t);
    stepIdx = 3;
  }

  drawSpotlightVeil(ctx, fit, cur, COLORS.sheet, 0.30 * prog(f, 276, 284));
  drawFocusBrackets(ctx, cur.x, cur.y, cur.w, cur.h, COLORS.accent, 16, 3.0, bracketAlpha);
  ctx.restore();

  const tags = ["三路输入波形", "3D 时序卷积", "通道注意力", "上升沿触发"];

  dom.innerHTML = `
    <div class="eyebrow-left" style="top:104px; color:${COLORS.inkMuted};">
      04 &nbsp;/&nbsp; MICRO-VISUALS
    </div>
    <div style="position:absolute; left:96px; top:156px; color:${COLORS.ink};" class="h-chapter">
      保留每个<br/>细节。
    </div>

    <div style="position:absolute; left:96px; top:470px;">
      <div class="super-num" style="color:${COLORS.accent};">36</div>
      <div style="margin-top:14px; font-size:44px; font-weight:700; color:${COLORS.ink};">种科学微图元</div>
      <div style="margin-top:16px; font-size:28px; color:${COLORS.inkMuted}; line-height:1.45;">
        波形 · 卷积 · 热力图<br/>纯矢量零空框
      </div>
    </div>

    <div style="position:absolute; left:528px; top:904px; width:1296px; display:flex; align-items:center; gap:32px;">
      ${tags.map((t, i) => `
        <div style="display:flex; align-items:center; gap:12px; font-size:26px; font-weight:${i === stepIdx ? 700 : 400}; color:${i === stepIdx ? COLORS.ink : "#9AA3AE"};">
          <span style="width:11px; height:11px; border-radius:50%; background:${i === stepIdx ? COLORS.accent : "#D5D9E0"};"></span>
          ${t}
        </div>
      `).join("")}
    </div>
  `;
}

// =========================================================================
// ACT 05 (F345..F464): 4.0s SIGNATURE — Real Color -> Hatched Grayscale + Deep Hatch Loupe
// =========================================================================
function renderPrint(f, imgs, ctx, svg, dom) {
  const colorImg = imgs.stats; // 1800x1296
  const grayImg = imgs.gray;   // 1700x1224
  const frame = { x: 650, y: 108, w: 1176, h: 847 };

  drawCardFrame(ctx, frame.x, frame.y, frame.w, frame.h, 14, COLORS.sheet, "#DCDAD3", 0.08);
  const dst = { x: frame.x + 8, y: frame.y + 8, w: frame.w - 16, h: frame.h - 16 };

  const q = easeInOut(prog(f, 372, 414));
  const slope = 0.18;
  const xTop = dst.x + (1.12 - 1.32 * q) * dst.w;
  const xBot = xTop + slope * dst.h;

  ctx.save();
  drawRoundedRect(ctx, dst.x, dst.y, dst.w, dst.h, 8);
  ctx.clip();

  ctx.drawImage(colorImg, 0, 0, colorImg.naturalWidth, colorImg.naturalHeight, dst.x, dst.y, dst.w, dst.h);

  if (q > 0.001) {
    ctx.save();
    ctx.beginPath();
    ctx.moveTo(xTop, dst.y);
    ctx.lineTo(dst.x + dst.w + 40, dst.y);
    ctx.lineTo(dst.x + dst.w + 40, dst.y + dst.h);
    ctx.lineTo(xBot, dst.y + dst.h);
    ctx.closePath();
    ctx.clip();
    ctx.drawImage(grayImg, 0, 0, grayImg.naturalWidth, grayImg.naturalHeight, dst.x, dst.y, dst.w, dst.h);
    ctx.restore();

    const beamEnv = Math.sin(Math.PI * clamp01(q));
    drawDiagonalBeam(ctx, xTop, dst.y, xBot, dst.y + dst.h, 0.22 * beamEnv);
  }

  const preFocus = prog(f, 354, 362) * (1 - prog(f, 372, 378));
  if (preFocus > 0.01) {
    drawFocusBrackets(ctx, dst.x + 30, dst.y + 18, dst.w * 0.45, dst.h * 0.44, COLORS.accent, 18, 3, preFocus);
  }

  const postFocus = prog(f, 414, 424);
  if (postFocus > 0.01) {
    // Highlight the 3 hatched violins in Panel (a) matching the optical loupe
    drawFocusBrackets(ctx, dst.x + 190, dst.y + 34, dst.w * 0.30, dst.h * 0.36, COLORS.accent, 16, 3, postFocus);
  }
  ctx.restore();

  // Tight optical magnification of the 3 distinct grayscale hatch patterns (src: 280,48,510,320 -> dst: 96,586,504,316)
  const loupeU = easeInOut(prog(f, 414, 428));
  if (loupeU > 0.01) {
    const lx = 96, ly = 586, lw = 504, lh = 316;
    ctx.save();
    ctx.globalAlpha = loupeU;
    drawCardFrame(ctx, lx, ly, lw, lh, 12, COLORS.sheet, COLORS.accent, 0.10, 2.0);
    ctx.save();
    drawRoundedRect(ctx, lx + 6, ly + 6, lw - 12, lh - 12, 8);
    ctx.clip();
    ctx.drawImage(grayImg, 280, 48, 510, 320, lx + 6, ly + 6, lw - 12, lh - 12);
    ctx.restore();
    ctx.restore();
  }

  const isPrintSafe = f >= 412;

  dom.innerHTML = `
    <div class="eyebrow-left" style="top:104px; color:${COLORS.inkMuted};">
      05 &nbsp;/&nbsp; PRINT SAFETY
    </div>
    <div style="position:absolute; left:96px; top:156px; color:${COLORS.ink};" class="h-chapter">
      黑白印刷，<br/>依然清晰。
    </div>

    <div style="position:absolute; left:96px; top:388px; display:flex; align-items:center; gap:16px;">
      <div class="badge-pill" style="background:${isPrintSafe ? "#ECEAE4" : COLORS.ink}; color:${isPrintSafe ? COLORS.inkMuted : COLORS.sheet};">
        COLOR
      </div>
      <span style="font-family:var(--font-mono); font-size:28px; color:${COLORS.accent}; font-weight:700;">→</span>
      <div class="badge-pill" style="background:${isPrintSafe ? COLORS.ink : "#ECEAE4"}; color:${isPrintSafe ? COLORS.sheet : COLORS.inkMuted}; border:${isPrintSafe ? `2px solid ${COLORS.accent}` : "2px solid transparent"};">
        PRINT SAFE
      </div>
    </div>

    <div style="position:absolute; left:96px; top:476px; font-size:30px; color:${COLORS.inkMuted}; line-height:1.45;">
      ${isPrintSafe ? "斜纹 · 交叉纹 · 点阵<br/>灰阶打印一眼区分" : "四联消融与统计图<br/>一键切换印刷安全版"}
    </div>

    <div class="eyebrow-left" style="top:948px; color:${COLORS.inkMuted}; font-size:21px;">
      SYNTHETIC DEMO
    </div>
  `;
}

// =========================================================================
// ACT 06 (F465..F539): Frozen Benchmark Provenance (N = 400, Clean Confusion Box)
// =========================================================================
function renderData(f, imgs, ctx, svg, dom) {
  const img = imgs.evaluation; // 1800x1296
  const frame = { x: 650, y: 108, w: 1176, h: 847 };
  drawCardFrame(ctx, frame.x, frame.y, frame.w, frame.h, 14, COLORS.sheet, "#DCDAD3", 0.07);
  const dst = { x: frame.x + 8, y: frame.y + 8, w: frame.w - 16, h: frame.h - 16 };

  ctx.save();
  drawRoundedRect(ctx, dst.x, dst.y, dst.w, dst.h, 8);
  ctx.clip();
  ctx.drawImage(img, 0, 0, img.naturalWidth, img.naturalHeight, dst.x, dst.y, dst.w, dst.h);

  // ROC -> PR -> exact clean Confusion Matrix ROI {x:1238, y:496, w:570, h:414}
  const toPR = easeInOut(prog(f, 488, 496));
  const toCM = easeInOut(prog(f, 500, 510));
  let hx = lerp(dst.x + 14, dst.x + dst.w * 0.50, toPR);
  let hy = lerp(dst.y + 10, dst.y + 10, toPR);
  let hw = dst.w * 0.48;
  let hh = dst.h * 0.46;
  if (toCM > 0) {
    hx = lerp(hx, 1238, toCM);
    hy = lerp(hy, 496, toCM);
    hw = lerp(hw, 570, toCM);
    hh = lerp(hh, 414, toCM);
  }
  const hole = { x: hx, y: hy, w: hw, h: hh };
  drawSpotlightVeil(ctx, dst, hole, COLORS.sheet, 0.32 * prog(f, 474, 482));
  drawFocusBrackets(ctx, hole.x, hole.y, hole.w, hole.h, COLORS.accent, 18, 3.2, prog(f, 474, 482));
  ctx.restore();

  const cmReady = prog(f, 504, 514);

  dom.innerHTML = `
    <div class="eyebrow-left" style="top:104px; color:${COLORS.inkMuted};">
      06 &nbsp;/&nbsp; DATA PROVENANCE
    </div>
    <div style="position:absolute; left:96px; top:156px; color:${COLORS.ink};" class="h-chapter">
      数据有据<br/>可查。
    </div>

    <div style="position:absolute; left:96px; top:430px;">
      <div style="font-family:var(--font-mono); font-size:78px; font-weight:700; color:${COLORS.ink}; letter-spacing:-0.02em;">
        N = <span style="color:${COLORS.accent};">400</span>
      </div>
      <div style="margin-top:20px; font-family:var(--font-mono); font-size:30px; font-weight:600; color:${COLORS.ink};">
        Frozen predictions
      </div>
      <div style="margin-top:10px; font-family:var(--font-mono); font-size:30px; font-weight:700; color:${COLORS.accent};">
        SHA-256 tracked
      </div>
      <div style="margin-top:28px; padding:16px 22px; background:#F3F1EB; border-radius:10px; border-left:4px solid ${COLORS.accent}; font-family:var(--font-mono); font-size:26px; color:${COLORS.ink}; opacity:${cmReady.toFixed(2)};">
        256 + 4 + 8 + 132 = 400
      </div>
    </div>

    <div class="eyebrow-left" style="top:948px; color:${COLORS.inkMuted}; font-size:21px;">
      SYNTHETIC DEMO
    </div>
  `;
}

// =========================================================================
// ACT 07 (F540..F614): Shared-Element Dock (Fixed P0-07a: Smooth Reveal through F584!)
// =========================================================================
function renderDeck(f, imgs, ctx, svg, dom) {
  const img = imgs.deck; // 1772x1102
  const frame = { x: 624, y: 146, w: 1200, h: 746 };
  const dst = { x: frame.x + 8, y: frame.y + 8, w: frame.w - 16, h: frame.h - 16 };

  const s4Src = { x: 900, y: 586, w: 840, h: 472 };
  const scaleX = dst.w / img.naturalWidth;
  const scaleY = dst.h / img.naturalHeight;
  const s4End = {
    x: dst.x + s4Src.x * scaleX,
    y: dst.y + s4Src.y * scaleY,
    w: s4Src.w * scaleX,
    h: s4Src.h * scaleY,
  };
  const s4Start = {
    x: dst.x + 80,
    y: dst.y + 82,
    w: dst.w - 160,
    h: (dst.w - 160) * (s4Src.h / s4Src.w),
  };

  const dockU = easeInOut(prog(f, 549, 572));
  const revealOthers = easeInOut(prog(f, 569, 584));

  drawCardFrame(ctx, frame.x, frame.y, frame.w, frame.h, 14, COLORS.sheet, "#DCDAD3", 0.08);

  ctx.save();
  drawRoundedRect(ctx, dst.x, dst.y, dst.w, dst.h, 8);
  ctx.clip();

  if (f < 584) {
    // Slides 1-3 + header cleanly wipe-reveal across F569..F584 (no sudden jump at F572!)
    if (revealOthers > 0.005) {
      ctx.save();
      ctx.beginPath();
      ctx.rect(dst.x, dst.y, dst.w, dst.h * revealOthers);
      ctx.clip();
      ctx.drawImage(img, 0, 0, img.naturalWidth, img.naturalHeight, dst.x, dst.y, dst.w, dst.h);
      ctx.restore();
    }
    // Slide 4 continuously stays on top through docking (F549..F572) and holds cleanly in slot (F572..F583)
    const cur = {
      x: lerp(s4Start.x, s4End.x, dockU),
      y: lerp(s4Start.y, s4End.y, dockU),
      w: lerp(s4Start.w, s4End.w, dockU),
      h: lerp(s4Start.h, s4End.h, dockU),
    };
    const borderFade = 1 - prog(f, 576, 584);
    drawCardFrame(ctx, cur.x - 3, cur.y - 3, cur.w + 6, cur.h + 6, 8, COLORS.sheet, COLORS.accent, 0.14 * (1 - dockU), 2.0 * borderFade + 0.5);
    ctx.drawImage(img, s4Src.x, s4Src.y, s4Src.w, s4Src.h, cur.x, cur.y, cur.w, cur.h);
  } else {
    // F584+: Full settled 4-slide contact sheet
    ctx.drawImage(img, 0, 0, img.naturalWidth, img.naturalHeight, dst.x, dst.y, dst.w, dst.h);
    drawFocusBrackets(ctx, s4End.x, s4End.y, s4End.w, s4End.h, COLORS.accent, 16, 2.5, prog(f, 584, 592));
  }
  ctx.restore();

  const proofU = prog(f, 580, 588);

  dom.innerHTML = `
    <div class="eyebrow-left" style="top:104px; color:${COLORS.inkMuted};">
      07 &nbsp;/&nbsp; 16:9 SLIDE DECK
    </div>
    <div style="position:absolute; left:96px; top:156px; color:${COLORS.ink};" class="h-chapter">
      从论文，<br/>到汇报。
    </div>

    <div style="position:absolute; left:96px; top:456px; opacity:${(0.35 + 0.65 * proofU).toFixed(2)};">
      <div class="super-num" style="color:${COLORS.accent}; font-size:132px;">4 / 4</div>
      <div style="margin-top:14px; font-size:42px; font-weight:700; color:${COLORS.ink};">纯矢量 PDF 页面</div>
      <div style="margin-top:16px; font-size:28px; color:${COLORS.inkMuted}; line-height:1.45;">
        原图直接挂载 · 等比不拉伸<br/>960 × 540 pt 统一画布
      </div>
    </div>
  `;
}

// =========================================================================
// ACT 08 (F615..F704): Dark Stage — Beat-Locked 3-Skin Hard Cut (Clean Eyebrow & Subtle Border)
// =========================================================================
function renderSkins(f, imgs, ctx, svg, dom) {
  const skinIdx = f < 645 ? 0 : f < 675 ? 1 : 2;
  const skinImgs = [imgs.pastel, imgs.academic, imgs.tech];
  const img = skinImgs[skinIdx];
  const frame = { x: 640, y: 114, w: 1184, h: 831 };

  const cardBg = skinIdx === 2 ? "#0D1117" : COLORS.sheet;
  const cardBorder = skinIdx === 2 ? "rgba(239, 84, 45, 0.30)" : COLORS.stageLine;
  drawCardFrame(ctx, frame.x, frame.y, frame.w, frame.h, 14, cardBg, cardBorder, 0.35);

  const dst = { x: frame.x + 8, y: frame.y + 8, w: frame.w - 16, h: frame.h - 16 };
  ctx.save();
  drawRoundedRect(ctx, dst.x, dst.y, dst.w, dst.h, 8);
  ctx.clip();
  ctx.drawImage(img, 0, 0, img.naturalWidth, img.naturalHeight, dst.x, dst.y, dst.w, dst.h);
  ctx.restore();

  const rows = [
    { num: "01 / 05", name: "PASTEL" },
    { num: "02 / 05", name: "ACADEMIC" },
    { num: "03 / 05", name: "TECH" },
  ];

  dom.innerHTML = `
    <div class="eyebrow-left" style="top:104px; color:${COLORS.lightMuted};">
      08 &nbsp;/&nbsp; STYLE SYSTEM
    </div>
    <div style="position:absolute; left:96px; top:156px; color:${COLORS.light};" class="h-chapter">
      一份图源，<br/>五种风格。
    </div>

    <div style="position:absolute; left:96px; top:444px; width:472px; display:flex; flex-direction:column; gap:18px;">
      ${rows.map((r, i) => {
        const active = i === skinIdx;
        return `
          <div style="display:flex; align-items:center; justify-content:space-between; padding:18px 26px; border-radius:12px;
                      background:${active ? COLORS.surface : "transparent"};
                      border:1.5px solid ${active ? COLORS.accent : COLORS.stageLine};">
            <span style="font-family:var(--font-mono); font-size:26px; font-weight:700; color:${active ? COLORS.accent : COLORS.inactiveDark};">${r.num}</span>
            <span style="font-family:var(--font-mono); font-size:32px; font-weight:700; letter-spacing:0.12em; color:${active ? COLORS.light : COLORS.inactiveDark};">${r.name}</span>
          </div>`;
      }).join("")}
      <div style="margin-top:10px; font-size:28px; color:${COLORS.lightMuted}; font-family:var(--font-mono); letter-spacing:0.08em;">
        + MORANDI &nbsp;·&nbsp; + WEB
      </div>
    </div>
  `;
}

// =========================================================================
// ACT 09 (F705..F794): Clean y=72 ECG Crop (ZERO Dark Strip!) + Real Section-A Node Probes
// =========================================================================
function renderReplica(f, imgs, ctx, svg, dom) {
  const img = imgs.ecg; // 2262x718; dark banner ends at y=69, body content at y=72..688
  const bmpSrc = { x: 14,   y: 72, w: 1110, h: 616 };
  const vecSrc = { x: 1138, y: 72, w: 1110, h: 616 };

  const frame = { x: 274, y: 220, w: 1372, h: 770 };
  drawCardFrame(ctx, frame.x, frame.y, frame.w, frame.h, 14, COLORS.sheet, COLORS.stageLine, 0.42);
  const dst = { x: 284, y: 230, w: 1352, h: 750 };

  const wipeQ = easeInOut(prog(f, 731, 764));
  const slope = 0.14;
  const xTop = dst.x + (1.10 - 1.26 * wipeQ) * dst.w;
  const xBot = xTop + slope * dst.h;

  ctx.save();
  drawRoundedRect(ctx, dst.x, dst.y, dst.w, dst.h, 8);
  ctx.clip();

  ctx.save();
  ctx.filter = "blur(0.9px)";
  ctx.drawImage(img, bmpSrc.x, bmpSrc.y, bmpSrc.w, bmpSrc.h, dst.x, dst.y, dst.w, dst.h);
  ctx.restore();

  if (wipeQ > 0.001) {
    ctx.save();
    ctx.beginPath();
    ctx.moveTo(xTop, dst.y);
    ctx.lineTo(dst.x + dst.w + 40, dst.y);
    ctx.lineTo(dst.x + dst.w + 40, dst.y + dst.h);
    ctx.lineTo(xBot, dst.y + dst.h);
    ctx.closePath();
    ctx.clip();
    ctx.drawImage(img, vecSrc.x, vecSrc.y, vecSrc.w, vecSrc.h, dst.x, dst.y, dst.w, dst.h);
    ctx.restore();

    const beamEnv = Math.sin(Math.PI * clamp01(wipeQ));
    drawDiagonalBeam(ctx, xTop, dst.y, xBot, dst.y + dst.h, 0.24 * beamEnv);
  }
  ctx.restore();

  // Real Section-A node boundary probes (ECG prefix, Multi-scale conv, Dilated residual TCN)
  const probeFade = 1 - prog(f, 732, 740);
  if (f >= 714 && probeFade > 0.01) {
    const p1 = prog(f, 714, 719) * probeFade;
    const p2 = prog(f, 719, 724) * probeFade;
    const p3 = prog(f, 724, 729) * probeFade;
    const boxes = [
      { x: dst.x + dst.w * 0.050, y: dst.y + dst.h * 0.115, w: dst.w * 0.155, h: dst.h * 0.340, a: p1 },
      { x: dst.x + dst.w * 0.228, y: dst.y + dst.h * 0.115, w: dst.w * 0.152, h: dst.h * 0.340, a: p2 },
      { x: dst.x + dst.w * 0.404, y: dst.y + dst.h * 0.115, w: dst.w * 0.245, h: dst.h * 0.340, a: p3 },
    ];
    let svgParts = "";
    for (const b of boxes) {
      if (b.a <= 0.01) continue;
      svgParts += `
        <rect x="${b.x.toFixed(1)}" y="${b.y.toFixed(1)}" width="${b.w.toFixed(1)}" height="${b.h.toFixed(1)}" rx="6"
              fill="rgba(239,84,45,0.06)" stroke="${COLORS.accent}" stroke-width="2.6" stroke-dasharray="9 6" opacity="${b.a.toFixed(2)}"/>
        <circle cx="${(b.x + b.w).toFixed(1)}" cy="${(b.y + b.h / 2).toFixed(1)}" r="5.5" fill="${COLORS.accent}" opacity="${b.a.toFixed(2)}"/>
      `;
    }
    svg.innerHTML = svgParts;
  }

  const stepIdx = f < 731 ? 0 : f < 764 ? 1 : 2;
  const steps = ["01  PROBE", "02  REBUILD", "03  SVG"];

  dom.innerHTML = `
    <div style="position:absolute; left:96px; top:62px; color:${COLORS.lightMuted};" class="eyebrow">
      09 &nbsp;/&nbsp; VECTOR REPLICA
    </div>
    <div style="position:absolute; left:96px; top:102px; color:${COLORS.light};" class="h-chapter">
      从截图，回到矢量。
    </div>
    <div style="position:absolute; right:96px; top:122px; display:flex; gap:28px;">
      ${steps.map((s, i) => `
        <span class="eyebrow" style="color:${i === stepIdx ? COLORS.accent : COLORS.inactiveDark}; font-size:26px;">${s}</span>
      `).join("")}
    </div>
  `;
}

// =========================================================================
// ACT 10 (F795..F884): Convergence + Hard Cut @ F850 (ZERO Crossfade!) + 12-Frame Silence (F867..F878)
// =========================================================================
function renderOverview(f, imgs, ctx, svg, dom) {
  // CRITICAL INVARIANT: F867..F878 (12 frames) mathematically frozen & bit-for-bit identical!
  const fe = f >= 867 && f <= 878 ? 867 : f;

  if (fe < 850) {
    // Phase 1 (F795..F849): Overview architecture sweeps & clips inward onto Col 2 (1 × SKILL.md)
    const img = imgs.overview; // 2880x1440
    const frame = { x: 160, y: 196, w: 1600, h: 800 };
    const convU = easeInOut(prog(fe, 824, 849));

    const clipX = lerp(frame.x, frame.x + frame.w * 0.222, convU);
    const clipW = lerp(frame.w, frame.w * 0.168, convU);
    const clipY = lerp(frame.y, frame.y + frame.h * 0.10, convU);
    const clipH = lerp(frame.h, frame.h * 0.80, convU);

    drawCardFrame(ctx, clipX, clipY, clipW, clipH, 14, COLORS.sheet, convU > 0.25 ? COLORS.accent : COLORS.stageLine, 0.35);
    ctx.save();
    drawRoundedRect(ctx, clipX + 6, clipY + 6, clipW - 12, clipH - 12, 10);
    ctx.clip();
    ctx.drawImage(img, 0, 0, img.naturalWidth, img.naturalHeight, frame.x + 8, frame.y + 8, frame.w - 16, frame.h - 16);

    if (convU < 0.05) {
      const toEng = easeInOut(prog(fe, 814, 822));
      const hx = lerp(frame.x + 28, frame.x + frame.w * 0.41, toEng);
      const hw = lerp(frame.w * 0.19, frame.w * 0.33, toEng);
      drawSpotlightVeil(ctx, frame, { x: hx, y: frame.y + 52, w: hw, h: frame.h - 90 }, COLORS.stage, 0.35 * prog(fe, 802, 809));
    }
    ctx.restore();

    dom.innerHTML = `
      <div style="position:absolute; left:96px; top:68px; color:${COLORS.lightMuted};" class="eyebrow">
        10 &nbsp;/&nbsp; UNIFIED ENGINE
      </div>
      <div style="position:absolute; left:96px; top:104px; color:${COLORS.light}; font-size:58px; font-weight:700;">
        所有这些能力……
      </div>
    `;
  } else {
    // Phase 2 (F850..F884): Clean single-frame match-cut (ZERO crossfade!), settles by F866 -> frozen F867..F878!
    const settleU = easeInOut(prog(fe, 850, 864));
    const yShift = lerp(18, 0, settleU);

    dom.innerHTML = `
      <div style="position:absolute; inset:0; display:flex; flex-direction:column; align-items:center; justify-content:center;">
        <div style="font-size:74px; font-weight:700; color:${COLORS.lightMuted}; letter-spacing:0.04em; transform:translateY(${(-yShift * 0.6).toFixed(2)}px);">
          所有这些……
        </div>
        <div style="margin-top:46px; padding:26px 56px; border-radius:16px; background:${COLORS.surface}; border:2.5px solid ${COLORS.accent};
                    font-family:var(--font-mono); font-size:82px; font-weight:700; color:${COLORS.light}; letter-spacing:-0.01em;
                    transform:translateY(${yShift.toFixed(2)}px);">
          1 × SKILL.md
        </div>
      </div>
    `;
  }
}

// =========================================================================
// ACT 11 (F885..F959): THE ONE HERO MOMENT — Tight Restrained Typographic Payoff
// =========================================================================
function renderPayoff(f, imgs, ctx, svg, dom) {
  const glowDecay = 1 - power3Out(prog(f, 885, 902));
  if (glowDecay > 0.005) {
    ctx.save();
    const grad = ctx.createRadialGradient(960, 510, 10, 960, 510, 460);
    grad.addColorStop(0, `rgba(239, 84, 45, ${(0.34 * glowDecay).toFixed(3)})`);
    grad.addColorStop(0.55, `rgba(239, 84, 45, ${(0.10 * glowDecay).toFixed(3)})`);
    grad.addColorStop(1, "rgba(239, 84, 45, 0)");
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, 1920, 1080);
    ctx.restore();
  }

  const st1 = prog(f, 903, 910);
  const st2 = prog(f, 910, 917);
  const st3 = prog(f, 917, 924);

  dom.innerHTML = `
    <div style="position:absolute; inset:0; display:flex; flex-direction:column; align-items:center; justify-content:center; text-align:center;">
      <div class="eyebrow" style="color:${COLORS.lightMuted}; font-size:32px; letter-spacing:0.24em;">
        FIGCRAFT &nbsp;2.1
      </div>
      <div class="h-payoff" style="margin-top:34px; color:${COLORS.light};">
        只需<span style="color:${COLORS.accent};">一个</span>技能。
      </div>
      <div style="margin-top:64px; display:flex; align-items:center; gap:36px; font-size:38px; font-weight:600; color:#D8E0EA;">
        <span style="opacity:${st1.toFixed(2)};">65 类图型</span>
        <span style="color:${COLORS.accent}; opacity:${st2.toFixed(2)};">·</span>
        <span style="opacity:${st2.toFixed(2)};">8 组实测样图</span>
        <span style="color:${COLORS.accent}; opacity:${st3.toFixed(2)};">·</span>
        <span style="font-family:var(--font-mono); font-size:34px; letter-spacing:0.12em; opacity:${st3.toFixed(2)};">MIT</span>
      </div>
      <div style="margin-top:42px; font-family:var(--font-mono); font-size:28px; letter-spacing:0.18em; color:${COLORS.inactiveDark}; opacity:${st3.toFixed(2)};">
        1.21 MiB
      </div>
    </div>
  `;
}

// =========================================================================
// ACT 12 (F960..F1079): 1728px Wide Terminal CTA (62px Command, Zero Idle Blink)
// =========================================================================
function renderInstall(f, tl, imgs, ctx, svg, dom) {
  const cmd = tl.terminal.command; // 40 chars
  const count = f < 969 ? 0 : Math.min(cmd.length, Math.floor(((f - 969) * cmd.length) / 42) + 1);
  const typed = cmd.slice(0, count);
  const showResult = f >= tl.beats.found;

  dom.innerHTML = `
    <div style="position:absolute; inset:0; display:flex; flex-direction:column; align-items:center; padding-top:98px;">
      <div style="font-size:86px; font-weight:700; color:${COLORS.light}; letter-spacing:-0.02em; line-height:1.05;">
        FigCraft<span style="font-family:var(--font-mono); font-size:44px; color:${COLORS.accent}; margin-left:18px;">2.1</span>
      </div>
      <div style="margin-top:18px; font-size:52px; font-weight:400; color:#CBD5E1; letter-spacing:0.01em;">
        一个技能，完成科研配图。
      </div>

      <div class="terminal-card" style="margin-top:58px;">
        <div class="terminal-bar">
          <span class="term-dot" style="background:#EF542D;"></span>
          <span class="term-dot" style="background:#E2A93B;"></span>
          <span class="term-dot" style="background:#3FB950;"></span>
          <span style="margin-left:auto; font-family:var(--font-mono); font-size:20px; color:${COLORS.inactiveDark}; letter-spacing:0.10em;">
            SINGLE-ENTRY INSTALL
          </span>
        </div>
        <div class="terminal-body">
          <div class="term-cmd-line">
            <span style="color:${COLORS.accent};">$</span>&nbsp;${typed}${!showResult ? '<span class="term-cursor"></span>' : ""}
          </div>
          <div class="term-out-line" style="opacity:${showResult ? 1 : 0};">
            ✓ &nbsp;${tl.terminal.result}
          </div>
          <div style="margin-top:18px; font-family:var(--font-mono); font-size:26px; color:${COLORS.lightMuted}; opacity:${showResult ? 1 : 0};">
            Claude Code &nbsp;/&nbsp; Codex &nbsp;/&nbsp; Cursor &nbsp;/&nbsp; Antigravity &nbsp;/&nbsp; ZCode
          </div>
        </div>
      </div>

      <div style="margin-top:70px; font-family:var(--font-mono); font-size:44px; font-weight:600; color:${COLORS.light}; letter-spacing:0.03em; border-bottom:3px solid ${COLORS.accent}; padding-bottom:8px;">
        ${tl.terminal.repo}
      </div>
    </div>
  `;
}

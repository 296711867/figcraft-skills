import { sceneTransform } from "./motion.js";
import { renderScene } from "./scenes.js";

const BG_MAP = {
  paper: "#F7F5EF",
  sheet: "#FFFFFF",
  stage: "#101318",
};

let TL = null;
let IMAGES = {};

const rootEl = document.getElementById("film-root");
const bgEl = document.getElementById("stage-bg");
const gridEl = document.getElementById("stage-grid");
const opacityLayer = document.getElementById("opacity-layer");
const motionLayer = document.getElementById("motion-layer");
const canvas = document.getElementById("scene-canvas");
const ctx = canvas.getContext("2d", { alpha: true });
const svg = document.getElementById("scene-svg");
const dom = document.getElementById("scene-dom");
const hud = document.getElementById("preview-hud");

function getScene(frame) {
  for (const sc of TL.scenes) {
    if (frame >= sc.start && frame < sc.end) {
      return sc;
    }
  }
  return TL.scenes[TL.scenes.length - 1];
}

function renderFrame(frame) {
  const f = Math.max(0, Math.min(TL.frames - 1, frame));
  const scene = getScene(f);
  const bgHex = BG_MAP[scene.bg] || "#101318";

  // Opaque stage ground — guarantees zero white flash across every seam
  rootEl.style.background = bgHex;
  bgEl.style.background = bgHex;

  // Static subtle engineering grid (disabled on pure white SCI sheets and during F867..F878 silence)
  const inSilence = f >= TL.beats.silenceStart && f < TL.beats.silenceEnd;
  if (scene.bg === "sheet" || inSilence) {
    gridEl.style.opacity = "0";
  } else if (scene.bg === "paper") {
    gridEl.style.opacity = "0.025";
    gridEl.style.backgroundImage = "radial-gradient(#14171D 1.1px, transparent 1.1px)";
    gridEl.style.backgroundSize = "48px 48px";
  } else {
    gridEl.style.opacity = "0.032";
    gridEl.style.backgroundImage = "radial-gradient(#F7F5EF 1.1px, transparent 1.1px)";
    gridEl.style.backgroundSize = "48px 48px";
  }

  // Separate opacity & blur/transform onto distinct nested wrappers (zero double-composite artifacts)
  const xf = sceneTransform(f, scene, TL);
  opacityLayer.style.opacity = xf.opacity.toFixed(4);
  motionLayer.style.transform = `translate3d(${xf.x.toFixed(3)}px, 0, 0) scale(${xf.scale.toFixed(5)})`;
  motionLayer.style.filter = xf.blur > 0.05 ? `blur(${xf.blur.toFixed(2)}px)` : "none";

  renderScene(f, scene, TL, IMAGES, ctx, svg, dom);

  if (hud && hud.style.display === "block") {
    hud.textContent = `F${String(f).padStart(4, "0")} / ${TL.frames - 1} (${(f / TL.fps).toFixed(2)}s) · ${scene.id}`;
  }
  return { frame: f, scene: scene.id, x: xf.x, scale: xf.scale, opacity: xf.opacity };
}

window.__seekFrame = function (frame) {
  try {
    window.__lastError = "";
    return renderFrame(Math.round(frame));
  } catch (err) {
    window.__lastError = String(err && err.stack ? err.stack : err);
    throw err;
  }
};

window.__seekTo = function (tSec) {
  const f = Math.max(0, Math.min(TL.frames - 1, Math.round(tSec * TL.fps)));
  return window.__seekFrame(f);
};

window.__rafFlush = function () {
  document.documentElement.getBoundingClientRect();
  return new Promise((resolve) =>
    requestAnimationFrame(() => requestAnimationFrame(() => resolve(true)))
  );
};

async function init() {
  try {
    const [tlResp, assetsResp] = await Promise.all([
      fetch("./timeline.json"),
      fetch("./assets.json"),
    ]);
    TL = await tlResp.json();
    const assetMap = await assetsResp.json();

    // Wait for local Windows fonts
    await Promise.allSettled([
      document.fonts.load('700 120px "Microsoft YaHei"'),
      document.fonts.load('400 44px "Microsoft YaHei"'),
      document.fonts.load('700 68px "Cascadia Mono"'),
      document.fonts.load('400 54px "Cascadia Mono"'),
    ]);
    await document.fonts.ready;

    // Preload and fully decode every real FigCraft showcase PNG (sequential with retry for zero socket contention)
    for (const [key, relPath] of Object.entries(assetMap)) {
      let loaded = null;
      for (let attempt = 0; attempt < 3; attempt++) {
        try {
          const img = new Image();
          await new Promise((resolve, reject) => {
            img.onload = () => resolve();
            img.onerror = () => reject(new Error(`Image load error: ${key} -> ${img.src}`));
            img.src = attempt === 0 ? relPath : `${relPath}?r=${attempt}`;
          });
          if (img.decode) await img.decode();
          if (!img.naturalWidth) throw new Error(`Image zero width: ${key}`);
          loaded = img;
          break;
        } catch (err) {
          if (attempt === 2) throw err;
          await new Promise((r) => setTimeout(r, 80));
        }
      }
      IMAGES[key] = loaded;
    }

    window.__timeline = TL;
    window.__seekFrame(0);
    await window.__rafFlush();
    window.__ready = true;

    // Optional interactive preview controls (?preview=1 or ?hud=1)
    const params = new URLSearchParams(window.location.search);
    if (params.get("hud") === "1" || params.get("preview") === "1") {
      hud.style.display = "block";
    }
    let curF = 0;
    let playing = params.get("preview") === "1";
    let lastTs = 0;

    function tick(ts) {
      if (playing) {
        if (!lastTs) lastTs = ts;
        if (ts - lastTs >= 1000 / TL.fps) {
          lastTs = ts;
          curF = (curF + 1) % TL.frames;
          window.__seekFrame(curF);
        }
      }
      requestAnimationFrame(tick);
    }
    if (playing) requestAnimationFrame(tick);

    window.addEventListener("keydown", (e) => {
      if (e.code === "Space") {
        playing = !playing;
        lastTs = 0;
        if (playing) requestAnimationFrame(tick);
      } else if (e.code === "ArrowRight") {
        playing = false;
        curF = Math.min(TL.frames - 1, curF + 1);
        window.__seekFrame(curF);
      } else if (e.code === "ArrowLeft") {
        playing = false;
        curF = Math.max(0, curF - 1);
        window.__seekFrame(curF);
      }
    });
  } catch (err) {
    window.__readyError = String(err && err.stack ? err.stack : err);
    window.__ready = false;
    console.error(err);
  }
}

init();

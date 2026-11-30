// Skyliner – scroll-gekoppelte Kamerafahrt und Mechanik-Regler
//
// Der Scroll-Fortschritt wählt das Bild der Blender-Kamerafahrt (481 Bilder, 13 Kamerapunkte).
// An jedem Kamerapunkt wird genau dieses eine Bild durch ein scharfes 4K-Standbild ersetzt.

const SEQUENCE = {
  count: 481,                       // Blender Frame 1–1441 mit Frame Step 3
  src: (i) => `frames/${window.innerWidth < 760 ? "m" : "d"}/${String(1 + 3 * i).padStart(4, "0")}.webp`,
};

const WAYPOINTS = 13;
const STEP = (SEQUENCE.count - 1) / (WAYPOINTS - 1);   // 40 Bilder zwischen zwei Punkten

const tour = document.getElementById("tour");
const caps = [...tour.querySelectorAll(".cap")];
const dotsNav = tour.querySelector(".dots");
const canvas = tour.querySelector(".sequence");
const loader = tour.querySelector(".loader");

const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const smooth = (a, b, v) => { const t = clamp((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };

// Fortschritt 0 … WAYPOINTS-1 über die Höhe der Tour-Sektion
// Jeder Abschnitt zwischen zwei Punkten: an beiden Enden ein kurzer Stopp (je 5 Bilder),
// dazwischen läuft die Fahrt mit weicher Beschleunigung. Die Bildanzahl bleibt gleich.
const HOLD_FRAMES = 5;
const HOLD = HOLD_FRAMES / (STEP + 2 * HOLD_FRAMES);           // Anteil eines Abschnitts pro Stopp
const ease = (t) => 0.5 - 0.5 * Math.cos(Math.PI * t);          // sanft an- und auslaufen

function progress() {
  const r = tour.getBoundingClientRect();
  const span = tour.offsetHeight - window.innerHeight;
  const s = clamp(-r.top / span, 0, 1) * (WAYPOINTS - 1);
  const k = Math.min(Math.floor(s), WAYPOINTS - 2);
  const t = clamp((s - k - HOLD) / (1 - 2 * HOLD), 0, 1);
  return k + ease(t);
}

function scrollToY(y) {
  if (lenis) lenis.scrollTo(y, { duration: 1.6 });
  else window.scrollTo({ top: y, behavior: reduced ? "auto" : "smooth" });
}

function scrollToWaypoint(i) {
  const span = tour.offsetHeight - window.innerHeight;
  scrollToY(tour.offsetTop + (i / (WAYPOINTS - 1)) * span);
}

// Kapitel-Punkte
const dots = caps.map((cap, i) => {
  const b = document.createElement("button");
  b.type = "button";
  b.setAttribute("aria-label", cap.querySelector("h1, h2").textContent);
  b.addEventListener("click", () => scrollToWaypoint(i));
  dotsNav.appendChild(b);
  return b;
});

// ---------- Bilder laden ----------
const frames = [];
const stillImgs = [];
let lastDrawn = -1;
let loaded = 0;
const TOTAL = SEQUENCE.count + WAYPOINTS;

function countLoaded() {
  loaded++;
  const pct = Math.round((100 * loaded) / TOTAL);
  loader.firstElementChild.style.transform = `scaleX(${(loaded / TOTAL).toFixed(3)})`;
  loader.setAttribute("aria-valuenow", pct);
  if (loaded >= TOTAL) loader.classList.add("done");
}

function loadStills() {
  // zuerst das Startbild, die übrigen Standbilder danach
  for (let w = 0; w < WAYPOINTS; w++) {
    const im = new Image();
    im.decoding = "async";
    im.onload = () => { stillImgs[w] = im; countLoaded(); lastDrawn = -1; update(); };
    im.onerror = countLoaded;
    im.src = `frames/s/${String(w).padStart(2, "0")}.webp`;
  }
}

function loadSequence() {
  // grob nach fein: erst jedes 32. Bild, dann jedes 16. … so ist die Fahrt schnell grob da
  const order = [];
  const seen = new Set();
  for (let step = 32; step >= 1; step = Math.floor(step / 2)) {
    for (let i = 0; i < SEQUENCE.count; i += step) if (!seen.has(i)) { seen.add(i); order.push(i); }
    if (step === 1) break;
  }
  let next = 0;
  const pump = () => {
    if (next >= order.length) return;
    const i = order[next++];
    const img = new Image();
    img.decoding = "async";
    img.onload = () => { frames[i] = img; countLoaded(); if (lastDrawn < 0) update(); pump(); };
    img.onerror = () => { countLoaded(); pump(); };
    img.src = SEQUENCE.src(i);
  };
  for (let k = 0; k < 6; k++) pump();
}

// ---------- Zeichnen ----------
function sizeCanvas() {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  canvas.width = canvas.clientWidth * dpr;
  canvas.height = canvas.clientHeight * dpr;
  lastDrawn = -1;
}

function drawFrame(i) {
  // nächsten bereits geladenen Frame nehmen
  let j = -1;
  for (let d = 0; d < SEQUENCE.count; d++) {
    if (frames[i - d]) { j = i - d; break; }
    if (frames[i + d]) { j = i + d; break; }
  }
  const wp = i / STEP;
  let still = Number.isInteger(wp) ? stillImgs[wp] : null;
  if (j < 0 && !still) still = stillImgs[0] || null;      // ganz am Anfang: Startbild
  if (j < 0 && !still) return;
  const key = still ? "s" + stillImgs.indexOf(still) : j;
  if (key === lastDrawn) return;
  const img = still || frames[j];
  const ctx = canvas.getContext("2d");
  const cw = canvas.width, ch = canvas.height;
  const s = Math.min(cw / img.width, ch / img.height);
  const w = img.width * s, h = img.height * s;
  const mobile = window.innerWidth < 760;
  const x = (cw - w) * (mobile ? 0.5 : 0.62);
  const y = (ch - h) * (mobile ? 0.18 : 0.5);
  ctx.save();
  ctx.clearRect(0, 0, cw, ch);
  ctx.globalCompositeOperation = "source-over";
  ctx.drawImage(img, x, y, w, h);
  // Bildränder weich in den dunklen Hintergrund auslaufen lassen
  const g = mobile ? ctx.createLinearGradient(0, y, 0, y + h) : ctx.createLinearGradient(x, 0, x + w, 0);
  const a = mobile ? 0.06 : 0.16, b = mobile ? 0.22 : 0.16;
  g.addColorStop(0, "rgba(0,0,0,0)");
  g.addColorStop(a, "rgba(0,0,0,1)");
  g.addColorStop(1 - b, "rgba(0,0,0,1)");
  g.addColorStop(1, "rgba(0,0,0,0)");
  ctx.globalCompositeOperation = "destination-in";
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, cw, ch);
  ctx.restore();
  lastDrawn = key;
}

// ---------- Texte und Punkte ----------
function renderCaptions(p) {
  caps.forEach((cap, i) => {
    const d = p - i;
    const o = i === 0 ? 1 - smooth(0.12, 0.38, d) : 1 - smooth(0.16, 0.4, Math.abs(d));
    cap.style.opacity = o.toFixed(3);
    cap.style.visibility = o > 0.01 ? "visible" : "hidden";
    const shift = clamp(-d * 40, -40, 40);
    cap.style.translate = `0 ${shift.toFixed(1)}px`;
  });
  const active = Math.round(p);
  dots.forEach((b, i) => b.classList.toggle("on", i === active));
}

// Kopfleiste: über der Tour zurückhaltend, danach mit Hintergrund
const topBar = document.querySelector(".top");
function renderTop() {
  const past = tour.getBoundingClientRect().bottom < window.innerHeight * 0.5;
  topBar.classList.toggle("solid", past);
}

function update() {
  const p = progress();
  drawFrame(Math.round((p / (WAYPOINTS - 1)) * (SEQUENCE.count - 1)));
  renderCaptions(p);
  renderTop();
}

// ---------- Mechanik-Regler ----------
// 44 Draufsichten aus Blender, Türwinkel in 3°-Schritten von 0 bis 129°.
// Hebelwinkel und Schlittenweg kommen direkt aus der Blender-Szene (values.json).
function initMechanism() {
  const root = document.getElementById("mechanik");
  if (!root) return;
  const cv = root.querySelector(".mech__canvas");
  const range = root.querySelector(".mech__range");
  const play = root.querySelector(".mech__play");
  const out = Object.fromEntries([...root.querySelectorAll("[data-v]")].map((el) => [el.dataset.v, el]));
  const N = Number(range.max) + 1;
  const imgs = [];
  let values = null;
  let current = 0;
  let started = false;

  const draw = (k) => {
    const im = imgs[k];
    if (!im) return;
    const ctx = cv.getContext("2d");
    if (cv.width !== im.width || cv.height !== im.height) { cv.width = im.width; cv.height = im.height; }
    ctx.clearRect(0, 0, cv.width, cv.height);
    ctx.drawImage(im, 0, 0);
  };
  const show = (k) => {
    current = k;
    range.value = k;
    range.style.setProperty("--fill", `${(100 * k) / (N - 1)}%`);
    if (values) {
      const v = values[k];
      out.door.textContent = Math.round(v.door);
      out.lever.textContent = Math.round(v.lever);
      out.slide.textContent = Math.round(v.slide);
    }
    draw(k);
  };

  const load = () => {
    if (started) return;
    started = true;
    fetch("frames/mech/values.json").then((r) => r.json()).then((j) => { values = j.values; show(current); }).catch(() => {});
    // erst Anfang und Ende, dann der Rest
    const order = [0, N - 1, ...Array.from({ length: N - 2 }, (_, i) => i + 1)];
    order.forEach((k) => {
      const im = new Image();
      im.decoding = "async";
      im.onload = () => { imgs[k] = im; if (k === current) draw(k); };
      im.src = `frames/mech/${String(k).padStart(2, "0")}.webp`;
    });
  };
  if ("IntersectionObserver" in window) {
    const io = new IntersectionObserver((es) => { if (es.some((e) => e.isIntersecting)) { load(); io.disconnect(); } }, { rootMargin: "800px 0px" });
    io.observe(root);
  } else load();

  // Abspielen: öffnen, kurz halten, schließen
  let anim = null;
  const stop = () => { if (anim) cancelAnimationFrame(anim); anim = null; play.classList.remove("on"); };
  play.addEventListener("click", () => {
    if (anim) { stop(); return; }
    load();
    play.classList.add("on");
    const from = current, opening = current < N - 1;
    const to = opening ? N - 1 : 0;
    const dur = 1800 * Math.max(0.25, Math.abs(to - from) / (N - 1));
    const t0 = performance.now();
    const tick = (t) => {
      const u = clamp((t - t0) / dur, 0, 1);
      const e = u * u * (3 - 2 * u);
      show(Math.round(from + (to - from) * e));
      if (u < 1) anim = requestAnimationFrame(tick);
      else stop();
    };
    anim = requestAnimationFrame(tick);
  });
  range.addEventListener("input", () => { stop(); load(); show(Number(range.value)); });
  show(0);
}

// ---------- Start ----------
let lenis = null;
const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

sizeCanvas();
loadStills();
loadSequence();
initMechanism();
window.addEventListener("resize", () => { sizeCanvas(); update(); });

if (window.Lenis && !reduced) {
  lenis = new Lenis({ lerp: 0.1, smoothWheel: true, wheelMultiplier: 1.1, touchMultiplier: 1.4 });
  lenis.on("scroll", update);
  const raf = (t) => { lenis.raf(t); requestAnimationFrame(raf); };
  requestAnimationFrame(raf);
} else {
  window.addEventListener("scroll", () => requestAnimationFrame(update), { passive: true });
}

// Anker-Links (Kopfleiste, „So funktioniert es“) weich anfahren
document.querySelectorAll('a[href^="#"]').forEach((a) => {
  a.addEventListener("click", (e) => {
    const id = a.getAttribute("href").slice(1);
    const el = document.getElementById(id);
    if (!el) return;
    e.preventDefault();
    scrollToY(id === "tour" ? 0 : el.getBoundingClientRect().top + window.scrollY);
    history.replaceState(null, "", "#" + id);
  });
});

update();

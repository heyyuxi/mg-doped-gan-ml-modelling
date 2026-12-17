"use strict";

const copyButton = document.querySelector("#copy-command");
if (navigator.clipboard) {
  copyButton.hidden = false;
  copyButton.addEventListener("click", async () => {
    const status = document.querySelector("#copy-status");
    try {
      await navigator.clipboard.writeText(document.querySelector("#quickstart-command").textContent);
      status.textContent = "Command copied.";
      copyButton.dataset.copied = "true";
    } catch {
      status.textContent = "Copy unavailable. Select the command above to copy it.";
      delete copyButton.dataset.copied;
    }
  });
}

const loadChart = document.querySelector("#load-chart");
const chartSlot = document.querySelector("#chart-slot");
const chartStatus = document.querySelector("#chart-status");
const staticChart = document.querySelector("#chart-static");
let chartFrame;
let chartTimeout;

function chartUnavailable() {
  clearTimeout(chartTimeout);
  const hadFocus = document.activeElement === chartFrame;
  chartFrame.remove();
  chartFrame = undefined;
  staticChart.open = true;
  loadChart.hidden = false;
  loadChart.removeAttribute("aria-disabled");
  loadChart.textContent = "Retry interactive chart";
  chartStatus.textContent = "Interactive chart unavailable. The static plot and released point details are below.";
  if (hadFocus) loadChart.focus();
}

function startChart() {
  if (chartFrame) return;
  chartObserver?.disconnect();
  chartFrame = document.createElement("iframe");
  chartFrame.className = "results-frame";
  chartFrame.title = "Interactive balanced mechanism gaps by Mg loading and temperature";
  chartFrame.inert = true;
  chartFrame.src = chartSlot.dataset.src;
  loadChart.setAttribute("aria-disabled", "true");
  chartStatus.textContent = "Loading interactive chart…";
  chartTimeout = setTimeout(chartUnavailable, 12000);
  chartSlot.append(chartFrame);
}

window.addEventListener("message", (event) => {
  if (!chartFrame || event.origin !== location.origin || event.source !== chartFrame.contentWindow) return;
  if (event.data === "observatory-chart-error") {
    chartUnavailable();
  } else if (event.data === "observatory-chart-ready" && chartFrame.inert) {
    clearTimeout(chartTimeout);
    const hadFocus = document.activeElement === loadChart;
    chartFrame.inert = false;
    loadChart.hidden = true;
    staticChart.open = false;
    chartStatus.textContent = "Interactive chart ready.";
    if (hadFocus) chartFrame.focus();
  }
});

loadChart.hidden = false;
loadChart.addEventListener("click", startChart);
const chartObserver = "IntersectionObserver" in window ? new IntersectionObserver((entries) => {
  if (entries.some((entry) => entry.isIntersecting)) startChart();
}, { rootMargin: "200px" }) : null;
chartObserver?.observe(loadChart);

// Fit the hero to the actual header height, including wrapped navigation.
const heroHeader = document.querySelector(".site-header");
if (heroHeader) {
  const syncHeaderHeight = () => document.documentElement.style.setProperty("--hero-header", heroHeader.getBoundingClientRect().height + "px");
  syncHeaderHeight();
  if ("ResizeObserver" in window) new ResizeObserver(syncHeaderHeight).observe(heroHeader);
  window.addEventListener("resize", syncHeaderHeight, {passive: true});
}

// Keep secondary model and playback controls accessible in the mobile disclosure.
const compactHero = matchMedia("(max-width: 820px)");
const heroControls = document.querySelector(".hero-controls");
const moreControls = document.querySelector(".hero-more");
const extraControls = document.querySelector(".hero-extra");
const pristineControl = document.querySelector('.hero-controls [data-model="supercell"]');
const playbackControl = document.querySelector("#spin");
function arrangeHeroControls() {
  if (compactHero.matches) {
    extraControls.prepend(pristineControl, playbackControl);
  } else {
    heroControls.insertBefore(pristineControl, moreControls);
    heroControls.insertBefore(playbackControl, moreControls);
  }
}
arrangeHeroControls();
compactHero.addEventListener("change", arrangeHeroControls);


// Scroll choreography: passive native scrolling, reversible, critically damped
// scene progress. The renderer, scientific values and layout remain unchanged.
(() => {
  const reduce = matchMedia("(prefers-reduced-motion: reduce)");
  const narrow = matchMedia("(max-width: 820px)");
  const hero = document.querySelector(".observatory");
  const heroTitle = hero.querySelector("h1");
  const canvas = hero.querySelector("#crystal");
  const clamp = n => Math.max(0, Math.min(1, n));
  const ease = p => p * p * (3 - 2 * p);
  const scenes = [];
  let frame = 0, last = 0, needsMeasure = true, snap = true, keyboard = false;
  const motionNodes = new Set();
  function addScene(anchor, layers, exit = false) {
    if (!anchor || !layers.length) return;
    for (const layer of layers) {
      if (!layer.node) continue;
      motionNodes.add(layer.node);
      layer.node.dataset.scrollMotion = "";
    }
    scenes.push({anchor, layers: layers.filter(l => l.node), exit, value: exit ? 0 : 1, velocity: 0, target: exit ? 0 : 1});
  }
  const layer = (node, y, alpha = 0) => ({node, y, alpha});
  addScene(hero, [layer(heroTitle, -44, .09), layer(canvas, 56)], true);
  addScene(document.querySelector(".research-context"), [
    layer(document.querySelector(".research-context-copy"), 20),
    layer(document.querySelector(".research-context .metrics-wrap"), 32)
  ]);
  addScene(document.querySelector(".evidence-strip"), [
    layer(document.querySelector(".evidence-grid > div:first-child"), 26)
  ]);
  document.querySelectorAll("main > section .section-intro").forEach(intro => {
    // Separate decorative chapter line from the readable content.
    const index = intro.querySelector(".section-index");
    const rule = document.createElement("span");
    rule.className = "scroll-chapter-rule";
    rule.setAttribute("aria-hidden", "true");
    if (index) index.append(rule);
    addScene(intro, [layer(intro.querySelector("h2"), 22), {node: index ? rule : null, rule: true}]);
  });
  function clear(node) {
    node.style.removeProperty("transform");
    node.style.removeProperty("opacity");
  }
  function reset() {
    if (frame) cancelAnimationFrame(frame);
    frame = 0; last = 0;
    for (const node of motionNodes) clear(node);
    for (const s of scenes) { s.value = s.target = s.exit ? 0 : 1; s.velocity = 0; }
    needsMeasure = true; snap = true;
  }
  function measure() {
    const h = Math.max(1, innerHeight);
    const atTop = scrollY <= 1;
    for (const s of scenes) {
      const r = s.anchor.getBoundingClientRect();
      // Entrance completes before a reader reaches the heading or data.
      s.target = s.exit ? clamp(scrollY / Math.min(h * .72, r.height * .8)) :
        clamp((h * .99 - r.top) / (h * .34));
      if (atTop && s.exit) s.target = 0;
      if (s.anchor.contains(document.activeElement) || (s.exit && (hero.matches(":focus-within") || hero.querySelector(".hero-more[open]")))) {
        s.target = s.exit ? 0 : 1;
        s.value = s.target; s.velocity = 0;
      }
      if (snap || keyboard || (r.bottom < -h * .2 || r.top > h * 1.3)) {
        s.value = s.target; s.velocity = 0;
      }
    }
    needsMeasure = false; snap = false;
  }
  function tick(time) {
    frame = 0;
    if (reduce.matches || document.hidden) { reset(); return; }
    const dt = last ? Math.min(.05, Math.max(.001, (time - last) / 1000)) : 1 / 60;
    last = time;
    if (needsMeasure) measure();
    let moving = false;
    for (const s of scenes) {
      // Same critically damped spring family as the accepted Hero zoom.
      const omega = 16, d = s.value - s.target, k = s.velocity + omega * d, decay = Math.exp(-omega * dt);
      s.value = s.target + (d + k * dt) * decay;
      s.velocity = (s.velocity - omega * k * dt) * decay;
      if (Math.abs(s.value - s.target) < .0005 && Math.abs(s.velocity) < .008) {
        s.value = s.target; s.velocity = 0;
      } else moving = true;
      const p = ease(clamp(s.value));
      const amount = s.exit ? p : 1 - p;
      for (const l of s.layers) {
        const node = l.node;
        // Canvas uses translation only (never scale), preserving pointer mapping.
        // Focused controls and open disclosures stay completely stationary.
        if (keyboard || node.matches(":focus-within") || (s.exit && node === canvas && (canvas.matches(":hover") || hero.matches(":focus-within") || hero.querySelector(".hero-more[open]")))) {
          clear(node); continue;
        }
        if (l.rule) {
          node.style.transform = "scaleX(" + (.18 + .82 * p).toFixed(4) + ")";
        } else {
          const y = l.y * amount * (narrow.matches ? .48 : 1);
          if (Math.abs(y) < .05) clear(node);
          else {
            node.style.transform = "translate3d(0," + y.toFixed(2) + "px,0)";
            if (l.alpha) node.style.opacity = (1 - l.alpha * amount).toFixed(3);
          }
        }
      }
    }
    if (moving) frame = requestAnimationFrame(tick); else last = 0;
  }
  function schedule(instant = false) {
    if (reduce.matches || document.hidden) return;
    needsMeasure = true; snap = snap || instant;
    if (!frame) frame = requestAnimationFrame(tick);
  }
  window.addEventListener("scroll", () => schedule(), {passive: true});
  window.addEventListener("resize", () => schedule(true), {passive: true});
  window.addEventListener("pageshow", () => schedule(true));
  window.addEventListener("hashchange", () => schedule(true));
  document.addEventListener("visibilitychange", () => document.hidden ? reset() : schedule(true));
  reduce.addEventListener("change", () => { reset(); if (!reduce.matches) schedule(true); });
  narrow.addEventListener("change", () => schedule(true));
  // No motion delays for keyboard navigation, anchor navigation or focused UI.
  document.addEventListener("keydown", e => {
    if (["Tab","PageUp","PageDown","Home","End","ArrowUp","ArrowDown"," "].includes(e.key)) {
      keyboard = true; reset();
    }
  });
  document.addEventListener("wheel", () => { if (keyboard) { keyboard = false; schedule(true); } }, {passive: true});
  document.addEventListener("pointerdown", () => { if (keyboard) { keyboard = false; schedule(true); } }, {passive: true});
  document.addEventListener("focusin", () => schedule(true));
  document.addEventListener("focusout", () => schedule(true));
  canvas.addEventListener("pointerenter", () => { clear(canvas); schedule(true); });
  canvas.addEventListener("pointerleave", () => schedule(true));
  hero.querySelector(".hero-more").addEventListener("toggle", () => schedule(true));
  schedule(true);
})();


// One-shot explanatory motion. The final values and all content are present
// without JS, and no live scientific chart is animated or recalculated.
(() => {
  if (!("IntersectionObserver" in window) || !Element.prototype.animate) return;
  const reduce = matchMedia("(prefers-reduced-motion: reduce)");
  const easing = "cubic-bezier(0.23, 1, 0.32, 1)";
  const groups = [
    { node: document.querySelector(".gap-mini"), selector: ".mini-bar",
      pending: "bar-growth-pending", kind: "bar", delays: [0, 100, 178, 235],
      durations: [740, 740, 650, 560] },
    { node: document.querySelector(".workflow-rail"), selector: ":scope > div",
      pending: "workflow-motion-pending", kind: "step", delays: [0, 82, 148, 195],
      durations: [460, 430, 400, 380] }
  ].filter(g => g.node);
  const active = new Map();
  let keyboard = false;
  let observer;
  function complete(g) {
    g.node.classList.remove(g.pending);
    for (const a of active.get(g) || []) a.cancel();
    active.delete(g);
    g.node.dataset.entrance = "complete";
    observer?.unobserve(g.node);
  }
  function start(g) {
    if (g.node.dataset.entrance !== "pending") return;
    if (reduce.matches || document.hidden || keyboard || g.node.matches(":focus-within")) {
      complete(g); return;
    }
    g.node.dataset.entrance = "playing";
    g.node.classList.remove(g.pending);
    const animations = [...g.node.querySelectorAll(g.selector)].map((el, i) => {
      const frames = g.kind === "bar" ?
        [{transform:"scaleX(0)"},{transform:"scaleX(1)"}] :
        [{transform:"translateY(" + Math.max(6, 13 - i * 2) + "px)",opacity:.78},
         {transform:"translateY(0)",opacity:1}];
      return el.animate(frames, {
        duration: g.durations[i] ?? 380, delay: g.delays[i] ?? 195,
        easing, fill:"backwards"
      });
    });
    active.set(g, animations);
    Promise.allSettled(animations.map(a => a.finished)).then(() => {
      if (active.get(g) === animations) complete(g);
    });
  }
  observer = new IntersectionObserver(entries => {
    for (const e of entries) {
      const g = groups.find(x => x.node === e.target);
      if (!g) continue;
      // Wait until the first data row / workflow step is actually in view.
      // Finish on exit; never restart or replay on return.
      if (e.isIntersecting && e.intersectionRatio >= .32) start(g);
      else if (!e.isIntersecting && g.node.dataset.entrance === "playing") complete(g);
    }
  }, {threshold:[0, .32]});
  for (const g of groups) {
    const r = g.node.getBoundingClientRect();
    if (reduce.matches || document.hidden || r.top < innerHeight) {
      // Restored scroll position / deep links must never hide visible content.
      complete(g);
    } else {
      g.node.dataset.entrance = "pending";
      g.node.classList.add(g.pending);
      observer.observe(g.node);
    }
  }
  const finishAll = () => groups.forEach(complete);
  reduce.addEventListener("change", () => { if (reduce.matches) finishAll(); });
  document.addEventListener("visibilitychange", () => { if (document.hidden) finishAll(); });
  document.addEventListener("keydown", e => {
    if (["Tab","PageUp","PageDown","Home","End","ArrowUp","ArrowDown"," "].includes(e.key)) {
      keyboard = true; finishAll();
    }
  });
  document.addEventListener("focusin", e => {
    groups.filter(g => g.node.contains(e.target)).forEach(complete);
  });
  window.addEventListener("hashchange", () => groups.filter(g => {
    const r = g.node.getBoundingClientRect();
    return r.bottom > 0 && r.top < innerHeight;
  }).forEach(complete));
  window.addEventListener("pageshow", e => { if (e.persisted) finishAll(); });
})();

"use strict";

const copyButton = document.querySelector("#copy-command");
if (navigator.clipboard) {
  copyButton.hidden = false;
  copyButton.addEventListener("click", async () => {
    const status = document.querySelector("#copy-status");
    try {
      await navigator.clipboard.writeText(document.querySelector("#quickstart-command").textContent);
      status.textContent = "Command copied.";
    } catch {
      status.textContent = "Copy unavailable. Select the command above to copy it.";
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

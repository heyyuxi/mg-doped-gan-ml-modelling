"use strict";

async function startCrystalViewer() {
  const byId = (id) => document.getElementById(id);
  const app = byId("crystal-app");
  const canvas = byId("crystal-canvas");
  const fallback = byId("crystal-fallback");
  const selection = byId("crystal-selection");
  const frame = byId("crystal-frame");
  const grid = byId("crystal-grid");
  const batchNames = { July1: "Batch 1", July2: "Batch 2", July3: "Batch 3" };
  const elements = {
    Ga: { color: "#a89070", radius: 0.37 },
    N: { color: "#4f83a9", radius: 0.32 },
    Mg: { color: "#df6b31", radius: 0.51 },
  };
  const axes = [
    ["a", "#a3482c", [0, 0, 0]],
    ["b", "#06786a", [1, 0, 0]],
    ["c", "#355eaa", [0, 1, 0]],
  ];
  const directions = [[1, 0, 0], [0, 1, 0], [0, 0, 1]];

  if (!window.$3Dmol) throw new Error("The local 3D renderer did not load");
  const response = await fetch("crystal-views.json");
  if (!response.ok) throw new Error("The local structure payload did not load");
  const data = await response.json();
  if (data.schema !== 1) throw new Error("Unsupported structure payload version");

  app.hidden = false;
  const viewer = $3Dmol.createViewer(canvas, {
    backgroundColor: "#f1f6f5", orthographic: true, disableFog: true,
  });
  const straightView = [...viewer.getView(), 0, 0];
  let current;
  let resetView;

  function point(fraction) {
    const [x, y, z] = [0, 1, 2].map((coordinate) =>
      current.cell.reduce((sum, vector, axis) => sum + vector[coordinate] * fraction[axis], 0));
    return { x, y, z };
  }

  function drawOverlays() {
    viewer.removeAllShapes();
    viewer.removeAllLabels();
    if (grid.checked && current.repeat) {
      for (const [start, end] of data.repeatFaceSegments) {
        viewer.addLine({ start: point(start), end: point(end), color: "#527b78" });
      }
    }
    if (frame.checked) {
      directions.forEach((direction, axis) => {
        const [u, v] = directions.filter((_, index) => index !== axis);
        for (const i of [0, 1]) {
          for (const j of [0, 1]) {
            const start = u.map((value, index) => i * value + j * v[index]);
            const end = start.map((value, index) => value + direction[index]);
            viewer.addLine({ start: point(start), end: point(end), color: "#445a60" });
          }
        }
        const [label, color, origin] = axes[axis];
        const alongEdge = (step) => point(origin.map((value, index) => value + direction[index] * step));
        viewer.addCylinder({
          start: alongEdge(0), end: alongEdge(0.25),
          radius: current.repeat ? 0.042 : 0.025, color, fromCap: 1, toCap: 1,
        });
        viewer.addLabel(label, {
          position: alongEdge(0.29), fontColor: color, fontSize: 15, font: "sans-serif",
          bold: true, alignment: "center", backgroundColor: "#fcfdfc", backgroundOpacity: 0.9,
        }, undefined, true);
      });
    }
    viewer.render();
  }

  function describe() {
    const counts = current.atoms.reduce((total, [symbol]) => {
      total[symbol] = (total[symbol] || 0) + 1;
      return total;
    }, {});
    const composition = Object.keys(elements).filter((symbol) => counts[symbol])
      .map((symbol) => `${counts[symbol]} ${symbol}`).join(", ");
    byId("crystal-composition").textContent = `${current.atoms.length} atoms · ${composition}`;
    const [a, b, c, alpha, beta, gamma] = current.cellParameters.map((value) => value.toFixed(3));
    byId("crystal-cell").textContent = `a, b, c = ${a}, ${b}, ${c} Å. α, β, γ = ${alpha}°, ${beta}°, ${gamma}°.`;
    byId("crystal-overlay").textContent = current.key === "supercell"
      ? "The grid traces actual orthorhombic repeat boundaries on the parent cell faces."
      : current.repeat
        ? "The grid marks fractional parent-reference subdivisions along this CIF’s cell vectors."
        : "The repeat grid applies at the supercell stage and to full archived cells.";
    let energy = "Parent construction from the verified wurtzite CIF.";
    if (current.role === "initial") {
        energy = `${batchNames[current.cohort]} initial geometry. This view has no paired relaxed or single-point energy.`;
    } else if (current.energyRole === "archived_relaxed_energy") {
        energy = `Ledger total: ${current.energy.toFixed(6)} eV/cell. Historical ${batchNames[current.cohort]} record with unresolved model checkpoint and convergence lineage.`;
    } else if (current.energyRole === "single_point_energy") {
        energy = `Ledger total: ${current.energy.toFixed(6)} eV/cell. ${batchNames[current.cohort]} MACE-MPA-0 medium single point on this archived relaxed geometry.`;
    }
    byId("crystal-energy").textContent = energy;
    byId("crystal-id").textContent = current.source;
    byId("crystal-hash").textContent = current.sha256;
    canvas.setAttribute("aria-label", `Interactive 3D structure: ${selection.selectedOptions[0].textContent}`);
  }

  function showStructure() {
    current = data.views.find((item) => item.key === selection.value);
    viewer.removeAllModels();
    const model = viewer.addModel();
    model.addAtoms(current.atoms.map(([elem, x, y, z], serial) => ({ elem, x, y, z, serial, bonds: [] })));
    for (const [elem, sphere] of Object.entries(elements)) {
      model.setStyle({ elem }, { sphere });
    }
    grid.disabled = !current.repeat;
    drawOverlays();
    viewer.setView(straightView);
    viewer.zoomTo();
    viewer.rotate(-34, "x");
    viewer.rotate(39, "y");
    viewer.zoom(canvas.clientWidth < 450 ? 1.55 : 1.18);
    resetView = [...viewer.getView(), 0, 0];
    describe();
  }

  const cameraActions = {
    left: () => viewer.rotate(-20, "y"),
    right: () => viewer.rotate(20, "y"),
    up: () => viewer.rotate(-20, "x"),
    down: () => viewer.rotate(20, "x"),
    in: () => viewer.zoom(1.2),
    out: () => viewer.zoom(1 / 1.2),
    reset: () => viewer.setView(resetView),
  };
  for (const button of app.querySelectorAll("[data-camera]")) {
    button.addEventListener("click", cameraActions[button.dataset.camera]);
  }
  const touchCamera = byId("crystal-touch");
  touchCamera.addEventListener("click", () => {
    const enabled = canvas.classList.toggle("touch-camera-enabled");
    touchCamera.setAttribute("aria-pressed", String(enabled));
  });
  // 3Dmol cancels native touch scrolling. Keep its touch handlers behind the toggle.
  for (const type of ["touchstart", "touchmove", "touchend", "touchcancel"]) {
    canvas.addEventListener(type, (event) => {
      if (!canvas.classList.contains("touch-camera-enabled")) event.stopPropagation();
    }, { capture: true, passive: true });
  }
  // Keep regular page scrolling available over the canvas.
  canvas.addEventListener("wheel", (event) => {
    if (!event.ctrlKey) event.stopPropagation();
  }, { capture: true, passive: true });
  selection.addEventListener("change", showStructure);
  frame.addEventListener("change", drawOverlays);
  grid.addEventListener("change", drawOverlays);
  showStructure();
  new ResizeObserver(() => viewer.resize()).observe(canvas);
  canvas.addEventListener("webglcontextlost", () => {
    app.hidden = true;
    fallback.hidden = false;
  }, true);
  fallback.hidden = true;
}

startCrystalViewer().catch((error) => {
  document.getElementById("crystal-app").hidden = true;
  console.warn("Crystal viewer fallback", error.message);
});

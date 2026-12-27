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
    backgroundColor: "#f1f6f5", orthographic: true, disableFog: true, nomouse: true,
  });
  const straightView = [...viewer.getView(), 0, 0];
  let current;
  let resetView;
  let zoomScale = 1;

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
    zoomScale = 1;
    describe();
  }

  // Own the input layer instead of relying on 3Dmol's legacy mouse/touch
  // handlers. Pointer capture keeps a drag continuous outside the canvas.
  const pointers = new Map();
  const rotateBy = (dx, dy) => {
    const distance = Math.hypot(dx, dy);
    if (!distance) return;
    const size = Math.max(1, Math.min(canvas.clientWidth, canvas.clientHeight));
    const halfAngle = Math.PI * distance / size;
    const u = Math.sin(halfAngle) / distance;
    const a = dy * u, b = dx * u, c = Math.cos(halfAngle);
    // Pre-multiply the camera-space rotation; the near face follows the drag.
    const v = viewer.getView();
    const [x, y, z, w] = v.slice(4, 8);
    const q = [c*x + a*w + b*z, c*y + b*w - a*z,
      c*z + a*y - b*x, c*w - a*x - b*y];
    const norm = Math.hypot(...q);
    viewer.setView([...v.slice(0, 4), ...q.map(value => value / norm)]);
  };
  const zoomBy = (factor) => {
    if (!Number.isFinite(factor) || factor <= 0) return;
    const next = Math.max(.55, Math.min(3.5, zoomScale * factor));
    viewer.zoom(next / zoomScale);
    zoomScale = next;
  };
  function resetCamera() {
    if (resetView) viewer.setView(resetView);
    zoomScale = 1;
  }
  const pinchDistance = () => {
    const [a, b] = pointers.values();
    return Math.hypot(a.x - b.x, a.y - b.y);
  };
  canvas.addEventListener("pointerdown", event => {
    if (event.pointerType === "mouse" && event.button !== 0) return;
    if (pointers.size >= 2) return;
    event.preventDefault();
    if (event.pointerType === "mouse") canvas.focus({ preventScroll: true });
    pointers.set(event.pointerId, { x: event.clientX, y: event.clientY });
    canvas.setPointerCapture(event.pointerId);
    canvas.classList.add("is-dragging");
  });
  canvas.addEventListener("pointermove", event => {
    const previous = pointers.get(event.pointerId);
    if (!previous) return;
    if (event.pointerType === "mouse" && !(event.buttons & 1)) {
      finishPointer(event);
      return;
    }
    const before = pointers.size === 2 ? pinchDistance() : 0;
    pointers.set(event.pointerId, { x: event.clientX, y: event.clientY });
    if (pointers.size === 2) {
      if (before > 1) zoomBy(pinchDistance() / before);
    } else {
      rotateBy(event.clientX - previous.x, event.clientY - previous.y);
    }
  });
  function finishPointer(event) {
    pointers.delete(event.pointerId);
    if (canvas.hasPointerCapture(event.pointerId)) canvas.releasePointerCapture(event.pointerId);
    if (!pointers.size) canvas.classList.remove("is-dragging");
  }
  for (const type of ["pointerup", "pointercancel", "lostpointercapture"]) {
    canvas.addEventListener(type, finishPointer);
  }
  canvas.addEventListener("wheel", event => {
    event.preventDefault();
    const unit = event.deltaMode === 1 ? 16 : event.deltaMode === 2 ? canvas.clientHeight : 1;
    zoomBy(Math.exp(Math.max(-.3, Math.min(.3, -event.deltaY * unit * .002))));
  }, { passive: false });
  canvas.addEventListener("keydown", event => {
    const step = Math.min(canvas.clientWidth, canvas.clientHeight) / 18;
    const actions = {
      ArrowLeft: () => rotateBy(-step, 0), ArrowRight: () => rotateBy(step, 0),
      ArrowUp: () => rotateBy(0, -step), ArrowDown: () => rotateBy(0, step),
      "+": () => zoomBy(1.2), "=": () => zoomBy(1.2), "-": () => zoomBy(1 / 1.2),
      Home: resetCamera,
    };
    if (event.altKey || event.ctrlKey || event.metaKey || !actions[event.key]) return;
    event.preventDefault();
    actions[event.key]();
  });
  app.querySelector('[data-camera="reset"]').addEventListener("click", resetCamera);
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

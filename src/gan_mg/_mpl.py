from __future__ import annotations

import os
from importlib.util import find_spec

F_NORM = r"$F_{\mathrm{norm}}$"
VN_LABEL = r"$\mathrm{V}_{\mathrm{N}}$"
MGI_LABEL = r"$\mathrm{Mg}_{\mathrm{i}}$"
BALANCED_GAP = r"$F_{\mathrm{norm}}(\mathrm{V}_{\mathrm{N}}) - F_{\mathrm{norm}}(\mathrm{Mg}_{\mathrm{i}})$"


def mechanism_label(mechanism: str) -> str:
    return {"vn": VN_LABEL, "mgi": MGI_LABEL}.get(mechanism.lower(), mechanism)


def ensure_agg() -> None:
    """Select a deterministic headless backend before importing pyplot."""
    if not os.environ.get("MPLBACKEND"):
        os.environ["MPLBACKEND"] = "Agg"

    if find_spec("matplotlib") is None:
        return

    import matplotlib

    matplotlib.use("Agg", force=True)

"""Dessin du schéma de fiabilité (diagramme de blocs) d'un système hiérarchique.

Le dessin est calculé UNE fois sous forme de « primitives » (rectangles, traits, textes),
puis rendu avec Matplotlib.

    série      →  blocs en ligne, reliés bout à bout
    parallèle  →  blocs empilés entre deux barres verticales
    k parmi n  →  idem, avec le badge « ≥ k/n »
    standby    →  principal (trait plein) + secours (pointillés) et paramètres de bascule
"""

from __future__ import annotations

import numpy as np

from systeme.architecture import KIND_LABELS, is_group, iter_nodes, node_reliability

CW, CH = 3.2, 1.5        # taille d'un composant
GAP = 1.0                # espace horizontal entre blocs en série
VGAP = 0.45              # espace vertical entre blocs en parallèle
PAD = 1.0                # marge des barres de parallèle
FP = 0.35                # marge intérieure d'un cadre de groupe
HEAD = 0.75              # hauteur de l'en-tête d'un groupe
IO = 1.3                 # largeur entrée/sortie du système

C_COMP = ("#EAF1FB", "#2F5D9B")        # remplissage, contour
C_STBY = ("#FFF4E0", "#B86E00")
C_GROUP = "#7A8699"

# Palette du schéma : claire par défaut, sombre si l'application est en mode sombre (set_dark).
_PAL_CLAIR = dict(comp=C_COMP, stby=C_STBY, group=C_GROUP, sub="#4B5563", rel="#0B3D91", line="#374151",
                  badge_fc="white", badge_ec="#374151", io_fc="#111827", io_txt="white", txt="#202124")
_PAL_SOMBRE = dict(comp=("#2B3A55", "#8AB4F8"), stby=("#4A3B1E", "#FDD663"), group="#A8ADB3", sub="#BDC1C6",
                   rel="#8AB4F8", line="#A8ADB3", badge_fc="#202124", badge_ec="#A8ADB3", io_fc="#E8EAED",
                   io_txt="#202124", txt="#E8EAED")
_PAL = dict(_PAL_CLAIR)


def set_dark(flag: bool) -> None:
    """Choisit la palette (claire ou sombre) utilisée par les prochains schémas."""
    _PAL.clear()
    _PAL.update(_PAL_SOMBRE if flag else _PAL_CLAIR)


def _fmt(x: float) -> str:
    s = f"{x:,.0f}" if abs(x) >= 100 else f"{x:.3g}"
    return s.replace(",", " ")


def _short(text: str, n: int = 26) -> str:
    return text if len(text) <= n else text[: n - 1] + "…"


def _comp_sub(c: dict) -> str:
    parts = []
    if c["model"] == "exponential" and c.get("mtbf"):
        parts.append(f"MTBF {_fmt(c['mtbf'])} h")
    elif c["model"] == "weibull" and c.get("beta") and c.get("eta"):
        parts.append(f"Weibull β={c['beta']:.2f} η={_fmt(c['eta'])}")
    if c.get("repairable", True) and c.get("mttr"):
        parts.append(f"MTTR {_fmt(c['mttr'])} h")
    elif not c.get("repairable", True):
        parts.append("non réparable")
    return " · ".join(parts)


def _pct(r) -> str:
    """Fiabilité en % pour l'affichage ; « n/a » si le bloc n'est pas calculable."""
    return "n/a" if r is None or r != r else f"{100 * r:.1f} %"


def reliabilities(root: dict, t: float) -> dict:
    """R(t) de CHAQUE bloc de l'arbre (composants, groupes, système) → {id: R ou None}."""
    out = {}
    for n, _, _ in iter_nodes(root):
        try:
            out[n["id"]] = float(node_reliability(n, np.array([t]))[0])
        except Exception:                      # groupe vide, paramètre manquant… : pas de valeur trompeuse
            out[n["id"]] = None
    return out


KIND_SHORT = {"series": "Série", "parallel": "Parallèle", "kofn": "k parmi n", "standby": "Secours"}


def _group_title(n: dict, rel=None, t=None) -> str:
    # La fiabilité vient en premier : si le titre est tronqué, c'est le détail technique qui disparaît.
    base = f"{n['name']}  ·  R = {_pct(rel)}  ·  {KIND_SHORT[n['type']]}" if t is not None \
        else f"{n['name']} — {KIND_LABELS[n['type']]}"
    if n["type"] == "kofn":
        base += f" ({n.get('k', 1)}/{len(n['children'])})"
    if n["type"] == "standby":
        base += f" · couverture {100 * float(n.get('coverage', 1)):.0f} %"
        if float(n.get("switch_time") or 0) > 0:
            base += f" · Ts {_fmt(float(n['switch_time']))} h"
    if n["type"] in ("parallel", "kofn"):
        if float(n.get("beta_ccf") or 0) > 0:
            base += f" · cause commune β={float(n['beta_ccf']):.2f}"
        if float(n.get("load_gamma") or 0) > 0:
            base += f" · partage de charge γ={float(n['load_gamma']):.2f}"
    return base


def measure(node: dict) -> tuple[float, float]:
    if not is_group(node):
        return CW, CH
    ch = node["children"]
    if not ch:
        return CW + 2 * FP, CH + HEAD + FP
    sizes = [measure(c) for c in ch]
    if node["type"] == "series":
        iw = sum(w for w, _ in sizes) + GAP * (len(sizes) - 1)
        ih = max(h for _, h in sizes)
    else:
        iw = max(w for w, _ in sizes) + 2 * PAD
        ih = sum(h for _, h in sizes) + VGAP * (len(sizes) - 1)
    return iw + 2 * FP, ih + HEAD + FP


def _line(prims, x0, y0, x1, y1):
    if abs(x0 - x1) > 1e-9 or abs(y0 - y1) > 1e-9:
        prims.append({"kind": "line", "x0": x0, "y0": y0, "x1": x1, "y1": y1})


def _draw(node: dict, x: float, y: float, prims: list, role: str = "", ctx: dict | None = None) -> tuple[tuple, tuple]:
    """Dessine `node` dans la boîte de coin haut-gauche (x, y). Retourne (point d'entrée, point de sortie)."""
    w, h = measure(node)
    if not is_group(node):
        style = "standby" if role == "standby" else "component"
        sub = _comp_sub(node)
        if role in ("principal", "standby"):
            sub = (("Principal" if role == "principal" else "Secours") + (" · " + sub if sub else ""))
        prims.append({"kind": "rect", "x": x, "y": y, "w": w, "h": h, "label": _short(node["name"]),
                      "sub": _short(sub, 34), "style": style,
                      "rel": (f"R({ctx['t']:g} h) = {_pct(ctx['R'].get(node['id']))}" if ctx else "")})
        return (x, y + h / 2), (x + w, y + h / 2)

    prims.append({"kind": "rect", "x": x, "y": y, "w": w, "h": h, "label": "", "sub": "", "style": "group"})
    prims.append({"kind": "text", "x": x + 0.2, "y": y + 0.32, "text": _short(_group_title(node, ctx["R"].get(node["id"]) if ctx else None, ctx["t"] if ctx else None), 95),
                  "size": 9, "anchor": "start"})
    ix, iy = x + FP, y + HEAD
    iw, ih = w - 2 * FP, h - HEAD - FP
    ymid = iy + ih / 2
    ch = node["children"]
    if not ch:
        prims.append({"kind": "text", "x": x + w / 2, "y": ymid, "text": "(groupe vide)", "size": 9, "anchor": "middle"})
        return (x, ymid), (x + w, ymid)

    if node["type"] == "series":
        cx, prev_out = ix, None
        first_in = last_out = None
        for c in ch:
            cw, chh = measure(c)
            pin, pout = _draw(c, cx, iy + (ih - chh) / 2, prims, "", ctx)
            if prev_out is not None:
                _line(prims, prev_out[0], prev_out[1], pin[0], pin[1])
            else:
                first_in = pin
            prev_out, last_out = pout, pout
            cx += cw + GAP
        _line(prims, x, first_in[1], first_in[0], first_in[1])
        _line(prims, last_out[0], last_out[1], x + w, last_out[1])
        return (x, first_in[1]), (x + w, last_out[1])

    # groupes en parallèle (parallel, kofn, standby)
    maxw = max(measure(c)[0] for c in ch)
    bus_l, bus_r = ix + PAD / 2, ix + iw - PAD / 2
    cy = iy
    ys = []
    for i, c in enumerate(ch):
        cw, chh = measure(c)
        r = ""
        if node["type"] == "standby":
            r = "principal" if i == 0 else "standby"
        pin, pout = _draw(c, ix + PAD + (maxw - cw) / 2, cy, prims, r, ctx)
        _line(prims, bus_l, pin[1], pin[0], pin[1])
        _line(prims, pout[0], pout[1], bus_r, pout[1])
        ys.append(pin[1])
        cy += chh + VGAP
    _line(prims, bus_l, min(ys), bus_l, max(ys))
    _line(prims, bus_r, min(ys), bus_r, max(ys))
    ym = (min(ys) + max(ys)) / 2
    _line(prims, x, ym, bus_l, ym)
    _line(prims, bus_r, ym, x + w, ym)
    if node["type"] == "kofn":
        prims.append({"kind": "badge", "x": bus_r - 0.1, "y": ym, "text": f"≥ {node.get('k', 1)}/{len(ch)}"})
    if node["type"] == "standby":
        prims.append({"kind": "badge", "x": bus_l + 0.1, "y": ym, "text": "SW"})
    return (x, ym), (x + w, ym)


def layout(root: dict, t_mission: float | None = None) -> dict:
    """Primitives du schéma + dimensions : {"prims": [...], "width": w, "height": h}.

    Si `t_mission` est donné, chaque composant, chaque groupe et le système affichent leur R(t_mission).
    """
    prims: list[dict] = []
    w, h = measure(root)
    ox = IO
    ctx = {"t": t_mission, "R": reliabilities(root, t_mission)} if t_mission else None
    pin, pout = _draw(root, ox, 0.2, prims, "", ctx)
    _line(prims, 0.35, pin[1], pin[0], pin[1])
    _line(prims, pout[0], pout[1], ox + w + IO - 0.35, pout[1])
    prims.append({"kind": "io", "x": 0.35, "y": pin[1], "text": "E"})
    prims.append({"kind": "io", "x": ox + w + IO - 0.35, "y": pout[1], "text": "S"})
    return {"prims": prims, "width": w + 2 * IO, "height": h + 0.4}


# ----------------------------------------------------------------------------
# Rendu Matplotlib (PDF / Excel)
# ----------------------------------------------------------------------------
def to_matplotlib(root: dict, title: str = "", t_mission: float | None = None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle

    lay = layout(root, t_mission)
    s = 0.47
    fig, ax = plt.subplots(figsize=(max(4, lay["width"] * s), max(2.2, lay["height"] * s)))
    for p in lay["prims"]:
        k = p["kind"]
        if k == "rect":
            if p["style"] == "group":
                ax.add_patch(Rectangle((p["x"], p["y"]), p["w"], p["h"], fill=False, ec=_PAL["group"], ls="--", lw=1.0))
            else:
                fill, line = _PAL["stby"] if p["style"] == "standby" else _PAL["comp"]
                ax.add_patch(Rectangle((p["x"], p["y"]), p["w"], p["h"], fc=fill, ec=line, lw=1.2,
                                       ls=":" if p["style"] == "standby" else "-", zorder=3))
                has_rel = bool(p.get("rel"))
                ax.text(p["x"] + p["w"] / 2, p["y"] + p["h"] * (0.24 if has_rel else 0.38), p["label"], ha="center",
                        va="center", fontsize=8.5, fontweight="bold", color=_PAL["txt"], zorder=4)
                if p["sub"]:
                    ax.text(p["x"] + p["w"] / 2, p["y"] + p["h"] * (0.54 if has_rel else 0.72), p["sub"].replace(" · ", "\n"), ha="center",
                            va="center", fontsize=6.4, linespacing=1.15, color=_PAL["sub"], zorder=4)
                if has_rel:
                    ax.text(p["x"] + p["w"] / 2, p["y"] + p["h"] * 0.82, p["rel"], ha="center", va="center",
                            fontsize=8, fontweight="bold", color=_PAL["rel"], zorder=4)
        elif k == "line":
            ax.plot([p["x0"], p["x1"]], [p["y0"], p["y1"]], color=_PAL["line"], lw=1.2, zorder=1)
        elif k == "text":
            ax.text(p["x"], p["y"], p["text"], ha="left", va="center", fontsize=7.5, color=_PAL["sub"])
        elif k == "badge":
            ax.text(p["x"], p["y"], p["text"], ha="center", va="center", fontsize=7.5, fontweight="bold", color=_PAL["txt"],
                    bbox=dict(boxstyle="round,pad=0.2", fc=_PAL["badge_fc"], ec=_PAL["badge_ec"], lw=0.8), zorder=5)
        elif k == "io":
            ax.text(p["x"], p["y"], p["text"], ha="center", va="center", fontsize=8, color=_PAL["io_txt"],
                    fontweight="bold", bbox=dict(boxstyle="round,pad=0.25", fc=_PAL["io_fc"], ec="none"), zorder=5)
    ax.set_xlim(0, lay["width"])
    ax.set_ylim(lay["height"], 0)
    ax.set_aspect("equal")
    ax.axis("off")
    if title:
        ax.set_title(title, fontsize=10.5, color=_PAL["txt"])
    fig.tight_layout()
    return fig

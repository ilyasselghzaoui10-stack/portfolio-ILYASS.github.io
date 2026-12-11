"""Architecture hiérarchique d'un système (diagramme de blocs de fiabilité).

Un système est un ARBRE de blocs (dictionnaires, donc sauvegardables en JSON) :

    bloc "component" : un composant (loi exponentielle ou Weibull, MTTR, réparable ou non)
    bloc "series"    : tous les enfants doivent fonctionner
    bloc "parallel"  : au moins 1 enfant doit fonctionner (redondance active)
    bloc "kofn"      : au moins k enfants sur n doivent fonctionner (redondance active)
    bloc "standby"   : redondance passive : enfant n°1 = principal, suivants = secours (Markov)

Un groupe peut contenir des composants ET d'autres groupes, sans limite de profondeur.
Le temps est en heures ; les taux en pannes/heure.
"""

from __future__ import annotations

import copy
import uuid

import numpy as np

from systeme import lois as rel
from systeme import redundancy as red
from systeme import series_parallel as sp
from systeme.lois import trapezoid

HOURS_PER_YEAR = 8760

GROUP_KINDS = ("series", "parallel", "kofn", "standby")
KIND_LABELS = {"component": "Composant", "series": "Série", "parallel": "Parallèle (actif)",
               "kofn": "k parmi n (actif)", "standby": "Redondance passive (standby)"}


def _uid() -> str:
    return uuid.uuid4().hex[:8]


# ----------------------------------------------------------------------------
# Création de blocs
# ----------------------------------------------------------------------------
def new_component(name: str, *, model: str = "exponential", mtbf: float | None = None,
                  lam: float | None = None, beta: float | None = None, eta: float | None = None,
                  mttr: float | None = None, repairable: bool = True, lam_standby: float = 0.0,
                  comp_type: str = "", ref: str = "") -> dict:
    """Crée un composant. En exponentiel, donner `mtbf` OU `lam` (λ = 1/MTBF)."""
    if model not in ("exponential", "weibull"):
        raise ValueError("model doit valoir 'exponential' ou 'weibull'.")
    if model == "exponential":
        if lam is None and mtbf:
            lam = 1.0 / mtbf
        if lam is not None and lam > 0 and not mtbf:
            mtbf = 1.0 / lam
    return {"id": _uid(), "type": "component", "name": name, "model": model, "lam": lam, "mtbf": mtbf,
            "beta": beta, "eta": eta, "mttr": mttr, "repairable": repairable,
            "lam_standby": lam_standby or 0.0, "comp_type": comp_type, "ref": ref}


def new_group(kind: str, name: str, children: list | None = None, *, k: int = 1,
              coverage: float = 1.0, switch_time: float = 0.0, restart_time: float = 1.0,
              beta_ccf: float = 0.0, load_gamma: float = 0.0) -> dict:
    if kind not in GROUP_KINDS:
        raise ValueError(f"Type de groupe inconnu : {kind}")
    return {"id": _uid(), "type": kind, "name": name, "children": list(children or []), "k": k,
            "coverage": coverage, "switch_time": switch_time, "restart_time": restart_time,
            "beta_ccf": beta_ccf, "load_gamma": load_gamma}


def is_group(node: dict) -> bool:
    return node["type"] in GROUP_KINDS


# ----------------------------------------------------------------------------
# Manipulation de l'arbre
# ----------------------------------------------------------------------------
def iter_nodes(node: dict, depth: int = 0, path: str = ""):
    """Parcours en profondeur : rend (nœud, profondeur, chemin lisible)."""
    here = f"{path} › {node['name']}" if path else node["name"]
    yield node, depth, here
    for ch in node.get("children", []):
        yield from iter_nodes(ch, depth + 1, here)


def find_node(root: dict, node_id: str) -> dict | None:
    for n, _, _ in iter_nodes(root):
        if n["id"] == node_id:
            return n
    return None


def find_parent(root: dict, node_id: str) -> dict | None:
    for n, _, _ in iter_nodes(root):
        if any(ch["id"] == node_id for ch in n.get("children", [])):
            return n
    return None


def add_child(root: dict, parent_id: str, child: dict) -> None:
    parent = find_node(root, parent_id)
    if parent is None or not is_group(parent):
        raise ValueError("Le parent doit être un groupe existant.")
    parent["children"].append(child)


def remove_node(root: dict, node_id: str) -> None:
    if root["id"] == node_id:
        raise ValueError("Impossible de supprimer la racine du système.")
    parent = find_parent(root, node_id)
    if parent is None:
        raise ValueError("Nœud introuvable.")
    parent["children"] = [c for c in parent["children"] if c["id"] != node_id]


def move_node(root: dict, node_id: str, delta: int) -> None:
    """Déplace un bloc de `delta` positions parmi ses frères (-1 = vers le haut)."""
    parent = find_parent(root, node_id)
    if parent is None:
        return
    ch = parent["children"]
    i = next(i for i, c in enumerate(ch) if c["id"] == node_id)
    j = i + delta
    if 0 <= j < len(ch):
        ch[i], ch[j] = ch[j], ch[i]


def reassign_ids(node: dict) -> dict:
    node["id"] = _uid()
    for ch in node.get("children", []):
        reassign_ids(ch)
    return node


def duplicate_node(root: dict, node_id: str) -> dict:
    parent = find_parent(root, node_id)
    node = find_node(root, node_id)
    if parent is None or node is None:
        raise ValueError("Impossible de dupliquer la racine.")
    cp = reassign_ids(copy.deepcopy(node))
    cp["name"] = node["name"] + " (copie)"
    parent["children"].append(cp)
    return cp


def count_components(root: dict) -> int:
    return sum(1 for n, _, _ in iter_nodes(root) if n["type"] == "component")


# ----------------------------------------------------------------------------
# Paramètres d'un composant
# ----------------------------------------------------------------------------
def comp_lambda(c: dict) -> float:
    if c["model"] != "exponential":
        raise red.ModelError(f"« {c['name']} » n'est pas exponentiel.")
    lam = c.get("lam")
    if lam is None and c.get("mtbf"):
        lam = 1.0 / c["mtbf"]
    if lam is None or lam <= 0:
        raise red.ModelError(f"« {c['name']} » : MTBF/λ manquant ou invalide.")
    return float(lam)


def comp_mean(c: dict) -> float:
    """MTBF (réparable) ou MTTF (non réparable)."""
    if c["model"] == "exponential":
        return 1.0 / comp_lambda(c)
    if not (c.get("beta") and c.get("eta") and c["beta"] > 0 and c["eta"] > 0):
        raise red.ModelError(f"« {c['name']} » : β et η requis (Weibull).")
    return rel.weibull_mean(c["beta"], c["eta"])


def comp_reliability(c: dict, t):
    if c["model"] == "exponential":
        return rel.exp_reliability(t, comp_lambda(c))
    comp_mean(c)  # valide
    return rel.weibull_reliability(t, c["beta"], c["eta"])


def comp_availability(c: dict) -> float | None:
    """Disponibilité stationnaire MTBF/(MTBF+MTTR) ; None si non définie (non réparable, MTTR inconnu)."""
    if not c.get("repairable", True):
        return None
    mttr = c.get("mttr")
    if mttr is None or mttr < 0:
        return None
    mean = comp_mean(c)
    return mean / (mean + mttr)


# ----------------------------------------------------------------------------
# Évaluation récursive
# ----------------------------------------------------------------------------
def _standby_spec(node: dict) -> red.StandbySpec:
    units = []
    for ch in node["children"]:
        if ch["type"] != "component":
            raise red.ModelError("Dans un standby, les enfants doivent être des composants "
                                 f"(« {ch['name']} » est un groupe).")
        if ch["model"] != "exponential":
            raise red.ModelError(f"Standby : « {ch['name']} » doit être exponentiel (modèle de Markov).")
        mttr = ch.get("mttr") if ch.get("repairable", True) else None
        units.append(red.StandbyUnit(comp_lambda(ch), float(ch.get("lam_standby") or 0.0),
                                     mttr if mttr and mttr > 0 else None, ch["name"]))
    return red.StandbySpec(units, float(node.get("coverage", 1.0)), float(node.get("switch_time", 0.0)),
                           float(node.get("restart_time", 1.0)))


def _children_exponential_lams(node: dict) -> list[float]:
    lams = []
    for ch in node["children"]:
        if ch["type"] != "component" or ch["model"] != "exponential":
            raise red.ModelError("Cause commune / partage de charge : les enfants doivent être des "
                                 "composants exponentiels.")
        lams.append(comp_lambda(ch))
    return lams


def node_reliability(node: dict, t):
    t = np.atleast_1d(np.asarray(t, dtype=float))
    kind = node["type"]
    if kind == "component":
        return np.asarray(comp_reliability(node, t), dtype=float)
    ch = node["children"]
    if not ch:
        raise red.ModelError(f"Le groupe « {node['name']} » est vide.")
    if kind == "standby":
        return np.asarray(red.standby_reliability(_standby_spec(node), t), dtype=float)
    if kind == "series":
        return sp.series([node_reliability(c, t) for c in ch])
    n = len(ch)
    k = 1 if kind == "parallel" else int(node.get("k", 1))
    if not 1 <= k <= n:
        raise red.ModelError(f"« {node['name']} » : k={k} invalide pour {n} enfant(s).")
    beta = float(node.get("beta_ccf") or 0.0)
    gamma = float(node.get("load_gamma") or 0.0)
    if beta > 0 and gamma > 0:
        raise red.ModelError("Cause commune et partage de charge ne sont pas combinables ici.")
    if beta > 0:
        return red.active_ccf_reliability(_children_exponential_lams(node), k, t, beta)
    if gamma > 0:
        lams = _children_exponential_lams(node)
        if not np.allclose(lams, lams[0]):
            raise red.ModelError("Partage de charge : composants identiques exigés (même λ).")
        return red.load_sharing_reliability(n, k, lams[0], gamma, t)
    return sp.k_of_n([node_reliability(c, t) for c in ch], k)


def node_availability(node: dict) -> float | None:
    """Disponibilité stationnaire du bloc (None si non définie : composant non réparable ou MTTR manquant)."""
    kind = node["type"]
    if kind == "component":
        return comp_availability(node)
    ch = node["children"]
    if not ch:
        raise red.ModelError(f"Le groupe « {node['name']} » est vide.")
    if kind == "standby":
        try:
            return red.standby_availability(_standby_spec(node))
        except red.ModelError:
            return None
    avs = [node_availability(c) for c in ch]
    if any(a is None for a in avs):
        return None
    if kind == "series":
        return float(sp.series(avs)[0])
    k = 1 if kind == "parallel" else int(node.get("k", 1))
    return float(sp.k_of_n(avs, k)[0])


def node_mttf(node: dict, horizon: float | None = None) -> float:
    """Temps moyen avant la première panne du bloc : MTTF = ∫0^∞ R(t) dt (intégration numérique)."""
    if node["type"] == "component":
        return comp_mean(node)
    if node["type"] == "standby":
        return red.standby_mttf(_standby_spec(node))
    horizon = horizon or suggest_horizon(node)
    t = np.linspace(0, horizon, 4001)
    return trapezoid(node_reliability(node, t), t)


def suggest_horizon(node: dict, level: float = 1e-3) -> float:
    """Horizon temporel assez long pour que R(t) tombe sous `level` (au plus 2^12 × la moyenne max)."""
    means = [comp_mean(n) for n, _, _ in iter_nodes(node) if n["type"] == "component"]
    if not means:
        raise red.ModelError("Le système ne contient aucun composant.")
    t = max(means) / 8.0
    for _ in range(18):
        if float(node_reliability(node, np.array([t]))[0]) < level:
            return t
        t *= 2.0
    return t


def validate_tree(root: dict) -> list[str]:
    """Liste d'erreurs de modélisation (vide = l'arbre est calculable)."""
    errs: list[str] = []
    n_comp = 0
    for n, _, path in iter_nodes(root):
        if n["type"] == "component":
            n_comp += 1
            try:
                comp_mean(n)
            except red.ModelError as e:
                errs.append(str(e))
            if n.get("repairable", True) and n.get("mttr") is not None and n["mttr"] < 0:
                errs.append(f"« {n['name']} » : MTTR négatif.")
        else:
            ch = n["children"]
            if not ch:
                errs.append(f"Groupe « {n['name']} » vide.")
                continue
            if n["type"] == "kofn" and not 1 <= int(n.get("k", 1)) <= len(ch):
                errs.append(f"« {n['name']} » : k doit être entre 1 et {len(ch)}.")
            if n["type"] == "standby":
                if len(ch) < 2:
                    errs.append(f"Standby « {n['name']} » : il faut un principal et au moins un secours.")
                try:
                    _standby_spec(n).validate()
                except red.ModelError as e:
                    errs.append(f"Standby « {n['name']} » : {e}")
            if n["type"] in ("parallel", "kofn"):
                b, g = float(n.get("beta_ccf") or 0), float(n.get("load_gamma") or 0)
                if b > 0 or g > 0:
                    try:
                        _children_exponential_lams(n)
                    except red.ModelError as e:
                        errs.append(f"« {n['name']} » : {e}")
                if b > 0 and g > 0:
                    errs.append(f"« {n['name']} » : cause commune et partage de charge incompatibles.")
    if n_comp == 0:
        errs.append("Le système ne contient aucun composant.")
    return errs


def system_assumptions(root: dict) -> list[str]:
    """Hypothèses réellement mobilisées par l'architecture (affichées avec chaque résultat)."""
    a = ["Composants indépendants (pas de dépendance autre que celles modélisées explicitement).",
         "Fiabilité R(t) du système = probabilité de fonctionner SANS panne système de 0 à t "
         "(non réparé jusqu'à la première panne système).",
         "Disponibilité = valeur stationnaire (long terme), réparations indépendantes."]
    kinds = {n["type"] for n, _, _ in iter_nodes(root)}
    if "standby" in kinds:
        a.append("Standby : modèle de Markov (taux constants) ; commutation avec couverture c et durée Ts ; "
                 "redémarrage manuel après échec de bascule ; une bascule en cours ne compte pas comme "
                 "défaillance de fiabilité mais comme indisponibilité.")
    if any(n["type"] in ("parallel", "kofn") and float(n.get("beta_ccf") or 0) > 0 for n, _, _ in iter_nodes(root)):
        a.append("Cause commune : modèle β-factor (une fraction β du taux détruit tous les composants du groupe).")
    if any(n["type"] in ("parallel", "kofn") and float(n.get("load_gamma") or 0) > 0 for n, _, _ in iter_nodes(root)):
        a.append("Partage de charge : λ(j) = λ·(n/j)^γ quand j composants restent en marche ; "
                 "disponibilité calculée en approximation indépendante pour ce groupe.")
    if any(n["type"] == "component" and n["model"] == "weibull" for n, _, _ in iter_nodes(root)):
        a.append("Composants Weibull : disponibilité stationnaire = MTBF/(MTBF+MTTR) avec MTBF = η·Γ(1+1/β) "
                 "(processus de renouvellement alterné).")
    if any(n["type"] == "component" and not n.get("repairable", True) for n, _, _ in iter_nodes(root)):
        a.append("Composants non réparables : pas de disponibilité stationnaire (A(t) = R(t)).")
    return a


def evaluate_system(root: dict, t_mission: float, horizon: float | None = None, n_points: int = 200) -> dict:
    """Évalue tout le système : R(t_mission), A, MTTF, courbes, tableau par bloc."""
    errs = validate_tree(root)
    if errs:
        raise red.ModelError(" ; ".join(errs))
    if t_mission < 0:
        raise ValueError("Le temps de mission doit être positif.")
    horizon = horizon or max(suggest_horizon(root), t_mission * 1.2, 1.0)
    t = np.linspace(0, horizon, n_points + 1)
    R = node_reliability(root, t)
    r_m = float(node_reliability(root, np.array([t_mission]))[0])
    a = node_availability(root)
    mttf = node_mttf(root, horizon * 3 if root["type"] not in ("component", "standby") else None)
    rows = []
    for n, depth, path in iter_nodes(root):
        try:
            rn = float(node_reliability(n, np.array([t_mission]))[0])
        except red.ModelError:
            rn = float("nan")
        try:
            an = node_availability(n)
        except red.ModelError:
            an = None
        rows.append({"Bloc": "   " * depth + n["name"], "Type": KIND_LABELS[n["type"]],
                     f"R({t_mission:g} h)": rn, "Disponibilité": an if an is not None else np.nan,
                     "Chemin": path})
    note = None
    if a is None:
        note = ("Disponibilité non calculable : un composant est non réparable, son MTTR est manquant, "
                "ou un standby n'a pas de MTTR sur chaque composant.")
    return {"t": t, "R": R, "R_mission": r_m, "availability": a, "mttf": mttf, "table": rows,
            "assumptions": system_assumptions(root), "availability_note": note,
            "downtime_per_year_h": (1 - a) * HOURS_PER_YEAR if a is not None else None}


# ----------------------------------------------------------------------------
# Système d'exemple (démonstration)
# ----------------------------------------------------------------------------
def example_system() -> dict:
    """Station de pompage : alimentation + (2 pompes en standby) + (3 capteurs, 2 sur 3) + automate."""
    pompe1 = new_component("Pompe principale", mtbf=4000, mttr=8, comp_type="Pompe")
    pompe2 = new_component("Pompe de secours", mtbf=4000, mttr=8, comp_type="Pompe", lam_standby=1 / 40000)
    standby = new_group("standby", "Pompage (standby)", [pompe1, pompe2], coverage=0.98,
                        switch_time=0.1, restart_time=2.0)
    caps = [new_component(f"Capteur {i}", mtbf=20000, mttr=2, comp_type="Capteur") for i in (1, 2, 3)]
    vote = new_group("kofn", "Capteurs 2oo3", caps, k=2)
    alim = new_component("Alimentation", mtbf=50000, mttr=4, comp_type="Électrique")
    plc = new_component("Automate", model="weibull", beta=1.8, eta=60000, mttr=6, comp_type="Automate")
    return new_group("series", "Station de pompage", [alim, standby, vote, plc])

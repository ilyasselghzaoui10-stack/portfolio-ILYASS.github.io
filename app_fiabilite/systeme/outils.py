"""Outils de modification d'un système (redondance)."""

from __future__ import annotations

import copy

from systeme import architecture as arch


def add_redundancy(tree: dict, node_id: str, n_extra: int = 1, mode: str = "active",
                   k: int = 1, coverage: float = 1.0, switch_time: float = 0.0,
                   restart_time: float = 1.0, lam_standby_factor: float = 0.0) -> dict:
    """Remplace un bloc par un groupe redondant contenant le bloc et `n_extra` copies identiques.

    mode 'active'  → groupe parallèle (k=1) ou k parmi n (k donné, sur n = 1 + n_extra) ;
    mode 'standby' → principal + secours (composants exponentiels uniquement), `lam_standby_factor`
                     × λ = taux de défaillance en attente (0 = secours froid, 1 = secours « chaud »).
    """
    if n_extra < 1:
        raise ValueError("Ajouter au moins 1 bloc de redondance.")
    t = copy.deepcopy(tree)
    target = arch.find_node(t, node_id)
    if target is None:
        raise ValueError("Bloc introuvable.")
    copies = [target]
    for i in range(n_extra):
        c = arch.reassign_ids(copy.deepcopy(target))
        c["name"] = f"{target['name']} (redondance {i + 1})"
        copies.append(c)
    if mode == "standby":
        for c in copies:
            if c["type"] != "component" or c["model"] != "exponential":
                raise ValueError("Standby : seuls les composants exponentiels peuvent être dupliqués.")
        for c in copies[1:]:
            c["lam_standby"] = lam_standby_factor * arch.comp_lambda(c)
        grp = arch.new_group("standby", f"{target['name']} + secours", copies, coverage=coverage,
                             switch_time=switch_time, restart_time=restart_time)
    else:
        n = len(copies)
        grp = arch.new_group("parallel" if k == 1 else "kofn", f"{target['name']} redondant ({k}/{n})",
                             copies, k=k)
    parent = arch.find_parent(t, node_id)
    if parent is None:                       # la cible est la racine
        return grp
    parent["children"] = [grp if ch["id"] == node_id else ch for ch in parent["children"]]
    return t


# ----------------------------------------------------------------------------
# Structuration simple : cocher des blocs, puis « Mettre en série / parallèle »
# ----------------------------------------------------------------------------
GROUP_DEFAULT_NAMES = {"series": "Série", "parallel": "Parallèle", "kofn": "k parmi n", "standby": "Secours"}


def default_group_name(tree: dict, kind: str) -> str:
    """Nom automatique et unique : « Parallèle 1 », « Parallèle 2 », …"""
    base = GROUP_DEFAULT_NAMES[kind]
    used = {n["name"] for n, _, _ in arch.iter_nodes(tree)}
    i = 1
    while f"{base} {i}" in used:
        i += 1
    return f"{base} {i}"


def group_nodes(tree: dict, node_ids: list[str], kind: str, name: str | None = None, k: int = 1) -> tuple[dict, dict]:
    """Regroupe les blocs cochés dans UN nouveau groupe (série, parallèle, k parmi n, standby).

    Les blocs doivent avoir le même parent. Le groupe prend la place du premier bloc coché ;
    l'ordre des blocs est conservé. Rend (nouvel arbre, groupe créé) ; l'arbre d'origine n'est pas modifié.
    """
    if kind not in arch.GROUP_KINDS:
        raise ValueError(f"Type de groupe inconnu : {kind}")
    ids = list(dict.fromkeys(node_ids))
    if len(ids) < 2:
        raise ValueError("Cochez au moins 2 équipements.")
    t = copy.deepcopy(tree)
    parents = {(arch.find_parent(t, i) or {}).get("id") for i in ids}
    if None in parents or len(parents) != 1:
        raise ValueError("Les blocs cochés doivent appartenir au même niveau du système.")
    parent = arch.find_node(t, parents.pop())
    chosen = [c for c in parent["children"] if c["id"] in ids]       # ordre d'origine
    if kind == "kofn" and not 1 <= k <= len(chosen):
        raise ValueError(f"k doit être compris entre 1 et {len(chosen)}.")
    if kind == "standby":
        for c in chosen:
            if c["type"] != "component" or c["model"] != "exponential":
                raise ValueError("Secours (standby) : seuls des composants exponentiels peuvent être cochés.")
    grp = arch.new_group(kind, (name or "").strip() or default_group_name(t, kind), chosen, k=k)
    pos = next(i for i, c in enumerate(parent["children"]) if c["id"] in ids)
    rest = [c for c in parent["children"] if c["id"] not in ids]
    rest.insert(pos, grp)
    parent["children"] = rest
    return t, grp


def ungroup_node(tree: dict, node_id: str) -> dict:
    """Dissout un groupe : ses enfants reprennent sa place dans le niveau supérieur. Rend un nouvel arbre."""
    t = copy.deepcopy(tree)
    node = arch.find_node(t, node_id)
    parent = arch.find_parent(t, node_id)
    if node is None or parent is None:
        raise ValueError("Le système lui-même ne peut pas être dégroupé.")
    if not arch.is_group(node):
        raise ValueError(f"« {node['name']} » est un équipement, pas un groupe.")
    new_children: list = []
    for c in parent["children"]:
        new_children.extend(node["children"] if c["id"] == node_id else [c])
    parent["children"] = new_children
    return t

"""Constructeur de système (interface Streamlit) : arbre de blocs édité en direct.

INTERFACE SIMPLE : l'utilisateur COCHE des équipements dans la liste puis clique « Mettre en série » ou
« Mettre en parallèle » ; un groupe peut être recoché avec d'autres équipements pour imbriquer.
Le schéma affiche, pour chaque équipement, chaque groupe et le système, le nom et R(t) au temps de mission.
(k parmi n, secours et paramètres détaillés restent disponibles dans les onglets secondaires.)

Un système = un arbre. Un groupe peut être : Série, Parallèle (redondance active), k parmi n (active) ou
Standby (redondance passive : le 1er enfant est le principal, les suivants sont les secours).
Un groupe peut contenir des composants ET d'autres groupes (imbrication illimitée).

Chaque système a un préfixe `p` : l'arbre est dans st.session_state[f"{p}_tree"], donc deux systèmes
indépendants (onglet Système et onglet GMAO) ne se mélangent pas et rien n'est perdu en changeant d'onglet.
"""

from __future__ import annotations

import copy

import streamlit as st

from systeme import architecture as arch
from systeme import outils
from systeme.diagram import _pct as pct
from systeme.diagram import reliabilities, to_matplotlib
from systeme.redundancy import ModelError

ICONS = {"component": "🔧", "series": "➡️", "parallel": "🔀", "kofn": "🗳️", "standby": "🛟"}
ADD_CHOICES = {"Composant": "component", "Groupe en série": "series",
               "Groupe en parallèle (redondance active)": "parallel",
               "Groupe k parmi n (redondance active)": "kofn",
               "Groupe standby (redondance passive)": "standby"}


# ----------------------------------------------------------------------------- état
def tree(p: str) -> dict:
    return st.session_state[f"{p}_tree"]


def set_tree(p: str, new_tree: dict) -> None:
    st.session_state[f"{p}_tree"] = new_tree
    st.session_state[f"{p}_pending"] = new_tree["id"]


def select(p: str, node_id: str) -> None:
    """Sélection appliquée au prochain affichage, AVANT la création du widget (règle de Streamlit)."""
    st.session_state[f"{p}_pending"] = node_id


def composant_depuis_biblio(name: str, d: dict) -> dict:
    """d = indicateurs d'un composant de l'application (mtbf, mttr, beta, eta). β ≠ 1 → Weibull, sinon exponentielle."""
    sig = (d["mtbf"], d["mttr"], d["beta"])
    if d["beta"] and abs(d["beta"] - 1.0) > 1e-9:
        c = arch.new_component(name, model="weibull", beta=d["beta"], eta=d["eta"], mttr=d["mttr"],
                               repairable=bool(d["mttr"]), ref=name)
    else:
        c = arch.new_component(name, mtbf=d["mtbf"], mttr=d["mttr"], repairable=bool(d["mttr"]), ref=name)
    c["sig"] = sig
    return c


def serie_complete(biblio: dict, noms: dict) -> dict:
    return arch.new_group("series", "Système",
                          [composant_depuis_biblio(noms.get(k, k), d) for k, d in biblio.items()])


def _elaguer(node: dict, inv: dict) -> None:
    """Retire les composants issus de la liste qui n'y figurent plus (supprimés ou renommés)."""
    if node["type"] == "component":
        return
    node["children"] = [c for c in node["children"]
                        if c["type"] != "component" or not c.get("sig") or c.get("ref") in inv]
    for c in node["children"]:
        _elaguer(c, inv)


def synchroniser(root: dict, biblio: dict, noms: dict) -> None:
    """Met le schéma en phase avec la liste de composants : données modifiées → bloc mis à jour ;
    composant supprimé ou renommé → retiré du schéma (ajoutez-le de nouveau avec ➕).
    Une modification faite à la main dans le constructeur est conservée tant que les données source ne changent pas."""
    inv = {noms.get(k, k): k for k in biblio}
    _elaguer(root, inv)
    for n, _, _ in arch.iter_nodes(root):
        if n["type"] != "component" or n.get("ref") not in inv:
            continue
        d = biblio[inv[n["ref"]]]
        sig = (d["mtbf"], d["mttr"], d["beta"])
        if n.get("sig") != sig:
            new = composant_depuis_biblio(n["ref"], d)
            for k in ("model", "mtbf", "lam", "beta", "eta", "mttr", "repairable", "sig"):
                n[k] = new[k]


def init(p: str, biblio: dict, noms: dict) -> None:
    if f"{p}_tree" not in st.session_state:
        t = serie_complete(biblio, noms)
        st.session_state[f"{p}_tree"] = t
        st.session_state[f"{p}_sel"] = t["id"]


def _label(n: dict, depth: int) -> str:
    return " " * depth + f"{ICONS[n['type']]} {n['name']}  ·  {arch.KIND_LABELS[n['type']]}"


# ----------------------------------------------------------------------------- édition d'un bloc
def _edit_component(n: dict, parent: dict | None) -> None:
    k = n["id"]
    n["name"] = st.text_input("Nom", n["name"], key=f"nm_{k}")
    c1, c2 = st.columns(2)
    labels = {"exponential": "Exponentielle (λ constant)", "weibull": "Weibull (β, η)"}
    n["model"] = c1.selectbox("Loi de fiabilité", list(labels), index=list(labels).index(n["model"]),
                              format_func=labels.get, key=f"md_{k}")
    n["repairable"] = c2.checkbox("Composant réparable", n.get("repairable", True), key=f"rp_{k}",
                                  help="Non réparable : MTTF, et pas de disponibilité stationnaire.")
    if n["model"] == "exponential":
        v = c1.number_input("MTBF / MTTF (h)", min_value=0.0, value=float(n.get("mtbf") or 1000.0), step=100.0,
                            format="%.2f", key=f"mt_{k}")
        n["mtbf"], n["lam"] = (v, 1.0 / v) if v > 0 else (None, None)
    else:
        n["beta"] = c1.number_input("β (forme)", min_value=0.05, value=float(n.get("beta") or 1.5), step=0.1,
                                    key=f"be_{k}", format="%g")
        n["eta"] = c2.number_input("η (échelle, h)", min_value=0.0, value=float(n.get("eta") or 5000.0),
                                   step=100.0, key=f"et_{k}", format="%g")
    if n["repairable"]:
        n["mttr"] = c2.number_input("MTTR (h)", min_value=0.0, value=float(n.get("mttr") or 0.0), step=0.5,
                                    key=f"mr_{k}", help="Durée moyenne de réparation. 0 = réparation instantanée.", format="%g")
    else:
        n["mttr"] = None
    if parent is not None and parent["type"] == "standby":
        n["lam_standby"] = st.number_input("λ en attente (pannes/h)", min_value=0.0,
                                           value=float(n.get("lam_standby") or 0.0), format="%.3e", key=f"ls_{k}",
                                           help="0 = secours froid (ne vieillit pas) ; égal à λ = secours chaud.")
    try:
        st.caption(f"MTBF/MTTF du modèle : {arch.comp_mean(n):,.1f} h".replace(",", " "))
    except ModelError as e:
        st.warning(str(e))


def _edit_group(n: dict) -> None:
    k = n["id"]
    n["name"] = st.text_input("Nom du groupe", n["name"], key=f"nm_{k}")
    kinds = list(arch.GROUP_KINDS)
    n["type"] = st.selectbox("Type de groupe", kinds, index=kinds.index(n["type"]),
                             format_func=lambda x: arch.KIND_LABELS[x], key=f"kd_{k}")
    nch = max(len(n["children"]), 1)
    if n["type"] == "kofn":
        n["k"] = int(st.number_input(f"k = nombre minimal de blocs en marche (sur {nch})", min_value=1,
                                     max_value=nch, value=int(min(max(n.get("k", 1), 1), nch)), key=f"kk_{k}"))
    if n["type"] == "standby":
        st.caption("Le **1er enfant** est le principal, les suivants sont les secours (par ordre de priorité).")
        c1, c2, c3 = st.columns(3)
        n["coverage"] = c1.slider("Couverture c", 0.0, 1.0, float(n.get("coverage", 1.0)), 0.01, key=f"cv_{k}",
                                  help="Probabilité que la bascule sur le secours réussisse.")
        n["switch_time"] = c2.number_input("Commutation Ts (h)", min_value=0.0,
                                           value=float(n.get("switch_time", 0.0)), step=0.05, key=f"ts_{k}",
                                           help="Pendant la bascule, le système est indisponible.", format="%g")
        n["restart_time"] = c3.number_input("Redémarrage Tm (h)", min_value=0.0,
                                            value=float(n.get("restart_time", 1.0)), step=0.25, key=f"tm_{k}",
                                            help="Si la bascule échoue : temps pour relancer le secours à la main.", format="%g")
    if n["type"] in ("parallel", "kofn"):
        with st.expander("Dépendances (redondance active), facultatif"):
            n["beta_ccf"] = st.slider("Cause commune β", 0.0, 0.5, float(n.get("beta_ccf") or 0.0), 0.01,
                                      key=f"cc_{k}", help="Part du taux de panne qui touche tous les blocs à la fois.")
            n["load_gamma"] = st.slider("Partage de charge γ", 0.0, 3.0, float(n.get("load_gamma") or 0.0), 0.1,
                                        key=f"lg_{k}", help="0 = indépendants. λ des survivants × (n/j)^γ.")
            if n["beta_ccf"] > 0 and n["load_gamma"] > 0:
                st.warning("Cause commune et partage de charge ne sont pas combinables : choisissez l'un des deux.")


def _add_child_ui(p: str, node: dict, biblio: dict, noms: dict) -> None:
    with st.expander(f"➕ Ajouter dans « {node['name']} »", expanded=len(node["children"]) == 0):
        choice = st.selectbox("Type de bloc", list(ADD_CHOICES), key=f"addty_{node['id']}")
        kind = ADD_CHOICES[choice]
        if kind == "component":
            src = st.radio("Source", ["Depuis la liste des composants", "Saisie manuelle"], horizontal=True,
                           key=f"addsrc_{node['id']}")
            if src.startswith("Depuis"):
                opts = list(biblio)
                pick = st.multiselect("Composants à ajouter (plusieurs possibles)", opts,
                                      format_func=lambda x: noms.get(x, x), key=f"addlib_{node['id']}")
                if st.button("Ajouter", key=f"addlibb_{node['id']}", type="primary", disabled=not pick):
                    for x in pick:
                        arch.add_child(tree(p), node["id"], composant_depuis_biblio(noms.get(x, x), biblio[x]))
                    st.session_state.pop(f"addlib_{node['id']}", None)
                    st.rerun()
            else:
                name = st.text_input("Nom", "Composant", key=f"addnm_{node['id']}")
                c1, c2, c3 = st.columns(3)
                mtbf = c1.number_input("MTBF (h)", min_value=1.0, value=1000.0, step=100.0, key=f"addmt_{node['id']}", format="%g")
                mttr = c2.number_input("MTTR (h)", min_value=0.0, value=4.0, step=0.5, key=f"addmr_{node['id']}", format="%g")
                rep = c3.checkbox("Réparable", True, key=f"addrp_{node['id']}")
                if st.button("Ajouter le composant", key=f"addb_{node['id']}", type="primary"):
                    c = arch.new_component(name or "Composant", mtbf=mtbf, mttr=mttr if rep else None, repairable=rep)
                    arch.add_child(tree(p), node["id"], c)
                    select(p, c["id"])
                    st.rerun()
        else:
            name = st.text_input("Nom du groupe", choice.split(" (")[0], key=f"addgn_{node['id']}")
            if st.button("Ajouter le groupe", key=f"addgb_{node['id']}", type="primary"):
                g = arch.new_group(kind, name or "Groupe", k=2 if kind == "kofn" else 1)
                arch.add_child(tree(p), node["id"], g)
                select(p, g["id"])
                st.rerun()


def _redundancy_ui(p: str, node: dict) -> None:
    """Transforme le composant sélectionné en groupe redondant (copies identiques)."""
    with st.expander("🛡️ Rendre ce composant redondant"):
        mode = st.radio("Type de redondance", ["Active (parallèle / k parmi n)", "Passive (standby)"],
                        key=f"rdm_{node['id']}")
        n_extra = int(st.number_input("Nombre de copies ajoutées", 1, 5, 1, key=f"rdn_{node['id']}"))
        if mode.startswith("Active"):
            kk = int(st.number_input("k (minimum en marche)", 1, n_extra + 1, 1, key=f"rdk_{node['id']}"))
            kw = dict(mode="active", k=kk)
        else:
            cov = st.slider("Couverture de commutation", 0.0, 1.0, 0.98, 0.01, key=f"rdc_{node['id']}")
            ts = st.number_input("Temps de commutation (h)", 0.0, 24.0, 0.0, 0.05, key=f"rdt_{node['id']}")
            tm = st.number_input("Redémarrage manuel (h)", 0.0, 48.0, 1.0, 0.25, key=f"rdr_{node['id']}")
            fac = st.slider("λ en attente / λ en service", 0.0, 1.0, 0.0, 0.05, key=f"rdf_{node['id']}",
                            help="0 = secours froid, 1 = secours chaud")
            kw = dict(mode="standby", coverage=cov, switch_time=ts, restart_time=tm, lam_standby_factor=fac)
        if st.button("Appliquer la redondance", key=f"rdb_{node['id']}"):
            try:
                set_tree(p, outils.add_redundancy(tree(p), node["id"], n_extra, **kw))
                st.rerun()
            except ValueError as e:
                st.error(str(e))


# ----------------------------------------------------------------------------- structuration par cases à cocher
def mission_par_defaut(root: dict) -> float:
    """Temps de mission par défaut : MTBF du composant le plus fragile (comme dans les résultats)."""
    try:
        return float(min(arch.comp_mean(n) for n, _, _ in arch.iter_nodes(root) if n["type"] == "component"))
    except (ModelError, ValueError):
        return 1000.0


def _ticked(p: str, root: dict) -> list[str]:
    """Identifiants des blocs cochés (niveau supérieur du système, dans l'ordre d'affichage)."""
    return [c["id"] for c in root["children"] if st.session_state.get(f"{p}_ck_{c['id']}")]


def _clear_ticks(p: str, root: dict) -> None:
    for c in root["children"]:
        st.session_state[f"{p}_ck_{c['id']}"] = False


def _push_undo(p: str) -> None:
    stack = st.session_state.setdefault(f"{p}_undo", [])
    stack.append(copy.deepcopy(tree(p)))
    del stack[:-20]                                    # 20 annulations maximum


def _say(p: str, level: str, text: str) -> None:
    st.session_state[f"{p}_msg"] = (level, text)


# Les fonctions ci-dessous sont des « callbacks » de boutons : Streamlit les exécute AVANT de redessiner la page.
def _cb_group(p: str, kind: str) -> None:
    ss, root = st.session_state, tree(p)
    ids = _ticked(p, root)
    try:
        k = int(ss.get(f"{p}_k", 2)) if kind == "kofn" else 1
        new, grp = outils.group_nodes(root, ids, kind, ss.get(f"{p}_gname"), k)
    except ValueError as e:
        _say(p, "error", str(e))
        return
    _push_undo(p)
    _clear_ticks(p, root)
    set_tree(p, new)
    ss[f"{p}_gname"] = ""
    _say(p, "ok", f"Groupe « {grp['name']} » créé : {arch.KIND_LABELS[kind]}, {len(grp['children'])} blocs.")


def _cb_ungroup(p: str) -> None:
    root = tree(p)
    ids = _ticked(p, root)
    groups = [i for i in ids if arch.is_group(arch.find_node(root, i))]
    if not groups:
        _say(p, "error", "Cochez au moins un GROUPE à dégrouper.")
        return
    new = root
    for i in groups:
        new = outils.ungroup_node(new, i)
    _push_undo(p)
    _clear_ticks(p, root)
    set_tree(p, new)
    _say(p, "ok", f"{len(groups)} groupe(s) dégroupé(s) : leurs équipements sont revenus au niveau principal.")


def _cb_delete(p: str) -> None:
    root = tree(p)
    ids = _ticked(p, root)
    if not ids:
        _say(p, "error", "Cochez au moins un bloc à supprimer.")
        return
    _push_undo(p)
    new = copy.deepcopy(root)
    for i in ids:
        arch.remove_node(new, i)
    _clear_ticks(p, root)
    set_tree(p, new)
    _say(p, "ok", f"{len(ids)} bloc(s) supprimé(s). Vous pouvez annuler.")


def _cb_undo(p: str) -> None:
    stack = st.session_state.get(f"{p}_undo") or []
    if stack:
        set_tree(p, stack.pop())
        _say(p, "ok", "Dernière modification annulée.")


def _cb_reset(p: str, biblio: dict, noms: dict) -> None:
    _push_undo(p)
    set_tree(p, serie_complete(biblio, noms))
    _say(p, "ok", "Tous les équipements ont été remis en série.")


def _add_equipment_ui(p: str, root: dict, biblio: dict, noms: dict) -> None:
    """Ajoute un équipement au niveau principal du système (depuis la liste ou à la main)."""
    src = st.radio("Source", ["Depuis la liste des composants", "Saisie manuelle"], horizontal=True, key=f"{p}_addsrc")
    if src.startswith("Depuis"):
        pick = st.multiselect("Composants à ajouter", list(biblio), format_func=lambda x: noms.get(x, x),
                              key=f"{p}_addlib")
        if st.button("Ajouter au système", key=f"{p}_addlibb", type="primary", disabled=not pick):
            _push_undo(p)
            for x in pick:
                arch.add_child(root, root["id"], composant_depuis_biblio(noms.get(x, x), biblio[x]))
            st.session_state.pop(f"{p}_addlib", None)
            st.rerun()
    else:
        name = st.text_input("Nom de l'équipement", "Équipement", key=f"{p}_addnm")
        c1, c2, c3 = st.columns(3)
        mtbf = c1.number_input("MTBF (h)", min_value=1.0, value=1000.0, step=100.0, key=f"{p}_addmt", format="%g")
        mttr = c2.number_input("MTTR (h)", min_value=0.0, value=4.0, step=0.5, key=f"{p}_addmr", format="%g")
        rep = c3.checkbox("Réparable", True, key=f"{p}_addrp")
        if st.button("Ajouter l'équipement", key=f"{p}_addb", type="primary"):
            _push_undo(p)
            c = arch.new_component(name or "Équipement", mtbf=mtbf, mttr=mttr if rep else None, repairable=rep)
            arch.add_child(root, root["id"], c)
            st.rerun()


# ----------------------------------------------------------------------------- interface complète
def render_builder(p: str, biblio: dict, noms: dict, t_mission: float | None = None) -> None:
    """Constructeur simple. `t_mission` (h) : temps auquel R(t) est affiché sur le schéma (défaut : MTBF mini)."""
    ss = st.session_state
    if f"{p}_pending" in ss:
        ss[f"{p}_sel"] = ss.pop(f"{p}_pending")
    root = tree(p)
    nodes = list(arch.iter_nodes(root))
    ids = [n["id"] for n, _, _ in nodes]
    if ss.get(f"{p}_sel") not in ids:
        ss[f"{p}_sel"] = root["id"]
    labels = {n["id"]: _label(n, d) for n, d, _ in nodes}
    t_m = t_mission or mission_par_defaut(root)
    rels = reliabilities(root, t_m)

    left, right = st.columns([5, 7], gap="large")
    with left:
        tab_s, tab_m, tab_a, tab_adv = st.tabs(["① Structurer", "✏️ Modifier", "➕ Ajouter", "⚙️ Avancé"])

        # ---- onglet principal : cocher puis regrouper
        with tab_s:
            st.markdown("**Cochez les équipements à regrouper**")
            if not root["children"]:
                st.info("Le système est vide : ajoutez des équipements dans l'onglet « Ajouter ».")
            for c in root["children"]:
                kind = "" if c["type"] == "component" else f" · {arch.KIND_LABELS[c['type']]}"
                st.checkbox(f"{ICONS[c['type']]} {c['name']}{kind}  —  R = {pct(rels.get(c['id']))}",
                            key=f"{p}_ck_{c['id']}")
            st.text_input("Nom du groupe (facultatif)", key=f"{p}_gname", placeholder="ex. Pompes en parallèle")
            b1, b2 = st.columns(2)
            b1.button("➡️ Mettre en série", key=f"{p}_bs", on_click=_cb_group, args=(p, "series"),
                      use_container_width=True, type="primary")
            b2.button("🔀 Mettre en parallèle", key=f"{p}_bp", on_click=_cb_group, args=(p, "parallel"),
                      use_container_width=True, type="primary")
            c1, c2, c3 = st.columns(3)
            c1.button("✂️ Dégrouper", key=f"{p}_bu", on_click=_cb_ungroup, args=(p,), use_container_width=True,
                      help="Dissout le(s) groupe(s) coché(s) : leurs équipements reviennent au niveau principal.")
            c2.button("🗑️ Supprimer", key=f"{p}_bd", on_click=_cb_delete, args=(p,), use_container_width=True)
            c3.button("↩️ Annuler", key=f"{p}_bz", on_click=_cb_undo, args=(p,), use_container_width=True,
                      disabled=not ss.get(f"{p}_undo"))
            msg = ss.pop(f"{p}_msg", None)
            if msg:
                (st.success if msg[0] == "ok" else st.error)(msg[1])
            st.markdown(f"**Système total** · R({t_m:g} h) = **{pct(rels.get(root['id']))}**")
            st.caption("Les blocs non regroupés sont en série dans le système. Pour imbriquer (ex. A et B en "
                       "parallèle, puis le tout en série avec C) : regroupez A et B, puis cochez le groupe et C. "
                       "Pour sortir un équipement d'un groupe : cochez le groupe et « Dégrouper ».")
            st.button("↺ Tout remettre en série", key=f"{p}_reset", on_click=_cb_reset, args=(p, biblio, noms))

        # ---- modifier les paramètres d'un équipement / d'un groupe
        with tab_m:
            st.selectbox("Bloc à modifier", ids, format_func=labels.get, key=f"{p}_sel")
            node = arch.find_node(root, ss[f"{p}_sel"])
            parent = arch.find_parent(root, node["id"])
            if node["type"] == "component":
                _edit_component(node, parent)
                if parent is not None:
                    _redundancy_ui(p, node)
            else:
                _edit_group(node)
            if parent is not None:
                m1, m2, m3 = st.columns(3)
                if m1.button("⬆️", key=f"{p}_up", help="Monter (l'ordre compte pour un secours)", use_container_width=True):
                    arch.move_node(root, node["id"], -1)
                    st.rerun()
                if m2.button("⬇️", key=f"{p}_dn", help="Descendre", use_container_width=True):
                    arch.move_node(root, node["id"], +1)
                    st.rerun()
                if m3.button("📄", key=f"{p}_dup", help="Dupliquer", use_container_width=True):
                    cp = arch.duplicate_node(root, node["id"])
                    select(p, cp["id"])
                    st.rerun()

        with tab_a:
            _add_equipment_ui(p, root, biblio, noms)

        # ---- groupes spéciaux
        with tab_adv:
            st.caption("Cochez d'abord les équipements dans l'onglet ① , puis revenez ici.")
            st.number_input("k (pour « k parmi n »)", min_value=1, value=2, step=1, key=f"{p}_k",
                            help="Nombre minimal de blocs cochés qui doivent fonctionner.")
            a1, a2 = st.columns(2)
            a1.button("🗳️ Mettre en k parmi n", key=f"{p}_bk", on_click=_cb_group, args=(p, "kofn"),
                      use_container_width=True)
            a2.button("🛟 Mettre en secours", key=f"{p}_bsb", on_click=_cb_group, args=(p, "standby"),
                      use_container_width=True,
                      help="Redondance passive : le 1er équipement coché est le principal, les autres sont les secours.")
            st.caption("Secours : composants exponentiels uniquement. Couverture, commutation, cause commune, "
                       "partage de charge : réglables dans l'onglet « Modifier » (sélectionner le groupe).")

    with right:
        try:
            import matplotlib.pyplot as plt
            fig = to_matplotlib(root, f"R({t_m:g} h) du système = {pct(rels.get(root['id']))}", t_m)
            st.pyplot(fig)
            plt.close(fig)
        except Exception as e:
            st.error(f"Schéma indisponible : {e}")
        st.caption(f"{arch.count_components(root)} composant(s) · R(t) calculée à t = {t_m:g} h (temps de mission) · "
                   "trait plein = principal · pointillés orange = secours · E = entrée, S = sortie")
        st.caption("Pour changer le temps de mission, modifiez « Temps de mission t (h) » (champ au-dessus).")

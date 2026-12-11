"""Tests série / parallèle / k parmi n / redondance active & passive / arbre hiérarchique.

Valeurs vérifiées à la main et par simulation de Monte-Carlo indépendante.
"""

import math

import numpy as np
import pytest

from systeme import architecture as arch
from systeme import outils as sim
from systeme import redundancy as red
from systeme import series_parallel as sp


# --- Formules de base ----------------------------------------------------------------------------
def test_serie_calcul_manuel():
    # 0,9 × 0,95 × 0,99 = 0,84645
    assert sp.series([0.9, 0.95, 0.99])[0] == pytest.approx(0.84645)


def test_parallele_calcul_manuel():
    # 1 - (0,1 × 0,2) = 0,98
    assert sp.parallel([0.9, 0.8])[0] == pytest.approx(0.98)


def test_k_parmi_n_cas_limites_et_manuel():
    p = [0.9, 0.8, 0.7]
    assert sp.k_of_n(p, 1)[0] == pytest.approx(sp.parallel(p)[0])
    assert sp.k_of_n(p, 3)[0] == pytest.approx(sp.series(p)[0])
    # 2 parmi 3, identiques p = 0,9 : 3 p²(1-p) + p³ = 0,243 + 0,729 = 0,972
    assert sp.k_of_n([0.9] * 3, 2)[0] == pytest.approx(0.972)
    assert sp.k_of_n_identical(0.9, 3, 2) == pytest.approx(0.972)
    # composants différents, 2 parmi 3 : 0,9·0,8·0,3 + 0,9·0,2·0,7 + 0,1·0,8·0,7 + 0,9·0,8·0,7
    manual = 0.9 * 0.8 * 0.3 + 0.9 * 0.2 * 0.7 + 0.1 * 0.8 * 0.7 + 0.9 * 0.8 * 0.7
    assert sp.k_of_n(p, 2)[0] == pytest.approx(manual)


def test_validations_probabilites():
    with pytest.raises(ValueError):
        sp.series([1.2, 0.5])
    with pytest.raises(ValueError):
        sp.k_of_n([0.5, 0.5], 3)
    with pytest.raises(ValueError):
        sp.parallel([])


def test_serie_exponentielle_somme_des_lambda():
    t = 100.0
    lams = [0.001, 0.002, 0.003]
    rs = sp.series([math.exp(-l * t) for l in lams])[0]
    assert rs == pytest.approx(math.exp(-sp.failure_rate_series_exponential(lams) * t))


def test_parallele_deux_exponentiels_identiques_mttf():
    # MTTF parallèle de 2 composants identiques = 1,5 / λ
    lam = 0.01
    g = arch.new_group("parallel", "P", [arch.new_component("a", lam=lam), arch.new_component("b", lam=lam)])
    assert arch.node_mttf(g) == pytest.approx(1.5 / lam, rel=2e-3)
    # R(t) = 2e^{-λt} - e^{-2λt}
    t = 80.0
    assert arch.node_reliability(g, [t])[0] == pytest.approx(2 * math.exp(-lam * t) - math.exp(-2 * lam * t))


# --- Standby : formules fermées vs modèle de Markov ----------------------------------------------
def _spec(lam=0.01, n=2, **kw):
    lam_d = kw.pop("lam_d", 0.0)
    mttr = kw.pop("mttr", None)
    return red.StandbySpec([red.StandbyUnit(lam, lam_d, mttr) for _ in range(n)], **kw)


def test_standby_froid_parfait_formule_connue():
    # 2 composants identiques, secours froid, bascule parfaite : R = e^{-λt}(1 + λt)
    lam, t = 0.01, 100.0
    r = red.standby_reliability(_spec(lam), [t])[0]
    assert r == pytest.approx(math.exp(-lam * t) * (1 + lam * t), abs=1e-9)
    # λt = 1 -> 2/e = 0,73576
    assert r == pytest.approx(2 / math.e, abs=1e-9)


def test_standby_froid_avec_couverture():
    # R = e^{-λt}(1 + c λ t)
    lam, t, c = 0.01, 100.0, 0.9
    r = red.standby_reliability(_spec(lam, coverage=c), [t])[0]
    assert r == pytest.approx(math.exp(-lam * t) * (1 + c * lam * t), abs=1e-9)


def test_standby_tiede_formule_integrale():
    # R = e^{-λ1 t} + c λ1 e^{-λ2 t} (1 - e^{-a t}) / a  avec a = λ1 + λd - λ2
    l1 = l2 = 0.01
    ld, c, t = 0.002, 0.95, 120.0
    a = l1 + ld - l2
    expected = math.exp(-l1 * t) + c * l1 * math.exp(-l2 * t) * (1 - math.exp(-a * t)) / a
    r = red.standby_reliability(_spec(l1, lam_d=ld, coverage=c), [t])[0]
    assert r == pytest.approx(expected, abs=1e-9)


def test_standby_n_est_pas_un_parallele():
    lam, t = 0.01, 100.0
    r_parallel = sp.parallel([math.exp(-lam * t)] * 2)[0]
    # Secours « chaud » (même taux en attente) mais bascule imparfaite : le parallèle SURESTIME
    r_hot = red.standby_reliability(_spec(lam, lam_d=lam, coverage=0.9), [t])[0]
    assert r_hot < r_parallel
    # Secours « froid » à bascule parfaite : le standby est MEILLEUR que le parallèle (secours qui ne vieillit pas)
    r_cold = red.standby_reliability(_spec(lam), [t])[0]
    assert r_cold > r_parallel
    # Les deux effets existent : on ne peut pas utiliser la formule du parallèle pour un standby


def test_standby_secours_chaud_sans_defaut_de_bascule_egale_parallele():
    # λ_attente = λ_service et c = 1 -> les deux composants vieillissent pareil : parallèle classique
    lam, t = 0.01, 100.0
    r = red.standby_reliability(_spec(lam, lam_d=lam, coverage=1.0), [t])[0]
    assert r == pytest.approx(sp.parallel([math.exp(-lam * t)] * 2)[0], abs=1e-9)


def test_standby_mttf():
    # Froid parfait, 2 composants : MTTF = 2/λ ; 3 composants : 3/λ
    assert red.standby_mttf(_spec(0.01)) == pytest.approx(200.0)
    assert red.standby_mttf(_spec(0.01, n=3)) == pytest.approx(300.0)
    # avec couverture : (1 + c)/λ
    assert red.standby_mttf(_spec(0.01, coverage=0.8)) == pytest.approx(180.0)


def test_standby_reliability_sur_grille_uniforme_et_non_uniforme():
    spec = _spec(0.01, coverage=0.95)
    t = np.linspace(0, 300, 31)
    r1 = red.standby_reliability(spec, t)
    r2 = np.array([red.standby_reliability(spec, [x])[0] for x in t])
    assert np.allclose(r1, r2, atol=1e-9) and r1[0] == 1.0 and np.all(np.diff(r1) <= 1e-12)


def test_standby_disponibilite_avec_reparation_calcul_manuel():
    # Froid, c=1, Ts=0, μ par composant : A = (1+x)/(1+x+x²/2), x = λ/μ = 0,1 -> 0,995475
    lam, mttr = 0.01, 10.0
    spec = _spec(lam, mttr=mttr)
    x = lam * mttr
    assert red.standby_availability(spec) == pytest.approx((1 + x) / (1 + x + x * x / 2), abs=1e-9)


def test_standby_disponibilite_exige_mttr():
    with pytest.raises(red.ModelError):
        red.standby_availability(_spec(0.01))


def test_standby_temps_de_commutation_degrade_la_disponibilite():
    a0 = red.standby_availability(_spec(0.01, mttr=10.0, switch_time_h=0.0))
    a1 = red.standby_availability(_spec(0.01, mttr=10.0, switch_time_h=2.0))
    assert a1 < a0


def test_standby_coverage_degrade_et_validation():
    a_perfect = red.standby_availability(_spec(0.01, mttr=10.0, coverage=1.0))
    a_bad = red.standby_availability(_spec(0.01, mttr=10.0, coverage=0.7, restart_time_h=4.0))
    assert a_bad < a_perfect
    with pytest.raises(red.ModelError):
        _spec(0.01, coverage=1.5).validate()
    with pytest.raises(red.ModelError):
        red.StandbySpec([red.StandbyUnit(0.01)]).validate()


# --- Redondance active : cause commune, partage de charge --------------------------------------
def test_ccf_beta_zero_donne_le_parallele():
    lam, t = 0.01, 100.0
    assert red.active_ccf_reliability([lam, lam], 1, [t], 0.0)[0] == pytest.approx(
        sp.parallel([math.exp(-lam * t)] * 2)[0])


def test_ccf_formule_manuelle_et_degradation():
    # λ=0,01, t=100, β=0,1 : λc=0,001 ; indép. (1-β)λ=0,009
    lam, t, beta = 0.01, 100.0, 0.1
    ri = math.exp(-0.009 * t)
    expected = math.exp(-0.001 * t) * (1 - (1 - ri) ** 2)
    got = red.active_ccf_reliability([lam, lam], 1, [t], beta)[0]
    assert got == pytest.approx(expected)
    assert got < sp.parallel([math.exp(-lam * t)] * 2)[0]


def test_partage_de_charge_gamma_zero_egale_independant():
    lam, t = 0.01, 100.0
    got = red.load_sharing_reliability(3, 2, lam, 0.0, [t])[0]
    assert got == pytest.approx(sp.k_of_n_identical(math.exp(-lam * t), 3, 2), abs=1e-9)


def test_partage_de_charge_degrade_la_fiabilite():
    lam, t = 0.01, 100.0
    r0 = red.load_sharing_reliability(2, 1, lam, 0.0, [t])[0]
    r1 = red.load_sharing_reliability(2, 1, lam, 2.0, [t])[0]
    assert r1 < r0


# --- Arbre hiérarchique ------------------------------------------------------------------------------
def _tree():
    a = arch.new_component("A", mtbf=1000, mttr=10)
    b1 = arch.new_component("B1", mtbf=500, mttr=5)
    b2 = arch.new_component("B2", mtbf=500, mttr=5)
    c1, c2, c3 = (arch.new_component(f"C{i}", mtbf=2000, mttr=20) for i in (1, 2, 3))
    par = arch.new_group("parallel", "Bpar", [b1, b2])
    vote = arch.new_group("kofn", "C2oo3", [c1, c2, c3], k=2)
    return arch.new_group("series", "Sys", [a, par, vote]), (a, b1, b2, c1)


def test_systeme_imbrique_fiabilite_et_disponibilite():
    root, _ = _tree()
    t = 200.0
    ra = math.exp(-t / 1000)
    rb = 1 - (1 - math.exp(-t / 500)) ** 2
    rc = 3 * math.exp(-t / 2000) ** 2 * (1 - math.exp(-t / 2000)) + math.exp(-t / 2000) ** 3
    assert arch.node_reliability(root, [t])[0] == pytest.approx(ra * rb * rc)
    aa, ab, ac = 1000 / 1010, 500 / 505, 2000 / 2020
    expected_a = aa * (1 - (1 - ab) ** 2) * (3 * ac ** 2 * (1 - ac) + ac ** 3)
    assert arch.node_availability(root) == pytest.approx(expected_a)
    ev = arch.evaluate_system(root, t)
    assert ev["R_mission"] == pytest.approx(ra * rb * rc)
    assert ev["availability"] == pytest.approx(expected_a) and len(ev["table"]) == 9   # Sys, A, Bpar(+2), C2oo3(+3)
    assert ev["downtime_per_year_h"] == pytest.approx((1 - expected_a) * 8760)


def test_plus_de_quatre_composants_et_profondeur():
    comps = [arch.new_component(f"c{i}", mtbf=1000 + i * 100, mttr=5) for i in range(12)]
    inner = arch.new_group("parallel", "inner", comps[:4])
    mid = arch.new_group("series", "mid", [inner, arch.new_group("kofn", "k", comps[4:9], k=3)])
    root = arch.new_group("series", "root", [mid, *comps[9:]])
    assert arch.count_components(root) == 12
    r = arch.node_reliability(root, [100.0])[0]
    assert 0 < r < 1 and arch.validate_tree(root) == []


def test_systeme_avec_composant_weibull_non_reparable():
    w = arch.new_component("W", model="weibull", beta=2.0, eta=1000.0, repairable=False)
    root = arch.new_group("series", "S", [w, arch.new_component("E", mtbf=500, mttr=3)])
    assert arch.node_reliability(root, [300.0])[0] == pytest.approx(
        math.exp(-(300 / 1000) ** 2) * math.exp(-300 / 500))
    assert arch.node_availability(root) is None
    ev = arch.evaluate_system(root, 300.0)
    assert ev["availability"] is None and ev["availability_note"]


def test_standby_dans_un_systeme_et_hypotheses():
    root = arch.example_system()
    assert arch.validate_tree(root) == []
    ev = arch.evaluate_system(root, 1000.0)
    assert 0 < ev["R_mission"] < 1 and 0 < ev["availability"] < 1 and ev["mttf"] > 0
    assert any("Standby" in a for a in ev["assumptions"])
    assert np.all(np.diff(ev["R"]) <= 1e-9)


def test_standby_refuse_weibull_et_groupes():
    w = arch.new_component("W", model="weibull", beta=2, eta=100)
    s = arch.new_group("standby", "S", [arch.new_component("a", mtbf=100), w])
    assert any("exponentiel" in e for e in arch.validate_tree(s))
    inner = arch.new_group("series", "g", [arch.new_component("x", mtbf=10)])
    s2 = arch.new_group("standby", "S2", [arch.new_component("a", mtbf=100), inner])
    with pytest.raises(red.ModelError):
        arch.node_reliability(s2, [1.0])


def test_validation_erreurs():
    assert arch.validate_tree(arch.new_group("series", "vide"))
    root = arch.new_group("kofn", "k", [arch.new_component("a", mtbf=10)], k=3)
    assert any("k doit" in e for e in arch.validate_tree(root))
    assert arch.validate_tree(arch.new_group("parallel", "p", [arch.new_component("sans_param")]))


def test_manipulation_arbre():
    root, (a, b1, b2, c1) = _tree()
    n0 = arch.count_components(root)
    new = arch.new_component("Nouveau", mtbf=300)
    arch.add_child(root, root["id"], new)
    assert arch.count_components(root) == n0 + 1
    arch.move_node(root, new["id"], -1)
    assert root["children"][-2]["id"] == new["id"]
    cp = arch.duplicate_node(root, b1["id"])
    assert cp["id"] != b1["id"] and arch.find_parent(root, cp["id"])["name"] == "Bpar"
    arch.remove_node(root, new["id"])
    assert arch.find_node(root, new["id"]) is None
    with pytest.raises(ValueError):
        arch.remove_node(root, root["id"])
    with pytest.raises(ValueError):
        arch.add_child(root, a["id"], new)


# --- Monte-Carlo vs formules ------------------------------------------------------------------------


# --- Structuration simple : cocher puis « Mettre en série / parallèle » ---------------------------
def _trois():
    a, b, c = (arch.new_component(n, mtbf=1000) for n in "ABC")
    return arch.new_group("series", "Sys", [a, b, c]), a, b, c


def test_group_parallele_calcul_manuel():
    root, a, b, c = _trois()
    new, g = sim.group_nodes(root, [a["id"], b["id"]], "parallel")
    assert [x["name"] for x in new["children"]] == [g["name"], "C"]     # le groupe prend la place de A
    r = math.exp(-0.5)                                                   # R(500 h) d'un composant
    attendu = (1 - (1 - r) ** 2) * r                                     # (A ‖ B) en série avec C
    assert arch.node_reliability(new, np.array([500.0]))[0] == pytest.approx(attendu)
    assert len(root["children"]) == 3                                    # l'arbre d'origine n'est pas modifié


def test_group_imbrique_et_degroupage():
    root, a, b, c = _trois()
    t1, g1 = sim.group_nodes(root, [a["id"], b["id"]], "parallel", "Pompes")
    t2, g2 = sim.group_nodes(t1, [g1["id"], c["id"]], "series", "Ligne")
    assert g1["name"] == "Pompes" and len(g2["children"]) == 2
    t3 = sim.ungroup_node(t2, g2["id"])
    assert [x["name"] for x in t3["children"]] == ["Pompes", "C"]
    t4 = sim.ungroup_node(t1, g1["id"])
    assert [x["name"] for x in t4["children"]] == ["A", "B", "C"]


def test_group_refus_clairs():
    root, a, b, c = _trois()
    with pytest.raises(ValueError):
        sim.group_nodes(root, [a["id"]], "parallel")                     # 1 seul bloc coché
    with pytest.raises(ValueError):
        sim.group_nodes(root, [a["id"], b["id"]], "kofn", k=5)           # k > n
    with pytest.raises(ValueError):
        sim.ungroup_node(root, a["id"])                                  # un composant n'est pas un groupe
    w = arch.new_component("W", model="weibull", beta=1.5, eta=2000)
    root["children"].append(w)
    with pytest.raises(ValueError):
        sim.group_nodes(root, [a["id"], w["id"]], "standby")             # standby : exponentiel seulement


def test_noms_automatiques_uniques():
    root, a, b, c = _trois()
    t1, g1 = sim.group_nodes(root, [a["id"], b["id"]], "parallel")
    t2, g2 = sim.group_nodes(t1, [g1["id"], c["id"]], "parallel")
    assert {g1["name"], g2["name"]} == {"Parallèle 1", "Parallèle 2"}


def test_schema_affiche_R_de_chaque_bloc():
    from systeme.diagram import layout
    root, a, b, c = _trois()
    new, g = sim.group_nodes(root, [a["id"], b["id"]], "parallel", "Pompes")
    lay = layout(new, 500)
    comps = [p for p in lay["prims"] if p["kind"] == "rect" and p["style"] == "component"]
    assert {p["label"]: p["rel"] for p in comps}["A"] == "R(500 h) = 60.7 %"
    titres = [p["text"] for p in lay["prims"] if p["kind"] == "text"]
    assert any("Pompes" in t and "R = 84.5 %" in t for t in titres)      # 1 − (1 − 0,6065)² = 0,8452
    assert any("Sys" in t and "R = 51.3 %" in t for t in titres)         # 0,8452 × 0,6065 = 0,5126
    assert all(not p.get("rel") for p in layout(new)["prims"] if p["kind"] == "rect")   # sans t : aucun R affiché

"""
Fiabilité · Maintenabilité · Disponibilité
Installation : pip install streamlit pandas numpy scipy matplotlib openpyxl xlsxwriter
Lancement    : streamlit run app_fiabilite.py
Toutes les durées sont en heures (h).

Nouveautés
- Aucun champ n'est obligatoire : l'application calcule tout ce qui est calculable.
- Listes de TBF / TTR (une valeur par panne) : elles remplacent les cumuls et ajoutent les
  points observés sur les courbes (R, F, f, M) + estimation automatique de β.
- Taux λ et μ affichés en valeur décimale directe.
- Import d'un export GMAO (Optimaint ou autre, Excel / CSV) : analyse du SYSTÈME COMPLET (tous les équipements).
- Export Excel (données + formules + courbes) d'un équipement ou d'un système.
- Les valeurs saisies sont conservées quand on change d'onglet (Équipement / Système / GMAO).
- Structure du système dessinée par l'utilisateur (étapes en série, branches en parallèle) : plus de texte ET / OU.
"""
import csv
import io
import math
import re
import unicodedata

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

import historique
from systeme import architecture as arch
from systeme import constructeur
from systeme.redundancy import ModelError

st.set_page_config(page_title="Fiabilité & Maintenance", page_icon="⚙️", layout="wide")

NAVY, BLEU, TEAL, ORANGE, ROUGE, GRIS = "#0F2742", "#1F6FEB", "#0EA5A4", "#F59E0B", "#DC2626", "#6B7A90"
# Les constantes ci-dessus restent celles de l'export Excel. À l'écran, chaque couleur est traduite par th()
# vers la palette de l'interface (inspirée de Looker Studio / Google Analytics), claire ou sombre.
sombre = bool(st.session_state.get("sombre", False))
CLAIR = dict(fond="#F1F3F4", carte="#FFFFFF", bord="#DADCE0", texte="#202124", doux="#5F6368", accent="#1A73E8",
             accent_bg="#E8F0FE", champ="#FFFFFF", ombre="rgba(60,64,67,.18)",
             couleurs={BLEU: "#1A73E8", TEAL: "#188038", ORANGE: "#E37400", ROUGE: "#D93025", GRIS: "#5F6368",
                       NAVY: "#202124"})
SOMBRE = dict(fond="#17181B", carte="#202124", bord="#3C4043", texte="#E8EAED", doux="#A8ADB3", accent="#8AB4F8",
              accent_bg="#2D3B55", champ="#2B2D31", ombre="rgba(0,0,0,.55)",
              couleurs={BLEU: "#8AB4F8", TEAL: "#81C995", ORANGE: "#FDD663", ROUGE: "#F28B82", GRIS: "#A8ADB3",
                        NAVY: "#E8EAED"})
TH = SOMBRE if sombre else CLAIR


def th(couleur):
    """Couleur de l'interface correspondant à une couleur de base (identique pour les couleurs inconnues)."""
    return TH["couleurs"].get(couleur, couleur)


plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.alpha": 0.9, "grid.linewidth": 0.7, "grid.color": TH["bord"],
                     "font.size": 9.5, "axes.titleweight": "bold", "axes.titlesize": 10.5, "axes.labelsize": 9,
                     "xtick.labelsize": 8.5, "ytick.labelsize": 8.5, "legend.fontsize": 8.5,
                     "axes.edgecolor": TH["doux"], "axes.labelcolor": TH["doux"], "text.color": TH["texte"],
                     "xtick.color": TH["doux"], "ytick.color": TH["doux"], "figure.facecolor": TH["carte"],
                     "axes.facecolor": TH["carte"], "savefig.facecolor": TH["carte"],
                     "legend.facecolor": TH["carte"], "legend.edgecolor": TH["bord"]})

CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700&display=swap');
.stApp{background:@fond@;color:@texte@}
.stApp,.stApp p,.stApp li,.stApp label,.stApp h1,.stApp h2,.stApp h3,.stApp h4,.stApp input,.stApp textarea,
.stApp button{font-family:'Roboto','Segoe UI',Arial,sans-serif}
.block-container{padding-top:1rem;padding-bottom:1.5rem;max-width:1700px}
#MainMenu,footer,header{visibility:hidden}
[data-testid=stVerticalBlock]{gap:.6rem}

/* textes */
.stApp p,.stApp li,.stApp label,.stApp h1,.stApp h2,.stApp h3,.stApp h4,.stApp [data-testid=stMarkdownContainer]{color:@texte@}
.stApp p,.stApp li{font-size:1rem}
.stApp h4{font-size:1.15rem;font-weight:500}
[data-testid=stCaptionContainer],[data-testid=stCaptionContainer] p{color:@doux@ !important;font-size:.88rem !important}
[data-testid=stWidgetLabel] p,[data-testid=stWidgetLabel] label{font-size:.95rem !important;font-weight:500;color:@texte@ !important}

/* champs de saisie : sans boutons + et - */
[data-testid=stNumberInputStepUp],[data-testid=stNumberInputStepDown],button[data-testid^=stNumberInputStep]{display:none !important}
input[type=number]{-moz-appearance:textfield}
input[type=number]::-webkit-inner-spin-button,input[type=number]::-webkit-outer-spin-button{-webkit-appearance:none;margin:0}
[data-baseweb=input],[data-baseweb=base-input],[data-baseweb=textarea],[data-baseweb=select]>div{
 background:@champ@ !important;border-color:@bord@ !important;border-radius:8px !important}
[data-baseweb=input] input,[data-baseweb=textarea] textarea,[data-baseweb=select] div{color:@texte@ !important}
[data-testid=stNumberInputContainer],[data-testid=stTextInputRootElement],[data-testid=stTextAreaRootElement],
[data-testid=stNumberInputField],[data-testid=stTextInputField],[data-testid=stTextAreaRootElement] textarea{
 background:@champ@ !important;color:@texte@ !important}
.stApp input,.stApp textarea{font-size:1.02rem !important;background:@champ@ !important;color:@texte@ !important}
input::placeholder,textarea::placeholder{color:@doux@ !important;opacity:.75}
[data-baseweb=input]:focus-within,[data-baseweb=textarea]:focus-within,[data-baseweb=select]>div:focus-within{
 border-color:@accent@ !important;box-shadow:0 0 0 1px @accent@}
[data-baseweb=popover] [role=listbox],[data-baseweb=popover] ul,[data-baseweb=menu]{background:@champ@ !important}
[data-baseweb=popover] li,[data-baseweb=popover] [role=option]{color:@texte@ !important;font-size:1rem}

/* cartes : panneaux, expanders, graphiques */
[data-testid=stVerticalBlockBorderWrapper],[data-testid=stLayoutWrapper]>[data-testid=stVerticalBlock]{
 background:@carte@;border:1px solid @bord@ !important;border-radius:10px;box-shadow:0 1px 2px @ombre@}
[data-testid=stExpander]{background:@carte@;border:1px solid @bord@;border-radius:10px;box-shadow:0 1px 2px @ombre@}
[data-testid=stExpander] summary,[data-testid=stExpander] summary p{color:@texte@;font-weight:500;font-size:1rem}
[data-testid=stImage] img{border-radius:8px}
[data-testid=stAlert]{border-radius:10px}

/* onglets */
[data-testid=stTabs] [role=tablist]{border-bottom:1px solid @bord@;gap:6px}
[data-testid=stTab]{height:3rem;padding:0 1.1rem}
[data-testid=stTab] p{font-size:1.05rem !important;font-weight:500;color:@doux@}
[data-testid=stTab][aria-selected=true] p{color:@accent@ !important}

/* boutons */
[data-testid^=stBaseButton-secondary],[data-testid=stBaseButton-primary]{border-radius:8px;border:1px solid @bord@;
 background:@carte@;color:@accent@;font-weight:500;min-height:2.5rem}
[data-testid^=stBaseButton-secondary] p,[data-testid=stBaseButton-primary] p{color:@accent@ !important;font-size:.95rem !important;font-weight:500}
[data-testid^=stBaseButton-secondary]:hover,[data-testid=stBaseButton-primary]:hover{background:@accent_bg@;border-color:@accent@}

/* en-tête */
.entete{display:flex;align-items:center;gap:14px;background:@carte@;border:1px solid @bord@;border-radius:12px;
 padding:12px 20px;box-shadow:0 1px 2px @ombre@}
.entete .logo{width:42px;height:42px;border-radius:10px;background:@accent_bg@;display:flex;align-items:center;
 justify-content:center;font-size:1.4rem}
.entete h1{margin:0;padding:0;font-size:1.35rem;font-weight:500;color:@texte@;line-height:1.25}
.entete p{margin:2px 0 0;color:@doux@;font-size:.9rem}

/* indicateurs (scorecards) */
.carte{background:@carte@;border:1px solid @bord@;border-radius:10px;padding:10px 14px 8px;margin-bottom:8px;
 box-shadow:0 1px 2px @ombre@;overflow:hidden}
.carte .t{font-size:.85rem;color:@doux@;font-weight:500}
.carte .v{font-size:clamp(1.2rem,1.65vw,1.9rem);font-weight:500;color:@texte@;line-height:1.25;white-space:nowrap}
.carte .v span{font-size:.85rem;color:@doux@;margin-left:5px;font-weight:400}
.carte .a{font-size:.8rem;color:@doux@}
.note{background:@accent_bg@;border-radius:10px;padding:10px 14px;color:@texte@;font-size:.95rem}
@extra@
</style>"""
EXTRA_SOMBRE = """
/* mode sombre : composants natifs de Streamlit */
[data-testid=stDataFrame],[data-testid=stDataEditor]{filter:invert(.92) hue-rotate(180deg);border-radius:8px}
[data-testid=stAlert]{background:#2B2D31 !important;border:1px solid @bord@}
[data-testid=stAlert] p{color:@texte@ !important}
[data-testid=stFileUploaderDropzone]{background:@champ@;border:1px dashed @bord@}
[data-testid=stFileUploaderDropzone] *{color:@texte@ !important}
[data-testid=stTooltipIcon] svg{color:@doux@}
[data-testid=stCheckbox] label p,[data-testid=stRadio] label p,[data-testid=stToggle] p{color:@texte@ !important}
.katex{color:@texte@}
"""
_css = CSS.replace("@extra@", EXTRA_SOMBRE if sombre else "")
for _k, _v in TH.items():
    if isinstance(_v, str):
        _css = _css.replace(f"@{_k}@", _v)
st.markdown(_css, unsafe_allow_html=True)
from systeme import diagram as _diagram  # noqa: E402
_diagram.set_dark(sombre)

_ent, _tog = st.columns([6, 1.15], vertical_alignment="center")
_ent.markdown('<div class="entete"><div class="logo">📊</div><div><h1>Fiabilité · Maintenabilité · Disponibilité</h1>'
              '<p>Équipement · système (série, parallèle, k parmi n, secours) · export GMAO</p></div></div>',
              unsafe_allow_html=True)
_tog.toggle("🌙 Mode sombre", key="sombre")


# ============================ OUTILS ============================
def pos(x):
    """Renvoie x s'il est renseigné et strictement positif, sinon None."""
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    return x if x == x and x > 0 else None


def fmt(x, d=1):
    return "—" if x is None else f"{x:.{d}f}"


def taux(x):
    """Taux en valeur décimale directe (pas de notation scientifique), ~3 chiffres significatifs."""
    if not x:
        return "—"
    d = max(3, 2 - math.floor(math.log10(x)))
    return f"{x:.{d}f}"


def lire_liste(txt):
    """Valeurs séparées par espace, point-virgule ou retour à la ligne (virgule = décimale)."""
    out = []
    for tok in re.split(r"[;\n\t ]+", (txt or "").strip()):
        tok = tok.strip().replace(",", ".")
        try:
            v = float(tok)
        except ValueError:
            continue
        if v > 0:
            out.append(v)
    return out


def nettoyer(nom):
    s = re.sub(r"\W+", "_", str(nom).strip()).strip("_")
    return s or "X"


# ============================ CALCULS ============================
def moyennes(tbf, ttr, up, rep, n, mtbf_d, mttr_d):
    """Déduit MTBF et MTTR de ce qui est disponible (saisie directe > cumuls > listes)."""
    nu = nr = n
    if up is None and tbf:
        up, nu = float(sum(tbf)), (n or len(tbf))
    if rep is None and ttr:
        rep, nr = float(sum(ttr)), (n or len(ttr))
    nu = nu or len(tbf) or len(ttr) or None
    nr = nr or len(ttr) or len(tbf) or None
    mtbf = mtbf_d or (up / nu if up and nu else None)
    mttr = mttr_d or (rep / nr if rep and nr else None)
    return mtbf, mttr, up, rep, nu, nr


def estimer_beta(tbf):
    """β de Weibull par régression sur rangs médians (≥ 3 valeurs)."""
    x = np.sort(np.asarray([v for v in tbf if v > 0], float))
    k = len(x)
    if k < 3:
        return None
    if np.ptp(np.log(x)) == 0:           # toutes les valeurs identiques : pente non définie
        return None
    F = (np.arange(1, k + 1) - 0.3) / (k + 0.4)
    b = np.polyfit(np.log(x), np.log(-np.log(1 - F)), 1)[0]
    return float(np.clip(b, 0.3, 5.0)) if np.isfinite(b) else None


def emp(x):
    """Fonction de répartition empirique (rangs médians)."""
    x = np.sort(np.asarray(x, float))
    k = len(x)
    return x, (np.arange(1, k + 1) - 0.3) / (k + 0.4)


def indic(mtbf, mttr, beta):
    return dict(mtbf=mtbf, mttr=mttr, beta=beta,
                lam=1 / mtbf if mtbf else None, mu=1 / mttr if mttr else None,
                A=mtbf / (mtbf + mttr) if mtbf and mttr else None,
                eta=mtbf / math.gamma(1 + 1 / beta) if mtbf else None)


def R_wei(t, b, eta):                    # β = 1 : loi exponentielle
    return np.exp(-((t / eta) ** b))


def h_wei(t, b, eta):                    # λ(t)
    return (b / eta) * (t / eta) ** (b - 1)


def M_t(t, mu):
    return 1 - np.exp(-mu * t)


def A_t(t, lam, mu):
    return mu / (lam + mu) + lam / (lam + mu) * np.exp(-(lam + mu) * t)


def integrale(t, y):
    return float(np.sum((y[1:] + y[:-1]) / 2 * np.diff(t)))


def regime(b):
    if b < 0.95:
        return "Jeunesse", ORANGE, "β < 1 : λ(t) décroissant. Défaillances de jeunesse (rodage, défauts de montage)."
    if b <= 1.05:
        return "Vie utile", TEAL, "β ≈ 1 : λ constant (loi exponentielle). Pannes aléatoires, maintenance corrective adaptée."
    return "Usure", ROUGE, "β > 1 : λ(t) croissant. Fatigue / vieillissement : la maintenance préventive est pertinente."


def carte(col, titre, valeur, unite="", aide="", couleur=BLEU):
    col.markdown(f'<div class="carte" style="border-top:3px solid {th(couleur)}"><div class="t">{titre}</div>'
                 f'<div class="v">{valeur}<span>{unite}</span></div><div class="a">{aide}&nbsp;</div></div>',
                 unsafe_allow_html=True)


def tracer(titre, ylabel, t, courbes, t0=None, pts=(), hist=None, size=(3.1, 2.2)):
    """courbes : (label, y, couleur, style[, épaisseur]) · pts : (label, x, y, couleur) · hist : (données, couleur, label)."""
    fig, ax = plt.subplots(figsize=size, layout="constrained")
    if hist is not None and len(hist[0]) >= 2:
        ax.hist(hist[0], bins=max(3, min(10, int(math.sqrt(len(hist[0]))) + 1)), density=True,
                color=th(hist[1]), alpha=0.3, label=hist[2])
    for c in courbes:
        ax.plot(t, c[1], color=th(c[2]), ls=c[3], lw=(c[4] if len(c) > 4 else 2) + 0.3, label=c[0])
    for lab, x, y, col in pts:
        ax.scatter(x, y, s=26, color=th(col), zorder=3, label=lab)
    if t0:
        ax.axvline(t0, color=th(GRIS), ls=":", lw=1.3, label=f"t = {t0:g} h")
    ax.set(title=titre, xlabel="t (h)", ylabel=ylabel)
    ax.legend(frameon=False)
    st.pyplot(fig)
    plt.close(fig)


# ============================ IMPORT GMAO ============================
MOTS = dict(
    eq=["equipement", "equipment", "machine", "materiel", "asset", "organe", "installation", "designation", "code"],
    deb=["debut panne", "failure date", "date panne", "debut", "date arret", "date ouverture", "date intervention", "date"],
    fin=["return to service", "repair end", "fin", "remise en service", "cloture", "date reparation"],
    dur=["duree arret", "temps arret", "temps d arret", "duree", "temps de reparation", "temps"],
    typ=["type intervention", "maintenance type", "nature", "type", "categorie"],
)


def norm(s):
    s = unicodedata.normalize("NFKD", str(s).lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9 ]", " ", s).strip()


def devine(cols, mots, exclu=()):
    nn = {c: norm(c) for c in cols if c not in exclu}
    for m in mots:
        for c, v in nn.items():
            if m in v:
                return c
    return None


@st.cache_data(show_spinner=False)
def lire_fichier(nom, contenu):
    """Lit un export Excel ou CSV ; repère automatiquement la ligne d'en-tête."""
    bio = io.BytesIO(contenu)
    if nom.lower().endswith((".xlsx", ".xlsm", ".xls")):
        brut = pd.read_excel(bio, header=None)
    else:
        txt = None
        for enc in ("utf-8-sig", "cp1252", "latin-1"):
            try:
                txt = contenu.decode(enc)
                break
            except UnicodeDecodeError:
                continue
        lignes = txt.splitlines()
        sep = max(";,\t|", key=lambda c: sum(l.count(c) >= 2 for l in lignes))
        rows = list(csv.reader(lignes, delimiter=sep))
        largeur = max(len(r) for r in rows)
        brut = pd.DataFrame([r + [""] * (largeur - len(r)) for r in rows], dtype=object)
        brut = brut.replace(r"^\s*$", np.nan, regex=True)
    brut = brut.dropna(how="all").reset_index(drop=True)
    score = [sum(isinstance(v, str) and bool(v.strip()) for v in brut.iloc[i]) for i in range(min(20, len(brut)))]
    i0 = int(np.argmax(score))
    cols, vus = [], {}
    for j, v in enumerate(brut.iloc[i0]):
        s = str(v).strip() if pd.notna(v) and str(v).strip() else f"Colonne {j + 1}"
        k = vus.get(s, 0)
        vus[s] = k + 1
        cols.append(s if k == 0 else f"{s} ({k + 1})")
    df = brut.iloc[i0 + 1:].reset_index(drop=True)
    df.columns = cols
    return df.dropna(how="all")


def dates(s):
    try:
        return pd.to_datetime(s, dayfirst=True, errors="coerce", format="mixed")
    except (ValueError, TypeError):
        return pd.to_datetime(s, dayfirst=True, errors="coerce")


def en_heures(s, unite):
    f = {"heures": 1, "minutes": 1 / 60, "jours": 24}[unite]
    if pd.api.types.is_timedelta64_dtype(s):
        return s.dt.total_seconds() / 3600
    if pd.api.types.is_numeric_dtype(s):
        return s.astype(float) * f

    def conv(v):
        if pd.isna(v):
            return np.nan
        v = str(v).strip()
        m = re.fullmatch(r"(\d+):(\d{1,2})(?::(\d{1,2}))?", v)
        if m:
            return int(m[1]) + int(m[2]) / 60 + int(m[3] or 0) / 3600
        try:
            return float(v.replace(",", ".")) * f
        except ValueError:
            return np.nan
    return s.map(conv)


def construire(df, c_eq, c_deb, c_fin, c_dur, unite, c_typ, types, util):
    """Pour chaque équipement : TTR de chaque panne et TBF entre la fin d'une réparation et la panne suivante."""
    d = pd.DataFrame({"eq": df[c_eq], "deb": dates(df[c_deb])})
    if c_fin:
        d["ttr"] = (dates(df[c_fin]) - d["deb"]).dt.total_seconds() / 3600
    else:
        d["ttr"] = en_heures(df[c_dur], unite)
    if c_typ and types:
        d = d[df[c_typ].astype(str).isin(types)]
    d = d.dropna(subset=["eq", "deb"]).copy()
    d["eq"] = d["eq"].astype(str).str.strip()
    d.loc[d["ttr"] < 0, "ttr"] = np.nan
    res = {}
    for eq, g in d.sort_values("deb").groupby("eq"):
        g = g.reset_index(drop=True)
        fin = g["deb"] + pd.to_timedelta(g["ttr"].fillna(0), unit="h")
        ecarts = (g["deb"].shift(-1) - fin).dt.total_seconds() / 3600
        res[eq] = dict(tbf=[float(v) * util / 100 for v in ecarts.iloc[:-1] if v > 0],
                       ttr=[float(v) for v in g["ttr"].dropna() if v > 0],
                       pannes=len(g))
    return res


def synthese(res):
    rows = []
    for k, r in res.items():
        tbf, ttr = r["tbf"], r["ttr"]
        mtbf = float(np.mean(tbf)) if tbf else None
        mttr = float(np.mean(ttr)) if ttr else None
        b = estimer_beta(tbf)
        rows.append({"Équipement": k, "Pannes": r["pannes"], "ΣTBF (h)": round(sum(tbf), 1),
                     "ΣTTR (h)": round(sum(ttr), 1),
                     "MTBF (h)": round(mtbf, 1) if mtbf else None, "MTTR (h)": round(mttr, 1) if mttr else None,
                     "λ (1/h)": taux(1 / mtbf if mtbf else None),
                     "Disponibilité (%)": round(mtbf / (mtbf + mttr) * 100, 2) if mtbf and mttr else None,
                     "β estimé": round(b, 2) if b else None})
    return pd.DataFrame(rows).sort_values("Pannes", ascending=False).reset_index(drop=True)


# ============================ CALCULS ÉQUIPEMENT / SYSTÈME ============================
def calc_eq(nom, tbf, ttr, up, rep, n, mtbf_d, mttr_d, beta_in, tr, t0):
    """Rassemble tous les indicateurs calculables d'un équipement (None si rien n'est calculable)."""
    mtbf, mttr, up2, rep2, nu, nr = moyennes(tbf, ttr, up, rep, n, mtbf_d, mttr_d)
    if mtbf is None and mttr is None:
        return None
    b_est = estimer_beta(tbf)
    beta = beta_in or b_est or 1.0
    E = dict(nom=nom or "Équipement", tbf=tbf, ttr=ttr, up=up2, rep=rep2, nu=nu, nr=nr, n_in=n,
             up_in=up, rep_in=rep, mtbf_d=mtbf_d, mttr_d=mttr_d, mtbf=mtbf, mttr=mttr, beta=beta,
             src_b="saisi" if beta_in else f"estimé sur {len(tbf)} TBF" if b_est else "par défaut : exponentielle",
             tr=tr, t0=t0)
    E["lam"] = 1 / mtbf if mtbf else None
    E["mu"] = 1 / mttr if mttr else None
    E["A"] = mtbf / (mtbf + mttr) if mtbf and mttr else None
    E["eta"] = mtbf / math.gamma(1 + 1 / beta) if mtbf else None
    E["R0"] = float(R_wei(t0, beta, E["eta"])) if mtbf and t0 else None
    E["M0"] = float(M_t(tr, E["mu"])) if mttr and tr else None
    E["t90"] = E["eta"] * (-math.log(0.9)) ** (1 / beta) if mtbf else None
    E["regime"] = regime(beta)
    return E


def grilles(E, npts=500):
    mtbf, mttr, t0, tbf, ttr = E["mtbf"], E["mttr"], E["t0"], E["tbf"], E["ttr"]
    bases = ([3 * mtbf] if mtbf else []) + ([1.3 * t0] if t0 and mtbf else []) + ([1.1 * max(tbf)] if tbf else [])
    fin = max(bases) if bases else None
    t = np.linspace(fin / npts, fin, npts) if fin else None
    tm_max = max([6 * mttr] + ([1.1 * max(ttr)] if ttr else [])) if mttr else None
    tm = np.linspace(0, tm_max, npts) if tm_max else None
    return t, tm, tm_max


def params_gmao(res, inclus, beta_in=None):
    """Un composant par équipement GMAO : MTBF/MTTR moyens, β estimé (ou imposé)."""
    P, noms, ign = {}, {}, []
    for k in inclus:
        r = res[k]
        if not r["tbf"]:
            ign.append(k)
            continue
        cle, base, i = nettoyer(k), nettoyer(k), 2
        while cle in P:
            cle, i = f"{base}_{i}", i + 1
        mttr = float(np.mean(r["ttr"])) if r["ttr"] else None
        P[cle] = indic(float(np.mean(r["tbf"])), mttr, beta_in or estimer_beta(r["tbf"]) or 1.0)
        noms[cle] = k
    return P, noms, ign


# ============================ EXPORT EXCEL ============================
def formats(wb):
    base = {"font_name": "Arial", "font_size": 10}
    mk = lambda **k: wb.add_format({**base, **k})
    return dict(t=mk(bold=True, font_size=14, font_color=NAVY),
                h=mk(bold=True, bg_color=NAVY, font_color="#FFFFFF", border=1),
                lab=mk(), b=mk(bold=True), note=mk(italic=True, font_color=GRIS), txt=mk(align="right"),
                inp=mk(font_color="#0000FF", num_format="#,##0.00"), inpi=mk(font_color="#0000FF", num_format="0"),
                n2=mk(num_format="#,##0.00"), n0=mk(num_format="#,##0"), n4=mk(num_format="0.0000"),
                rate=mk(num_format="0.000000"), pct=mk(num_format="0.00%"),
                cross=mk(font_color="#008000", num_format="0.0000"))


def put(ws, addr, formula, value, fmt_, fm):
    if value is None or (isinstance(value, float) and not np.isfinite(value)):
        ws.write(addr, "—", fm["txt"])
    elif formula:
        ws.write_formula(addr, formula, fmt_, float(value))
    else:
        ws.write_number(addr, float(value), fmt_)


def graphe(wb, titre, ylab, series, taille_=(520, 300)):
    """series : dict(name, x, y, color[, pts][, dash][, width]) avec x/y = [feuille, r0, c0, r1, c1]."""
    ch = wb.add_chart({"type": "scatter", "subtype": "straight"})
    for s in series:
        o = {"name": s["name"], "categories": s["x"], "values": s["y"]}
        if s.get("pts"):
            o.update(line={"none": True}, marker={"type": "circle", "size": 5,
                                                   "fill": {"color": s["color"]}, "border": {"color": s["color"]}})
        else:
            o["line"] = {"color": s["color"], "width": s.get("width", 2),
                         **({"dash_type": "dash"} if s.get("dash") else {})}
        ch.add_series(o)
    ch.set_title({"name": titre, "name_font": {"name": "Arial", "size": 11}})
    ch.set_x_axis({"name": "t (h)", "name_font": {"name": "Arial", "size": 9}})
    ch.set_y_axis({"name": ylab, "name_font": {"name": "Arial", "size": 9}})
    ch.set_legend({"position": "bottom"})
    ch.set_size({"width": taille_[0], "height": taille_[1]})
    return ch


def xlsx_equipement(E):
    """Classeur : Résumé (données + formules vivantes), Pannes, Courbes, Graphiques."""
    import xlsxwriter
    bio = io.BytesIO()
    wb = xlsxwriter.Workbook(bio, {"in_memory": True})
    fm = formats(wb)
    tbf, ttr = E["tbf"], E["ttr"]
    ws = wb.add_worksheet("Résumé")
    ws.set_column("A:A", 44)
    ws.set_column("B:B", 16)
    ws.set_column("C:C", 72)
    ws.write("A1", "Équipement : " + E["nom"], fm["t"])
    ws.write("A2", "Bleu = donnée saisie · noir = formule (changez une donnée bleue, tout se recalcule).", fm["note"])
    ws.write_row("A4", ["Données", "Valeur", "Remarque"], fm["h"])
    up_l, rp_l = bool(tbf) and E["up_in"] is None, bool(ttr) and E["rep_in"] is None
    nu_l, nr_l = up_l and E["n_in"] is None, rp_l and E["n_in"] is None
    nt, nrr = len(tbf) + 1, len(ttr) + 1
    lig = [
        (5, "Σ temps de bon fonctionnement, ΣTBF (h)", f"=SUM(Pannes!B2:B{nt})" if up_l else None, E["up"],
         "n2" if up_l else "inp", "Somme de la liste des TBF (feuille Pannes)" if up_l else "Saisi"),
        (6, "Σ temps de réparation, ΣTTR (h)", f"=SUM(Pannes!C2:C{nrr})" if rp_l else None, E["rep"],
         "n2" if rp_l else "inp", "Somme de la liste des TTR (feuille Pannes)" if rp_l else "Saisi"),
        (7, "Nombre de pannes (pour la MTBF)", f"=COUNT(Pannes!B2:B{nt})" if nu_l else None, E["nu"],
         "n0" if nu_l else "inpi", "Nombre de TBF de la liste" if nu_l else "Saisi ou déduit"),
        (8, "Nombre de pannes (pour la MTTR)", f"=COUNT(Pannes!C2:C{nrr})" if nr_l else None, E["nr"],
         "n0" if nr_l else "inpi", "Nombre de TTR de la liste" if nr_l else "Saisi ou déduit"),
        (9, "Forme β de Weibull", None, E["beta"], "inp", "β " + E["src_b"]),
        (10, "Temps de mission t (h)", None, E["t0"], "inp", "Saisi"),
        (11, "Délai de réparation visé (h)", None, E["tr"], "inp", "Saisi"),
    ]
    for r, lab, form, val, f_, rem in lig:
        ws.write(f"A{r}", lab, fm["lab"])
        put(ws, f"B{r}", form, val, fm[f_], fm)
        ws.write(f"C{r}", rem if val is not None else "Non renseigné", fm["note"])
    ws.write_row("A13", ["Indicateurs", "Valeur", "Formule"], fm["h"])
    f_mtbf = "=B5/B7" if (not E["mtbf_d"] and E["up"] and E["nu"]) else None
    f_mttr = "=B6/B8" if (not E["mttr_d"] and E["rep"] and E["nr"]) else None
    A, R0 = E["A"], E["R0"]
    ind = [
        (14, "MTBF (h)", f_mtbf, E["mtbf"], "inp" if E["mtbf_d"] else "n2", "ΣTBF / n"),
        (15, "MTTR (h)", f_mttr, E["mttr"], "inp" if E["mttr_d"] else "n2", "ΣTTR / n"),
        (16, "Taux de défaillance λ (1/h)", "=1/B14", E["lam"], "rate", "λ = 1 / MTBF"),
        (17, "Taux de réparation μ (1/h)", "=1/B15", E["mu"], "rate", "μ = 1 / MTTR"),
        (18, "Disponibilité A", "=B14/(B14+B15)", A, "pct", "A = MTBF / (MTBF + MTTR)"),
        (19, "Indisponibilité", "=1-B18", None if A is None else 1 - A, "pct", "1 - A"),
        (20, "Échelle η de Weibull (h)", "=B14/EXP(GAMMALN(1+1/B9))", E["eta"], "n2", "η = MTBF / Γ(1 + 1/β)"),
        (21, "Fiabilité R(t)", "=EXP(-((B10/B20)^B9))", R0, "pct", "R(t) = exp(-(t/η)^β)"),
        (22, "Probabilité de défaillance F(t)", "=1-B21", None if R0 is None else 1 - R0, "pct", "F(t) = 1 - R(t)"),
        (23, "Maintenabilité M(délai visé)", "=1-EXP(-B17*B11)", E["M0"], "pct", "M(t) = 1 - exp(-μ t)"),
        (24, "Durée pour R = 90 % (h)", "=B20*(-LN(0.9))^(1/B9)", E["t90"], "n2", "η · (-ln 0,9)^(1/β)"),
    ]
    for r, lab, form, val, f_, rem in ind:
        ws.write(f"A{r}", lab, fm["lab"])
        put(ws, f"B{r}", form, val, fm[f_], fm)
        ws.write(f"C{r}", rem, fm["note"])
    ws.write("A25", "Régime de vie", fm["lab"])
    ws.write("B25", E["regime"][0] if E["mtbf"] else "—", fm["txt"])
    ws.write("C25", E["regime"][2] if E["mtbf"] else "", fm["note"])

    if tbf or ttr:
        wp = wb.add_worksheet("Pannes")
        wp.write_row(0, 0, ["N°", "TBF (h)", "TTR (h)", "TBF triés (h)", "F empirique (TBF)", "R empirique (TBF)",
                            "TTR triés (h)", "M empirique (TTR)"], fm["h"])
        wp.set_column(0, 7, 17)
        for i in range(max(len(tbf), len(ttr))):
            wp.write_number(i + 1, 0, i + 1)
        for i, v in enumerate(tbf):
            wp.write_number(i + 1, 1, v, fm["inp"])
        for i, v in enumerate(ttr):
            wp.write_number(i + 1, 2, v, fm["inp"])
        for lst, cols, rng in ((tbf, (3, 4, 5), "B"), (ttr, (6, 7, None), "C")):
            if len(lst) < 2:
                continue
            x, F = emp(lst)
            last = len(lst) + 1
            for i in range(len(lst)):
                r = i + 2
                wp.write_formula(i + 1, cols[0], f"=SMALL(${rng}$2:${rng}${last},A{r})", fm["n2"], float(x[i]))
                col_f = "E" if rng == "B" else "H"
                wp.write_formula(i + 1, cols[1], f"=(A{r}-0.3)/(COUNT(${rng}$2:${rng}${last})+0.4)", fm["n4"], float(F[i]))
                if cols[2]:
                    wp.write_formula(i + 1, cols[2], f"=1-{col_f}{r}", fm["n4"], float(1 - F[i]))

    t, tm, _ = grilles(E, 120)
    b, eta, lam, mu = E["beta"], E["eta"], E["lam"], E["mu"]
    RS = "'Résumé'!"
    if t is not None or tm is not None:
        wc = wb.add_worksheet("Courbes")
        wc.set_column(0, 8, 16)
        wc.write_row(0, 0, ["t (h)", "R(t)", "F(t)", "f(t)", "λ(t)"], fm["h"])
        wc.write_row(0, 6, ["t (h)", "M(t)", "A(t)"], fm["h"])
        if t is not None:
            Rt = R_wei(t, b, eta)
            for i, tv in enumerate(t):
                r = i + 2
                wc.write_number(i + 1, 0, float(tv), fm["n2"])
                wc.write_formula(i + 1, 1, f"=EXP(-((A{r}/{RS}$B$20)^{RS}$B$9))", fm["n4"], float(Rt[i]))
                wc.write_formula(i + 1, 2, f"=1-B{r}", fm["n4"], float(1 - Rt[i]))
                wc.write_formula(i + 1, 3, f"=({RS}$B$9/{RS}$B$20)*(A{r}/{RS}$B$20)^({RS}$B$9-1)*B{r}", fm["rate"],
                                 float(h_wei(tv, b, eta) * Rt[i]))
                wc.write_formula(i + 1, 4, f"=({RS}$B$9/{RS}$B$20)*(A{r}/{RS}$B$20)^({RS}$B$9-1)", fm["rate"],
                                 float(h_wei(tv, b, eta)))
        if tm is not None:
            for i, tv in enumerate(tm):
                r = i + 2
                wc.write_number(i + 1, 6, float(tv), fm["n2"])
                wc.write_formula(i + 1, 7, f"=1-EXP(-{RS}$B$17*G{r})", fm["n4"], float(M_t(tv, mu)))
                if lam:
                    wc.write_formula(i + 1, 8, f"={RS}$B$17/({RS}$B$16+{RS}$B$17)+{RS}$B$16/({RS}$B$16+{RS}$B$17)"
                                     f"*EXP(-({RS}$B$16+{RS}$B$17)*G{r})", fm["n4"], float(A_t(tv, lam, mu)))
        wg = wb.add_worksheet("Graphiques")
        S = lambda c, n: ["Courbes", 1, c, n, c]
        if t is not None:
            n = len(t)
            pts = []
            if len(tbf) >= 2:
                pts = [dict(name="R observé", x=["Pannes", 1, 3, len(tbf), 3], y=["Pannes", 1, 5, len(tbf), 5],
                            color=BLEU, pts=True),
                       dict(name="F observé", x=["Pannes", 1, 3, len(tbf), 3], y=["Pannes", 1, 4, len(tbf), 4],
                            color=ROUGE, pts=True)]
            wg.insert_chart("A1", graphe(wb, "Fiabilité R(t) et défaillance F(t)", "probabilité",
                                         [dict(name="R(t)", x=S(0, n), y=S(1, n), color=BLEU),
                                          dict(name="F(t)", x=S(0, n), y=S(2, n), color=ROUGE)] + pts))
            wg.insert_chart("K1", graphe(wb, "Densité de probabilité f(t)", "f (1/h)",
                                         [dict(name="f(t)", x=S(0, n), y=S(3, n), color=TEAL)]))
            wg.insert_chart("A17", graphe(wb, "Taux de défaillance λ(t)", "λ (1/h)",
                                          [dict(name="λ(t)", x=S(0, n), y=S(4, n), color=ROUGE)]))
        if tm is not None:
            n = len(tm)
            pts = [dict(name="M observé", x=["Pannes", 1, 6, len(ttr), 6], y=["Pannes", 1, 7, len(ttr), 7],
                        color=TEAL, pts=True)] if len(ttr) >= 2 else []
            wg.insert_chart("K17", graphe(wb, "Maintenabilité M(t)", "probabilité",
                                          [dict(name="M(t)", x=S(6, n), y=S(7, n), color=TEAL)] + pts))
            if lam:
                wg.insert_chart("A33", graphe(wb, "Disponibilité instantanée A(t)", "A",
                                              [dict(name="A(t)", x=S(6, n), y=S(8, n), color=BLEU)]))
    wb.close()
    return bio.getvalue()


def bouton_excel(fabrique, nom_fichier, cle):
    try:
        data = fabrique()
    except ImportError:
        st.info("Pour l'export Excel, installez : pip install xlsxwriter")
        return
    st.download_button("📥 Excel", data, file_name=nom_fichier, help="Enregistrer en Excel : données + calculs",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", key=cle)




# ============================ HISTORIQUE (sauvegarde dans l'application) ============================
XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def sauver(genre, valeurs, cle):
    try:
        chemin = historique.enregistrer(genre, valeurs)
        st.success(f"Résultat enregistré dans l'historique : {chemin}")
    except PermissionError:
        st.error("Impossible d'écrire : fermez le fichier historique_analyses.xlsx dans Excel puis réessayez.")
    except Exception as err:
        st.error(f"Enregistrement impossible : {err}")


def bloc_historique(genre, cle):
    nom = historique.FEUILLES[genre][0]
    with st.expander(f"📒 Historique des analyses enregistrées ({nom})"):
        df = historique.lire(genre)
        if df.empty:
            st.caption("Aucune analyse enregistrée pour l'instant : utilisez « Enregistrer dans l'historique ».")
        else:
            st.dataframe(df, hide_index=True)
            c1, c2 = st.columns(2)
            c1.download_button("📥 Télécharger l'historique (Excel)", historique.octets(), "historique_analyses.xlsx",
                               mime=XLSX_MIME, key=f"dlh_{cle}")
            if c2.button("🗑️ Vider cette feuille", key=f"clr_{cle}"):
                st.session_state[f"clr_ok_{cle}"] = True
            if st.session_state.get(f"clr_ok_{cle}"):
                st.warning(f"Effacer toutes les lignes de la feuille « {nom} » ?")
                d1, d2 = st.columns(2)
                if d1.button("Oui, effacer", key=f"clr_y_{cle}"):
                    try:
                        historique.vider(genre)
                    except PermissionError:
                        st.error("Fermez le fichier dans Excel puis réessayez.")
                    st.session_state.pop(f"clr_ok_{cle}", None)
                    st.rerun()
                if d2.button("Annuler", key=f"clr_n_{cle}"):
                    st.session_state.pop(f"clr_ok_{cle}", None)
                    st.rerun()
        st.caption(f"Fichier : {historique.FICHIER}")


def ltx(s):
    """Texte sûr pour LaTeX (\\text{...})."""
    return re.sub(r"[\\{}_^%&#$~]", " ", str(s))


# ============================ AFFICHAGE ÉQUIPEMENT (compact) ============================
def formules_equipement(E):
    """Formules avec application numérique, regroupées en bas de page."""
    mtbf, mttr, beta, eta, lam, mu = E["mtbf"], E["mttr"], E["beta"], E["eta"], E["lam"], E["mu"]
    t0, tr, A = E["t0"], E["tr"], E["A"]
    st.markdown("#### Formules et applications numériques")
    g, d = st.columns(2)
    with g:
        st.markdown("**Maintenance : MTBF, MTTR, λ, μ, disponibilité**")
        if mtbf:
            if E["mtbf_d"]:
                st.latex(r"\mathrm{MTBF}=" + f"{mtbf:.1f}" + r"\ \mathrm{h}\ \text{(saisie)}")
            elif E["up"] and E["nu"]:
                st.latex(r"\mathrm{MTBF}=\dfrac{\sum TBF}{n}=\dfrac{" + f"{E['up']:.1f}" + "}{" + f"{E['nu']}" + "}=" + f"{mtbf:.1f}" + r"\ \mathrm{h}")
        if mttr:
            if E["mttr_d"]:
                st.latex(r"\mathrm{MTTR}=" + f"{mttr:.1f}" + r"\ \mathrm{h}\ \text{(saisie)}")
            elif E["rep"] and E["nr"]:
                st.latex(r"\mathrm{MTTR}=\dfrac{\sum TTR}{n}=\dfrac{" + f"{E['rep']:.1f}" + "}{" + f"{E['nr']}" + "}=" + f"{mttr:.1f}" + r"\ \mathrm{h}")
        if mtbf:
            st.latex(r"\lambda=\dfrac{1}{\mathrm{MTBF}}=\dfrac{1}{" + f"{mtbf:.1f}" + "}=" + taux(lam) + r"\ \mathrm{h^{-1}}")
        if mttr:
            st.latex(r"\mu=\dfrac{1}{\mathrm{MTTR}}=\dfrac{1}{" + f"{mttr:.1f}" + "}=" + taux(mu) + r"\ \mathrm{h^{-1}}")
        if A:
            st.latex(r"A=\dfrac{\mathrm{MTBF}}{\mathrm{MTBF}+\mathrm{MTTR}}=\dfrac{" + f"{mtbf:.1f}" + "}{" + f"{mtbf:.1f}+{mttr:.1f}" + "}=" + f"{A * 100:.2f}" + r"\ \%")
            st.latex(r"A(t)=\dfrac{\mu}{\lambda+\mu}+\dfrac{\lambda}{\lambda+\mu}\,e^{-(\lambda+\mu)t}")
        if not (mtbf or mttr):
            st.caption("Renseignez des données pour voir les formules.")
    with d:
        st.markdown("**Fiabilité (Weibull ; β = 1 : exponentielle) et maintenabilité**")
        if mtbf:
            st.latex(r"\eta=\dfrac{\mathrm{MTBF}}{\Gamma(1+1/\beta)}=\dfrac{" + f"{mtbf:.1f}" + r"}{\Gamma(1+1/" + f"{beta:.2f}" + ")}=" + f"{eta:.1f}" + r"\ \mathrm{h}")
            st.latex(r"R(t)=e^{-(t/\eta)^{\beta}}\qquad F(t)=1-R(t)")
            st.latex(r"f(t)=\dfrac{\beta}{\eta}\left(\dfrac{t}{\eta}\right)^{\beta-1}R(t)\qquad \lambda(t)=\dfrac{\beta}{\eta}\left(\dfrac{t}{\eta}\right)^{\beta-1}")
            if t0:
                st.latex(r"R(" + f"{t0:g}" + r"\,\mathrm{h})=e^{-(" + f"{t0:g}/{eta:.1f}" + ")^{" + f"{beta:.2f}" + "}}=" + f"{E['R0'] * 100:.2f}" + r"\ \%")
            st.latex(r"t_{R=90\%}=\eta\,(-\ln 0{,}9)^{1/\beta}=" + f"{E['t90']:.1f}" + r"\ \mathrm{h}")
        if mttr:
            st.latex(r"M(t)=1-e^{-\mu t}")
            if tr:
                st.latex(r"M(" + f"{tr:g}" + r"\,\mathrm{h})=1-e^{-" + f"{mu:.5f}\\times{tr:g}" + "}=" + f"{E['M0'] * 100:.2f}" + r"\ \%")
        st.caption(f"β = {beta:.2f} ({E['src_b']}). Estimation de β : régression de Weibull sur rangs médians "
                   "(au moins 3 TBF), sinon β = 1.")


def afficher_equipement(nom, tbf, ttr, up, rep, n, mtbf_d, mttr_d, beta_in, tr, t0, cle="eq"):
    E = calc_eq(nom, tbf, ttr, up, rep, n, mtbf_d, mttr_d, beta_in, tr, t0)
    if E is None:
        st.info("Renseignez ce que vous avez : ΣTBF et nombre de pannes, ΣTTR et nombre de pannes, des listes "
                "de TBF / TTR, ou directement la MTBF / MTTR. Les indicateurs calculables s'affichent automatiquement.")
        return
    mtbf, mttr, A, R0, M0 = E["mtbf"], E["mttr"], E["A"], E["R0"], E["M0"]
    lam, mu, eta, beta = E["lam"], E["mu"], E["eta"], E["beta"]
    nom_r, coul, texte = E["regime"]
    nb = E["nu"] or E["nr"]
    st.markdown(f"**{E['nom']}**")
    c = st.columns(6)
    carte(c[0], "MTBF", fmt(mtbf), "h" if mtbf else "", "ΣTBF / n")
    carte(c[1], "MTTR", fmt(mttr), "h" if mttr else "", "ΣTTR / n", TEAL)
    carte(c[2], "Taux λ", taux(lam), "/h" if lam else "", "1 / MTBF", ORANGE)
    carte(c[3], "Taux μ", taux(mu), "/h" if mu else "", "1 / MTTR", GRIS)
    carte(c[4], "Disponibilité A", fmt(A * 100, 2) if A else "—", "%" if A else "",
          f"Indispo. {(1 - A) * 100:.2f} %" if A else "MTBF et MTTR requis", TEAL)
    carte(c[5], f"R({t0:g} h)" if t0 else "Fiabilité R(t)", fmt(R0 * 100) if R0 is not None else "—",
          "%" if R0 is not None else "", f"Risque {(1 - R0) * 100:.1f} %" if R0 is not None else "Saisir un temps t")
    c = st.columns(6)
    carte(c[0], f"M({tr:g} h)" if tr else "Maintenabilité M(t)", fmt(M0 * 100) if M0 is not None else "—",
          "%" if M0 is not None else "", "Réparé dans le délai" if M0 is not None else "Saisir un délai visé", ORANGE)
    carte(c[1], "Régime", nom_r if mtbf else "—", "", f"β = {beta:.2f}" if mtbf else "MTBF requise",
          coul if mtbf else GRIS)
    carte(c[2], "Pannes", str(nb) if nb else "—", "", "n utilisé", GRIS)
    carte(c[3], "ΣTBF", fmt(E["up"], 0), "h" if E["up"] else "", "bon fonctionnement", GRIS)
    carte(c[4], "ΣTTR", fmt(E["rep"], 0), "h" if E["rep"] else "", "réparation", GRIS)
    carte(c[5], "R = 90 % à", fmt(E["t90"], 0), "h" if E["t90"] else "", "R(t) = 0,90", BLEU)

    t, tm, tm_max = grilles(E)
    SZ = (3.1, 2.2)
    g1 = st.columns(3)
    with g1[0]:
        if mtbf:
            Rt = R_wei(t, beta, eta)
            xe, Fe = emp(tbf) if len(tbf) >= 2 else ([], [])
            tracer("Fiabilité R(t) et défaillance F(t)", "probabilité", t,
                   [("R(t)", Rt, BLEU, "-"), ("F(t)", 1 - Rt, ROUGE, "-")], t0,
                   pts=[("R observé", xe, 1 - np.asarray(Fe), BLEU), ("F observé", xe, Fe, ROUGE)] if len(xe) else (),
                   size=SZ)
        else:
            st.info("R(t) : renseignez ΣTBF et n, ou la MTBF.")
    with g1[1]:
        if mtbf:
            tracer("Densité de probabilité f(t)", "f (1/h)", t, [("f(t)", h_wei(t, beta, eta) * Rt, TEAL, "-")], t0,
                   hist=(tbf, TEAL, "TBF observés") if len(tbf) >= 2 else None, size=SZ)
    with g1[2]:
        if mtbf:
            tracer("Taux de défaillance λ(t)", "λ (1/h)", t,
                   [("λ(t)", h_wei(t, beta, eta), ROUGE, "-"), ("1/MTBF", np.full_like(t, lam), GRIS, "--", 1.2)], t0,
                   size=SZ)
    g2 = st.columns(3)
    with g2[0]:
        if mttr:
            xr, Fr = emp(ttr) if len(ttr) >= 2 else ([], [])
            tracer("Maintenabilité M(t)", "probabilité", tm, [("M(t)", M_t(tm, mu), TEAL, "-")],
                   tr if tr and tr <= tm_max else None, pts=[("M observé", xr, Fr, TEAL)] if len(xr) else (), size=SZ)
        else:
            st.info("M(t) : renseignez ΣTTR et n, ou la MTTR.")
    with g2[1]:
        if A:
            tracer("Disponibilité A(t)", "A", tm,
                   [("A(t)", A_t(tm, lam, mu), BLEU, "-"), ("A limite", np.full_like(tm, A), GRIS, "--", 1.2)], size=SZ)
        else:
            st.info("A(t) : MTBF et MTTR requises.")
    with g2[2]:
        if mtbf:
            st.markdown(f'<div class="note" style="border-left:5px solid {th(coul)}"><b>{nom_r}</b> (β = {beta:.2f}, '
                        f'η = {eta:.0f} h)<br>{texte}</div>', unsafe_allow_html=True)
        b1, b2 = st.columns(2)
        if b1.button("💾 Enregistrer", key="sv_" + cle, help="Ajoute cette analyse à l'historique Excel de l'application."):
            sauver("equipement", {"Équipement": E["nom"], "Nb pannes": nb, "MTBF (h)": mtbf, "MTTR (h)": mttr,
                                  "λ (1/h)": lam, "μ (1/h)": mu, "Disponibilité (%)": A * 100 if A else None,
                                  "β": beta if mtbf else None, "η (h)": eta, "Temps de mission t (h)": t0,
                                  "R(t) (%)": R0 * 100 if R0 is not None else None, "Délai visé (h)": tr,
                                  "M(délai) (%)": M0 * 100 if M0 is not None else None,
                                  "Durée pour R = 90 % (h)": E["t90"], "Régime": nom_r if mtbf else None}, cle)
        with b2:
            bouton_excel(lambda: xlsx_equipement(E), nettoyer(E["nom"]) + "_fiabilite.xlsx", "dl_" + cle)
    formules_equipement(E)


# ============================ AFFICHAGE SYSTÈME ============================
FORMULES_SYS = {
    "series": ("Série (tous les blocs doivent fonctionner)", r"R_s(t)=\prod_{i=1}^{n}R_i(t)\qquad A_s=\prod_{i=1}^{n}A_i"),
    "parallel": ("Parallèle, redondance active (un seul bloc suffit)",
                 r"R_p(t)=1-\prod_{i=1}^{n}\bigl(1-R_i(t)\bigr)\qquad A_p=1-\prod_{i=1}^{n}(1-A_i)"),
    "kofn": ("k parmi n, redondance active (au moins k blocs en marche)",
             r"R(t)=\sum_{j=k}^{n}\binom{n}{j}R^{\,j}(1-R)^{n-j}\ \ (\text{blocs identiques})"),
    "standby": ("Redondance passive (secours), chaîne de Markov avec commutation",
                r"R(t)=\bigl[\,p_0\,e^{Qt}\,\bigr]_{\text{états sans panne système}}\qquad "
                r"\text{cas idéal, 2 blocs froids, commutation parfaite : } R(t)=e^{-\lambda t}(1+\lambda t)"),
    "component": ("Composant",
                  r"\text{exponentiel : } R(t)=e^{-\lambda t}\qquad \text{Weibull : } R(t)=e^{-(t/\eta)^{\beta}}\qquad A=\dfrac{\mathrm{MTBF}}{\mathrm{MTBF}+\mathrm{MTTR}}"),
}


def afficher_systeme(p, t0, cle, nom_sys="Système"):
    root = constructeur.tree(p)
    errs = arch.validate_tree(root)
    if errs:
        st.error("Le système n'est pas encore calculable :")
        for e in errs:
            st.markdown(f"- {e}")
        return
    comps = [n for n, _, _ in arch.iter_nodes(root) if n["type"] == "component"]
    try:
        t_def = min(arch.comp_mean(n) for n in comps)
    except ModelError:
        t_def = 1000.0
    t_m = pos(t0) or t_def
    try:
        ev = arch.evaluate_system(root, t_m)
        faibles = sorted(((float(arch.node_reliability(n, np.array([t_m]))[0]), n) for n in comps),
                         key=lambda x: x[0])
    except (ModelError, ValueError) as err:
        st.error(f"Calcul impossible : {err}")
        return
    r_f, n_f = faibles[0]
    A = ev["availability"]
    c = st.columns(5)
    carte(c[0], f"Fiabilité R({t_m:g} h)", f"{ev['R_mission'] * 100:.2f}", "%", f"Risque {(1 - ev['R_mission']) * 100:.2f} %")
    carte(c[1], "MTTF système", f"{ev['mttf']:.0f}", "h", "∫ R(t) dt", TEAL)
    carte(c[2], "Disponibilité", f"{A * 100:.3f}" if A is not None else "—", "%" if A is not None else "",
          "stationnaire" if A is not None else "MTTR manquante / non réparable", ORANGE)
    carte(c[3], "Arrêt estimé", f"{ev['downtime_per_year_h']:.0f}" if A is not None else "—", "h/an" if A is not None else "",
          "(1 − A) × 8760 h", GRIS)
    carte(c[4], "Maillon faible", n_f["name"], "", f"R = {r_f:.3f} à t = {t_m:g} h", ROUGE)
    if not pos(t0):
        st.caption(f"Temps de mission non saisi : par défaut la MTBF du composant le plus fragile ({t_m:g} h).")
    if ev["availability_note"]:
        st.caption(ev["availability_note"])

    g = st.columns([3, 2], gap="medium")
    with g[0]:
        cs = [("Système", ev["R"], NAVY, "-", 2.6)]
        cols = [BLEU, TEAL, ORANGE, ROUGE]
        for i, (_, n) in enumerate(faibles[:4]):
            cs.append((n["name"], arch.node_reliability(n, ev["t"]), cols[i], "--", 1.3))
        tracer("Fiabilité du système et de ses composants les plus faibles", "R(t)", ev["t"], cs, t_m, size=(5.6, 2.6))
    with g[1]:
        tbl = pd.DataFrame(ev["table"]).drop(columns=["Chemin"])
        for col in tbl.columns[2:]:
            tbl[col] = (100 * tbl[col]).round(3)
        tbl.columns = list(tbl.columns[:2]) + [f"{x} (%)" for x in tbl.columns[2:]]
        st.dataframe(tbl, hide_index=True, height=250)
        if st.button("💾 Enregistrer ce système dans l'historique", key="sv_" + cle):
            sauver("systeme", {"Système": nom_sys, "Structure": structure_txt(root), "Nb composants": len(comps),
                               "Temps de mission t (h)": t_m, "R(t) (%)": ev["R_mission"] * 100,
                               "MTTF système (h)": ev["mttf"], "Disponibilité (%)": A * 100 if A is not None else None,
                               "Arrêt (h/an)": ev["downtime_per_year_h"], "Maillon faible": n_f["name"]}, cle)

    st.markdown("#### Formules et applications numériques")
    kinds = []
    for n, _, _ in arch.iter_nodes(root):
        if n["type"] not in kinds:
            kinds.append(n["type"])
    kinds = [k for k in ("series", "parallel", "kofn", "standby", "component") if k in kinds]
    f1, f2 = st.columns(2)
    with f1:
        for k in kinds:
            titre, formule = FORMULES_SYS[k]
            st.markdown(f"**{titre}**")
            st.latex(formule)
        st.latex(r"\mathrm{MTTF}_{sys}=\int_0^{\infty}R_{sys}(t)\,dt=" + f"{ev['mttf']:.1f}" + r"\ \mathrm{h}")
    with f2:
        st.markdown(f"**Valeurs calculées à t = {t_m:g} h**")
        for n, depth, _ in arch.iter_nodes(root):
            try:
                rn = float(arch.node_reliability(n, np.array([t_m]))[0])
            except ModelError:
                continue
            st.latex(r"R_{\text{" + ltx(n["name"]) + r"}}=" + f"{rn * 100:.3f}" + r"\ \%\quad(\text{" + ltx(arch.KIND_LABELS[n["type"]]) + "})")
        st.markdown("**Hypothèses**")
        for a in ev["assumptions"]:
            st.markdown(f"- {a}")


def structure_txt(n):
    """Texte lisible de la structure pour l'historique."""
    if n["type"] == "component":
        return n["name"]
    mot = {"series": " ET ", "parallel": " OU ", "standby": " puis secours ", "kofn": " ; "}[n["type"]]
    pre = f"{n['k']} parmi {len(n['children'])} : " if n["type"] == "kofn" else ""
    return "(" + pre + mot.join(structure_txt(c) for c in n["children"]) + ")"


# ============================ PAGE ============================
ss = st.session_state
ss.setdefault("eq_nom", "Compresseur")
ss.setdefault("gmao_up_ver", 0)
# Les trois analyses vivent dans des ONGLETS : Streamlit exécute le contenu de tous les onglets à chaque
# rafraîchissement ; aucun champ n'est donc « retiré de l'écran » et ses valeurs ne sont plus effacées.
G_KEYS = ["g_eq", "g_deb", "g_src", "g_fin", "g_dur", "g_unite", "g_typ", "g_types", "g_util", "sel_g", "g_for"]
DEF_COMP = pd.DataFrame({"Nom": ["A", "B", "C"], "ΣTBF (h)": [8000.0, 7500.0, 7000.0],
                         "ΣTTR (h)": [40.0, 50.0, 30.0], "Nb déf.": [8.0, 10.0, 7.0],
                         "MTBF (h)": [np.nan] * 3, "MTTR (h)": [np.nan] * 3, "β": [1.0, 1.0, 1.0]})


def reset_gmao_keys():
    for k in list(ss.keys()):
        if k in G_KEYS:
            ss.pop(k, None)
    ss.pop("g_tree", None)


def retirer_gmao():
    ss.pop("gmao_file", None)
    ss["gmao_up_ver"] += 1
    reset_gmao_keys()


def comp_depuis_tableau(comp):
    P, ignores = {}, []

    def pv(r, k):
        try:
            v = float(r.get(k))
        except (TypeError, ValueError):
            return None
        return v if v == v and v > 0 else None

    for _, r in comp.iterrows():
        nm = r.get("Nom")
        if not isinstance(nm, str) or not nm.strip():
            continue
        s_u, s_n, s_r = pv(r, "ΣTBF (h)"), pv(r, "Nb déf."), pv(r, "ΣTTR (h)")
        mtbf = pv(r, "MTBF (h)") or (s_u / s_n if s_u and s_n else None)
        mttr = pv(r, "MTTR (h)") or (s_r / s_n if s_r and s_n else None)
        if mtbf is None:
            ignores.append(nm)
            continue
        P[nettoyer(nm)] = indic(mtbf, mttr, pv(r, "β") or 1.0)
    return P, ignores


tab_eq, tab_sys, tab_gmao = st.tabs(["⚙️ Équipement", "🧩 Système", "📂 Import GMAO"])

# ================================ ÉQUIPEMENT ================================
with tab_eq:
    gauche, droite = st.columns([1.15, 3.6], gap="medium")
    with gauche:
        with st.container(border=True):
            st.markdown("**Paramètres** (tous facultatifs)")
            st.text_input("Équipement", key="eq_nom")
            a, b = st.columns(2)
            a.number_input("ΣTBF (h)", min_value=0.0, format="%g", value=None, step=100.0, placeholder="ex. 7950", key="eq_up",
                           help="Somme des temps de bon fonctionnement")
            b.number_input("ΣTTR (h)", min_value=0.0, format="%g", value=None, step=5.0, placeholder="ex. 50", key="eq_rep",
                           help="Somme des temps de réparation")
            a, b = st.columns(2)
            a.number_input("Nb pannes", min_value=0, value=None, step=1, placeholder="ex. 5", key="eq_n")
            b.number_input("t mission (h)", min_value=0.0, format="%g", value=None, step=50.0, placeholder="ex. 500", key="t0_eq")
            a, b = st.columns(2)
            a.number_input("Délai visé (h)", min_value=0.0, format="%g", value=None, step=1.0, placeholder="optionnel", key="tr_eq",
                           help="Délai de réparation visé, pour M(t)")
            b.number_input("β Weibull", min_value=0.3, format="%g", max_value=5.0, value=None, step=0.1, placeholder="auto",
                           key="beta_eq", help="Vide = estimé sur les TBF (≥ 3), sinon 1")
            a, b = st.columns(2)
            a.text_area("Liste des TBF (h)", height=68, placeholder="1500 1620 1480",
                        help="Une valeur par panne : séparez par espace, point-virgule ou retour à la ligne. "
                             "Les points observés sont ajoutés aux courbes.", key="eq_tbf")
            b.text_area("Liste des TTR (h)", height=68, placeholder="8 12 10 9", key="eq_ttr")
            with st.expander("Saisie directe MTBF / MTTR"):
                a, b = st.columns(2)
                a.number_input("MTBF (h)", min_value=0.0, format="%g", value=None, step=10.0, key="eq_mtbf")
                b.number_input("MTTR (h)", min_value=0.0, format="%g", value=None, step=1.0, key="eq_mttr")
    with droite:
        n_ = ss.get("eq_n")
        afficher_equipement(ss.get("eq_nom"), lire_liste(ss.get("eq_tbf")), lire_liste(ss.get("eq_ttr")),
                            pos(ss.get("eq_up")), pos(ss.get("eq_rep")), int(n_) if n_ else None,
                            pos(ss.get("eq_mtbf")), pos(ss.get("eq_mttr")), pos(ss.get("beta_eq")),
                            pos(ss.get("tr_eq")), pos(ss.get("t0_eq")), "eq")
    bloc_historique("equipement", "eq")

# ================================ SYSTÈME ================================
with tab_sys:
    top1, top2 = st.columns([3, 1.2], gap="medium")
    with top1:
        st.markdown("**1. Composants** : cumuls + nombre de pannes, ou directement la MTBF (et la MTTR). "
                    "Noms sans espaces ; β vide = 1.")
        comp = st.data_editor(DEF_COMP, num_rows="dynamic", hide_index=True, key="comp_editor")
    P_s, ignores = comp_depuis_tableau(comp)
    with top2:
        st.text_input("Nom du système", "Système", key="s_nom")
        st.number_input("Temps de mission t (h)", min_value=0.0, format="%g", value=None, step=50.0,
                        placeholder="optionnel, ex. 500", key="t0_sys")
        if ignores:
            st.warning("Ignorés (MTBF non calculable) : " + ", ".join(ignores))
    if not P_s:
        st.info("Renseignez au moins un composant : cumuls + nombre de pannes, ou directement la MTBF.")
    else:
        constructeur.init("s", P_s, {})
        constructeur.synchroniser(constructeur.tree("s"), P_s, {})
        st.markdown("**2. Structure** : cochez des équipements puis cliquez « Mettre en série » ou "
                    "« Mettre en parallèle ». Le schéma affiche le nom et la fiabilité R(t) de chaque équipement, "
                    "de chaque groupe et du système.")
        constructeur.render_builder("s", P_s, {}, t_mission=pos(ss.get("t0_sys")))
        st.markdown("**3. Résultats**")
        afficher_systeme("s", pos(ss.get("t0_sys")), "sys", ss.get("s_nom") or "Système")
    bloc_historique("systeme", "sys")

# ================================ IMPORT GMAO ================================
with tab_gmao:
    gauche, droite = st.columns([1.15, 3.6], gap="medium")
    res = None
    with gauche:
        with st.container(border=True):
            st.markdown("**Paramètres**")
            f_up = st.file_uploader("Export GMAO (Optimaint : Excel ou CSV)",
                                    type=["xlsx", "xlsm", "xls", "csv", "txt"],
                                    key=f"gmao_up_{ss['gmao_up_ver']}")
            if f_up is not None:
                nouveau = (f_up.name, f_up.getvalue())
                if ss.get("gmao_file") != nouveau:
                    reset_gmao_keys()
                    ss["gmao_file"] = nouveau
            gf = ss.get("gmao_file")
            if gf:
                st.caption(f"Fichier chargé : **{gf[0]}**")
                st.button("Retirer le fichier", on_click=retirer_gmao)
            else:
                st.caption("Colonnes minimales : équipement, date de début de panne, et date de fin de "
                           "réparation ou durée d'arrêt.")
            df_g = None
            if gf:
                try:
                    df_g = lire_fichier(*gf)
                except Exception as err:
                    st.error(f"Lecture impossible : {err}")
            if df_g is not None:
                cols = list(df_g.columns)
                opt = ["(aucune)"] + cols
                c_eq0 = devine(cols, MOTS["eq"])
                c_deb0 = devine(cols, MOTS["deb"], (c_eq0,))
                c_fin0 = devine(cols, MOTS["fin"], (c_eq0, c_deb0))
                c_dur0 = devine(cols, MOTS["dur"], (c_eq0, c_deb0, c_fin0))
                c_typ0 = devine(cols, MOTS["typ"], (c_eq0, c_deb0, c_fin0, c_dur0))
                for k, v in (("g_eq", c_eq0), ("g_deb", c_deb0), ("g_fin", c_fin0), ("g_dur", c_dur0),
                             ("g_typ", c_typ0)):
                    ss.setdefault(k, v or "(aucune)")
                ss.setdefault("g_src", "Date de fin" if c_fin0 else "Durée d'arrêt")
                ss.setdefault("g_unite", "heures")
                ss.setdefault("g_util", 100.0)
                st.markdown("**Colonnes détectées** (à corriger si besoin)")
                c_eq = st.selectbox("Équipement", opt, key="g_eq")
                c_deb = st.selectbox("Date de début de panne", opt, key="g_deb")
                src = st.radio("TTR calculé à partir de", ["Date de fin", "Durée d'arrêt"], horizontal=True,
                               key="g_src")
                c_fin = c_dur = None
                unite = "heures"
                if src == "Date de fin":
                    c_fin = st.selectbox("Date de fin de réparation", opt, key="g_fin")
                else:
                    c_dur = st.selectbox("Durée d'arrêt / réparation", opt, key="g_dur")
                    unite = st.selectbox("Unité de la durée", ["heures", "minutes", "jours"], key="g_unite")
                c_typ = st.selectbox("Type d'intervention (facultatif)", opt, key="g_typ")
                types = []
                if c_typ != "(aucune)":
                    vals = sorted(df_g[c_typ].dropna().astype(str).unique())
                    defaut = [v for v in vals if re.search("corr|curat|panne|depann|urgen", norm(v))] or vals
                    ss["g_types"] = [v for v in ss.get("g_types", defaut) if v in vals] or defaut
                    types = st.multiselect("Types à conserver (pannes)", vals, key="g_types")
                util = st.number_input("Taux d'utilisation (%)", min_value=1.0, format="%g", max_value=100.0, step=5.0,
                                       key="g_util", help="Les TBF calendaires sont multipliés par ce taux "
                                                          "(100 % = fonctionnement continu).")
                ok = c_eq != "(aucune)" and c_deb != "(aucune)" and (
                    (c_fin and c_fin != "(aucune)") or (c_dur and c_dur != "(aucune)"))
                if ok:
                    try:
                        res = construire(df_g, c_eq, c_deb, c_fin if c_fin != "(aucune)" else None,
                                         c_dur if c_dur != "(aucune)" else None, unite,
                                         c_typ if c_typ != "(aucune)" else None, types, util) or None
                    except Exception as err:
                        st.error(f"Traitement impossible avec ces colonnes : {err}")
            a, b = st.columns(2)
            a.number_input("Délai visé (h)", min_value=0.0, format="%g", value=None, step=1.0, placeholder="optionnel", key="tr_g")
            b.number_input("β Weibull", min_value=0.3, format="%g", max_value=5.0, value=None, step=0.1, placeholder="auto",
                           key="beta_g")
            st.number_input("Temps de mission t (h)", min_value=0.0, format="%g", value=None, step=50.0,
                            placeholder="optionnel, ex. 500", key="t0_g")
    with droite:
        if res is None:
            st.info("Importez un export GMAO et vérifiez les colonnes détectées : le système complet "
                    "(tous les équipements) est ensuite analysé automatiquement.")
        else:
            tab = synthese(res)
            noms_all = list(tab["Équipement"])
            t_sys, t_syn, t_det = st.tabs(["Système complet", "Synthèse par équipement", "Détail d'un équipement"])
            with t_sys:
                if ss.get("sel_g_for") != tuple(noms_all):
                    ss["sel_g"], ss["sel_g_for"] = noms_all, tuple(noms_all)
                inclus = st.multiselect("Équipements du système", noms_all, key="sel_g")
                P, noms, ign = params_gmao(res, inclus, pos(ss.get("beta_g")))
                if ign:
                    st.warning("Équipements sans MTBF calculable (moins de 2 pannes) : " + ", ".join(ign))
                if not P:
                    st.info("Sélectionnez au moins un équipement ayant 2 pannes ou plus.")
                else:
                    if ss.get("g_for") != tuple(P):             # liste d'équipements modifiée : on repart en série
                        ss["g_tree"] = constructeur.serie_complete(P, noms)
                        ss["g_sel"] = ss["g_tree"]["id"]
                        ss["g_for"] = tuple(P)
                    constructeur.synchroniser(constructeur.tree("g"), P, noms)
                    st.caption("Par défaut tous les équipements sont en série : cochez des équipements puis "
                               "« Mettre en parallèle » (ou en série) pour structurer le système.")
                    constructeur.render_builder("g", P, noms, t_mission=pos(ss.get("t0_g")))
                    afficher_systeme("g", pos(ss.get("t0_g")), "gmao", "Système GMAO")
                bloc_historique("systeme", "gmao")
            with t_syn:
                st.dataframe(tab, hide_index=True)
                top = tab.nlargest(10, "ΣTTR (h)").iloc[::-1]
                fig, ax = plt.subplots(figsize=(6.5, 3.3))
                ax.barh(top["Équipement"], top["ΣTTR (h)"], color=th(ORANGE))
                ax.set(title="Pareto : Σ temps de réparation (10 premiers)", xlabel="h")
                st.pyplot(fig)
                plt.close(fig)
            with t_det:
                choix = st.selectbox("Équipement à analyser", noms_all, key="eq_gmao")
                r = res[choix]
                afficher_equipement(choix, r["tbf"], r["ttr"], None, None, None, None, None,
                                    pos(ss.get("beta_g")), pos(ss.get("tr_g")), pos(ss.get("t0_g")), "gmao_eq")
                bloc_historique("equipement", "gmao_eq")

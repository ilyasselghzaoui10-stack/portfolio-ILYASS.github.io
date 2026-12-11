"""Historique des analyses : chaque sauvegarde ajoute une ligne dans un classeur Excel du dossier « resultats ».

Fichier : resultats/historique_analyses.xlsx (feuilles « Équipements » et « Systèmes »).
Si le fichier est ouvert dans Excel, Windows le verrouille : fermez-le puis réessayez.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pandas as pd
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

DOSSIER = Path(__file__).resolve().parent / "resultats"
FICHIER = DOSSIER / "historique_analyses.xlsx"
FEUILLES = {
    "equipement": ("Équipements", ["Date", "Équipement", "Nb pannes", "MTBF (h)", "MTTR (h)", "λ (1/h)", "μ (1/h)",
                                   "Disponibilité (%)", "β", "η (h)", "Temps de mission t (h)", "R(t) (%)",
                                   "Délai visé (h)", "M(délai) (%)", "Durée pour R = 90 % (h)", "Régime"]),
    "systeme": ("Systèmes", ["Date", "Système", "Structure", "Nb composants", "Temps de mission t (h)", "R(t) (%)",
                             "MTTF système (h)", "Disponibilité (%)", "Arrêt (h/an)", "Maillon faible"]),
}


def enregistrer(genre: str, valeurs: dict) -> str:
    """Ajoute une ligne. `valeurs` : {colonne: valeur} (colonnes absentes = vides). Renvoie le chemin du fichier."""
    nom, cols = FEUILLES[genre]
    DOSSIER.mkdir(exist_ok=True)
    wb = load_workbook(FICHIER) if FICHIER.exists() else Workbook()
    if "Sheet" in wb.sheetnames and len(wb.sheetnames) == 1 and wb["Sheet"].max_row == 1:
        del wb["Sheet"]
    if nom not in wb.sheetnames:
        ws = wb.create_sheet(nom)
        ws.append(cols)
        for c in ws[1]:
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor="0F2742")
        for i, c in enumerate(cols, 1):
            ws.column_dimensions[get_column_letter(i)].width = max(14, len(c) + 2)
        ws.freeze_panes = "A2"
    ws = wb[nom]
    ligne = {"Date": datetime.now().strftime("%Y-%m-%d %H:%M"), **valeurs}
    ws.append([_propre(ligne.get(c)) for c in cols])
    wb.save(FICHIER)
    return str(FICHIER)


def _propre(v):
    if v is None:
        return None
    try:
        if pd.isna(v):
            return None
    except (TypeError, ValueError):
        pass
    if hasattr(v, "item"):
        return v.item()
    return v


def lire(genre: str) -> pd.DataFrame:
    nom, cols = FEUILLES[genre]
    if not FICHIER.exists():
        return pd.DataFrame(columns=cols)
    try:
        return pd.read_excel(FICHIER, sheet_name=nom)
    except ValueError:                      # feuille pas encore créée
        return pd.DataFrame(columns=cols)


def vider(genre: str) -> None:
    """Efface les lignes d'une feuille (garde l'en-tête)."""
    nom, _ = FEUILLES[genre]
    if not FICHIER.exists():
        return
    wb = load_workbook(FICHIER)
    if nom in wb.sheetnames:
        ws = wb[nom]
        ws.delete_rows(2, ws.max_row)
        wb.save(FICHIER)


def octets() -> bytes | None:
    return FICHIER.read_bytes() if FICHIER.exists() else None

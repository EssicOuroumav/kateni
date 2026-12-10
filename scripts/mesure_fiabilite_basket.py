"""
Kateni — fiabilité du basket par ligue, pour la page Bilan (ticket t5, 10/12/2026)
===================================================================================
Pour chaque ligue (NCAA, NBA, EuroLeague, EuroCup, NBL, WNBA), depuis octobre 2025, sans fuite : bons vainqueurs et,
par tranche de chance du favori, chance annoncée contre ce qui est arrivé. Écrit docs/mesures/fiabilite_basket.json.

Usage : python3 scripts/mesure_fiabilite_basket.py
"""
import json
import sys
import warnings
from pathlib import Path

import pandas as pd

warnings.filterwarnings("ignore")
RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
from kateni.fiabilite_basket import FICHIER, lignes_fiabilite, mesurer  # noqa: E402

d = mesurer(pd.read_csv(RACINE / "basket_resultats.csv"))
FICHIER.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
for ligne in lignes_fiabilite(d):
    print(" · ".join(f"{k} : {v}" for k, v in ligne.items()))

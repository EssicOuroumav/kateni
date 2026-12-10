"""
Kateni — basket : le modèle face aux cotes du marché (ticket t1, 05/12/2026)
=============================================================================
Sur les matchs déjà joués dont le robot a relevé les cotes (basket_cotes.csv, DraftKings via ESPN), compare le
modèle seul, le marché seul et des mélanges 10/25/50 % de modèle. Sans fuite : modèle réajusté avec les seuls matchs
d'avant chaque jour ; part du modèle réglée sur la première moitié des matchs (par date), vérifiée sur la seconde.
Écrit docs/mesures/basket_marche.json (lu par l'application : part du modèle par ligue, désaccords).

Usage : python3 scripts/mesure_basket_marche.py
"""
import json
import sys
from pathlib import Path

import pandas as pd

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
from kateni.basket_marche import evaluer  # noqa: E402

res = evaluer(pd.read_csv(RACINE / "basket_resultats.csv"), pd.read_csv(RACINE / "basket_cotes.csv"))
for lg, r in res.items():
    if r["statut"] != "mesuré":
        print(f"{lg} : {r['matchs']} matchs joués avec cotes — {r['statut']}")
        continue
    print(f"\n{lg} : {r['matchs']} matchs joués avec cotes · réglage jusqu'au {r['fin_reglage']}, "
          f"vérification à partir du {r['debut_verification']}")
    print(f"  {'Version':10} {'log loss vérif.':>16} {'bons vainqueurs':>16}")
    for k in ("modèle", "50 %", "25 %", "10 %", "marché"):
        print(f"  {k:10} {r['log_loss'][k]:16.4f} {r['bons_vainqueurs'][k]:16.1%}")
    print(f"  -> part du modèle retenue (réglage) : {r['part_modele']:.0%}")
    dz, ch = r["desaccords"], r["cote_2_20"]
    if dz["n"]:
        print(f"  Désaccords (Kateni et le marché ne donnent pas le même vainqueur) : {dz['n']} matchs, "
              f"l'équipe de Kateni a gagné {dz['equipe_kateni_gagne']:.0%}")
    if ch["n"]:
        print(f"  Équipe donnée gagnante par Kateni à cote ≥ 2,20 : {ch['n']} matchs, gagnés {ch['equipe_kateni_gagne']:.0%}")
(RACINE / "docs/mesures/basket_marche.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")

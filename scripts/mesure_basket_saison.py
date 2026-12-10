"""
Kateni — début de saison NCAA : moins de poids à la saison précédente ? (ticket t3, 10/12/2026)
=================================================================================================
Variantes : réglage actuel ; rappel entre saisons 30 % et 60 % (les matchs d'avant le 1er octobre de la saison en
cours pèsent 0,7 ou 0,4 fois) ; demi-vie NCAA 30 jours. Sans fuite : modèle réajusté chaque semaine avec les seuls
matchs passés. Choix sur novembre 2025 - mars 2026, vérification sur novembre - décembre 2026. Une variante n'est
adoptée que si elle fait mieux que le réglage actuel sur la vérification.

Usage : python3 scripts/mesure_basket_saison.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
from kateni.basket import ajuster, marches  # noqa: E402

VARIANTES = {"actuel": {}, "rappel 30 %": {"rappel_saison": 0.3}, "rappel 60 %": {"rappel_saison": 0.6},
             "demi-vie 30 j": {"demi_vie_ncaa": 30.0}}
REGLAGE = (pd.Timestamp("2025-11-01", tz="UTC"), pd.Timestamp("2026-04-01", tz="UTC"))
VERIF = (pd.Timestamp("2026-11-01", tz="UTC"), pd.Timestamp("2027-01-01", tz="UTC"))

df = pd.read_csv(RACINE / "basket_resultats.csv")
T = pd.to_datetime(df["DateUtc"], utc=True, format="ISO8601")


def log_loss(periode, reglages):
    sel = df[(df["ligue"] == "NCAA") & (T >= periode[0]) & (T < periode[1]) & df["HPTS"].notna()]
    p, y = [], []
    for sem, g in sel.groupby(T[sel.index].dt.to_period("W")):
        m = ajuster(df, date_ref=sem.start_time, **reglages)
        for _, r in g.iterrows():
            if not (m.connait(r["HomeTeam"]) and m.connait(r["AwayTeam"])):
                continue
            ne = bool(r["Neutre"]) if "Neutre" in r and pd.notna(r["Neutre"]) else False
            a, b = m.points(r["HomeTeam"], r["AwayTeam"], "NCAA", ne)
            p.append(marches(a, b, *m.ecarts_types("NCAA"))["Vainqueur"]["1"])
            y.append(float(r["HPTS"] > r["APTS"]))
    p, y = np.clip(np.array(p), 1e-4, 1 - 1e-4), np.array(y)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))), float(((p > .5) == (y == 1)).mean()), len(p)


res = {}
for nom, reg in VARIANTES.items():
    res[nom] = (log_loss(REGLAGE, reg), log_loss(VERIF, reg))
    (lr, br, nr), (lv, bv, nv) = res[nom]
    print(f"{nom:14} réglage {lr:.4f} ({br:.1%}, {nr} matchs) · vérification {lv:.4f} ({bv:.1%}, {nv} matchs)", flush=True)
choisi = min(res, key=lambda k: res[k][0][0])
gagne = res[choisi][1][0] < res["actuel"][1][0]
print(f"\nMeilleure variante sur le réglage : {choisi}. Vérification : {res[choisi][1][0]:.4f} contre "
      f"{res['actuel'][1][0]:.4f} pour l'actuel -> " + ("ADOPTÉE" if gagne and choisi != "actuel" else "NON ADOPTÉE"))

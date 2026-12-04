"""
Kateni — sentinelle des données, lancée par le robot après chaque mise à jour (24/11/2026).
Écrit alertes_donnees.json (affiché au propriétaire dans l'app) et l'affiche dans le journal du robot.

    python3 scripts/sentinelle.py
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kateni.config import RACINE  # noqa: E402
from kateni.donnees import charger_tout  # noqa: E402
from kateni.sentinelle import FICHIER, ecrire, verifier  # noqa: E402

b = RACINE / "basket_resultats.csv"
# Prochain match annoncé par compétition (calendrier foot, matchs de basket à venir)
prochains = {}
try:
    from kateni.calendrier import charger
    cal = charger()
    prochains.update(pd.to_datetime(cal["Date"]).groupby(cal["competition"]).min().to_dict())
except Exception:  # calendrier illisible : la sentinelle marche quand même, sans cette information
    pass
av = RACINE / "basket_a_venir.csv"
if av.exists():
    a = pd.read_csv(av)
    t = pd.to_datetime(a["DateUtc"], utc=True, format="ISO8601").dt.tz_convert(None)
    t = t[t >= pd.Timestamp.now().normalize()]
    prochains.update(t.groupby(a.loc[t.index, "ligue"]).min().to_dict())
r = verifier(charger_tout(), pd.read_csv(b) if b.exists() else None, prochains=prochains)
ecrire(r, RACINE / FICHIER)
if r["alertes"]:
    print("Sentinelle : données EN RETARD pour " + ", ".join(
        f"{a['championnat']} (dernier résultat le {a['dernier']}, il y a {a['jours']} jours)" for a in r["alertes"]))
else:
    print(f"Sentinelle : rien d'anormal ({r['en_saison']} championnats en saison"
          + (", trêve générale" if r["treve"] else "") + ").")

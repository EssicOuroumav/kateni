"""
Kateni — fiabilité du basket, pour la page Bilan (ticket t5, 10/12/2026)
=========================================================================
`mesurer` : pour chaque ligue, sans fuite (modèle réajusté chaque semaine avec les seuls matchs passés), nombre de
matchs, bons vainqueurs, et pour les tranches de chance du favori 50-65 / 65-80 / 80 %+ : chance annoncée en moyenne
contre ce qui est arrivé. Écrit par scripts/mesure_fiabilite_basket.py dans docs/mesures/fiabilite_basket.json ; la
page Bilan lit ce fichier (aucun calcul à l'ouverture). `lignes_marche` reprend la mesure Kateni contre le marché
(docs/mesures/basket_marche.json, ticket t1).
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

LIGUES = ("NCAA", "NBA", "EuroLeague", "EuroCup", "NBL", "WNBA")
TRANCHES = ((0.50, 0.65, "50 à 65 %"), (0.65, 0.80, "65 à 80 %"), (0.80, 1.01, "80 % et plus"))
FICHIER = Path(__file__).resolve().parent.parent / "docs/mesures/fiabilite_basket.json"


def mesurer(resultats: pd.DataFrame, debut: str = "2025-10-01", fin: str | None = None) -> dict:
    """Fiabilité par ligue sur [debut, fin[ (modèle seul, réajusté chaque semaine)."""
    from kateni.basket import ajuster, marches
    t = pd.to_datetime(resultats["DateUtc"], utc=True, format="ISO8601")
    a_tester = resultats[(t >= pd.Timestamp(debut, tz="UTC")) & resultats["HPTS"].notna()
                         & ((t < pd.Timestamp(fin, tz="UTC")) if fin else True)]
    lignes = []
    for sem, g in a_tester.groupby(t[a_tester.index].dt.to_period("W")):
        m = ajuster(resultats, date_ref=sem.start_time)
        for _, r in g.iterrows():
            if not (m.connait(r["HomeTeam"]) and m.connait(r["AwayTeam"])):
                continue
            ne = r.get("Neutre")
            ne = bool(ne) if ne is not None and not pd.isna(ne) else False
            a, b = m.points(r["HomeTeam"], r["AwayTeam"], r["ligue"], ne)
            p = marches(a, b, *m.ecarts_types(r["ligue"]))["Vainqueur"]["1"]
            dom_gagne = r["HPTS"] > r["APTS"]
            lignes.append({"ligue": r["ligue"], "q": max(p, 1 - p), "ok": dom_gagne == (p >= 0.5)})
    d = pd.DataFrame(lignes, columns=["ligue", "q", "ok"])
    out = {}
    for lg, g in d.groupby("ligue"):
        tr = []
        for lo, hi, nom in TRANCHES:
            s = g[(g["q"] >= lo) & (g["q"] < hi)]
            tr.append({"tranche": nom, "n": int(len(s)),
                       "annonce": float(s["q"].mean()) if len(s) else None,
                       "arrive": float(s["ok"].mean()) if len(s) else None})
        out[lg] = {"matchs": int(len(g)), "bons_vainqueurs": float(g["ok"].mean()), "tranches": tr,
                   "debut": debut}
    return out


def charger(chemin: Path | str = FICHIER) -> dict | None:
    """Le fichier de mesure, ou None s'il manque ou est illisible."""
    try:
        return json.loads(Path(chemin).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _n(x: int) -> str:
    return f"{x:,}".replace(",", " ")


def lignes_fiabilite(d: dict) -> list[dict]:
    """Une ligne par ligue (ordre LIGUES), prête pour un tableau."""
    out = []
    for lg in [x for x in LIGUES if x in d] + [x for x in d if x not in LIGUES]:
        r = d[lg]
        ligne = {"Ligue": lg, "Matchs": _n(r["matchs"]), "Bons vainqueurs": f"{r['bons_vainqueurs']:.0%}"}
        for c in r["tranches"]:
            ligne[c["tranche"]] = ("–" if not c["n"] or c["n"] < 30 else
                                   f"annoncé {c['annonce']:.0%} → arrivé {c['arrive']:.0%} ({_n(c['n'])} matchs)")
        out.append(ligne)
    return out


def lignes_marche(m: dict | None) -> list[dict]:
    """« Kateni contre le marché » pour les ligues mesurées en t1 (log loss : plus bas = plus fiable)."""
    out = []
    for lg in [x for x in LIGUES if x in (m or {})]:
        r = m[lg]
        if r.get("statut") != "mesuré":
            continue
        lk, lm = r["log_loss"]["modèle"], r["log_loss"]["marché"]
        out.append({"Ligue": lg, "Matchs avec cotes": _n(r["matchs"]),
                    "Bons vainqueurs Kateni": f"{r['bons_vainqueurs']['modèle']:.0%}",
                    "Bons vainqueurs marché": f"{r['bons_vainqueurs']['marché']:.0%}",
                    "Chances les plus justes": "le marché" if lm < lk else "Kateni"})
    return out

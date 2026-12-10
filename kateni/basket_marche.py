"""
Kateni — basket : le modèle face aux cotes du marché (05/12/2026)
==================================================================
Les cotes du marché (DraftKings, relevées par le robot via ESPN dans basket_cotes.csv) donnent :
  - la chance du vainqueur : cotes « vainqueur » sans marge ; à défaut, le handicap (loi normale de l'écart) ;
  - les points attendus : écart = −handicap, total = ligne de total.
`evaluer` compare, sans fuite, le modèle seul, le marché seul et des mélanges, réglés sur la première moitié des
matchs (par date) et vérifiés sur la seconde. Utilisé par scripts/mesure_basket_marche.py et, pour les chiffres
affichés, par la page Basket et Mon coupon (ticket t2).
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import norm

MIN_MATCHS = 50          # en dessous, une ligue garde le modèle seul (trop peu de matchs pour juger)
MELANGES = {"10 %": 0.10, "25 %": 0.25, "50 %": 0.50}


def _cote(x) -> float | None:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if v > 1 and not np.isnan(v) else None


def proba_marche(cote_dom, cote_ext, handicap_dom, sd_ecart: float) -> float | None:
    """Chance que l'équipe à domicile gagne selon le marché (prolongations comprises), ou None sans cotes."""
    c1, c2 = _cote(cote_dom), _cote(cote_ext)
    if c1 and c2:
        return float((1 / c1) / (1 / c1 + 1 / c2))
    try:
        h = float(handicap_dom)
    except (TypeError, ValueError):
        return None
    if np.isnan(h):
        return None
    return float(1 - norm.cdf(0, -h, sd_ecart))


def points_marche(handicap_dom, total) -> tuple[float, float] | None:
    """(points dom, points ext) attendus par le marché : écart = −handicap, somme = total."""
    try:
        h, t = float(handicap_dom), float(total)
    except (TypeError, ValueError):
        return None
    if np.isnan(h) or np.isnan(t):
        return None
    return (t - h) / 2, (t + h) / 2


def part_modele(ligue: str | None) -> float:
    """Part du modèle dans le pronostic quand les cotes existent, mesurée par scripts/mesure_basket_marche.py
    (docs/mesures/basket_marche.json). Ligue non mesurée : 1,0 (modèle seul)."""
    import json
    from pathlib import Path
    f = Path(__file__).resolve().parent.parent / "docs/mesures/basket_marche.json"
    try:
        r = json.loads(f.read_text(encoding="utf-8")).get(ligue or "", {})
    except (OSError, ValueError):
        return 1.0
    return float(r.get("part_modele", 1.0)) if r.get("statut") == "mesuré" else 1.0


_COTES_CACHE: dict = {}


def cotes_du_match(ligue: str, date_utc, dom: str, ext: str) -> dict | None:
    """Dernières cotes relevées par le robot pour ce match (basket_cotes.csv), ou None."""
    from pathlib import Path
    f = Path(__file__).resolve().parent.parent / "basket_cotes.csv"
    if not f.exists():
        return None
    cle = f.stat().st_mtime
    if _COTES_CACHE.get("cle") != cle:
        c = pd.read_csv(f)
        c["t"] = pd.to_datetime(c["DateUtc"], utc=True, format="ISO8601")
        _COTES_CACHE.update(cle=cle, df=c)
    c = _COTES_CACHE["df"]
    try:
        t = pd.Timestamp(date_utc)
        t = t.tz_localize("UTC") if t.tzinfo is None else t.tz_convert("UTC")
    except (TypeError, ValueError):
        return None
    m = c[(c["ligue"] == ligue) & (c["HomeTeam"] == dom) & (c["AwayTeam"] == ext)
          & ((c["t"] - t).abs() <= pd.Timedelta(hours=12))]
    if not len(m):
        return None
    x = m.iloc[-1]
    return {k: (None if pd.isna(x.get(k)) else x.get(k)) for k in ("cote_dom", "cote_ext", "handicap_dom", "total")}


def ajuster_au_marche(mod, dom: str, ext: str, ligue: str | None, neutre: bool, cotes: dict | None,
                      part: float | None = None) -> dict:
    """Pronostic du match entier : points attendus et chances de tous les paris, tirés du marché selon la part du
    modèle de la ligue (0 = marché seul). Sans cotes utilisables : modèle seul, identique à avant.
    Rend {"p": marchés, "a", "b", "sd_e", "sd_t", "pk": vainqueur selon le modèle seul, "pm": selon le marché,
    "source": "modèle" | "marché" | "modèle + marché"}."""
    from kateni.basket import marches
    a, b = mod.points(dom, ext, ligue, neutre)
    sd_e, sd_t = mod.ecarts_types(ligue)
    pk = float(marches(a, b, sd_e, sd_t)["Vainqueur"]["1"])
    cotes = cotes or {}
    pm = proba_marche(cotes.get("cote_dom"), cotes.get("cote_ext"), cotes.get("handicap_dom"), sd_e)
    pts = points_marche(cotes.get("handicap_dom"), cotes.get("total"))
    if pts is None and pm is not None and points_marche(0, cotes.get("total")) is not None:
        # Total sans handicap : écart tiré des cotes « vainqueur » (loi normale de l'écart), total du marché
        e = float(norm.ppf(min(max(pm, 1e-4), 1 - 1e-4)) * sd_e)
        pts = points_marche(-e, cotes.get("total"))
    w = part_modele(ligue) if part is None else float(part)
    if pm is None and pts is None or w >= 1.0:
        return {"p": marches(a, b, sd_e, sd_t), "a": a, "b": b, "sd_e": sd_e, "sd_t": sd_t, "pk": pk, "pm": pm,
                "source": "modèle"}
    if pts is not None:
        a, b = w * a + (1 - w) * pts[0], w * b + (1 - w) * pts[1]
    p = marches(a, b, sd_e, sd_t)
    if pm is not None:   # le vainqueur suit les cotes « vainqueur » elles-mêmes, pas seulement le handicap
        v = w * pk + (1 - w) * pm
        p["Vainqueur"] = {"1": v, "2": 1 - v}
    return {"p": p, "a": a, "b": b, "sd_e": sd_e, "sd_t": sd_t, "pk": pk, "pm": pm,
            "source": "marché" if w == 0 else "modèle + marché"}


SEUIL_DESACCORD = 0.15   # 15 points d'écart entre le modèle seul et le marché sur le vainqueur


MIN_DESACCORDS = 20      # en dessous, le taux mesuré n'est pas affiché (trop peu de matchs pour être parlant)


def taux_marche_desaccords(ligue: str | None) -> tuple[float, int] | None:
    """(part des désaccords où le marché a eu raison, nombre de ces matchs), d'après la mesure
    (docs/mesures/basket_marche.json) : matchs où modèle et marché désignent des vainqueurs OPPOSÉS."""
    import json
    from pathlib import Path
    f = Path(__file__).resolve().parent.parent / "docs/mesures/basket_marche.json"
    try:
        d = json.loads(f.read_text(encoding="utf-8")).get(ligue or "", {}).get("desaccords") or {}
    except (OSError, ValueError):
        return None
    k, n = d.get("equipe_kateni_gagne"), int(d.get("n") or 0)
    return None if k is None or n < MIN_DESACCORDS else (1 - float(k), n)


def message_desaccord(rm: dict, dom: str, ext: str, taux_marche: tuple[float, int] | None = None) -> str | None:
    """Avertissement quand le modèle seul (pk) et le marché (pm) diffèrent de 15 points ou plus ; sinon None.
    Le taux mesuré n'est cité que si modèle et marché désignent des vainqueurs opposés (c'est ce qu'il mesure)."""
    pk, pm = rm.get("pk"), rm.get("pm")
    if pk is None or pm is None or abs(pk - pm) < SEUIL_DESACCORD - 1e-9:   # 15 points inclus (arrondi des calculs)
        return None
    equipe, q = (dom, pm) if pm >= 0.5 else (ext, 1 - pm)
    msg = f"Le marché n'est pas d'accord avec le modèle : il donne {q:.0%} à {equipe}."
    if taux_marche is not None and (pk > 0.5) != (pm > 0.5):
        msg += (f" Quand le modèle et le marché ne donnent pas le même vainqueur, le marché a eu raison dans "
                f"{taux_marche[0]:.0%} des cas ({taux_marche[1]} matchs).")
    return msg.replace("%", " %").replace("  %", " %")


def outsider(cote: float | None, chance_marche: float | None) -> str | None:
    """Sélection sur une équipe payée 2,20 ou plus que le marché voit perdante (moins de 50 %)."""
    if cote is None or chance_marche is None or float(cote) < 2.20 or chance_marche >= 0.5:
        return None
    return "Outsider : le marché la voit perdante"


def _ll(p: np.ndarray, y: np.ndarray) -> float:
    p = np.clip(p, 1e-4, 1 - 1e-4)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def predictions(resultats: pd.DataFrame, cotes: pd.DataFrame) -> pd.DataFrame:
    """Chaque match joué qui a des cotes : chance du modèle (réajusté avec les seuls matchs d'avant le jour du match)
    et chance du marché. Colonnes : ligue, t, pk, pm, y, cote_fav_kateni."""
    from kateni.basket import ajuster
    r = resultats.copy()
    r["t"] = pd.to_datetime(r["DateUtc"], utc=True, format="ISO8601")
    c = cotes.copy()
    c["t"] = pd.to_datetime(c["DateUtc"], utc=True, format="ISO8601")
    cols = ["ligue", "HomeTeam", "AwayTeam", "t", "HPTS", "APTS"] + (["Neutre"] if "Neutre" in r.columns else [])
    m = c.merge(r[cols], on=["ligue", "HomeTeam", "AwayTeam", "t"])
    m = m[m["HPTS"].notna()]
    out = []
    for jour, g in m.groupby(m["t"].dt.normalize()):
        mod = ajuster(resultats, date_ref=jour.tz_localize(None))
        for _, x in g.iterrows():
            if not (mod.connait(x["HomeTeam"]) and mod.connait(x["AwayTeam"])):
                continue
            ne = x.get("Neutre")
            ne = bool(ne) if ne is not None and not pd.isna(ne) else False
            a, b = mod.points(x["HomeTeam"], x["AwayTeam"], x["ligue"], ne)
            sd_e, _ = mod.ecarts_types(x["ligue"])
            pk = float(1 - norm.cdf(0, a - b, sd_e))
            pm = proba_marche(x.get("cote_dom"), x.get("cote_ext"), x.get("handicap_dom"), sd_e)
            if pm is None:
                continue
            fav_dom = pk > 0.5
            cote_fav = _cote(x.get("cote_dom") if fav_dom else x.get("cote_ext"))
            out.append({"ligue": x["ligue"], "t": x["t"], "pk": pk, "pm": pm,
                        "y": float(x["HPTS"] > x["APTS"]), "cote_fav_kateni": cote_fav})
    return pd.DataFrame(out, columns=["ligue", "t", "pk", "pm", "y", "cote_fav_kateni"])


def evaluer(resultats: pd.DataFrame, cotes: pd.DataFrame, min_matchs: int = MIN_MATCHS) -> dict:
    """Par ligue : log loss et bons vainqueurs (vérification) du modèle, du marché et des mélanges ; part du modèle
    retenue (réglée sur la première moitié des matchs) ; désaccords. Ligue trop petite : modèle seul conservé."""
    d = predictions(resultats, cotes)
    ligues = sorted(set(cotes["ligue"]) | set(d["ligue"]))
    res = {}
    for lg in ligues:
        g = d[d["ligue"] == lg].sort_values("t").reset_index(drop=True)
        if len(g) < min_matchs:
            res[lg] = {"statut": "trop peu de matchs, modèle seul conservé", "matchs": int(len(g)), "part_modele": 1.0}
            continue
        # Coupure à un changement de jour : aucun jour à la fois dans le réglage et dans la vérification
        jours = g["t"].dt.normalize()
        jour_coupe = jours.iloc[len(g) // 2]
        reg, ver = g[jours < jour_coupe], g[jours >= jour_coupe]
        if not len(reg) or not len(ver):
            res[lg] = {"statut": "trop peu de matchs, modèle seul conservé", "matchs": int(len(g)), "part_modele": 1.0}
            continue
        candidats = {"marché": 0.0, **MELANGES, "modèle": 1.0}
        ll_reg = {k: _ll(w * reg["pk"] + (1 - w) * reg["pm"], reg["y"].to_numpy()) for k, w in candidats.items()}
        w_retenu = min((w for k, w in candidats.items() if w <= 0.5), key=lambda w: _ll(
            w * reg["pk"] + (1 - w) * reg["pm"], reg["y"].to_numpy()))
        ll_ver, bons = {}, {}
        for k, w in candidats.items():
            p = (w * ver["pk"] + (1 - w) * ver["pm"]).to_numpy()
            ll_ver[k] = _ll(p, ver["y"].to_numpy())
            bons[k] = float(((p > 0.5) == (ver["y"].to_numpy() == 1)).mean())
        equipe_kateni_gagne = np.where(g["pk"] > 0.5, g["y"], 1 - g["y"])
        desac = (g["pk"] > 0.5) != (g["pm"] > 0.5)
        cher = pd.to_numeric(g["cote_fav_kateni"], errors="coerce").fillna(0) >= 2.20
        res[lg] = {
            "statut": "mesuré", "matchs": int(len(g)), "part_modele": float(w_retenu),
            "fin_reglage": f"{reg['t'].max():%Y-%m-%d}", "debut_verification": f"{ver['t'].min():%Y-%m-%d}",
            "log_loss_reglage": ll_reg, "log_loss": ll_ver, "bons_vainqueurs": bons,
            "desaccords": {"n": int(desac.sum()),
                           "equipe_kateni_gagne": float(equipe_kateni_gagne[desac].mean()) if desac.any() else None},
            "cote_2_20": {"n": int(cher.sum()),
                          "equipe_kateni_gagne": float(equipe_kateni_gagne[cher].mean()) if cher.any() else None},
        }
    return res

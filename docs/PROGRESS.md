# Kateni — suivi du projet

Plan validé le 21/10/2026 : lots 0 à 3 (voir le plan dans la conversation, résumé dans `CAHIER-DES-CHARGES.md`).

## Lot 0 — 21/10/2026 (fait)
- Git initialisé ; `.gitignore` (secrets, `paris.csv`, téléchargements bruts, dossier `données/` en double) ; `requirements.txt` figé ; app limitée à `localhost`.
- **Données à jour** au 19-20/10/2026 : `scripts/maj_donnees.py` (football-data.co.uk, 13 championnats, avec mi-temps, cartons rouges, xG, cotes d'ouverture et de clôture) ; `scripts/maj_europe.py` (C1 et C3 2026-27 depuis l'API Wikipédia, plus le calendrier `a_venir.csv` et les minutes des buts `buts_minutes.csv`).
- **Table d'alias** `equipes_alias.csv` : un club = un nom (« Paris Saint-Germain » → « Paris SG »).
- **Nouveau moteur** `kateni/` : Poisson Dixon-Coles global pondéré dans le temps (toutes compétitions, niveau propre aux clubs hors championnats couverts), marchés étendus, cotes sans marge, mise Kelly plafonnée, **module live**, stockage des paris sans doublon, règlement automatique.
- **App** à 4 pages : Avant-match, Live, Mes paris, Bilan. Charte du logo appliquée (rouge `#B80000`, blanc, noir ; titres en Exo 2) ; logo affiché (`assets/logo_256.png`, copie légère de `assets/logo.png`).
- **Backtest honnête** (`scripts/backtest.py`) : 5 252 matchs, le marché bat le modèle (log loss 0,9933 contre 1,0106) ; paris simulés −17 %. D'où `POIDS_MODELE = 0.25` (`kateni/config.py`).
- Tests : `python3 -m pytest -q tests` → 12 passés. App vérifiée dans le navigateur : avant-match avec cotes de test, live « PSG 2-0 Barça, 34e », Mes paris, Bilan ; `lsof` → `127.0.0.1:8501`.

## Lot 2 — base Neon (reliée le 21/10/2026)
- Décision du propriétaire : **Neon** (pas de mise en pause après 7 jours, contrairement à Supabase).
- `db/001_paris.sql` (table `paris`, contraintes, idempotente) ; `kateni/db.py` (choix de la base sans repli) ; `PostgresStore` (`kateni/stockage.py`) ; `scripts/db.py` (`verifier`, `migrer`, `importer-csv`, `sauvegarde [--check]`).
- Deux branches Neon : `main` = vrais paris, partagés entre le Mac et l'app en ligne ; `test` = essais et migrations d'abord.
- `localhost` imposé par le lanceur du Mac et non plus par `config.toml` (sinon risque de blocage sur Streamlit Cloud).
- **Neon obligatoire** (décision du propriétaire) : sans connexion Neon, l'enregistrement des paris est bloqué avec les étapes à suivre ; plus aucun repli sur `paris.csv`. Les analyses restent consultables. Vérifié dans l'app.
- Projet Neon `Kateni` dans une organisation **personnelle** (séparée de l'ONG AICHA et de Vercel), AWS US East 1, Postgres 18. Branches `production` (`ep-young-feather-…`) et `test` (`ep-crimson-glitter-…`, sans expiration), hôtes distincts vérifiés (`scripts/db.py verifier`).
- Adresses enregistrées par le propriétaire via `scripts/neon_connexion.py` (presse-papiers, jamais affichées) dans `.streamlit/secrets.toml` (droits 600, hors Git).
- Migration 001 appliquée sur `test`, puis sur `production` ; première sauvegarde vérifiée (`sauvegardes/`, empreinte conforme).
- App vérifiée : Mes paris affiche « base Neon « prod » » ; Bilan s'affiche.
- Tests : 19 passés, dont le test réel sur la branche `test` (`python3 -m pytest -q tests`).

## Lot 2 bis — préparation de la mise en ligne (21/10/2026)
- Test sur **machine vierge** (clone GitHub + environnement Python neuf, sans secret) : installation OK, Avant-match OK, enregistrement bloqué avec message (attendu).
- Simulation **Streamlit Cloud** (secrets fournis par Streamlit, ligne `url` seulement, pointée vers la branche `test`) : connexion OK ; 3 clics sur « Enregistrer » → **1 ligne** dans `test`, **0** dans `production` ; ligne d'essai supprimée ensuite.
- `port` retiré de `config.toml` (Cloud impose le sien) ; message d'erreur mis à jour (branche `production`, outil `neon_connexion.py`) ; cases vides affichées « – » (`placeholder`).
- Outil `scripts/secrets_cloud.py` : copie dans le presse-papiers le bloc de secrets pour Streamlit Cloud, **branche production seulement**.

## Lot 2 ter — mise en ligne et nouveau design (21/10/2026)
- En ligne : https://kateni.streamlit.app (Streamlit Community Cloud, Python 3.13, secrets = branche production seulement). **Privée, prouvé** : sans connexion, `/`, `/mes_paris`, `/_stcore/health`, `/app/static/…` renvoient 303 vers la connexion Streamlit (curl, 21/10/2026).
- Accès de Streamlit aux dépôts privés GitHub accordé par le propriétaire (tous ses dépôts privés : choix assumé, révocable dans GitHub > Settings > Applications).
- Design : étapes numérotées, **cote minimale** affichée pour chaque choix (`kateni/cotes.py::cote_minimale`, testée contre la règle de décision), mots de Betclic (« Les 2 équipes marquent : Oui »), verdict « À jouer / Pas de valeur », cartes pour les paris en attente, page **Guide**, mise en page centrée (téléphone), nombres au format français.
- Vocabulaire : « chance selon le modèle » (étape 3) ≠ « chance retenue » (modèle 25 % + cote 75 %, verdict).
- Vérifié sur une copie reliée à la branche `test` (`KATENI_CIBLE=test`, port 8599) : verdicts, double clic = 1 ligne, « Gagné » → +720 FCFA, Live, Guide, Bilan ; données d'essai supprimées ; production : 0 ligne.

## Lot 2 quater — la prédiction redevient le cœur de Kateni (21/10/2026)
- Retour du propriétaire : son projet est **la prédiction des matchs de ses championnats** ; la page centrée sur les cotes l'avait éloigné de l'essentiel.
- Comparaison mesurée ancien contre nouveau modèle (5 252 matchs, 08/2025 → 10/2026) : V2 un peu meilleur en moyenne (49,6 % contre 49,0 % de bons pronostics 1N2) ; V1 meilleur en PL, L1, BEL, TUR. Décision du propriétaire : **le meilleur modèle par championnat** (`MODELE_PAR_COMPETITION`).
- `kateni/modele_v1.py` : copie fidèle de `kateni_engine.py` (test : lambdas identiques à 1e-9).
- Nouvelle première page **Prédictions** : championnat → tous les matchs à venir avec pronostic (favori et chance, score le plus probable, +2,5 buts, les 2 marquent), détail, comparaison facultative avec les cotes (bouton vers la page **Cotes Betclic**), simulation libre de n'importe quelle affiche.
- Calendrier des championnats : `fixtures.csv` et `new_league_fixtures.csv` de football-data (`scripts/maj_donnees.py`), fusionné avec la C1 et la C3.
- Vérifié sur la copie de test : Prédictions (Liga, PL), envoi vers Cotes Betclic avec les mêmes chiffres ; 23 tests.

## Lot 1 — tentative d'amélioration du modèle (21/10/2026)
Méthode : réglage sur 2024-25, mesure sur 08/2025 → 10/2026 (`scripts/ameliorer.py`, journal dans `docs/mesures/`).
| Version (période de test) | Bons pronostics 1N2 | Log loss 1N2 |
|---|---|---|
| Avant (app actuelle) | 49,3 % | 1,0139 |
| V2 réglé (demi-vie 270 j, xG 0,8, rappel 1) + nuls + confiance | 49,6 % | 1,0144 |
| Combinaison V1 + V2 réglé | 49,2 % | 1,0162 |
| Cotes du marché | 51,3 % | 0,993 (matchs avec cotes) |
**Décision : rien n'est adopté** (les réglages gagnants en 2024-25 ne gagnent pas en 2025-26). Plafond actuel ≈ information (compositions, blessures), pas réglages.

## Données ajoutées (21/10/2026)
- 9 championnats (Écosse, Grèce, Autriche, Suisse, Norvège, Danemark, Suède, Pologne, Roumanie) : ≈ 27 000 matchs ; 67 clubs européens sur 84 ont désormais leur championnat. Mesures : C1/C3 sans gain (log loss 0,9144 dans les deux cas, 270 matchs) ; championnats principaux inchangés (1,0168 contre 1,0173). Gardés pour la couverture (24 championnats prédictibles).
- Ligue Europa 2025-26 (188 matchs), absente d'openfootball, récupérée sur Wikipédia ; 799 buts avec minute.
- `scripts/maj_europe.py` : pause et nouvel essai sur erreur 429, calendrier et minutes jamais réécrits si une page ne répond pas (test hors ligne).

## Quatre améliorations demandées le 21/10/2026
1. **Mise à jour automatique** (`.github/workflows/maj-donnees.yml`) : 05:15 et 14:15 UTC, tests avant d'enregistrer, aucun secret. Deux lancements réels : le 1er a révélé un tri non déterministe (fausses modifications) → tri stable ; le 2e : « Aucune nouvelle donnée ». **Avant de pousser depuis le Mac : `git pull --rebase`** (le robot enregistre aussi).
2. **Cotes du marché dans les pronostics** (page Prédictions) : 25 % modèle + 75 % marché quand les cotes Bet365 sont publiées. Mesure 2025-26 : 49,4 % → 50,9 % de bons pronostics 1N2 (marché seul 51,3 %) ; +2,5 buts 56,2 % → 57,1 %. Vérifié : Levante – Ath Bilbao 38/28/34 (modèle) + 28/27/45 (marché) = 31/27/42.
3. **Prudence sur les favoris corrigée** (`scripts/calibration.py`, `kateni/marches.py::calibrer`) : défaut présent en 2024-25 et 2025-26 ; correction réglée sur 2024-25 (A = 1,125, B = 0,024), mesurée sur 2025-26 : log loss 1,0091 → 1,0085 ; favoris 60-70 % écart 5,0 → 2,9 points, 70 %+ : 3,5 → 1,5 point. Appliquée au 1N2 et à la double chance d'avant-match.
4. **Live calibré sur nos matchs** (`scripts/calibrer_live.py`) : 4 796 matchs de 2024-25 (mi-temps → final) pour régler, 5 822 de 2025-26 pour mesurer. Mesuré : 53,9 % des buts attendus après la pause ; menée de 1 : +15,4 % ; menée de 2+ : +4,7 % ; mène de 1 : −5,3 % ; mène de 2+ : +0,4 %. Log loss du résultat final prédit à la mi-temps : 0,8158 → 0,8153. Cartons rouges : valeurs des études (minute des expulsions inconnue). Exemple PSG 2-0 Barça (34e) : PSG gagne 84 % → 88 %, Barça marque encore 76 % → 70 %.


## Calendrier (21/10/2026, première page sur décision du propriétaire)
- Sources : fixturedownload.com (saison complète, 12 championnats, jusqu'au 30/05/2027), Wikipédia (C1/C3, jusqu'au 28/01/2027), football-data (prochains jours, avec cotes). `kateni/calendrier.py` : fusion, dédoublonnage (même match à moins de 3 jours → la source avec cotes), **heures d'Abidjan** (UTC ; la mention « Paris − 2 h » serait devenue fausse au passage à l'heure d'hiver du 25/10).
- 113 noms d'équipes reliés à la main, chaque cible vérifiée dans son championnat (ex. « R. Racing Club » → Santander, « Vitória SC » → Guimaraes).
- Page **Calendrier** : jour par jour, navigation vers le jour suivant/précédent ayant des matchs, filtre « Mes championnats », carte compacte + détail ; carte partagée avec Prédictions (`kateni/affichage.py`).
- Vérifié : 21/10 → 11 matchs, 22/10 → 18 (C3), 24/10 → 54 matchs ; 3 156 matchs sur 151 jours ; test des heures (été/hiver) et du dédoublonnage ; 26 tests.


## Cotes de Ligue des champions et Ligue Europa (21/10/2026)
- Source : **OddsPapi** (compte gratuit du propriétaire, 250 requêtes/mois), bookmaker **Pinnacle** ; tournois 7 (C1) et 679 (C3) ; marchés 101 (1N2), 1010 (±2,5 buts), 104 (les 2 marquent).
- Clé : secret GitHub `ODDS_API_KEY` + `.streamlit/secrets.toml` (local, hors Git), enregistrée par double-clic (`Odds_API_cle.command`), jamais affichée ; contrôle : aucun des 100 fichiers suivis ne contient la clé.
- `scripts/maj_cotes_europe.py` : 1 requête par passage (+1 si nouvelle équipe), garde-fou à 230/250 via `/v4/account` (gratuit), cotes précédentes conservées en cas d'échec. Robot : ≈ 60 requêtes/mois.
- 30 noms OddsPapi reliés à la main ; 27/27 matchs des 21-22/10 reliés ; affichage « Marché (Pinnacle …) » vérifié (Como – Man United : modèle 43 % → pronostic 40 %).
- Le propriétaire avait d'abord ouvert un compte sur OddsPapi au lieu de The Odds API (lien d'une source citée par l'assistant) : OddsPapi a été vérifié dans sa documentation et retenu.


## Noter un pari placé sur Betclic (21/10/2026)
- Manque signalé par le propriétaire : seuls les paris « À jouer » pouvaient être enregistrés. Ajout dans **Mes paris** d'un formulaire libre (match du calendrier ou choix libre, 13 choix réglables automatiquement, cote, mise, réel/fictif), mode « réel » par défaut.
- Vérifié sur la branche test : pari noté (chance Kateni affichée), même saisie répétée → « déjà noté », 1 seule ligne ; ligne d'essai supprimée ; production : 0 ligne.


## Événements classés du plus probable au moins probable (21/10/2026)
- Demande du propriétaire : décider vite sans fouiller. `kateni/affichage.py::evenements` : 22 événements par match (1N2, double chance, ±0,5 à 4,5 buts, les 2 marquent, chaque équipe marque), mêmes chiffres que le pronostic (marché inclus quand disponible), avec la **cote juste** (1 ÷ chance).
- Dans chaque match (« Détail du pronostic ») et en haut du Calendrier (« Les événements les plus probables du jour », seuil réglable, « plus de 0,5 but » écarté car sans intérêt). Pronostic mis en cache par match.
- Vérifié : 21/10, 64 événements ≥ 70 % (Sporting marque 94,7 %…) ; test de cohérence (sommes, tri).

- **Live** : liste « Ce qui peut encore arriver » (fin de match, marque encore, prochain but, totaux ouverts) classée, sans les événements certains ou impossibles ; cotes d'avant-match **automatiques** quand Kateni les connaît (Bet365/Pinnacle), saisie manuelle sinon. Vérifié : Como – Man United, Pinnacle repris tout seul ; 60e, 1-0 → « Como ou nul 91 % », « Como gagne 68 % ».


## Absences des joueurs : cotes Pinnacle relevées juste avant les matchs (21/10/2026, option A)
- Analyse : aucun effet d'absence mesurable avec nos données (pas d'historique des compositions ; études : effets modestes et variables) → pas d'ajustement inventé. Les bookmakers intègrent les absences ; le problème était l'**heure** de nos cotes (Bet365 relevée des jours avant).
- `scripts/maj_cotes.py` (remplace `maj_cotes_europe.py`) : 24 compétitions ; **5 par appel au plus** (limite OddsPapi découverte : erreur 400) ; passage **horaire 10 h-20 h UTC** (`.github/workflows/cotes-avant-match.yml`) ne relevant que les compétitions dont un match commence dans 20 à 80 min ; passage du matin pour C1/C3 ; rythme mensuel surveillé (prioritaires seules si dépassement) et plafond 230/250.
- `kateni/calendrier.py` : rattachement strict par compétition + ressemblance des deux noms (sans confondre les deux Manchester) ; match déplacé détecté (noms identiques, ≤ 4 jours) → date/heure de Pinnacle ; heure du relevé affichée. Essai réel (2 requêtes) : 129/129 matchs rattachés après 4 alias ajoutés ; Toulouse – Troyes déplacé au 25/10 16:15 automatiquement. Rapport de rattachement dans le journal du robot.
- Budget estimé ≈ 130 requêtes/mois ; 14/250 utilisées au 21/10.

## Domicile/extérieur, terrain neutre et corners (21/10/2026)
- Avantage du terrain propre à chaque club (option `ridge_dom` de `modele.ajuster`) : réglage 2024-25, test 2025-26 sur 8 592 matchs : log loss 1N2 1,0148 contre 1,0146 sans → **non adopté** (`docs/mesures/2026-10-21_avantage_terrain_par_club_NON_ADOPTE.txt`). L'avantage par championnat reste.
- Terrain neutre : `modele.terrain_neutre` (finales C1/C3, mi-mai à juin) + interrupteur en simulation et en choix libre ; prédiction = moyenne géométrique des deux sens du match.
- Corners : colonnes HC/AC conservées (14 championnats), `kateni/corners.py` (modèle global sur les corners, rappel 30, demi-vie 365 j, binomiale négative). Test 2025-26 (5 822 matchs) : bien calibré, nettement meilleur que la moyenne du championnat par équipe, à peine meilleur pour le total (`docs/mesures/2026-10-21_corners.txt`). Affiché dans le détail, les listes d'événements, Cotes Betclic, Live (corners déjà obtenus), Mes paris ; paris corners réglés automatiquement.
- Pas de cotes de corners du marché : le pronostic corners est le modèle seul.

## Relevé des cotes par l'app elle-même (22/10/2026)
- Constat : le robot GitHub horaire démarre avec 4 à 5 h de retard ; le relevé « juste avant le match » arrivait trop tard.
- `kateni/pinnacle.py` (code du relevé partagé par le robot et l'app) ; `ui.cotes_imminentes` : quand on ouvre l'app, les compétitions dont un match commence dans moins de 75 min et dont la cote a plus de 30 min sont relevées (au plus une fois par compétition et par demi-heure, verrou partagé, rythme du budget respecté, erreurs silencieuses).
- La clé OddsPapi doit être dans les secrets de Streamlit Cloud (`[odds_api]`) : `Secrets_Streamlit.command` la copie désormais avec la base.

## Paris combinés (22/10/2026)
- Migration `db/002_combines.sql` (colonne `selections`, type « combiné ») appliquée sur test puis prod (19:26). Un combiné = une ligne de paris (cote totale, mise, gain) ; sélections en JSON. `kateni/combine.py` : chance (sélections d'un même match calculées ensemble sur la grille des scores), règlement (perdu dès qu'une sélection rate).
- Essai réel sur la branche test : combiné Levante gagne + moins de 4,5 buts (21/10, 3-1) réglé « gagné », +950 FCFA pour 500 à 2,90 ; ligne d'essai supprimée ensuite.
- Erreur : la sauvegarde de prod lancée AVANT la migration a échoué (le nouveau code lit la colonne `selections`). Sans conséquence (0 pari en prod, vérifié) ; sauvegarde refaite après. Leçon : sauvegarder avec l'ancien code, ou migrer avant de changer le code de lecture.

## Ligue Conférence (22/10/2026)
- Code `ECL`, source Wikipédia (`scripts/maj_europe.py`, saisons 2024-25 à 2026-27 : 332 matchs joués, 80 à venir), coupe européenne du modèle global (`COUPES`), finale sur terrain neutre, cotes Pinnacle (OddsPapi 34480).
- 6 alias ajoutés (Heidenheim, Lausanne, Mjallby, St Truiden, Guimaraes, Buyuksehyr) ; les 42 autres clubs jouent dans des championnats non couverts : niveau commun estimé, d'où l'intérêt des cotes du marché.
- Premier relevé Pinnacle (22/10, 19:4x) : 0 match (journée en cours, la suivante pas encore cotée) ; à vérifier à la prochaine journée.

## Quatre championnats ajoutés (22/10/2026)
- 2. Bundesliga (`BL2`, D2, 1 908 matchs, corners), Chine (`CHN`, 3 032), Japon (`JPN`, 4 633), Irlande (`IRL`, 2 733) : football-data, cotes Pinnacle (OddsPapi 44, 649, 196, 192). Shamrock Rovers et Shelbourne (Ligue Conférence) sont désormais reliés à leur championnat.
- Étudiés et écartés par le propriétaire : Australie, Arabie saoudite, Israël, Islande, Vietnam (pas de source gratuite avec dates et calendrier). Déjà présents : Ligue 2, Liga 2, Danemark, Norvège, Suisse.
- Calendrier de ces championnats : seulement les matchs publiés par football-data quelques jours avant (pas de calendrier de saison gratuit).
- Correctif : `maj_calendrier` gardait un calendrier incomplet quand une des deux sources ne répondait pas ; il conserve maintenant les matchs précédents de la source muette (essai avec panne simulée).

## Forme récente et confrontations directes (25/10/2026) — NON ADOPTÉES
- Demande du propriétaire après Man United – Bournemouth (0-3). `scripts/mesure_forme.py` : sur le pronostic de l'app (25 % modèle + 75 % marché), correction par la forme (écart au modèle sur les 6 derniers matchs) ou par les confrontations directes (4 dernières, 4 ans), réglée sur 2024-25, testée sur 6 189 matchs : log loss 0,9948 contre 0,9947, bons pronostics identiques (51,1 %). Coefficients réglés presque nuls (+0,006 et +0,030) : le marché intègre déjà ces informations. `docs/mesures/2026-10-25_forme_face_a_face.txt`.

## Tirs, tirs cadrés, fautes, « plus grand nombre » (25/10/2026)
- Colonnes HS/AS, HST/AST, HF/AF conservées (15 championnats). `kateni/statistiques.py` (même méthode que les corners). Mesure `docs/mesures/2026-10-25_stats.txt` (test 2025-26, 6 200 matchs) : meilleur que la moyenne du championnat pour chaque statistique ; « plus grand nombre » bien calibré (bons pronostics : tirs 66 %, tirs cadrés 60 %, corners 58 %, fautes 57 %).
- Affichés dans le détail, les listes d'événements, Cotes Betclic (onglet « Tirs et fautes », « plus grand nombre de corners »), Mes paris ; réglés automatiquement.
- Corners de la 1re mi-temps : pas de source gratuite, non fait.

## Live automatique (25/10/2026)
- `kateni/scores_direct.py` : scores, minute et cartons rouges des matchs en cours (tableau public ESPN, gratuit, non officiel ; 28 compétitions de Kateni, pas la Pologne). Rattachement aux noms de Kateni par le calendrier puis par les équipes connues (essai réel : 22/22 matchs rattachés après l'alias « Ajax Amsterdam »).
- Page Live : cartes « En direct » avec score et prédiction live, rafraîchies chaque minute (`st.fragment(run_every=60)`), « Détail » pré-remplit score, minute, rouges ; matchs commencés sans score : saisie à la main ; source muette : message et saisie à la main.
- Piège : un bouton dans un fragment ne relance que le fragment ; `st.rerun()` explicite pour ouvrir l'analyse.

- Live, suite (25/10) : statistiques du moment lues à la source (corners, tirs, tirs cadrés, fautes) ; `statistiques.marches_stat_live` (lignes restantes et « plus grand nombre » avec l'écart actuel, part du match restante = profil des buts) ; résumé et liste « Ce qui peut encore arriver » complets en direct.

## Page Kamikaze (25/10/2026)
- Demande du propriétaire : seulement « victoire du favori » et « favori gagne ou nul », classés du plus sûr au moins sûr. `app_pages/kamikaze.py` ; fiabilité mesurée par `scripts/mesure_kamikaze.py` (6 189 matchs de championnat, pronostic 25 % modèle + 75 % marché) : `docs/mesures/kamikaze_fiabilite.json`. Bien calibré, légèrement prudent pour les gros favoris (annoncé 74 % → arrivé 80 % ; gagne ou nul annoncé 92 % → arrivé 96 %).
- Mesure faite avec les cotes d'ouverture et le modèle global : un match sans cotes porte la pastille « modèle seul, moins sûr ».

- Kamikaze refaite (27/10) à la demande du propriétaire (cartes « Scénario 1/2/3 ») : « Solides » = matchs où victoire du favori ≥ 60 %, gagne ou nul ≥ 80 % et un scénario de corners ≥ 70 % (ligne la plus probable sans dépasser 85 %) ; « Kamikaze » = trois scénarios à 50-60 % (choix du propriétaire : « une chance sur 50 ou 60 » = 50-60 %), un par famille : résultat, buts, corners (sinon tirs/fautes). Chance des trois ensemble affichée (même match calculé ensemble).
- Scénarios spéciaux (27/10), affichés sous les solides : par match, le scénario le plus inhabituel de chaque famille (toute la bibliothèque d'événements) avec chance 33-50 % (cote juste 2 à 3) et au moins 1,25 fois la chance moyenne du même scénario sur tous les matchs des 7 prochains jours ; trois familles différentes ; matchs solides en premier, 10 matchs au plus. Aucun changement du modèle (sélection seulement), donc pas de nouvelle mesure ; les chances restent celles du modèle calibré.

## Accès par code (29/10/2026)
- Demande du propriétaire : donner Kateni à 1-2 camarades, chacun avec son code, impossible à partager. Plan validé point par point. `kateni/acces.py` (codes, empreintes scrypt, sessions, anti-essais), `kateni/connexion.py` (page de code, revérification toutes les 60 s), `app_pages/acces.py` (propriétaire : créer, couper, rétablir, éjections), migration `db/003_acces.sql` (tables `acces`, `acces_echecs`, colonne `paris.utilisateur`, défaut « proprietaire »). Appliquée sur test puis prod (sauvegarde avant et après : 1 pari conservé).
- `PostgresStore.pour(utilisateur)` : chaque personne ne lit, ne règle et ne supprime que ses paris ; bankroll par personne. Sur le Mac, `KATENI_LOCAL=1` (lanceur) : propriétaire sans code.
- Piège revu : la sauvegarde d'avant migration lisait la nouvelle colonne ; `lire()` vérifie maintenant si la colonne existe.
- Supprimer un camarade (29/10) : page Accès, bouton « Supprimer » avec confirmation ; efface son accès et tous ses paris (jamais le propriétaire). `Acces.supprimer`, testé sur la branche test.
- Reste à faire par le propriétaire : Reboot, `Code_proprietaire.command`, passer l'app en publique dans Streamlit Cloud, puis créer les codes des camarades dans Accès.

## Lot du 07/11/2026 : foot (demandes du propriétaire)
- Page Kamikaze supprimée (fichier, menu, guide). Mesure `scripts/mesure_kamikaze.py` et son JSON gardés.
- Marchés retirés de l'app : tous les corners (`config.CORNERS_PROPOSES = False`, modèle gardé), les fautes, l'option « égalité » de « plus de tirs » (`statistiques.PROPOSEES`, `SANS_EGALITE`). Restent : tirs et tirs cadrés. Les anciens paris sur ces marchés se règlent toujours.
- « Une des deux équipes gagne (A ou B) » : libellé de la double chance 12, mise en avant dans le détail et en tête de l'onglet Double chance.
- A-League (Australie) ajoutée : scores ESPN jour par jour (`maj_donnees.maj_espn`, `ESPN_FOOT`), calendrier 4 semaines (`a_venir_espn`), direct ESPN. 514 matchs depuis 2023-24, sans cotes. Mesure 2025-26 (168 matchs) : modèle seul moins bon que les fréquences du championnat (log loss 1,0976 contre 1,0922) ; mélange 50/50 meilleur (1,0860) → `config.PART_MODELE = {"AUS": 0.5}` appliqué à la grille des scores (`ui.matrice_match`). Réglage et mesure sur le même petit échantillon : à revérifier en fin de saison. Le Live n'applique pas ce mélange.
- Ukraine et Vietnam : aucune source gratuite fiable avec dates ; abandonnés (choix du propriétaire).

## Basket (07/11/2026)
- Sources gratuites sans clé : NBA (tableau des scores ESPN, un jour à la fois), EuroLeague et EuroCup (API officielle publique `api-live.euroleague.net`). `scripts/maj_basket.py` → `basket_resultats.csv` (4 265 matchs depuis 2024-25, score par quart-temps) et `basket_a_venir.csv` ; ajouté au robot quotidien.
- Modèle `kateni/basket.py` : attaque/défense par équipe + avantage du terrain par ligue, moindres carrés pondérés dans le temps ; écart et total en loi normale. Réglage janvier-juin 2025 (demi-vie 60 j, rappel 2), mesure 2025-26 sur 1 849 matchs : log loss vainqueur 0,613 contre 0,681 naïf, 66,7 % de bons vainqueurs, calibré (annoncé 72 % → 74 %, 85 % → 86 %). Écarts-types élargis de 8 % (écart) et 6 % (total) selon le rapport mesuré (`docs/mesures/2026-11-07_basket.txt`).
- « Pourquoi ce pronostic ? » (07/11) : `affichage.explication`, en tête du détail de chaque match : favori, forme des 5 derniers matchs (résultats réels), buts attendus, accord ou désaccord modèle/marché. Rien d'inventé (pas d'actualité ni de blessés) ; demandé après la synthèse des sites concurrents.
- Page `app_pages/basket.py` : ligue, jour, carte par match (favori, score attendu, total, écart), « Toutes les prédictions » (vainqueur, temps réglementaire, handicaps, totaux, points par équipe, 1re mi-temps, 1er quart-temps, écart final, pair/impair = 50 %), simulation libre. Pas encore : paris basket dans Mes paris, live basket, cotes du marché.

## Lot du 08/11/2026 : design « Nuit de match » et 5 championnats
- Design choisi par le propriétaire parmi trois maquettes (`docs/maquettes_design.html`) : thème sombre (`.streamlit/config.toml`), barre du haut sombre avec page active vert gazon, halos de projecteurs, titres Oxanium, barre de chances tricolore (`affichage.barre_chances`, aussi sur le basket).
- Argentine, Brésil, Mexique, Finlande (football-data `new/`, avec cotes) et Russie (ESPN, football-data arrêté en août 2026) ajoutés. Mesure (`scripts/mesure_ligue.py`, `docs/mesures/2026-11-08_nouveaux_championnats.txt`, août 2025-octobre 2026) : le modèle seul bat la prédiction naïve partout sur le 1N2 (log loss ARG 1,061 / 1,085 ; BRA 1,005 / 1,046 ; MEX 1,027 / 1,072 ; FIN 1,023 / 1,070 ; RUS 0,976 / 1,078) ; le mélange avec la moyenne dégrade le 1N2 → aucune correction (`PART_MODELE` inchangé). Russie : calibration moins bonne aux extrêmes (seulement 496 matchs pour apprendre).

## Lot du 11/11/2026 : sélections nationales, calendrier du basket, fiabilité par pari
- Sélections nationales (code INT) : résultats depuis 2016 de la base publique martj42 (GitHub, gratuite) + 45 derniers jours ESPN (17 compétitions : amicaux, Ligue des nations, qualifications CDM/CAN/Euro/Asie, CONCACAF…), calendrier 14 jours ESPN avec terrain neutre (`ui.neutre_du_match`). Matchs sur terrain neutre appris à part (« INTN », sans avantage du terrain). Mesure (913 matchs, août 2025-oct. 2026) : 61 % de bons pronostics contre 48,7 % naïf, log loss 0,873 contre 1,044 ; un peu prudent aux extrêmes (annoncé 76 % → 83 %). `docs/mesures/2026-11-11_selections.txt`.
- Basket : calendrier comme le foot (jour précédent/suivant, date, aujourd'hui) ; jours passés = pronostic recalculé avec les seuls matchs d'avant ce jour + résultat (vu juste / raté) + bilan du jour.
- Fiabilité par type de pari (`scripts/mesure_marches.py`, 11 602 matchs) : double chance, nombre de buts, résultat et « une équipe marque » bien calibrés ; « les deux équipes marquent » trop confiant au-dessus de 60 % (annoncé 72 % → 65 %). `docs/mesures/2026-11-11_fiabilite_par_pari.txt`.
- Correction de « les deux équipes marquent » (demande du propriétaire) : `marches.calibrer`, p' = sigmoïde(0,635·logit(p) + 0,070), réglée sur 2024-25, mesurée sur 11 602 matchs : log loss 0,6854 → 0,6831, chances désormais justes (annoncé 62 % → arrivé 64 %). `scripts/mesure_btts.py`.

## Erreurs et décisions (pour le bilan)
| Symptôme | Cause | Correction |
|---|---|---|
| La Liga et la Bundesliga « perdent » environ 70 matchs à la mise à jour | les anciens fichiers comptaient deux fois les matchs de 2025-26 (noms Understat et football-data mélangés : « RasenBallsport Leipzig » et « RB Leipzig ») | nouvelle source unique ; noms unifiés par alias |
| Scores de C1 non lus | Wikipédia écrit certains scores avec le signe moins « − » (U+2212) | expression régulière `[–−-]` |
| Paris jamais réglés (test rouge) | la sélection « 1 » du 1N2 relue comme le nombre 1 depuis le CSV | lecture en texte, puis conversion explicite des colonnes numériques |
| LASK, Viking « moyens » face à des clubs de Ligue 1 | rappel vers la moyenne générale pour des clubs sans championnat couvert | niveau de base estimé pour ces clubs |
| Explications de configuration de Neon jugées confuses (fichier à éditer à la main) | trop d'étapes manuelles | outil `scripts/neon_connexion.py` : copier dans Neon, puis une commande |
| Compte Neon géré par Vercel : « New project » bloqué ; seuls les projets de l'ONG visibles | organisation Neon créée par l'intégration Vercel de l'ONG | organisation Neon personnelle ; ne jamais mettre Kateni dans les bases de l'ONG |
| L'assistant a copié tout le dossier du projet (secrets compris) dans son dossier temporaire et fait un `git stash` inutile | commande composée écrite trop vite | copie supprimée aussitôt (jamais sortie du Mac), état Git vérifié ; règle : ne jamais copier le dossier du projet, toujours partir d'un `git clone` (sans secrets) |
| Adresses Neon (avec mot de passe) collées dans le Terminal, puis bloc de secrets remplacé par du texte du Terminal (« Invalid TOML ») | trop de commandes à taper et à copier pour un propriétaire non développeur ; message de l'outil ambigu (contenait « [neon] ») | mots de passe réinitialisés sur les deux branches ; fichiers à double-cliquer `Neon_production.command`, `Neon_test.command`, `Secrets_Streamlit.command` ; messages sans ambiguïté |
| « Les 2 équipes marquent » : le propriétaire croyait devoir répondre oui/non | cases Oui/Non sans explication : elles attendaient la cote de chaque choix | chaque ligne = un choix avec les mots de Betclic, sa cote minimale et une case « Cote Betclic » |
| « Chance selon Kateni » 43 % puis 32 % au verdict | même nom pour le modèle seul et le mélange modèle + marché | « chance selon le modèle » / « chance retenue » |
| En ligne, `ImportError` sur les 4 pages après la mise à jour du design (local OK, GitHub à jour) | Streamlit Cloud recharge les pages après un `git push` mais garde en mémoire les anciens modules `kateni/*` | **Reboot app** (Manage app > ⋮ > Reboot) après toute mise à jour qui modifie `kateni/` ; à reporter dans `starter` (stack Streamlit) |
| Le propriétaire ne retrouvait plus son projet (« même l'ancien modèle faisait mieux ») | l'assistant a réorganisé l'app autour des cotes au lieu de la prédiction, sans le valider avec lui | page Prédictions en premier ; mesure des deux modèles avant de conclure ; règle : **faire valider tout changement de parcours principal avant de le coder** |
| Calendrier `a_venir.csv` vidé | relances répétées du script → Wikipédia renvoie 429 ; le script réécrivait le calendrier même sans données | restauré depuis Git ; pause + nouvel essai ; calendrier conservé si une page échoue ; test `test_maj_europe_ne_vide_jamais_le_calendrier` |
| Alias proposé « Red Star Belgrade » → « Red Star » | rapprochement automatique de noms (Red Star FC = Ligue 2 française) | refusé : les alias sont vérifiés à la main |
| L'assistant a d'abord jugé « trompeuse » la part de 2e mi-temps mesurée (0,539) | hypothèse non vérifiée (modèle surestimant les buts) | vérifiée puis réfutée (échelle 0,996) : la valeur mesurée est cohérente avec l'effet du score ; règle : vérifier une hypothèse avant de l'écarter |
| Cases « None » dans les tableaux | affichage par défaut de Streamlit pour une valeur manquante (pas un problème de type) | `st.dataframe(..., placeholder="–")` |
| Le modèle ne bat pas le marché | fait mesuré, pas un bug | Kateni s'ancre sur les cotes saisies ; peu de paris proposés |

## À faire
- **Propriétaire** : ce soir, saisir les cotes Betclic des matchs de C1 et enregistrer les paris en **fictif** ; demain, « Mettre à jour les données » dans Mes paris pour les régler.
- **Assistant, lot 1** : calibrer le live sur les mi-temps et les minutes des buts ; régler ρ, la demi-vie et le xG par backtest ; backtest des marchés plus/moins 2,5 et les deux équipes marquent ; piste « comparer Betclic à une cote de référence (Pinnacle) » via une API de cotes gratuite.
- **Assistant, lot 2** : base en ligne + Streamlit Cloud privé. Lot 3 : nettoyage des anciens scripts (après accord).

## 11/11/2026 — Basket : EuroLeague et EuroCup réapparaissent
- Cause 1 : une équipe était « connue » à partir de 5 matchs *pondérés par l'âge* ; en début de saison, les équipes d'EuroCup (6 matchs récents) n'y arrivaient pas → « pas de pronostic ». Désormais : 5 vrais matchs joués.
  Mesure 2025-26 (docs/mesures/2026-11-11_basket_equipes_connues.txt) : 1 916 matchs pronostiqués au lieu de 1 849, bons vainqueurs 66,8 % (avant 66,7 %), calibration inchangée ; EuroCup 65,4 % (avant 64,0 %).
- Cause 2 : un match commencé disparaissait de la page jusqu'à l'arrivée de son résultat. Désormais, tous les matchs du jour restent affichés.
- Basket : menu « Championnat » comme au foot (NBA / EuroLeague / EuroCup / Tous), avec le nombre de matchs du jour ; le choix est gardé en changeant de page ; « Jour suivant/précédent » saute aux jours de la ligue choisie ; bilan « bon vainqueur » aussi pour les matchs déjà terminés aujourd'hui.
- Vérification complète du 11/11 : 9 pages sans erreur ; foot : 2 961 matchs publiés sur 15 jours, tous pronostiqués ; sélections : pas de trou (fenêtre d'octobre finie le 07/10, reprise le 12/11).

## 24/11/2026 — Onglet Football, lignes de pari lisibles, détail du basket
- Onglet « Prédictions » renommé « Football ».
- Détail du foot : buts de chaque équipe, tirs et tirs cadrés en « plus de x,5 » (au lieu de moyennes à virgule).
- Bug corrigé : « Une des deux équipes gagne » et la double chance du détail utilisaient le modèle seul ; ils utilisent maintenant le pronostic affiché (modèle + marché). Mesure (11 602 matchs) : chiffre bien calibré (annoncé 82 % → arrivé 81 % ; 88 % → 87 %).
- Basket : « Détail du pronostic » (pourquoi, forme sur 5 matchs, vainqueur, temps réglementaire, handicap, total, points de chaque équipe, 1re mi-temps, écart).
- Forme sur les 7 derniers matchs (foot et basket) + bilan réel de la saison : l'équipe qui reçoit à domicile, l'équipe qui se déplace à l'extérieur (début de saison = après la dernière coupure de plus de 40 jours).
- Avantage du terrain propre à chaque équipe, basket : mesuré, NON adopté (2025-26 : 66,7 % de bons vainqueurs contre 66,8 % ; `docs/mesures/2026-11-24_basket_terrain_par_equipe_NON_ADOPTE.txt`). Déjà non adopté au foot le 21/10. L'avantage par ligue reste, et l'app l'indique comme « mesuré sur toutes les équipes de la ligue ».
- Foot, 1re mi-temps ajoutée (mesurée : 44,2 % de bons résultats à la mi-temps contre 40,3 % naïf sur 6 189 matchs, calibrée ; `docs/mesures/2026-11-24_mi_temps_foot.txt`).
- Foot, enchaînements (match 3 jours avant ou moins) : mesuré, NON adopté (50,9 % → 51,0 %, bruit ; `docs/mesures/2026-11-24_repos_foot.txt`).
- « Bon pari seulement si Betclic paie plus de… » (cote juste) sur chaque carte foot et basket.
- Basket : calcul en matrice creuse (prêt pour la NCAA), terrain neutre, options mesurables (enchaînements, écarts-types par ligue) désactivées tant qu'elles ne sont pas mesurées.
- Basket : nouvelles ligues NBL (Australie), WNBA, NCAA (ESPN, gratuit). Mesure juil. 2025-nov. 2026 (`docs/mesures/2026-11-24_basket_v2.txt`) : les 6 ligues battent le naïf (NCAA 70,8 % de bons vainqueurs, WNBA 66,2 %, NBL 60,2 %). FIBA sélections : qualifications absentes de la source gratuite.
- Basket : NCAA ajustée sans les équipes presque absentes (avantage du terrain 12 → ~7 points ; log loss NCAA 0,5706 → 0,54) et avec ses propres écarts-types ; élargissement réglé par période (match 1,06 ; mi-temps 1,31 ; quart-temps 1,60).
- Basket : enchaînements (match la veille) et écarts-types par ligue mesurés, NON adoptés. Terrain neutre pris en compte (tournois NCAA).
- Basket : cotes du marché (DraftKings via ESPN) enregistrées à chaque passage du robot dans `basket_cotes.csv`, pour mesurer plus tard le mélange modèle + marché (pas d'historique gratuit).

## 24/11/2026 — Analyse complète, pronostic foot tiré du marché
- Remesure du poids du modèle (`scripts/mesure_poids_marche.py`, 6 189 matchs) : le marché seul bat tout mélange (1N2 0,9930 contre 0,9945 pour 25 % modèle ; +2,5 buts 0,6760 contre 0,6766), sur le réglage et sur le test.
- Les autres paris calculés à partir des buts attendus implicites dans les cotes sont tous plus justes (`scripts/mesure_marche_derives.py`) : les deux marquent 0,6856 → 0,6837, domicile marque 0,5118 → 0,5040, extérieur marque 0,5842 → 0,5769, +1,5 0,5400 → 0,5343, +3,5 0,6062 → 0,5986, mi-temps 1,0448 → 1,0366.
- Adopté : quand les cotes Pinnacle/Bet365 existent, tout le pronostic part du marché (`POIDS_MODELE_PRONOSTIC = 0`). `POIDS_MODELE = 0.25` reste pour la décision sur les cotes Betclic saisies (sinon aucun pari ne serait jamais proposé).
- **Sauvegarde : premier vrai test de restauration** (`python3 scripts/db.py restaurer-test FICHIER`, dans une table temporaire de la base test, la prod n'est jamais touchée). Il a trouvé un défaut : dans le fichier, « vide » et « absent » s'écrivaient pareil, et la restauration échouait (colonne obligatoire). Corrigé (`\N` pour les cases absentes ; les anciennes sauvegardes restent restaurables). Restauration vérifiée identique au fichier, ancien et nouveau format.
- **Sentinelle des données** (`kateni/sentinelle.py`, lancée par le robot) : alerte si un championnat en saison ne reçoit plus de résultats (plus de max(10 j, 3 × l'écart habituel), et le championnat jouait l'an dernier à la même période ; trêve générale = pas d'alerte). Rejouée sur le 23/11 : aurait signalé 8 des championnats bloqués ; aucune fausse alerte aujourd'hui ni pendant les trêves. Affichée au propriétaire en haut du Calendrier.
- **Nouvelle page « Mon coupon »** (`app_pages/coupon.py`, `kateni/coupon.py`) : capture d'un coupon Betclic → lecture par Tesseract (gratuit, `packages.txt` sur Streamlit Cloud) → rapprochement avec le calendrier → tableau corrigeable (match, pari, cote) → analyse avec les chiffres de la page Football (cotes du marché du calendrier) : verdict Solide/Correct/Risqué, bien/mal payé, pari plus sûr sur le même match ; combiné : chance que tout passe, cote juste, espérance, maillon faible ; enregistrement dans Mes paris. Testé sur un texte de coupon (test automatique) et à la main dans l'app ; la lecture d'une vraie capture reste à vérifier avec un coupon réel.
- « Mon coupon » testé de bout en bout : lecture Tesseract sur Linux (comme Streamlit Cloud, `.github/workflows/test-lecture-coupon.yml`, faux coupon `tests/donnees/coupon_test.png` : lecture correcte) ; dans l'app, dépôt d'une capture → 3 sélections reconnues → analyse → enregistrement (base test, coupons d'essai effacés ensuite). Corrigé : message d'enregistrement caché dans la section repliée ; suggestion « double chance avec la même équipe » en premier. Reste : une vraie capture Betclic CI.
- « Mon coupon », premier vrai coupon Betclic CI (25/11/2026) : la vraie mise en page écrit le match AVANT le pari et la cote (ma capture de test faisait l'inverse) → décalage d'une ligne ; cotes lues « 1 16 » ; « + de 1,5 » / « +de2,5 » ; « Atlético Madrid » non rapproché de « Ath Madrid ». Corrigé : sens de lecture détecté, cotes sans virgule, signes + / −, noms de la source en plus des noms de Kateni. Test automatique avec le texte du vrai coupon : 5 sélections sur 5. Cote totale toujours recalculée depuis les cotes corrigées (alerte si elle diffère de celle lue sur la capture). Vérifié (AppTest) : une correction de pari ou de cote change bien l'analyse.

## 25/11/2026 — Ménage
- Supprimés (inutilisés) : `kateni_engine.py`, `kateni_predict.py`, `kateni_backtest_v2.py`, `kateni_fetch_xg.py`, `kateni_parse_cl_el.py`. Gardé : `kateni_add_result.py` (saisie de secours, citée par le robot). Le test de fidélité de `modele_v1` garde les valeurs de l'ancien moteur, relevées avant suppression.
- `numpy==2.3.3` figé : le robot et Streamlit Cloud installaient numpy 2.5.5 (non testé, avertissements « generic unit » annonçant de futures erreurs).
- Failles connues (base OSV, 25/11/2026) : aucune pour les 9 bibliothèques de `requirements.txt`.
- Mac : pièces Homebrew laissées par l'essai Tesseract retirées quand plus rien ne les utilise ; cache vidé (1,1 Go).
- **Basket dans « Mon coupon »** : matchs de basket des 10 prochains jours (🏀), paris Vainqueur, Handicap, Total de points, Points d'une équipe (avec la ligne, ex. 221,5), lecture sur la capture (`basket.pari_lu`), chances du modèle de basket (mêmes écarts-types que la page Basket), suggestions plus sûres, chance du combiné foot + basket (basket supposé indépendant). Règlement automatique des sélections de basket d'un combiné (`reglement.resultat_basket`, `basket.regler_selection` ; ligne tombée pile = remboursée). Pari très peu probable (< 30 %) : Kateni dit qui il voit gagner. Tests : chances cohérentes avec la page Basket, règlement, lecture ; page testée avec un coupon foot + basket (AppTest).
- Deuxième vrai coupon (25/11/2026) : « Bayern Munich 163 » (virgule perdue) → la cote totale « Mise F 3,69 » était prise pour la cote du pari (combiné affiché +61 %, faux). Corrigé : cotes collées « 163 » = 1,63 ; lignes du bas du coupon (mise, gain, total) jamais lues comme cote d'un pari ; « Mise … 3,69 » lu comme cote totale (alerte si les cotes du tableau ne la donnent pas) ; alerte « cote à vérifier » si une cote dépasse de plus de 50 % la cote juste.

## 25/11/2026 — Onglet « Mes paris » supprimé, page Bilan = fiabilité
- Demande du propriétaire : noter ses paris ne lui sert pas → onglet « Mes paris » supprimé (`app_pages/mes_paris.py`), ainsi que les boutons « enregistrer » (Mon coupon, Cotes Betclic, Live). Les données de la base ne sont pas effacées.
- Inquiétude du propriétaire : un pari à 82 % perdu (Slavia – Villarreal, plus de 1,5 but). Fiabilité remesurée avec la méthode actuelle (cotes du marché ; `scripts/mesure_fiabilite_actuelle.py`, 6 189 matchs) : tous les types de pari sont justes (ex. plus de 1,5 but annoncé 82 % → passé 83 % sur 1 186 paris ; nombre de buts 85 % → 86 % sur 6 027). Page Bilan : tableau « Kateni dit-il vrai ? » + exemple du Slavia + backtest.
- 04/12/2026 : sentinelle, 2 fausses alertes (EuroCup sans match du 19/11 au 07/12, Ligue 2 sans match du 24/11 au 03/12). Corrigé : pas d'alerte si la source annonce déjà un match de la compétition dans les 10 prochains jours (la source fonctionne, c'est une pause du calendrier). Test : alerte maintenue si le prochain match annoncé est lointain.

## 05/12/2026 — Basket : Kateni face au marché (lot basket-ncaa-marche)
- t1, mesure (`scripts/mesure_basket_marche.py`, `kateni/basket_marche.py`, `docs/mesures/2026-12-05_basket_marche.txt`) : NCAA 428 matchs avec cotes DraftKings, vérification à partir du 29/11 : marché seul 0,4762 de log loss, modèle seul 0,5047 ; désaccords : l'équipe de Kateni gagne 46 % (52 matchs) ; cote ≥ 2,20 : 33 % (21 matchs). **Décision : NCAA = marché seul (0 % de modèle) quand les cotes existent ; NBA = 50 % (69 matchs seulement, à remesurer).** Part retenue écrite dans `docs/mesures/basket_marche.json`.
- t2 : page Basket et Mon coupon tirent le pronostic des cotes relevées (`basket_marche.ajuster_au_marche`, badge « Cotes du marché », détail « Modèle Kateni seul » + écart) ; sans cotes, identique.
- t3, début de saison NCAA (`scripts/mesure_basket_saison.py`) : rappel entre saisons 30 % / 60 % et demi-vie 30 j, tous moins bons que l'actuel en vérification (0,5295 / 0,5417 / 0,5723 contre 0,5212) → **NON ADOPTÉ** (`docs/mesures/2026-12-10_basket_saison_NON_ADOPTE.txt`). Options gardées dans `basket.ajuster`, désactivées.
- t4 : avertissement « Le marché n'est pas d'accord avec le modèle » (écart ≥ 15 points) sur la page Basket et dans Mon coupon ; taux mesuré cité seulement pour des vainqueurs opposés (NCAA : marché raison 54 % sur 52 matchs) ; badge « Outsider : le marché la voit perdante » (cote ≥ 2,20, marché < 50 %).
- t5 : page Bilan, section « Basket : Kateni dit-il vrai ? » (`scripts/mesure_fiabilite_basket.py` → `docs/mesures/fiabilite_basket.json`) : NCAA 72 % de bons vainqueurs, annoncé 89 % → arrivé 89 % ; NBL trop sûre en tranche 65-80 % (71 % → 61 %) ; tableau Kateni contre le marché (t1).

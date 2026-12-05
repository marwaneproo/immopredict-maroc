# 🔍 Analyse du projet — ImmoPredict Maroc

> Document d'analyse technique généré le **25/07/2026**
> Branche : `main` · Dernier commit : `ff0a4c51`
> Objet : description de chaque partie du projet + suggestions d'amélioration

---

## 📌 Vue d'ensemble

**ImmoPredict Maroc** est une application web **Streamlit** d'estimation de prix immobiliers au Maroc,
développée dans le cadre d'un **PFE Data Science**. Elle s'appuie sur un modèle **CatBoost** entraîné
sur ~37 000 annonces couvrant 6 villes et 60 quartiers, sur la période 2020–2026.

| Élément | Valeur |
|---|---|
| Langage / stack | Python 3.11, Streamlit, Plotly, CatBoost, scikit-learn, category_encoders |
| Lignes de code applicatif | ~390 lignes (hors dépendances) |
| Modules Python | 5 (`app.py`, `config.py`, `utils/` × 3) |
| Dataset | 36 973 lignes × 24 colonnes (5,9 Mo) |
| Modèle | CatBoost sur `log(prix)` — R² = 0,979 / MAPE = 8,85 % |
| Pages prévues | 7 · **Pages implémentées : 3** (43 %) |
| Déploiement | Devcontainer / GitHub Codespaces (port 8501) |

### État d'avancement

```
Dashboard              ████████████████████  100 %
Estimation             ████████████████████  100 %
Comparaison modèles    ████████████████████  100 %
Analyse du marché      ░░░░░░░░░░░░░░░░░░░░    0 %   (placeholder)
Explainable AI         ░░░░░░░░░░░░░░░░░░░░    0 %   (placeholder)
Insights               ░░░░░░░░░░░░░░░░░░░░    0 %   (placeholder)
Carte                  ░░░░░░░░░░░░░░░░░░░░    0 %   (placeholder, coords déjà prêtes)
```

### Architecture actuelle

```
                        ┌──────────────────────────┐
                        │        app.py            │  Interface + routeur
                        │  (UI, CSS, 7 pages)      │
                        └───────────┬──────────────┘
                                    │
              ┌─────────────────────┼─────────────────────┐
              ▼                     ▼                     ▼
     ┌────────────────┐   ┌──────────────────┐   ┌─────────────────┐
     │  config.py     │   │ utils/           │   │ utils/          │
     │  constantes    │   │ data_loader.py   │   │ prediction.py   │
     │  couleurs, GPS │   │ (cache Streamlit)│   │ (métier, pur)   │
     └────────────────┘   └────────┬─────────┘   └────────┬────────┘
                                   │                      │
                          ┌────────▼────────┐    ┌────────▼─────────┐
                          │ data/*.csv      │    │ models/*.pkl     │
                          │ 36 973 annonces │    │ CatBoost + enc.  │
                          └─────────────────┘    └──────────────────┘
```

---

## 1. `app.py` — Point d'entrée, navigation et pages

### Description

Fichier unique de **248 lignes** qui contient à la fois :
- la configuration Streamlit ([app.py:22-23](app.py#L22-L23)) ;
- une feuille de style CSS injectée en `unsafe_allow_html` ([app.py:26-55](app.py#L26-L55)) — cartes KPI, bandeau « hero », carte de prix, encadrés d'info ;
- la barre latérale de navigation par `st.radio` ([app.py:62-73](app.py#L62-L73)) ;
- les 3 pages implémentées + 1 fonction placeholder ;
- un routeur `if/elif` en fin de fichier ([app.py:244-247](app.py#L244-L247)).

**Pages implémentées :**

| Page | Lignes | Contenu |
|---|---|---|
| 🏠 Dashboard | [79-126](app.py#L79-L126) | 6 KPI (annonces, prix moyen/médian, prix/m², surface, villes, quartiers) + barres du prix médian par ville + camembert des types de biens + courbe d'évolution annuelle du prix/m² |
| 💰 Estimation | [132-184](app.py#L132-L184) | Formulaire 11 champs (ville, quartier lié, type, standing, surface, chambres, SDB, étage, 3 équipements) → prix estimé, prix/m², fourchette ±10 %, score qualité /100 |
| 🏆 Comparaison modèles | [190-233](app.py#L190-L233) | Tableau + 2 graphiques comparant 7 algorithmes (R², MAE, RMSE, MAPE) |

### ⚠️ Points d'attention

1. **Fichier monolithique.** Le README annonce un dossier `pages/` (« une page par fichier ») qui n'existe pas. Chaque nouvelle page va allonger `app.py`, qui dépassera vite les 600–800 lignes.
2. **Résultats des modèles codés en dur** ([app.py:196-204](app.py#L196-L204)). Les métriques proviennent du notebook Colab et sont recopiées manuellement : elles peuvent diverger silencieusement du modèle réellement embarqué dans `immo_artifacts.pkl`.
3. **R² = 0,98 écrit en dur dans le titre** de la page Estimation ([app.py:134](app.py#L134)) — même problème de désynchronisation.
4. **Chargement global** : `load_data()` et `load_model()` sont exécutés à l'import ([app.py:58-59](app.py#L58-L59)), donc pour *toutes* les pages, même celles qui n'utilisent ni l'un ni l'autre.
5. **`use_container_width`** est déprécié dans les versions récentes de Streamlit (remplacé par `width="stretch"`) → futurs warnings à l'exécution.
6. **Routeur fragile** : la navigation repose sur la comparaison de chaînes contenant des emojis. Un simple changement de libellé casse le routage sans erreur explicite.

### 💡 Suggestions

- **Migrer vers le multipage natif de Streamlit** : créer `pages/1_Dashboard.py`, `pages/2_Estimation.py`, etc. — c'est exactement ce que le README promet, et cela supprime le routeur.
  Alternative légère : garder `app.py` comme routeur mais déplacer chaque page dans `views/dashboard.py`, `views/estimation.py`… avec un dictionnaire `PAGES = {"🏠 Dashboard": dashboard.render, ...}`.
- **Externaliser les métriques** dans `data/model_results.json` (ou les stocker directement dans le `.pkl` sous la clé `metrics`), puis les lire à l'affichage. Un seul endroit à mettre à jour après réentraînement.
- **Sortir le CSS** dans `assets/styles.css` chargé via `st.markdown(open(...).read())` — `app.py` redevient lisible.
- **Lazy loading** : ne charger le modèle que dans les pages Estimation / Explainable AI.
- Ajouter un **pied de page** avec version du modèle, date d'entraînement et nom de l'auteur (valorisant en soutenance).

---

## 2. `config.py` — Configuration centrale

### Description

Module de **45 lignes**, sans dépendance externe, qui centralise :
- les chemins (`BASE_DIR`, `DATA_PATH`, `MODEL_PATH`) via `pathlib` — portable Windows/Linux ;
- la palette de couleurs (8 teintes) et la séquence Plotly (`PLOTLY_SEQ`) ;
- les coordonnées GPS des 6 villes (`VILLES_COORDS`) ;
- les métadonnées de l'application (titre, icône, tagline).

C'est la partie la plus propre du projet : source de vérité unique, bien documentée.

### ⚠️ Points d'attention

- `VILLES_COORDS` est **défini mais jamais utilisé** ([config.py:32-39](config.py#L32-L39)) : il attend la page Carte.
- Aucune notion d'**environnement** (dev / prod) ni de variables d'environnement.
- Les seuils métier (fourchette ±10 %, coefficients du score qualité) sont dans `prediction.py`, pas ici — la « source unique » est donc partielle.

### 💡 Suggestions

- Ajouter les **constantes métier** manquantes : `IC_MARGE = 0.10`, `SCORE_POIDS = {...}`, `ANNEE_REF = 2026`.
- Prévoir un `MODEL_VERSION` / `MODEL_TRAINED_AT` affichés dans l'interface.
- Compléter `VILLES_COORDS` si d'autres villes sont ajoutées au dataset (Meknès, Oujda, Tétouan…), et envisager des **coordonnées par quartier** pour une carte réellement fine.
- Charger les chemins depuis des variables d'environnement avec valeur par défaut (`os.getenv("DATA_PATH", BASE_DIR / ...)`) pour faciliter le déploiement Docker.

---

## 3. `utils/data_loader.py` — Chargement des données et du modèle

### Description

38 lignes. Deux fonctions :
- `load_data()` décorée `@st.cache_data` → lit le CSV avec parsing de `date_publication` ;
- `load_model()` décorée `@st.cache_resource` → `joblib.load()` des artefacts.

Les deux vérifient l'existence du fichier et affichent un `st.error` explicite suivi de `st.stop()` — bonne gestion d'erreur pour un utilisateur non technique.

### ⚠️ Points d'attention

1. **Hack `sys.path.append`** ([data_loader.py:15](utils/data_loader.py#L15)) répété aussi dans `visualizations.py`. Symptôme d'une arborescence non packagée ; fonctionne, mais fragile si le répertoire de travail change.
2. **Couplage à Streamlit** : le module importe `streamlit` et appelle `st.error`/`st.stop`. Il ne pourra donc **pas** alimenter la future API FastAPI, contrairement à `prediction.py`.
3. **Pas de validation du schéma** : si le CSV change de colonnes, l'erreur surgira plus tard, dans le dashboard, sous forme de `KeyError` obscure.
4. Le CSV de 5,9 Mo est relu à chaque démarrage à froid ; `parse_dates` sur 37 000 lignes est le poste le plus lent.

### 💡 Suggestions

- Ajouter un `utils/__init__.py` non vide + lancer via `python -m streamlit run app.py`, ou simplement un `pyproject.toml`/`setup.cfg` — cela supprime les `sys.path.append`.
- **Séparer I/O et présentation** : `load_data_raw()` lève une `FileNotFoundError`, et seul `app.py` la traduit en `st.error`. Le module redevient réutilisable côté API.
- **Valider le schéma** à l'entrée (liste de colonnes attendues, ou `pandera`/`pydantic`) avec un message clair.
- **Passer au format Parquet** : `data_national_immobilier.parquet` sera ~5× plus petit et se chargera plusieurs fois plus vite, tout en conservant les types (dont les dates).
- Ajouter un `ttl` au cache si les données doivent un jour être rafraîchies.

---

## 4. `utils/prediction.py` — Couche métier (prédiction)

### Description

68 lignes, **aucune dépendance à Streamlit** — c'est le point fort de l'architecture, conforme à l'objectif annoncé d'alimenter une API.

- `construire_features()` : transforme un dictionnaire d'entrée brute en DataFrame d'une ligne avec les **14 features** attendues, réordonnées via `artifacts["features"]`. Calcule les features dérivées : `standing_num`, `amenities_score`, `superficie_par_chambre`, `ratio_sdb_chambre`, `trimestre`.
- `predire()` : applique le `TargetEncoder` (ville, quartier) puis l'`OrdinalEncoder` (type de bien), prédit `log(prix)`, applique `np.expm1()`, et retourne un dict `{prix, prix_m2, ic_bas, ic_haut, score, standing}`.

### ⚠️ Points d'attention

1. **La « fourchette de confiance » n'en est pas une** ([prediction.py:65-66](utils/prediction.py#L65-L66)) : `ic_bas = prix × 0,90` et `ic_haut = prix × 1,10`. C'est un pourcentage arbitraire, pas un intervalle de prédiction statistique. Or l'interface l'affiche comme « fourchette estimée (±10 %) » — un jury de PFE posera la question.
2. **Score qualité arbitraire** ([prediction.py:55-59](utils/prediction.py#L55-L59)) : `standing × 18 + équipements × 8 + 10`, plafonné à 100. La formule n'est ni documentée ni justifiée, et n'a aucun lien avec le modèle.
3. **Année/mois codés en dur** : `infos.get("annee", 2026)` et `.get("mois", 6)`. En 2027, toute estimation sera silencieusement faite « comme si » on était en juin 2026.
4. **Aucune validation des entrées** : `superficie = 0` provoquerait une division par zéro ; une ville inconnue lèverait une erreur d'encodeur non interceptée. L'interface Streamlit protège aujourd'hui (bornes des widgets), mais une API n'aurait aucun garde-fou.
5. **Pas de gestion des catégories inconnues** (nouveau quartier) explicitée.

### 💡 Suggestions

- **Vrai intervalle de prédiction** — trois options, par ordre de coût croissant :
  - **(a)** dériver l'intervalle des résidus du jeu de test : `± 1,96 × RMSE_log` appliqué dans l'espace log puis `expm1` → intervalle asymétrique réaliste, quasi gratuit ;
  - **(b)** entraîner CatBoost en **régression quantile** (`loss_function='Quantile:alpha=0.1'` et `0.9`) → 2 modèles supplémentaires, intervalle honnête à 80 % ;
  - **(c)** conformal prediction (`mapie`) pour une garantie de couverture formelle — excellent différenciateur en soutenance.
- **Documenter ou remplacer le score qualité** : soit assumer un indicateur heuristique (et l'écrire dans l'UI : « indice indicatif »), soit le calculer par rapport au marché (percentile du prix/m² prédit dans le quartier), ce qui est bien plus parlant.
- Remplacer les valeurs par défaut d'année/mois par `datetime.now()`, et **exposer un curseur d'année** dans l'UI pour projeter le prix (feature vendeuse : « combien vaudra ce bien en 2028 ? »).
- Ajouter une **validation d'entrée** avec `pydantic` : bornes, types, énumérations. Le même schéma servira de contrat pour l'API FastAPI.
- Ajouter une fonction `predire_batch()` (DataFrame → DataFrame) : utile pour une future page d'import CSV et pour les tests.

---

## 5. `utils/visualizations.py` — Graphiques réutilisables

### Description

32 lignes, une seule fonction `bar_comparaison()` : barres horizontales Plotly comparant les modèles sur une métrique, avec mise en vert du meilleur et étiquettes formatées.

### ⚠️ Points d'attention

- **Sous-exploité** : le module ne contient qu'une fonction alors que `app.py` construit 3 graphiques Plotly en ligne (barres par ville, camembert, courbe d'évolution) — le principe DRY affiché dans la docstring n'est donc pas appliqué.
- Contient lui aussi le `sys.path.append`.
- La logique « le meilleur est en vert » dépend du paramètre `ascending` passé par l'appelant : erreur silencieuse de couleur possible si l'appelant se trompe.

### 💡 Suggestions

- **Y déplacer les 3 graphiques du dashboard** (`bar_prix_par_ville()`, `pie_types_biens()`, `line_evolution()`) — cela allège `app.py` et prépare la réutilisation dans la page « Analyse du marché ».
- Prévoir dès maintenant les helpers des pages manquantes : `heatmap_ville_quartier()`, `box_prix_par_type()`, `scatter_surface_prix()`, `map_villes()`, `waterfall_shap()`.
- Factoriser un **thème Plotly commun** (`plotly.io.templates`) construit à partir de `COLORS` : police, grille, marges identiques partout → rendu nettement plus professionnel.
- Déduire le sens « meilleur = haut/bas » d'une constante `METRIQUES_SENS = {"R2": "max", "MAE": "min", ...}` plutôt que d'un booléen passé à la main.

---

## 6. `data/data_national_immobilier.csv` — Le dataset

### Description

**36 973 lignes × 24 colonnes**, 5,9 Mo. Aucune ligne strictement dupliquée.

**Colonnes** : `prix`, `superficie`, `prix_par_m2`, `ville`, `quartier`, `type_bien`, `standing`,
`nb_chambres`, `nb_salles_bain`, `etage`, `parking`, `ascenseur`, `terrasse`, `date_publication`,
`annee`, `mois`, `trimestre`, `periode`, `superficie_par_chambre`, `ratio_sdb_chambre`,
`log_prix`, `log_superficie`, `amenities_score`, `standing_num`.

**Répartitions observées :**

| Ville | Annonces | | Type | Annonces | | Standing | Annonces | | Année | Annonces |
|---|---:|---|---|---:|---|---|---:|---|---|---:|
| Casablanca | 11 326 | | Appartement | 18 358 | | Moyen | 15 015 | | 2020 | 2 961 |
| Rabat | 6 455 | | Maison | 11 749 | | Haut standing | 10 218 | | 2021 | 3 700 |
| Tanger | 5 753 | | Studio | 3 914 | | Economique | 6 815 | | 2022 | 5 530 |
| Marrakech | 5 365 | | Villa | 2 952 | | Luxe | 4 925 | | 2023 | 6 663 |
| Fes | 4 803 | | | | | | | | 2024 | 7 396 |
| Agadir | 3 271 | | | | | | | | 2025 | 5 180 |
| | | | | | | | | | 2026 | 5 543 |

**Statistiques prix** : moyenne ≈ 4,35 M DH · min 190 000 DH · max 49,88 M DH · surface moyenne 129,3 m².
**Quartiers** : 60 au total — 15 à Casablanca, exactement 10 dans chacune des 5 autres villes.

### ⚠️ Points d'attention

1. **Données très probablement synthétiques** : la régularité parfaite (10 quartiers par ville), l'absence totale de doublons et un R² de 0,979 sur des données immobilières réelles — où 0,75–0,85 est déjà un excellent résultat — pointent vers un dataset généré. **Ce n'est pas un défaut en soi pour un PFE, mais cela doit être écrit noir sur blanc**, sinon le jury conclura à une fuite de données ou à un surapprentissage.
2. **Colonnes redondantes / à risque de fuite** : `prix_par_m2` et `log_prix` sont des transformations directes de la cible. Elles ne figurent pas dans les 14 features du modèle (bon point), mais leur présence dans le CSV rend l'erreur facile lors d'un futur réentraînement.
3. **Pas de dictionnaire de données** : unités (DH ?), signification de `standing`, référentiel de `etage` (0 = RDC ?) ne sont documentés nulle part.
4. **Le CSV est versionné dans Git** (5,9 Mo) : acceptable ici, mais chaque nouvelle version fera grossir l'historique de façon irréversible.
5. **L'historique Git montre des suppressions/rajouts successifs** du dataset (commits `92d497df`, `8d8d7fb2`, `c5b9c373`) — le fichier a déjà gonflé le dépôt plusieurs fois.

### 💡 Suggestions

- **Ajouter une section « Provenance des données »** au README : origine (scraping Avito/Mubawab ? génération synthétique ? mixte), méthode, période, limites. C'est la première question d'un jury.
- **Documenter le dictionnaire de données** dans `data/README.md` (nom, type, unité, valeurs possibles, exemple).
- **Convertir en Parquet** (`data_national_immobilier.parquet`) : gain de taille et de vitesse, types préservés.
- Si un scraping réel existe, **versionner le script de collecte** (`scripts/scraping.py`) : c'est une part importante du travail de PFE, aujourd'hui invisible dans le dépôt.
- Ajouter une **analyse de valeurs aberrantes** documentée (49,88 M DH pour un bien : plausible pour une villa de luxe, mais à justifier).

---

## 7. `models/immo_artifacts.pkl` — Les artefacts du modèle

### Description

Fichier joblib de **255 Ko** contenant, d'après son utilisation dans le code, au minimum :

| Clé | Rôle |
|---|---|
| `model` | Le modèle CatBoost entraîné sur `log(prix)` |
| `te` | `TargetEncoder` pour `ville` et `quartier` |
| `oe` | `OrdinalEncoder` pour `type_bien` |
| `features` | Liste ordonnée des 14 features |
| `villes`, `types`, `standings` | Listes pour peupler les widgets |
| `quartiers_par_ville` | Dict ville → liste de quartiers (sélecteurs liés) |
| `standing_order` | Dict standing → rang numérique |

### 🚨 Problème majeur : doublon d'artefacts

Il existe **deux fichiers `immo_artifacts.pkl` de tailles différentes** :

| Chemin | Taille | Utilisé ? |
|---|---:|---|
| `models/immo_artifacts.pkl` | 255 Ko | ✅ oui — pointé par `config.MODEL_PATH` |
| `utils/immo_artifacts.pkl` | 453 Ko | ❌ **non** — code mort, jamais chargé |

Les deux sont versionnés dans Git. Le second est vraisemblablement une version antérieure (ou postérieure !) oubliée. **Risque réel de confusion sur la version du modèle réellement déployée.**

### ⚠️ Autres points d'attention

- **Aucun script d'entraînement dans le dépôt** : ni notebook, ni `train.py`. Le commentaire « Résultats issus de votre notebook (Section 6) » ([app.py:195](app.py#L195)) renvoie à un fichier absent. **Le modèle n'est donc pas reproductible.**
- **Pickle et versions de bibliothèques** : `requirements.txt` épingle `scikit-learn==1.6.1` (nécessaire), mais **pas** `catboost` ni `category_encoders`. Une mise à jour de l'une d'elles peut rendre le `.pkl` illisible ou produire des warnings de dépicklage.
- Aucune métadonnée dans l'artefact : date d'entraînement, hash du dataset, métriques, seed.
- Un `.pkl` est un format **exécutable** : charger un pickle non fiable exécute du code arbitraire. Sans risque ici (auteur = utilisateur), mais à mentionner si l'app est déployée publiquement.

### 💡 Suggestions

- **Supprimer `utils/immo_artifacts.pkl`** après vérification, ou le renommer explicitement (`models/archive/immo_artifacts_v1.pkl`).
- **Ajouter `notebooks/immopredict_training.ipynb` ou `scripts/train.py`** au dépôt — c'est le cœur du travail de data science et sa pièce à conviction principale.
- **Enrichir l'artefact** d'un bloc de métadonnées :
  ```python
  artifacts["meta"] = {
      "version": "1.0.0",
      "trained_at": "2026-06-15",
      "dataset_rows": 36973,
      "sklearn": sklearn.__version__,
      "catboost": catboost.__version__,
      "metrics": {"R2": 0.9794, "MAE": 339565, "RMSE": 681148, "MAPE": 8.85},
      "residual_std_log": ...,   # pour l'intervalle de prédiction
  }
  ```
  puis les afficher dans l'UI → plus de valeurs codées en dur.
- **Épingler toutes les versions** dans `requirements.txt`.
- Sur le long terme, envisager le format natif CatBoost (`model.save_model()`) pour le modèle, plus stable que le pickle.

---

## 8. Déploiement & configuration (`requirements.txt`, `runtime.txt`, `.devcontainer/`)

### Description

- **`requirements.txt`** : 8 dépendances — `streamlit`, `scikit-learn==1.6.1`, `category_encoders`, `catboost`, `pandas`, `numpy`, `plotly`, `joblib`.
- **`runtime.txt`** : `python-3.11` (format Heroku / Streamlit Cloud).
- **`.devcontainer/devcontainer.json`** : image `mcr.microsoft.com/devcontainers/python:1-3.11-bookworm`, installation automatique des dépendances, lancement automatique de `streamlit run app.py` sur le port 8501 avec ouverture de l'aperçu. Configuration soignée, prête pour GitHub Codespaces.

### ⚠️ Points d'attention

1. **Une seule version épinglée sur 8.** Un `pip install` dans six mois installera un Streamlit/CatBoost potentiellement incompatible → l'app risque de ne plus démarrer le jour de la soutenance.
2. `--server.enableXsrfProtection false` dans le devcontainer : acceptable en Codespaces, **à ne jamais reprendre tel quel** en déploiement public.
3. Pas de `Dockerfile` ni de `.streamlit/config.toml` (thème, taille max d'upload, options serveur).
4. Pas de CI (GitHub Actions) : rien ne vérifie que l'application démarre après un commit.

### 💡 Suggestions

- **Épingler toutes les versions** (`pip freeze` filtré, ou passer à `uv` / `poetry` avec fichier de lock).
- Ajouter **`.streamlit/config.toml`** pour le thème (aligné sur `COLORS`) — cela remplacerait une partie du CSS injecté.
- Ajouter un **`Dockerfile`** minimal : rend le projet déployable partout (Render, Fly.io, VPS) et fait bonne impression en soutenance.
- Ajouter un **workflow GitHub Actions** simple : installation des dépendances + `python -c "import app"` ou un test de fumée sur `predire()`. Quelques lignes, gros effet.
- Déployer sur **Streamlit Community Cloud** (gratuit) et mettre le lien dans le README — un démonstrateur en ligne vaut mieux qu'une capture d'écran.

---

## 9. Gestion de version (Git) — 🚨 Point critique

### Constat

Le dépôt suit **20 159 fichiers**, dont **20 136 appartiennent au dossier `venv/`** (soit 99,9 %).

```
Fichiers versionnés    : 20 159
dont venv/             : 20 136   ← environnement virtuel complet dans Git
dont __pycache__/*.pyc :      11   ← bytecode compilé
dont code réel         :      12
```

**Il n'existe aucun fichier `.gitignore`.**

Conséquences concrètes :
- dépôt lourd, `git clone` lent, historique pollué ;
- le `venv` versionné est **inutilisable** : ses scripts pointent en dur vers `C:\Users\zoro\AppData\Local\Programs\Python\Python312\python.exe`, un chemin qui n'existe pas sur cette machine. `venv/Scripts/python.exe` échoue avec `No Python at ...` ;
- les `.pyc` versionnés créeront des conflits de merge inutiles ;
- risque de fuite : un `venv` ou un `.env` versionné peut contenir des secrets ou des chemins personnels (c'est déjà le cas ici avec le nom d'utilisateur `zoro`).

### 💡 Suggestions — **à traiter en priorité**

1. **Créer un `.gitignore`** :
   ```gitignore
   # Environnements
   venv/
   .venv/
   env/

   # Python
   __pycache__/
   *.py[cod]
   *.egg-info/

   # Streamlit / OS / IDE
   .streamlit/secrets.toml
   .DS_Store
   Thumbs.db
   .vscode/
   .idea/

   # Données volumineuses (optionnel, si passage à un stockage externe)
   # data/*.csv
   ```
2. **Dé-suivre les fichiers déjà commités** (sans les supprimer du disque) :
   ```bash
   git rm -r --cached venv __pycache__ utils/__pycache__
   git commit -m "chore: retirer venv et __pycache__ du suivi Git + ajout .gitignore"
   ```
3. **Recréer un environnement virtuel local propre** — l'actuel est cassé :
   ```bash
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```
4. Adopter des **messages de commit conventionnels** (`feat:`, `fix:`, `docs:`, `chore:`) — l'historique actuel mélange français et libellés automatiques GitHub (« Add files via upload », « Delete data/re.txt »), ce qui donne une impression de travail non maîtrisé. Les prochains commits peuvent redresser l'impression.
5. Travailler sur des **branches de fonctionnalité** (`feat/page-carte`, `feat/explainable-ai`) plutôt que directement sur `main`.

---

## 10. Documentation (`README.md`)

### Description

README de 60 lignes, en français, bien structuré : arborescence, installation en 3 étapes, choix d'architecture (SOLID, cache Streamlit, backend réutilisable).

### ⚠️ Points d'attention

- **Titre obsolète** : « Étape A (Base + Dashboard) » alors que 3 pages sont faites.
- **Arborescence inexacte** : `utils/visualizations.py`, `runtime.txt` et `.devcontainer/` n'y figurent pas.
- Mentionne un dossier `pages/` « aux étapes suivantes » et une « API FastAPI (étape J) » sans feuille de route visible.
- **Aucune capture d'écran**, aucun lien de démo, aucune description du modèle ni des performances.
- Ne dit rien de la provenance des données ni des limites du modèle.

### 💡 Suggestions

- Réécrire le README autour de : **démo (GIF/captures) → fonctionnalités → performances du modèle → installation → architecture → données → limites → auteur**.
- Ajouter des **badges** (Python 3.11, Streamlit, licence, lien de démo).
- Ajouter 2–3 **captures d'écran** (`assets/screenshots/`) : c'est ce qui donne immédiatement envie d'ouvrir le projet.
- Ajouter une section **« Limites connues »** (données synthétiques ou partielles, 6 villes seulement, intervalle indicatif) : l'honnêteté méthodologique est très bien notée en PFE.
- Ajouter une **licence** (MIT) et la mention du contexte académique.

---

## 11. Qualité de code & tests — partie absente

### Constat

Le projet ne contient **aucun test**, aucun linter, aucun formateur, aucun type hint systématique.
Pour un PFE, c'est courant ; mais quelques tests bien choisis sont un différenciateur fort et peu coûteux.

### 💡 Suggestions

- **`tests/test_prediction.py`** avec 4–5 cas suffisants et parlants :
  - `construire_features()` produit exactement 14 colonnes dans l'ordre de `artifacts["features"]` ;
  - `predire()` renvoie un prix strictement positif et cohérent (`ic_bas < prix < ic_haut`) ;
  - le prix croît de façon monotone avec la superficie, toutes choses égales par ailleurs ;
  - une villa haut standing à Casablanca coûte plus cher qu'un studio économique à Fès (test de bon sens métier) ;
  - `amenities_score` vaut bien 0 à 3.
- Ajouter **`ruff`** (linter + formateur, un seul outil, rapide) et un fichier `pyproject.toml` de configuration.
- Ajouter des **type hints** sur les fonctions publiques de `prediction.py` (`infos: dict` → un `TypedDict` ou un modèle pydantic).
- Mettre en place **`pre-commit`** pour lancer ruff + les tests avant chaque commit.

---

## 12. Les 4 pages non implémentées

Elles affichent toutes le placeholder `page_a_venir()` ([app.py:237-240](app.py#L237-L240)). Voici ce qu'elles devraient contenir, par ordre de rapport valeur/effort.

### 🧠 Explainable AI — **la plus importante pour un PFE**

C'est la page qui transforme une « boîte noire » en travail de data science défendable.

- **Importance globale des features** : `model.get_feature_importance()` de CatBoost (immédiat).
- **SHAP** : `shap.TreeExplainer` sur CatBoost — summary plot (global) + **waterfall plot sur le bien que l'utilisateur vient d'estimer** (local). C'est l'effet « waouh » de la soutenance : *« votre bien vaut 2,4 M DH ; +680 k DH viennent du quartier, +310 k DH de la superficie, −90 k DH de l'absence d'ascenseur »*.
- **Dépendance partielle** : prix prédit en fonction de la superficie, par standing.
- ⚠️ Ajouter `shap` à `requirements.txt` et **mettre en cache l'explainer** (`@st.cache_resource`) — c'est coûteux à construire.

### 📊 Analyse du marché

- Filtres croisés (ville × type × standing × période) avec KPI recalculés en direct.
- **Heatmap prix/m² ville × quartier** — très lisible et très visuelle.
- Boxplots des prix par type de bien et par standing (met en évidence la dispersion).
- Nuage de points superficie × prix, coloré par ville, avec droite de tendance.
- Évolution temporelle par ville (`periode`/`trimestre` sont déjà dans le dataset et inexploités).
- Matrice de corrélation des variables numériques.

### 🗺️ Carte

- `VILLES_COORDS` est **déjà prêt** dans `config.py` : `px.scatter_mapbox()` avec taille = nombre d'annonces et couleur = prix/m² médian se code en ~20 lignes. **C'est la page au meilleur rapport valeur/effort.**
- Étape suivante : géocoder les 60 quartiers (fichier statique `data/quartiers_coords.csv`) pour une carte réellement fine.
- Alternative sans clé API : `st.map()` ou `pydeck` avec une couche hexagonale.

### 💡 Insights

- Top 10 des quartiers les plus chers / les plus abordables.
- « Meilleur rapport qualité-prix » : quartiers dont le prix/m² est bas relativement au standing moyen.
- Taux de croissance annuel du prix/m² par ville (2020 → 2026).
- Impact chiffré de chaque équipement (parking / ascenseur / terrasse) sur le prix médian.
- Recommandations textuelles générées automatiquement à partir de ces agrégats.

---

## 🎯 Feuille de route suggérée

### Priorité 1 — Hygiène du dépôt (≈ 1 heure, impact maximal)

| # | Action | Fichier |
|---|---|---|
| 1 | Créer `.gitignore` et dé-suivre `venv/` + `__pycache__/` | `.gitignore` |
| 2 | Supprimer le doublon `utils/immo_artifacts.pkl` | `utils/` |
| 3 | Recréer un venv local fonctionnel (l'actuel est cassé) | — |
| 4 | Épingler toutes les versions de `requirements.txt` | `requirements.txt` |
| 5 | Mettre le README à jour (titre, arborescence, données) | `README.md` |

### Priorité 2 — Crédibilité scientifique (≈ 1 journée)

| # | Action |
|---|---|
| 6 | Ajouter le notebook / script d'entraînement au dépôt |
| 7 | Stocker les métriques et métadonnées dans le `.pkl`, supprimer les valeurs codées en dur |
| 8 | Remplacer la fourchette ±10 % par un vrai intervalle de prédiction (résidus ou quantile) |
| 9 | Documenter la provenance des données et les limites du modèle |

### Priorité 3 — Complétude fonctionnelle (≈ 2–4 jours)

| # | Action |
|---|---|
| 10 | Page **Explainable AI** avec SHAP (la plus valorisante) |
| 11 | Page **Carte** (rapide : `VILLES_COORDS` déjà disponible) |
| 12 | Page **Analyse du marché** (filtres + heatmap + boxplots) |
| 13 | Page **Insights** |
| 14 | Refactoring en `pages/` ou `views/` avant que `app.py` n'explose |

### Priorité 4 — Finitions & bonus

| # | Action |
|---|---|
| 15 | Tests `pytest` sur la couche métier + ruff + GitHub Actions |
| 16 | API **FastAPI** (`/predict`) — `prediction.py` est déjà prêt pour ça |
| 17 | `Dockerfile` + déploiement public (Streamlit Cloud / Render) |
| 18 | Export PDF du rapport d'estimation (bonus très apprécié) |
| 19 | Comparaison d'un bien au marché de son quartier (percentile) |
| 20 | Historisation des estimations (SQLite) pour une page « Mes estimations » |

---

## ✅ Ce qui est déjà bien fait

Pour équilibrer l'analyse, plusieurs choix méritent d'être soulignés :

- **Séparation des responsabilités réelle** : `prediction.py` ne dépend pas de Streamlit — l'API FastAPI annoncée est effectivement à portée de main.
- **Configuration centralisée** dans `config.py`, avec `pathlib` (portable Windows/Linux).
- **Cache Streamlit correctement employé** : `@st.cache_data` pour les données, `@st.cache_resource` pour le modèle — c'est la distinction exacte attendue.
- **Gestion d'erreur orientée utilisateur** sur les fichiers manquants, avec message actionnable.
- **Interface soignée** : palette cohérente, cartes KPI, dégradés, mise en page en colonnes — visuellement au-dessus d'un Streamlit par défaut.
- **Sélecteurs liés** ville → quartier via `quartiers_par_ville` : détail UX qui évite les combinaisons impossibles.
- **Prédiction sur `log(prix)`** avec `expm1` : le bon choix pour une cible à distribution asymétrique.
- **Benchmark de 7 algorithmes** couvrant 4 familles (linéaire, bagging, boosting, deep learning) avec 4 métriques : démarche méthodologique complète.
- **Devcontainer fonctionnel** : le projet démarre en un clic sur GitHub Codespaces.
- **Code commenté en français**, avec docstrings sur chaque module et fonction.

---

## 📊 Synthèse

| Dimension | Note | Commentaire |
|---|:---:|---|
| Architecture logicielle | 🟢 **Bonne** | Séparation UI/métier/config respectée, backend réutilisable |
| Qualité de l'interface | 🟢 **Bonne** | Design cohérent et professionnel |
| Modélisation ML | 🟡 **Correcte** | Benchmark solide, mais non reproductible (pas de script d'entraînement) |
| Rigueur statistique | 🟠 **À renforcer** | Intervalle et score qualité arbitraires ; performances à contextualiser |
| Complétude fonctionnelle | 🟠 **43 %** | 4 pages sur 7 sont des placeholders |
| Gestion de version | 🔴 **Critique** | `venv/` versionné (20 136 fichiers), pas de `.gitignore` |
| Documentation | 🟡 **Partielle** | README propre mais obsolète et incomplet |
| Tests & CI | 🔴 **Absents** | Aucun test, aucun linter, aucune CI |

**En résumé** : les fondations techniques sont saines et l'application est déjà démontrable.
Les trois chantiers qui feront la différence sont, dans l'ordre : **(1)** nettoyer le dépôt Git,
**(2)** rendre le modèle reproductible et ses chiffres vérifiables, **(3)** livrer la page
**Explainable AI**, qui est l'attendu le plus fort d'un jury de PFE en Data Science.

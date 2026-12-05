# 🎨 Plan d'amélioration du design — ImmoPredict Maroc

> Plan de refonte UI composant par composant
> Date : 25/07/2026 · Cible : `app.py`, `config.py`, `utils/visualizations.py`
> Méthode : d'abord les **fondations** (tokens), ensuite chaque **composant**

---

## 🧱 Partie 0 — Fondations du design system

Avant de retoucher un composant, il faut une base commune. Aujourd'hui les valeurs de style
(couleurs, arrondis, ombres, espacements) sont **écrites en dur dans le CSS de `app.py`**
([app.py:26-55](app.py#L26-L55)) et dupliquées à chaque usage. Toute modification demande de
chercher/remplacer dans tout le fichier.

### 0.1 — Définir les tokens dans `config.py`

```python
# ── Design tokens ────────────────────────────────────────────
RADIUS  = {"sm": "8px",  "md": "14px", "lg": "18px", "full": "999px"}
SHADOW  = {
    "sm": "0 2px 8px rgba(15,23,42,0.06)",
    "md": "0 4px 14px rgba(15,23,42,0.08)",
    "lg": "0 10px 30px rgba(37,99,235,0.18)",
}
SPACE   = {"xs": "0.4rem", "sm": "0.8rem", "md": "1.2rem", "lg": "2rem"}
FONT    = "'Inter', 'Source Sans Pro', sans-serif"
```

### 0.2 — Échelle typographique cohérente

Actuellement 6 tailles sont utilisées sans logique d'échelle (`2.2rem`, `1.9rem`, `1.05rem`,
`0.95rem`, `0.85rem`, `0.8rem`). Passer à une échelle de 5 niveaux :

| Niveau | Taille | Graisse | Usage |
|---|---|---|---|
| Display | `2.2rem` | 800 | Titre du hero |
| H2 | `1.5rem` | 700 | Titres de section |
| Value | `1.9rem` | 800 | Valeur d'un KPI |
| Body | `1rem` | 400 | Texte courant |
| Caption | `0.82rem` | 500 | Libellés, sous-titres |

### 0.3 — Externaliser le CSS

Déplacer tout le bloc `st.markdown("<style>…")` vers `assets/styles.css`, chargé ainsi :

```python
def charger_css(chemin="assets/styles.css"):
    st.markdown(f"<style>{Path(chemin).read_text(encoding='utf-8')}</style>",
                unsafe_allow_html=True)
```

`app.py` perd 30 lignes et le CSS devient éditable avec la coloration syntaxique.

### 0.4 — Fichier de thème Streamlit

**Indispensable** : sans `.streamlit/config.toml`, la couleur primaire de Streamlit reste
son rouge par défaut `#FF4B4B`. Vos boutons, la barre de progression et la puce du menu
sont donc **rouges** dans une charte bleue.

```toml
[theme]
primaryColor             = "#2563eb"
backgroundColor          = "#ffffff"
secondaryBackgroundColor = "#f1f5f9"
textColor                = "#0f172a"

[client]
toolbarMode = "minimal"
```

---

## 🧩 Partie 1 — Plan par composant

### 1. Barre latérale (navigation)

**Code** : [app.py:62-73](app.py#L62-L73) · **Rôle** : identité + navigation entre 7 pages

| Aspect | État actuel | Direction cible |
|---|---|---|
| Identité | Titre texte + emoji | Logo `assets/logo.png` (180 px) |
| Navigation | `st.radio` brut, libellés avec emoji | `st.navigation` / `st.Page` (icônes natives, URL par page) |
| Puce active | Rouge (thème par défaut) | Bleu + fond `#eff6ff` sur l'élément actif |
| Métadonnées | 2 `st.caption` (annonces, villes) | Bloc « À propos du modèle » repliable : version, R², date d'entraînement |
| Pied | Absent | Auteur + année + lien GitHub |

```
   AVANT                          APRÈS
 ┌──────────────────┐       ┌──────────────────┐
 │ 🏠 ImmoPredict   │       │   [  LOGO  ]     │
 │ Estimation par…  │       │ ─────────────    │
 │ ─────────────    │       │ 🏠 Dashboard     │
 │ ○ 🏠 Dashboard   │       │ 💰 Estimation  ◀ │  ← état actif marqué
 │ ● 💰 Estimation  │       │ 📊 Marché        │
 │ ○ 📊 Analyse…    │       │ ─────────────    │
 │ ─────────────    │       │ ▸ ℹ️ Le modèle   │  ← expander
 │ 📦 36 973 annon. │       │ ─────────────    │
 │ 🏙️ 6 villes      │       │ PFE · H.E. 2026  │
 └──────────────────┘       └──────────────────┘
```

---

### 2. Bandeau « hero » (en-tête de page)

**Code** : [app.py:29-35](app.py#L29-L35) (CSS) + 4 usages · **Rôle** : titre de page

| Problème | Correction |
|---|---|
| Occupe ~120 px sur **chaque** page — 15 % de la hauteur en 1366×768 | Réduire `padding` à `1.2rem 2rem` |
| Ombre très lourde (`0 10px 30px`) | `0 4px 16px rgba(37,99,235,0.18)` |
| Dupliqué en HTML brut 4 fois | Factoriser : `hero("💰 Estimation", "sous-titre")` dans `visualizations.py` |
| Aucun contexte affiché | Ajouter à droite un badge dynamique (nb d'annonces, date de mise à jour) |

**Variante à considérer** : supprimer le dégradé et ne garder qu'un titre + une barre
dégradée de 4 px en dessous. Plus sobre, plus « produit », et libère 80 px de hauteur.

---

### 3. Cartes KPI (Dashboard)

**Code** : [app.py:36-43](app.py#L36-L43) (CSS) + [app.py:84-99](app.py#L84-L99) · **Rôle** : 6 chiffres clés

| Aspect | État actuel | Direction cible |
|---|---|---|
| Structure | libellé / valeur / sous-titre | + **icône** en haut à droite, + **variation** vs année précédente |
| Contexte | Aucun | Delta coloré `▲ 6,2 %` (vert si hausse, rouge si baisse) |
| Densité | Chiffre isolé | **Sparkline** de 40 px sur 2020–2026 |
| Fond | `background: white` en dur | Variable CSS (compatible mode sombre) |
| Interaction | Statique | `:hover` → légère élévation `translateY(-2px)` |
| Contraste | `.kpi-sub` en `#94a3b8` = ratio 2,6:1 ❌ | `#64748b` = 4,6:1 ✅ (WCAG AA) |

```
   AVANT                          APRÈS
 ┌────────────────────┐    ┌────────────────────────┐
 │ PRIX MOYEN         │    │ PRIX MOYEN          💰 │
 │ 4.35 M DH          │    │ 4.35 M DH      ▲ 6,2 % │
 │ médian : 3.10 M DH │    │ ▁▂▃▄▅▆█   médian 3.10M │
 └────────────────────┘    └────────────────────────┘
      ▲ bordure 4px bleue        ▲ conservée
```

Le delta se calcule directement depuis vos données :
```python
delta = df[df.annee == 2026].prix.median() / df[df.annee == 2025].prix.median() - 1
```

---

### 4. Graphiques Plotly

**Code** : [app.py:106-126](app.py#L106-L126), [app.py:215-219](app.py#L215-L219),
[utils/visualizations.py](utils/visualizations.py) · **Rôle** : 5 graphiques

| Problème | Correction |
|---|---|
| Chaque figure redéfinit ses marges, hauteurs, polices | **Template Plotly commun** `pio.templates["immo"]` |
| Fonds blancs opaques, grilles grises par défaut | `paper_bgcolor` transparent, grille `#e2e8f0` |
| Infobulles au style natif | `hoverlabel` avec bordure bleue + fond blanc |
| 3 graphiques construits en ligne dans `app.py` | Déplacer dans `visualizations.py` : `bar_prix_par_ville()`, `pie_types_biens()`, `line_evolution()` |
| Barre de couleur inutile affichée puis masquée | Gérée une fois dans le template |
| Pas de titre d'axe cohérent | Convention : unité toujours entre parenthèses, ex. `Prix médian (DH)` |

**Palette** : `PLOTLY_SEQ` compte 8 couleurs très saturées. Pour les graphiques catégoriels
à 4 modalités (types de biens), préférer 4 teintes d'une même famille bleue → plus lisible,
moins « arc-en-ciel ».

---

### 5. Formulaire d'estimation

**Code** : [app.py:140-159](app.py#L140-L159) · **Rôle** : saisie de 11 caractéristiques

| Aspect | État actuel | Direction cible |
|---|---|---|
| Rerun | Chaque widget déclenche un recalcul complet | Envelopper dans `st.form` → un seul rerun à la validation |
| Groupement | 8 champs en 2 colonnes + 3 cases | 3 blocs titrés : **Localisation** · **Caractéristiques** · **Équipements** |
| Équipements | 3 `st.checkbox` alignés | `st.pills(..., selection_mode="multi")` — plus compact et plus moderne |
| Aide | Aucune | `help="..."` sur chaque champ (étage 0 = RDC, standing…) |
| Démo | Saisie manuelle à chaque fois | 3 **presets** : `🏢 Studio étudiant` · `👨‍👩‍👧 Familial` · `🏖️ Villa luxe` |
| Réinitialisation | Absente | Bouton « ↺ Réinitialiser » |
| Bouton principal | Rouge (thème par défaut) | Bleu, pleine largeur, avec icône |

---

### 6. Carte de résultat (prix estimé)

**Code** : [app.py:44-51](app.py#L44-L51) (CSS) + [app.py:171-178](app.py#L171-L178) · **Rôle** : la sortie du modèle

C'est **le composant le plus important de l'application** — celui que le jury regardera.

| Problème | Correction |
|---|---|
| ⚠️ Le résultat **disparaît** dès qu'un autre widget est touché | Stocker dans `st.session_state.resultat` |
| Apparition brutale | `st.spinner("🔎 Analyse de 36 973 biens comparables…")` |
| Valeur sans contexte marché | Ligne de positionnement : « plus cher que **68 %** des appartements de ce quartier » |
| Fourchette en simple texte | Barre visuelle bas — estimation — haut |
| Aucune action possible | Boutons `📄 Exporter en PDF` · `📋 Copier` |

```
   APRÈS
 ┌────────────────────────────────┐
 │        💰 PRIX ESTIMÉ          │
 │       2 450 000 DH             │
 │        ≈ 16 300 DH/m²          │
 │  ├────────●──────────┤         │  ← fourchette visuelle
 │  2.20M          2.70M          │
 │  📊 + cher que 68 % du quartier│
 └────────────────────────────────┘
```

---

### 7. Score de qualité

**Code** : [app.py:181-182](app.py#L181-L182) · **Rôle** : indicateur 0–100

| Problème | Correction |
|---|---|
| `st.progress()` : barre plate et rouge | **Jauge Plotly** (`go.Indicator`) avec zones colorées |
| Aucune échelle de lecture | Zones : 0–40 faible · 40–70 correct · 70–100 très bon |
| Valeur non expliquée | Info-bulle détaillant le calcul (standing + équipements) |
| Présenté comme une mesure du modèle | Libellé honnête : « indice indicatif » |

```
   AVANT                        APRÈS
 ┌──────────────────┐     ┌──────────────────┐
 │ ⭐ Score  74/100 │     │      ╭───────╮   │
 │ ▓▓▓▓▓▓▓▓▓░░░░░░  │     │    ╱  74/100  ╲  │
 │      ▲ rouge     │     │   │ ▁▂▃▅▆█    │  │
 └──────────────────┘     │    ╲ Très bon ╱  │
                          └──────────────────┘
```

---

### 8. Tableau de comparaison des modèles

**Code** : [app.py:221-228](app.py#L221-L228) · **Rôle** : benchmark de 7 algorithmes

| Aspect | État actuel | Direction cible |
|---|---|---|
| Format | Valeurs converties en texte (tri impossible) | Garder le numérique + `column_config` pour le formatage |
| Lecture | Tableau plat | `ProgressColumn` sur R² → barres dans les cellules |
| Meilleur modèle | Non distingué | Ligne surlignée + médaille 🥇 |
| Familles | Colonne texte | Badges colorés (Boosting / Bagging / Linéaire / Deep Learning) |

```python
st.dataframe(results, hide_index=True, column_config={
    "R2":  st.column_config.ProgressColumn("R²", min_value=0.8, max_value=1.0, format="%.4f"),
    "MAE": st.column_config.NumberColumn("MAE", format="%d DH"),
    "MAPE":st.column_config.NumberColumn("MAPE", format="%.2f %%"),
})
```

---

### 9. Pages non implémentées (états vides)

**Code** : [app.py:237-240](app.py#L237-L240) · **Rôle** : 4 pages sur 7

Un `st.info("Page en cours de développement")` donne une impression d'inachevé.
Un état vide **soigné** donne au contraire une impression de projet maîtrisé :

- icône ou illustration centrée ;
- une phrase décrivant **ce que la page contiendra** ;
- une liste à puces des 3–4 visualisations prévues ;
- un badge « 🚧 Sprint 3 » indiquant que c'est planifié, pas oublié.

---

### 10. Micro-interactions et retours utilisateur

| Situation | Retour actuel | Direction cible |
|---|---|---|
| Chargement des données | Spinner Streamlit natif | Conservé (déjà correct ✅) |
| Calcul d'une estimation | Aucun | `st.spinner` + `st.toast("Estimation prête")` |
| Survol d'une carte KPI | Aucun | Élévation CSS + transition `0.2s` |
| Fichier manquant | `st.error` + `st.stop` ✅ | Conservé, ajouter une aide pas-à-pas |
| Changement de page | Rechargement sec | Transition douce (`fade-in` CSS 0,3 s) |

---

### 11. Pied de page (à créer)

Composant absent. En contexte PFE, il crédibilise :

```
──────────────────────────────────────────────────────────
ImmoPredict Maroc v1.0  ·  Modèle CatBoost R²=0.979
Entraîné le 15/06/2026 sur 36 973 annonces
PFE Data Science — Hamza Elhanafy · 2026
──────────────────────────────────────────────────────────
```

---

### 12. Responsive et accessibilité

| Point | Action |
|---|---|
| Colonnes | Vérifier le rendu sous 1366 px (projecteur de soutenance) |
| Contraste | `#94a3b8` sur blanc = 2,6:1 ❌ → passer à `#64748b` (4,6:1) |
| Emoji seuls | Toujours accompagnés de texte (déjà le cas ✅ — à maintenir) |
| Mode sombre | Variables CSS, ou forcer le clair via `config.toml` |
| Dépréciation | `use_container_width` → `width="stretch"` (évite les warnings en démo) |

---

## 🗓️ Partie 2 — Plan d'exécution

### Sprint 1 — Fondations (≈ 1 h) 🔥 impact maximal

- [ ] Créer `.streamlit/config.toml` (thème bleu) → corrige boutons, progress, radio
- [ ] Ajouter les tokens (`RADIUS`, `SHADOW`, `SPACE`, `FONT`) dans `config.py`
- [ ] Externaliser le CSS vers `assets/styles.css`
- [ ] Corriger le contraste `.kpi-sub` (#94a3b8 → #64748b)
- [ ] Remplacer `use_container_width` par `width="stretch"`

### Sprint 2 — Composant résultat (≈ 1 h 30) 🔥 le plus visible en démo

- [ ] Persistance du résultat via `st.session_state`
- [ ] `st.form` autour du formulaire d'estimation
- [ ] `st.spinner` pendant le calcul
- [ ] Jauge Plotly à la place de `st.progress`
- [ ] Fourchette de prix en barre visuelle

### Sprint 3 — Harmonisation graphique (≈ 1 h 30)

- [ ] Template Plotly `immo` commun
- [ ] Déplacer les 3 graphiques du dashboard vers `visualizations.py`
- [ ] Helper `format_dh()` (le motif de formatage apparaît 6 fois)
- [ ] Factoriser le composant `hero()`
- [ ] Alléger le hero (padding + ombre)

### Sprint 4 — Navigation et densité (≈ 2 h)

- [ ] Migrer vers `st.navigation` / `st.Page`
- [ ] Logo + bloc « À propos du modèle » dans la sidebar
- [ ] Pied de page
- [ ] KPI enrichis : icône + delta annuel
- [ ] Tableau de comparaison avec `column_config`

### Sprint 5 — Finitions (≈ 3 h)

- [ ] Police Inter (Google Fonts)
- [ ] Sparklines dans les cartes KPI
- [ ] Positionnement du bien vs marché du quartier
- [ ] Presets de démonstration
- [ ] États vides soignés pour les 4 pages à venir
- [ ] Micro-interactions (hover, toast, fade-in)

---

## ✅ Checklist de validation finale

Avant la soutenance, vérifier composant par composant :

- [ ] Aucun élément rouge involontaire (bouton, progress, radio)
- [ ] Aucun warning de dépréciation affiché à l'écran
- [ ] Le résultat d'estimation **reste affiché** après modification d'un champ
- [ ] Rendu correct en 1366×768 (résolution projecteur typique)
- [ ] Les 5 graphiques partagent police, marges et palette
- [ ] Les 4 pages non finies affichent un état vide soigné, pas un `st.info` brut
- [ ] Chaque chiffre affiché est justifiable (source, calcul)
- [ ] Démarrage à froid < 10 s

---

## 📐 Récapitulatif des fichiers touchés

| Fichier | Nature | Sprints |
|---|---|---|
| `.streamlit/config.toml` | 🆕 à créer | 1 |
| `assets/styles.css` | 🆕 à créer | 1, 5 |
| `assets/logo.png` | 🆕 à créer | 4 |
| `config.py` | ✏️ tokens + constantes | 1 |
| `app.py` | ✏️ refonte des composants | 1 → 5 |
| `utils/visualizations.py` | ✏️ template + 5 fonctions | 3, 4 |
| `utils/formatting.py` | 🆕 helpers d'affichage | 3 |

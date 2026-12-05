"""
config.py — Configuration centrale de l'application
====================================================
Regroupe tous les chemins, couleurs et constantes au même endroit.
Principe SOLID : une seule source de vérité pour la configuration.
"""

from pathlib import Path

# ── Chemins ──────────────────────────────────────────────────
BASE_DIR   = Path(__file__).parent
DATA_PATH  = BASE_DIR / "data" / "data_national_immobilier.csv"
MODEL_PATH = BASE_DIR / "models" / "immo_artifacts.pkl"

# ── Palette de couleurs (bleu professionnel) ─────────────────
COLORS = {
    "primary":    "#2563eb",   # bleu principal
    "primary_dk": "#1e3a8a",   # bleu foncé
    "primary_lt": "#eff6ff",   # bleu très clair (fond d'élément actif)
    "success":    "#059669",   # vert
    "success_lt": "#10b981",   # vert clair (fin de dégradé)
    "accent":     "#7c3aed",   # violet
    "warning":    "#f59e0b",   # orange
    "danger":     "#dc2626",   # rouge
    "light":      "#f1f5f9",   # gris clair
    "dark":       "#0f172a",   # gris foncé
    # Teintes de support (texte secondaire, bordures, texte sur fond coloré)
    "muted":      "#64748b",   # texte secondaire sur fond clair
    "muted_lt":   "#94a3b8",   # texte tertiaire sur fond clair
    "border":     "#e2e8f0",   # bordures et séparateurs
    "on_primary": "#dbeafe",   # texte sur fond bleu
    "on_success": "#d1fae5",   # texte sur fond vert
    "on_success_sub": "#a7f3d0",  # texte tertiaire sur fond vert
}

# Séquence de couleurs pour les graphiques Plotly
PLOTLY_SEQ = ["#2563eb", "#059669", "#7c3aed", "#f59e0b",
              "#dc2626", "#0891b2", "#db2777", "#65a30d"]

# ── Design tokens ────────────────────────────────────────────
# Source de vérité unique du design system. Chaque token est exposé
# automatiquement au CSS sous forme de variable (voir utils/styling.py) :
#   RADIUS["md"]  →  var(--radius-md)
#   COLORS["primary"] → var(--color-primary)

RADIUS = {
    "sm":   "8px",     # encadrés d'information
    "md":   "14px",    # cartes KPI
    "lg":   "16px",    # carte de prix
    "xl":   "18px",    # bandeau hero
    "full": "999px",   # badges, pilules
}

SHADOW = {
    "sm":      "0 2px 8px rgba(15,23,42,0.06)",
    "md":      "0 4px 14px rgba(15,23,42,0.08)",    # cartes KPI
    "lg":      "0 10px 30px rgba(37,99,235,0.25)",  # teinte primaire (hero)
    "success": "0 8px 24px rgba(16,185,129,0.30)",  # teinte succès (carte prix)
}

SPACE = {
    "xs":  "0.4rem",
    "sm":  "0.8rem",
    "md":  "1.2rem",
    "lg":  "1.5rem",
    "xl":  "2rem",
    "2xl": "2.5rem",
}

# ── Échelle typographique ────────────────────────────────────
# 6 niveaux au lieu des 8 tailles ad hoc précédentes.
#   hero    2.6rem / 800  → valeur du prix estimé
#   display 2.2rem / 800  → titre de page (hero)
#   value   1.9rem / 800  → valeur d'un KPI
#   h2      1.5rem / 700  → titre de section
#   body    1rem   / 400  → texte courant
#   caption 0.82rem/ 500  → libellés, sous-titres
#   micro   0.75rem/ 500  → mentions légales, pied de page
FONT_SIZES = {
    "hero":    "2.6rem",
    "display": "2.2rem",
    "value":   "1.9rem",
    "h2":      "1.5rem",
    "body":    "1rem",
    "caption": "0.82rem",
    "micro":   "0.75rem",
}

# 'Inter' n'est pas encore chargé (prévu au sprint 5) : la chaîne de
# repli utilise donc la police par défaut de Streamlit sans rien casser.
FONT_FAMILY = "'Inter', 'Source Sans Pro', -apple-system, sans-serif"

# ── Coordonnées GPS des villes (pour la carte) ───────────────
VILLES_COORDS = {
    "Casablanca": {"lat": 33.5731, "lon": -7.5898},
    "Rabat":      {"lat": 34.0209, "lon": -6.8416},
    "Marrakech":  {"lat": 31.6295, "lon": -7.9811},
    "Fes":        {"lat": 34.0181, "lon": -5.0078},
    "Tanger":     {"lat": 35.7595, "lon": -5.8340},
    "Agadir":     {"lat": 30.4278, "lon": -9.5981},
}

# ── Métadonnées de l'application ─────────────────────────────
APP_TITLE   = "ImmoPredict Maroc"
APP_ICON    = "🏠"
APP_TAGLINE = "Estimation par Intelligence Artificielle"
APP_AUTEUR  = "Ridwan Es-sbai"
APP_ANNEE   = "2026"

# ── Informations sur le modèle déployé ───────────────────────
# ⚠️ Dette technique assumée : ces valeurs sont recopiées du notebook
# d'entraînement. Elles devront être lues depuis immo_artifacts.pkl
# (clé "meta") pour garantir qu'elles décrivent bien le modèle
# réellement chargé — voir ANALYSE_PROJET.md, section 7.
MODELE_INFO = {
    "nom":     "CatBoost",
    "r2":      0.9794,
    "mape":    8.85,
    "annonces": 36973,
}

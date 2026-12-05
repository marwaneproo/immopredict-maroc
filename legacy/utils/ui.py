"""
utils/ui.py — Composants d'interface réutilisables
==================================================
Fabriques de fragments HTML et blocs Streamlit partagés entre les
pages. Les classes CSS employées ici sont définies dans
assets/styles.css (principe DRY : le style n'est jamais en ligne).
"""

import streamlit as st
import pandas as pd
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))
from config import (APP_TITLE, APP_ICON, APP_TAGLINE, APP_AUTEUR,
                    APP_ANNEE, MODELE_INFO)

# ── Libellés de navigation ───────────────────────────────────
# Nommés en constantes pour que le routeur de app.py ne compare plus
# des chaînes littérales : renommer une page ici suffit, le routage
# suit automatiquement.
PAGE_DASHBOARD   = "🏠 Dashboard"
PAGE_ESTIMATION  = "💰 Estimation"
PAGE_MARCHE      = "📊 Analyse du marché"
PAGE_XAI         = "🧠 Explainable AI"
PAGE_COMPARAISON = "🏆 Comparaison modèles"
PAGE_INSIGHTS    = "💡 Insights"
PAGE_CARTE       = "🗺️ Carte"

PAGES = [PAGE_DASHBOARD, PAGE_ESTIMATION, PAGE_MARCHE, PAGE_XAI,
         PAGE_COMPARAISON, PAGE_INSIGHTS, PAGE_CARTE]


def _milliers(n) -> str:
    """Formate un entier avec l'espace comme séparateur de milliers."""
    return f"{int(n):,}".replace(",", " ")


def _bloc_marque() -> str:
    """Pastille dégradée + nom de l'application + accroche."""
    return f"""
    <div class="sb-brand">
        <div class="mark">{APP_ICON}</div>
        <div>
            <div class="name">{APP_TITLE}</div>
            <div class="tag">{APP_TAGLINE}</div>
        </div>
    </div>"""


def _bloc_stats(df: pd.DataFrame) -> str:
    """Trois lignes de statistiques sur le jeu de données chargé."""
    return f"""
    <div class="sb-stat">📦<span><b>{_milliers(len(df))}</b> annonces</span></div>
    <div class="sb-stat">🏙️<span><b>{df['ville'].nunique()}</b> villes ·
        <b>{df['quartier'].nunique()}</b> quartiers</span></div>
    <div class="sb-stat">📅<span>{int(df['annee'].min())} – {int(df['annee'].max())}</span></div>"""


def _bloc_pied() -> str:
    """Mention de bas de barre latérale."""
    return f"""
    <div class="sb-foot">
        PFE Data Science · {APP_ANNEE}<br>{APP_AUTEUR}
    </div>"""


def _aller_a(page: str) -> None:
    """Callback de navigation : exécuté avant le rerun, donc le menu se
    redessine directement avec la bonne entrée active (pas de st.rerun)."""
    st.session_state.page_active = page


def _menu_navigation() -> str:
    """
    Menu de navigation en boutons pleine largeur.

    L'entrée active utilise type="primary" et les autres type="secondary" :
    l'état actif est donc rendu par Streamlit lui-même, et les entrées
    inactives sont déjà encadrées nativement. Même si la feuille de style
    ne s'applique pas, le menu reste lisible et utilisable — à la
    différence d'un st.radio remodelé par CSS.

    La portée du style est assurée par st.container(key=...), qui expose
    une classe `.st-key-nav_menu` documentée (aucun testid interne ciblé).
    """
    if "page_active" not in st.session_state:
        st.session_state.page_active = PAGES[0]

    with st.container(key="nav_menu"):
        for i, page in enumerate(PAGES):
            actif = page == st.session_state.page_active
            st.button(
                page,
                # La clé devient une classe CSS `.st-key-<clé>` : l'entrée
                # active est ainsi ciblable sans deviner d'attribut interne.
                key="nav_actif" if actif else f"nav_{i}",
                type="primary" if actif else "secondary",
                width="stretch",
                on_click=_aller_a,
                args=(page,),
            )

    return st.session_state.page_active


def render_sidebar(df: pd.DataFrame) -> str:
    """
    Construit la barre latérale complète et retourne la page choisie.

    Structure : marque · navigation · statistiques · à propos · pied.
    """
    with st.sidebar:
        st.markdown(_bloc_marque(), unsafe_allow_html=True)

        page = _menu_navigation()

        st.divider()
        st.markdown(_bloc_stats(df), unsafe_allow_html=True)

        with st.expander("ℹ️ À propos du modèle"):
            st.markdown(
                f"""**{MODELE_INFO['nom']}** — gradient boosting sur arbres

- R² = **{MODELE_INFO['r2']:.3f}**
- Erreur relative moyenne : **{MODELE_INFO['mape']:.2f} %**
- Entraîné sur **{_milliers(MODELE_INFO['annonces'])}** annonces
- Cible : `log(prix)`, 14 variables explicatives"""
            )

        st.markdown(_bloc_pied(), unsafe_allow_html=True)

    return page

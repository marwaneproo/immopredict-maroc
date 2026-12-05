"""
utils/styling.py — Injection du design system dans Streamlit
============================================================
Traduit les design tokens de config.py en variables CSS, puis
charge la feuille de style assets/styles.css qui les consomme.

Principe : config.py reste la source de vérité unique. Le CSS ne
contient aucune valeur en dur, uniquement des var(--...).
"""

import streamlit as st
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))
from config import (BASE_DIR, COLORS, RADIUS, SHADOW, SPACE,
                    FONT_SIZES, FONT_FAMILY)

CSS_PATH = BASE_DIR / "assets" / "styles.css"


def _variables_css() -> str:
    """Construit le bloc :root à partir des tokens de config.py."""
    groupes = [
        ("color",  COLORS),
        ("radius", RADIUS),
        ("shadow", SHADOW),
        ("space",  SPACE),
        ("text",   FONT_SIZES),
    ]
    lignes = [f"    --{prefixe}-{cle.replace('_', '-')}: {valeur};"
              for prefixe, tokens in groupes
              for cle, valeur in tokens.items()]
    lignes.append(f"    --font-family: {FONT_FAMILY};")
    return ":root {\n" + "\n".join(lignes) + "\n}"


def charger_styles() -> None:
    """Injecte les variables CSS puis la feuille de style de l'application."""
    if not CSS_PATH.exists():
        st.warning(f"⚠️ Feuille de style introuvable : {CSS_PATH}")
        return
    css = _variables_css() + "\n" + CSS_PATH.read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)

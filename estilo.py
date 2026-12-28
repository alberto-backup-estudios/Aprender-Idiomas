"""Estilo común. Usa clases st-key-*, que Streamlit genera a partir de key=, y dos data-testid."""
import streamlit as st

ACENTO = {"it": "#1f8a5b", "de": "#c77700"}
NOTAS = {"otra": "#d64545", "dificil": "#d98a00", "bien": "#2f9e62", "facil": "#3a7bd5"}


def aplicar(idioma):
    color = ACENTO.get(idioma, "#5b6b7b")
    notas = "".join(f".st-key-nota_{k} button {{border-bottom: 4px solid {c};}}" for k, c in NOTAS.items())
    st.html(f"""<style>
[data-testid="stMainBlockContainer"] {{padding-top: 4.5rem !important; padding-bottom: 2rem !important;}}
[class*="st-key-bloque_"] {{padding: 0.5rem 0.9rem !important;}}
.st-key-tarjeta [data-testid="stHeaderActionElements"] {{display: none;}}
.st-key-portada {{border-left: 6px solid {color}; border-radius: 10px; padding: 1rem 1.25rem;
  background: color-mix(in srgb, {color} 9%, transparent);}}
.st-key-portada h2 {{padding: 0;}}
.st-key-tarjeta {{border-top: 6px solid {color}; border-radius: 14px; min-height: 21rem; padding: 1.75rem 1.5rem;
  justify-content: center; text-align: center;}}
.st-key-tarjeta h2 {{font-size: 2.75rem; line-height: 1.15; text-align: center;}}
.st-key-tarjeta h3 {{color: {color}; font-size: 1.75rem; text-align: center;}}
.st-key-tarjeta p {{font-size: 1.2rem; text-align: center;}}
{notas}
[class*="st-key-nota_"] button {{min-height: 3.5rem;}}
</style>""")

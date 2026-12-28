import json
import zipfile

import streamlit as st

import tarjetas as sr
from datos import Registro

CARPETA = {"it": "Italiano", "de": "Aleman"}
TECLAS = {"otra": "1", "dificil": "2", "bien": "3", "facil": "4"}


@st.cache_data(show_spinner="Cargando el mazo...")
def _mazo(ruta, modificado):
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


@st.cache_data(max_entries=300, show_spinner=False)
def _audio(apkg, numero):
    with zipfile.ZipFile(apkg) as z:
        return z.read(numero)


def cargar_mazo(drive, idioma):
    ruta = drive.parent / CARPETA[idioma] / "mazo.json" if drive else None
    return _mazo(str(ruta), ruta.stat().st_mtime) if ruta and ruta.is_file() else None


def registro_repasos(drive):
    return Registro(drive=drive, prefijo="repasos")


def estados(drive):
    if "repasos" not in st.session_state:
        st.session_state["repasos"] = registro_repasos(drive).leer()
    return sr.estados(st.session_state["repasos"])


def resumen(drive, idioma, hoy, max_nuevas=sr.NUEVAS_POR_DIA):
    mazo = cargar_mazo(drive, idioma)
    return sr.resumen(mazo["tarjetas"], estados(drive), hoy, max_nuevas) if mazo else None


def responder(drive, idioma, tarjeta, nota, hoy):
    # Drive se actualiza cada 5 respuestas y al terminar; la copia local, siempre.
    n = st.session_state["sin_subir"] = st.session_state.get("sin_subir", 0) + 1
    e = registro_repasos(drive).agregar("repaso", sincronizar=n >= 5, idioma=idioma, tarjeta=tarjeta, nota=nota,
                                        dia=hoy.isoformat())
    if n >= 5:
        st.session_state["sin_subir"] = 0
    st.session_state["repasos"].append(e)
    st.session_state["ultimo"] = e["id"]
    st.session_state.pop("vista", None)


def deshacer(drive):
    e = registro_repasos(drive).agregar("borrar", ref=st.session_state.pop("ultimo"))
    st.session_state["repasos"].append(e)
    st.session_state.pop("vista", None)


def pie(drive, r):
    a, b, c = st.columns(3)
    a.metric("Por repasar", r["pendientes"])
    b.metric("Nuevas por ver", r["nuevas"])
    c.metric("Maduras", r["maduras"], help="Tarjetas con un plazo de 21 días o más. Son las que cuentan en las revisiones.")
    if "ultimo" in st.session_state:
        st.button("Deshacer la última respuesta", on_click=deshacer, args=(drive,), type="tertiary")


def pagina(plan, drive, hoy, principal):
    nombre = lambda c: plan["idiomas"][c]["nombre"]
    idioma = st.segmented_control("Idioma", list(plan["idiomas"]), format_func=nombre, default=principal or "it",
                                  key="idioma_tarjetas", required=True)
    mazo = cargar_mazo(drive, idioma)
    if not mazo:
        st.warning("No encuentro el mazo en Google Drive. Revisa que Drive esté abierto.")
        return
    max_nuevas = sr.NUEVAS_POR_DIA if idioma == principal else 0
    est = estados(drive)
    r = sr.resumen(mazo["tarjetas"], est, hoy, max_nuevas)
    if idioma != principal:
        st.caption(f"Hoy no toca {nombre(idioma).lower()}: solo repaso, sin tarjetas nuevas.")

    t = r["siguiente"]
    if not t:
        if st.session_state.get("sin_subir"):
            registro_repasos(drive).leer()
            st.session_state["sin_subir"] = 0
        st.success("Listo por hoy: no quedan tarjetas.")
        pie(drive, r)
        return
    vista = st.session_state.get("vista") == t["id"]
    with st.container(border=True, key="tarjeta"):
        st.markdown(f"## {t['palabra']}")
        if t["frase"]:
            st.markdown(f"*{t['frase']}*")
        if t["audio"] is not None:
            try:
                st.audio(_audio(str(drive.parent / CARPETA[idioma] / mazo["apkg"]), t["audio"]), format="audio/mp3",
                         autoplay=not vista)
            except (OSError, KeyError):
                st.caption("No se pudo leer el audio desde Drive.")
        if vista:
            st.divider()
            st.markdown(f"### {t['es']}")
            if t["frase_es"]:
                st.markdown(t["frase_es"])
            if t["nota"]:
                st.caption(t["nota"])
    if not vista:
        a, b = st.columns([2, 1])
        if a.button("Ver respuesta", type="primary", shortcut="Space", width="stretch"):
            st.session_state["vista"] = t["id"]
            st.rerun()
        if t["id"] not in est:
            b.button("Ya la sé, no mostrar más", on_click=responder, args=(drive, idioma, t["id"], "sabida", hoy),
                     width="stretch")
        pie(drive, r)
        return
    for col, (nota, texto) in zip(st.columns(4), sr.NOTAS.items()):
        dias = sr.responder(est.get(t["id"]), nota, hoy)["dias"]
        col.button(f"{texto} · {sr.plazo(dias)}", key=f"nota_{nota}", shortcut=TECLAS[nota], width="stretch",
                   on_click=responder, args=(drive, idioma, t["id"], nota, hoy))
    pie(drive, r)

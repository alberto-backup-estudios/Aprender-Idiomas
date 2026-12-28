import json
import os
import time
from datetime import date
from pathlib import Path

import streamlit as st

import escucha
import estilo
import logica
import pagina_progreso
import pagina_revision
import pagina_tarjetas
import pagina_videos
from datos import Registro, carpeta_drive

DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre"]
COLOR = {"it": "green", "de": "orange"}

st.set_page_config(page_title="Idiomas", page_icon="🎧", layout="centered")
plan = json.loads((Path(__file__).parent / "plan.json").read_text(encoding="utf-8"))
videos = escucha.cargar()
drive = carpeta_drive()
registro = Registro(drive=drive)
eventos = registro.leer()
hoy = date.fromisoformat(os.environ["IDIOMAS_HOY"]) if os.environ.get("IDIOMAS_HOY") else date.today()
inicio = logica.inicio(eventos)
inicio = date.fromisoformat(inicio) if inicio and hoy.isoformat() < inicio else None


# Streamlit olvida los controles de una página que no se muestra: se conservan al cambiar de pestaña.
for k in list(st.session_state):
    if k.startswith(("b_", "m_", "corta_", "rev_")):
        st.session_state[k] = st.session_state[k]


def ir_a(pagina, idioma=None):
    st.session_state["pagina"] = pagina
    if idioma:
        st.session_state["idioma_tarjetas"] = idioma


def nombre(idioma):
    return plan["idiomas"][idioma]["nombre"]


def guardar(tipo, aviso, **campos):
    registro.agregar(tipo, **campos)
    st.session_state["aviso"] = aviso
    st.rerun()


def mostrar_recursos(idioma, etapa):
    for r in logica.recursos(plan, idioma, etapa):
        titulo = f"[{r['nombre']}]({r['url']})" if r["url"] else r["nombre"]
        st.markdown(f"- {titulo}: {r['para'].lower()}")


@st.fragment(run_every=1)
def temporizador(bloques):
    fin = st.session_state.get("fin")
    if fin:
        resta = int(fin - time.time())
        if resta > 0:
            st.metric(st.session_state["fin_nombre"], f"{resta // 60:02d}:{resta % 60:02d}")
        else:
            st.success(f"Terminó: {st.session_state['fin_nombre']}")
        if st.button("Detener temporizador"):
            del st.session_state["fin"]
            st.rerun(scope="fragment")
        return
    elegido = st.selectbox("Bloque", [f"{b['nombre']} ({b['min']} min)" for b in bloques])
    if st.button("Iniciar temporizador"):
        b = next(b for b in bloques if elegido == f"{b['nombre']} ({b['min']} min)")
        st.session_state.update(fin=time.time() + b["min"] * 60, fin_nombre=b["nombre"])
        st.rerun(scope="fragment")


def boton_tarjetas(idioma):
    r = pagina_tarjetas.resumen(drive, idioma, hoy)
    if r:
        st.button(f"Estudiar tarjetas: {r['pendientes']} por repasar y {r['nuevas']} nuevas", on_click=ir_a,
                  args=("Tarjetas", idioma), type="primary", width="stretch")


def escucha_completa(sesion):
    for b in sesion["bloques"]:
        st.markdown(f"**{b['bloque']}**")
        st.caption(b["guia"])
        pagina_videos.lista(b)


def pagina_antes():
    with st.container(key="portada", gap="small"):
        st.header(f"Empiezas el {DIAS[inicio.weekday()]} {inicio.day} de {MESES[inicio.month - 1]}")
        st.markdown("Ese día se abren las tarjetas y el registro. Por ahora puedes mirar los videos de la primera sesión.")
    for c in sorted(plan["idiomas"], key=lambda c: c != logica.que_toca(plan, inicio)[0]):
        s = escucha.de_hoy(videos, plan, eventos, c, hoy)
        with st.expander(f"{nombre(c)}: sesión {s['sesion']}", expanded=True):
            escucha_completa(s)


def formulario(idioma, etapa, dia, clave, sesion):
    rutina = plan["idiomas"][idioma]["rutina"]
    corta = False
    if rutina[0]["min_corta"] is not None:
        corta = st.toggle("Hoy no puedo completa: versión corta", key=f"corta_{clave}")
    bloques = [{"nombre": b["nombre"], "min": b["min_corta"] if corta else b["min"], "que": b["descripcion"]}
               for b in rutina]
    bloques = sorted((b for b in bloques if b["min"]), key=lambda b: not b["nombre"].startswith("Escuch"))
    escuchar = {b["bloque"]: b for b in sesion["bloques"]}
    hechos = []
    for i, b in enumerate(bloques):
        with st.container(border=True, key=f"bloque_{i}", gap="xsmall"):
            c1, c2 = st.columns([4, 1], vertical_alignment="center", gap="small")
            c1 = c1.container(gap=None)
            listo = c1.checkbox(f"**{i + 1}. {b['nombre']}**", key=f"b_{clave}_{corta}_{b['nombre']}")
            c1.caption(escuchar[b["nombre"]]["guia"] if b["nombre"] in escuchar else b["que"])
            minutos = c2.number_input("Minutos", 0, 240, b["min"], key=f"m_{clave}_{corta}_{b['nombre']}",
                                      label_visibility="collapsed")
            if "tarjetas" in b["nombre"].lower():
                boton_tarjetas(idioma)
            elif b["nombre"] in escuchar:
                pagina_videos.lista(escuchar[b["nombre"]])
        if listo:
            hechos.append({"nombre": b["nombre"], "min": minutos})
    with st.expander("Temporizador"):
        temporizador(bloques)
    with st.form(f"registrar_{clave}"):
        st.markdown("**Registrar sesión**")
        entendido = st.slider("Cuánto entendí (%)", 0, 100, 50, 5)
        extra = st.expander("Material y nota (opcional)")
        opciones = [v["titulo"] for b in sesion["bloques"] for v in b["videos"]]
        material = extra.selectbox("Material principal", opciones, index=0 if opciones else None,
                                   accept_new_options=True, help="Elige de la lista, o escribe otro o pega un enlace.")
        r = pagina_tarjetas.resumen(drive, idioma, hoy)
        nota = extra.text_input("Nota")
        if st.form_submit_button("Registrar sesión", type="primary"):
            if not hechos:
                st.error("Marca al menos un bloque hecho.")
            else:
                guardar("sesion", "Sesión registrada.", idioma=idioma, fecha=dia.isoformat(), etapa=etapa,
                        modo="corta" if corta else "completa", bloques=hechos,
                        minutos=sum(b["min"] for b in hechos), entendido=entendido, tarjetas=r and r["nuevas_hoy"],
                        material=material, nota=nota.strip())


def pagina_hoy():
    if inicio:
        pagina_antes()
        return
    idioma, otro = logica.que_toca(plan, hoy)
    st.caption(f"{DIAS[hoy.weekday()].capitalize()} {hoy:%d-%m-%Y} · Racha: {logica.racha(plan, eventos, hoy)} días")
    for c in plan["idiomas"]:
        pagina_revision.asistente(plan, videos, eventos, c, hoy, guardar)
    if idioma is None:
        st.header("Descanso")
        st.write("Hoy no toca estudiar. Si quieres, mira un video por gusto.")
        return
    p = logica.progreso(plan, eventos, idioma)
    e = logica.etapas(plan, eventos, idioma)[p["etapa"] - 1]
    with st.container(key="portada", gap="small"):
        st.header(f":{COLOR[idioma]}[{nombre(idioma)}] · etapa {p['etapa']}")
        st.markdown(f"**{e['tema']}**  \nMeta: {e['meta']}")
        st.progress(min(p["hechas"] / p["objetivo"], 1.0), pagina_progreso.sesiones(p) + " de la etapa")
    with st.expander("Gramática de la etapa"):
        st.markdown(f"Reconocer: {e['gramatica']}")
        st.caption(plan["idiomas"][idioma]["nota"])

    sesion = escucha.de_hoy(videos, plan, eventos, idioma, hoy)
    hechas = logica.del_dia(eventos, "sesion", idioma, hoy)
    if hechas:
        s = hechas[-1]
        st.success(f"Hecho: {s['minutos']} min, entendiste {s['entendido']} %.")
        if st.button("Deshacer este registro"):
            guardar("borrar", "Registro deshecho.", ref=s["id"])
        with st.expander("Videos de hoy"):
            escucha_completa(sesion)
        boton_tarjetas(idioma)
    else:
        formulario(idioma, p["etapa"], hoy, f"{hoy}_{idioma}", sesion)

    minutos = plan["anki_cruzado_min"]
    with st.container(border=True):
        if logica.del_dia(eventos, "anki_cruzado", otro, hoy):
            st.write(f"✅ Tarjetas de {nombre(otro).lower()}, {minutos} min")
        else:
            t, a, b = st.columns([3, 1, 1.2], vertical_alignment="center")
            t.write(f"Además: {minutos} min de tarjetas de {nombre(otro).lower()}, solo repaso.")
            a.button("Repasar", on_click=ir_a, args=("Tarjetas", otro), width="stretch")
            if b.button("Ya las hice", width="stretch"):
                guardar("anki_cruzado", "Repaso registrado.", idioma=otro, fecha=hoy.isoformat(), minutos=minutos)


def pagina_plan():
    idioma = st.segmented_control("Idioma", list(plan["idiomas"]), format_func=nombre, default="it", required=True)
    p = logica.progreso(plan, eventos, idioma)
    for e in logica.etapas(plan, eventos, idioma):
        n = e["numero"]
        marca = "▶ " if n == p["etapa"] else ""
        revision = f" · {e['revision']}" if e["revision"] else ""
        with st.expander(f"{marca}Etapa {n} (fase {e['fase']}): {e['tema']}{revision}", expanded=n == p["etapa"]):
            st.markdown(f"Reconocer: {e['gramatica']}  \nMeta: {e['meta']}")
            if st.toggle("Ver los videos de cada sesión", key=f"vid_{idioma}_{n}"):
                for s in range(1, p["objetivo"] + 1):
                    st.markdown(f"**Sesión {s}**")
                    for b in escucha.de_sesion(videos, idioma, n, s):
                        pagina_videos.lista(b)
            st.markdown("Otros sitios, si quieres más:")
            mostrar_recursos(idioma, n)
            if st.toggle("Editar", key=f"ed_{idioma}_{n}"):
                with st.form(f"editar_{idioma}_{n}"):
                    nuevo = {"tema": st.text_input("Tema", e["tema"]),
                             "gramatica": st.text_input("Reconocer", e["gramatica"]),
                             "meta": st.text_input("Meta", e["meta"])}
                    if st.form_submit_button("Guardar cambios"):
                        cambios = {k: v.strip() for k, v in nuevo.items() if v.strip() and v.strip() != e[k]}
                        if cambios:
                            guardar("edicion", "Etapa actualizada.", idioma=idioma, etapa=n, cambios=cambios)
    st.subheader("Historial")
    historia = [x for x in logica.vigentes(eventos) if x["tipo"] in ("avance", "edicion") and x["idioma"] == idioma]
    if not historia:
        st.caption("Sin cambios todavía.")
    for x in reversed(historia):
        if x["tipo"] == "avance":
            texto = f"repetir etapa {x['de']}" if x["a"] == x["de"] else f"de la etapa {x['de']} a la {x['a']}"
        else:
            texto = f"etapa {x['etapa']}: " + "; ".join(f"{k} → {v}" for k, v in x["cambios"].items())
        st.write(f"{x['ts'][:10]} · {texto}")


if "aviso" in st.session_state:
    st.toast(st.session_state.pop("aviso"))
st.session_state.setdefault("pagina", "Hoy")
pagina = st.segmented_control("Página", ["Hoy", "Tarjetas", "Videos", "Progreso", "Plan"], key="pagina",
                              label_visibility="collapsed", required=True)
principal = logica.que_toca(plan, hoy)[0]
estilo.aplicar(st.session_state.get("idioma_tarjetas") or principal or "it" if pagina == "Tarjetas" else principal)
if pagina == "Hoy":
    pagina_hoy()
elif pagina == "Tarjetas" and inicio:
    st.info(f"Las tarjetas se abren el {DIAS[inicio.weekday()]} {inicio.day} de {MESES[inicio.month - 1]}.")
elif pagina == "Tarjetas":
    pagina_tarjetas.pagina(plan, drive, hoy, logica.que_toca(plan, hoy)[0])
elif pagina == "Videos":
    pagina_videos.pagina(plan, eventos, hoy, logica.que_toca(plan, hoy)[0], guardar)
elif pagina == "Progreso":
    pagina_progreso.pagina(plan, eventos, hoy)
else:
    pagina_plan()
if drive:
    st.caption("Avance compartido entre tus PCs por Google Drive.")
else:
    st.warning("No encuentro la carpeta de Google Drive: el avance queda solo en este PC. Revisa que Drive esté abierto.")

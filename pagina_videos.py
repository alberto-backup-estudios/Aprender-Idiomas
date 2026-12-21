import json
from pathlib import Path
from urllib.parse import quote_plus

import streamlit as st

import datos
import logica
import youtube

CFG = json.loads((Path(__file__).parent / "busquedas.json").read_text(encoding="utf-8"))
BOTONES = {"util": "Visto: útil", "no_util": "Visto: no útil", "dificil": "Muy difícil", "facil": "Muy fácil",
           "canal_no": "No me interesa el canal"}
PARA = {"intensiva": "escucha intensiva", "extensa": "escucha extensa", "": "video por gusto"}


def valoraciones(eventos, idioma):
    return [e for e in logica.vigentes(eventos) if e["tipo"] == "video" and e["idioma"] == idioma]


def recomendados(plan, eventos, idioma, hoy, cantidad=4):
    etapa = logica.progreso(plan, eventos, idioma)["etapa"]
    fase = plan["idiomas"][idioma]["etapas"][etapa - 1]["fase"]
    return youtube.Buscador(datos.LOCAL).recomendados(idioma, CFG[idioma], etapa, fase, valoraciones(eventos, idioma),
                                                      hoy, cantidad)


def enlace(v):
    return f"https://www.youtube.com/watch?v={v['id']}"


def detalle(v):
    return f"{v['canal_nombre']} · {v['seg'] // 60}:{v['seg'] % 60:02d} · {PARA[youtube.bloque(v['seg'])]}"


def pagina(plan, eventos, hoy, principal, guardar):
    nombre = lambda c: plan["idiomas"][c]["nombre"]
    idioma = st.segmented_control("Idioma", list(plan["idiomas"]), format_func=nombre, default=principal or "it",
                                  key="idioma_videos") or principal or "it"
    p = logica.progreso(plan, eventos, idioma)
    etapa, cfg = p["etapa"], CFG[idioma]
    e = logica.etapas(plan, eventos, idioma)[etapa - 1]
    vals = valoraciones(eventos, idioma)
    n = youtube.nivel(e["fase"], vals, etapa)
    st.markdown(f"**Etapa {etapa}: {e['tema']}**  \nMeta: {e['meta']}")

    llave = youtube.clave()
    if llave:
        b = youtube.Buscador(datos.LOCAL)
        hay = b.candidatos(idioma, etapa, hoy)
        if st.button("Buscar más" if hay else "Buscar videos", type="secondary" if hay else "primary"):
            try:
                with st.spinner("Buscando en YouTube..."):
                    b.actualizar(idioma, cfg, etapa, n, llave, hoy)
            except youtube.ErrorYouTube as x:
                st.error(f"No se pudo buscar en YouTube: {x}.")
        lista = recomendados(plan, eventos, idioma, hoy)
        if hay is not None and not lista:
            st.info("No quedan videos adecuados. Prueba con «Buscar más».")
        for v in lista:
            with st.container(border=True):
                a, c = st.columns([1, 2])
                if v["miniatura"]:
                    a.image(v["miniatura"])
                titulo = v["titulo"].replace("[", "(").replace("]", ")")
                c.markdown(f"**[{titulo}]({enlace(v)})**")
                c.caption(detalle(v) + (" · con subtítulos" if v["subtitulos"] else ""))
                veredicto = c.selectbox("Tu opinión", list(BOTONES), format_func=BOTONES.get, index=None,
                                        placeholder="¿Qué te pareció?", key=f"v_{v['id']}", label_visibility="collapsed")
                if veredicto:
                    guardar("video", "Opinión guardada.", idioma=idioma, etapa=etapa, youtube_id=v["id"],
                            canal=v["canal"], titulo=v["titulo"], veredicto=veredicto)
        st.caption(f"Cuota de YouTube usada hoy: {b.usadas(hoy)} de {youtube.PRESUPUESTO}.")
    else:
        st.info("Falta la clave gratuita de YouTube para que la app elija los videos. "
                "Mientras tanto, estos enlaces abren las búsquedas de tu etapa.")
    st.subheader("Buscar en YouTube")
    for q in youtube.consultas(cfg, etapa, n):
        st.markdown(f"- [{q}](https://www.youtube.com/results?search_query={quote_plus(q)})")
    for canal in cfg["canales"]:
        st.markdown(f"- Canal recomendado: [{canal}](https://www.youtube.com/@{canal})")

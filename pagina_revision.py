"""Asistente al completar una etapa. Lo que Alberto escribe lo evalúa Claude en una sesión, no la app."""
import streamlit as st

import escucha
import pagina_videos
import revisiones

VEREDICTO = {"ok": "✅ Vas bien", "bajo": "🟡 Un poco bajo la meta", "muy_bajo": "🔴 Muy bajo la meta"}


def resultado(r):
    return f"{VEREDICTO[r['veredicto']]}. Entendiste {r['video_pct']} % (meta {r['meta_video_pct']} %)"


def _escribir(idioma, s, videos, hoy, guardar):
    n = s["etapa"]
    prueba = escucha.de_revision(videos, idioma, n)
    st.write("Toca revisión. Escribe en español lo que entendiste, aunque sea poco. No busques palabras.")
    st.markdown("**Video:** míralo sin leer los subtítulos")
    pagina_videos.linea(prueba["video"])
    if pagina_videos.subtitulos_en_imagen([prueba["video"]]):
        st.caption(pagina_videos.TAPAR)
    resumen = st.text_area("Qué entendiste del video", key=f"rev_{idioma}_{n}_video", height=140)
    podcast = ""
    if "podcast" in prueba:
        st.markdown("**Podcast:** escúchalo sin leer")
        pagina_videos.linea(prueba["podcast"])
        podcast = st.text_area("Qué entendiste del podcast", key=f"rev_{idioma}_{n}_podcast", height=140)
    if st.button("Enviar la prueba", type="primary", key=f"enviar_{idioma}"):
        if not resumen.strip():
            st.error("Escribe lo que entendiste del video, aunque sea poco.")
        elif "podcast" in prueba and not podcast.strip():
            st.error("Falta escribir lo que entendiste del podcast, aunque sea poco.")
        else:
            guardar("prueba", "Prueba guardada.", fecha=hoy.isoformat(),
                    **revisiones.prueba(idioma, n, prueba["video"]["id"], resumen, podcast))


def _evaluacion(s):
    st.info("Prueba guardada. Abre una sesión de Claude en idiomas para que la evalúe. Mientras tanto puedes seguir estudiando.")
    with st.expander("Lo que escribiste"):
        st.markdown("**Video**")
        st.text(s["prueba"]["resumen"])
        if s["prueba"].get("podcast"):
            st.markdown("**Podcast**")
            st.text(s["prueba"]["podcast"])


def _decidir(idioma, s, guardar):
    n, r = s["etapa"], s["revision"]
    if r:
        st.markdown(resultado(r))
        if r.get("podcast_ok") is not None:
            st.markdown("Podcast: " + ("captaste la idea." if r["podcast_ok"] else "todavía no captaste la idea."))
        if r.get("comentario"):
            st.text(r["comentario"])
        st.caption(f"Tarjetas maduras: {r['maduras']}. Es solo un dato, no cambia el resultado.")
    if s["paso"] == "fin":
        st.success("Terminaste todas las etapas de este idioma.")
    for col, a in zip(st.columns(len(s["opciones"])), s["opciones"]):
        texto = f"Pasar a la etapa {a}" if a > n else "Repetir la etapa" if a == n else f"Volver a la etapa {a}"
        if col.button(texto, type="primary" if a == s["propone"] else "secondary", key=f"ir_{idioma}_{a}",
                      help="Es lo que se propone según tu resultado." if r and a == s["propone"] else None,
                      width="stretch"):
            guardar("avance", f"Ahora estás en la etapa {a}." if a != n else f"Repites la etapa {n}.",
                    idioma=idioma, de=n, a=a)


def asistente(plan, videos, eventos, idioma, hoy, guardar):
    s = revisiones.estado(plan, eventos, idioma)
    if s["paso"] == "estudiar":
        return
    with st.container(border=True, key=f"revision_{idioma}"):
        st.markdown(f"**{plan['idiomas'][idioma]['nombre']}: etapa {s['etapa']} completada.**")
        if s["paso"] == "revision":
            _escribir(idioma, s, videos, hoy, guardar)
        elif s["paso"] == "evaluacion":
            _evaluacion(s)
        else:
            _decidir(idioma, s, guardar)

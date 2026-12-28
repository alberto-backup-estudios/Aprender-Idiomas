from datetime import date

import altair as alt
import streamlit as st

import estadisticas
import estilo
import pagina_revision

REFUERZO = {"revision": "la última revisión quedó un poco bajo la meta",
            "entendido": "en esta etapa estás entendiendo menos de la mitad"}


def sesiones(p):
    extra = p["hechas"] - p["objetivo"]
    return f"{min(p['hechas'], p['objetivo'])} de {p['objetivo']} sesiones" + (f" (y {extra} más)" if extra > 0 else "")


def horas(minutos):
    h, m = divmod(minutos, 60)
    return f"{h} h {m} min" if h else f"{m} min"


def _grafico(filas, campo, titulo, color, unidad, linea=False):
    # Las semanas sin dato quedan como hueco: unirlas inventaría un valor.
    datos = alt.Data(values=[{"semana": f"{date.fromisoformat(f['semana']):%d-%m}", "valor": f[campo],
                              "texto": "sin dato" if f[campo] is None else f"{f[campo]} {unidad}"} for f in filas])
    base = alt.Chart(datos, title=alt.TitleParams(titulo, anchor="start", fontSize=13, fontWeight="normal"))
    marca = (base.mark_line(color=color, strokeWidth=2, point=alt.OverlayMarkDef(color=color, size=70)) if linea
             else base.mark_bar(color=color, size=18, cornerRadiusEnd=4))
    escala = alt.Scale(domain=[0, 100]) if linea else alt.Scale(domainMin=0)
    return marca.encode(
        x=alt.X("semana:N", sort=None, title=None, axis=alt.Axis(labelAngle=0, ticks=False, labelOverlap=True)),
        y=alt.Y("valor:Q", title=None, scale=escala, axis=alt.Axis(values=[0, 50, 100]) if linea else alt.Axis(tickCount=4, format="d")),
        tooltip=[alt.Tooltip("semana:N", title="Semana del"), alt.Tooltip("texto:N", title=titulo)],
    ).properties(height=190)


def pagina(plan, eventos, hoy):
    p = estadisticas.progreso(plan, eventos, hoy)
    st.metric("Racha", f"{p['racha']} día" + ("" if p["racha"] == 1 else "s"),
              help="Días seguidos en que hiciste la sesión que tocaba. El domingo no la corta.")
    for c, d in p["idiomas"].items():
        with st.container(border=True, key=f"progreso_{c}"):
            e, total, semana = d["etapa"], d["total"], d["semana"]
            st.subheader(plan["idiomas"][c]["nombre"])
            st.progress(min(e["hechas"] / e["objetivo"], 1.0),
                        f"Etapa {e['etapa']}: {sesiones(e)}")
            if not total["minutos"]:
                st.caption("Todavía no hay sesiones registradas.")
                continue
            a, b, x = st.columns(3)
            a.metric("Tiempo total", horas(total["minutos"]))
            b.metric("Esta semana", horas(semana["minutos"]))
            x.metric("Entendido", "—" if total["entendido"] is None else f"{total['entendido']} %",
                     help="Promedio de todas las sesiones.")
            if d["refuerzo"]:
                st.info(f"Etapa con refuerzo: {REFUERZO[d['refuerzo']]}. En Videos verás sugerencias más fáciles.")
            filas = [f for f in p["semanas"] if f["idioma"] == c]
            a, b = st.columns(2)
            a.altair_chart(_grafico(filas, "minutos", "Minutos por semana", estilo.ACENTO[c], "min"), width="stretch")
            b.altair_chart(_grafico(filas, "entendido", "Cuánto entendí (%)", estilo.ACENTO[c], "%", linea=True),
                           width="stretch")
            with st.expander("Ver en tabla"):
                st.table([{"Semana del": f"{date.fromisoformat(f['semana']):%d-%m-%Y}", "Minutos": str(f["minutos"]),
                           "Sesiones": str(f["sesiones"]),
                           "Entendido": "—" if f["entendido"] is None else f"{f['entendido']} %"}
                          for f in reversed(filas)])
            if d["revisiones"]:
                st.markdown("**Revisiones**")
                for r in reversed(d["revisiones"]):
                    st.markdown(f"- Etapa {r['etapa']} ({date.fromisoformat(r['fecha']):%d-%m-%Y}): "
                                f"{pagina_revision.resultado(r)}")

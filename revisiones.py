"""Revisiones de etapa (F5 y 7.3 de ESPECIFICACION.md). Lógica pura sobre la lista de eventos."""
import logica

SESIONES_DOS_SEMANAS = 6
MIN_SESIONES_REFUERZO = 3


def veredicto(meta, video_pct):
    """Solo cuenta lo que entendió; las tarjetas maduras se guardan como dato (sección 0)."""
    diferencia = video_pct - meta["video_pct"]
    # Con metas de 15 % la resta sola nunca daría «muy_bajo».
    return "muy_bajo" if diferencia < -15 or video_pct < meta["video_pct"] / 2 else "ok" if diferencia >= -5 else "bajo"


def destino(plan, idioma, etapa, resultado):
    """Etapa que se propone después de la revisión; None si el plan terminó."""
    p = plan["idiomas"][idioma]
    if resultado == "muy_bajo":
        # Repetir las 2 semanas anteriores incluye la etapa recién hecha.
        return max(1, etapa - SESIONES_DOS_SEMANAS // p["sesiones_por_etapa"] + 1)
    return etapa + 1 if etapa < len(p["etapas"]) else None


def evaluar(plan, idioma, etapa, video_pct, maduras, podcast_ok=None, comentario=""):
    """Campos del evento «revision», listos para Registro.agregar. Lo registra Claude al evaluar la prueba."""
    meta = plan["idiomas"][idioma]["revisiones"].get(str(etapa))
    if not meta:
        raise ValueError(f"La etapa {etapa} no tiene revisión.")
    if not 0 <= video_pct <= 100 or maduras < 0:
        raise ValueError("El porcentaje va de 0 a 100 y las tarjetas no pueden ser negativas.")
    v = veredicto(meta, video_pct)
    return {"idioma": idioma, "etapa": etapa, "video_pct": video_pct, "maduras": maduras, "podcast_ok": podcast_ok,
            "comentario": comentario.strip(), "meta_video_pct": meta["video_pct"], "meta_tarjetas": meta["tarjetas"],
            "veredicto": v, "propone": destino(plan, idioma, etapa, v)}


def prueba(idioma, etapa, video, resumen, podcast=""):
    """Campos del evento «prueba»: lo que Alberto escribió en español sobre lo que entendió."""
    if not resumen.strip():
        raise ValueError("Escribe lo que entendiste, aunque sea poco.")
    return {"idioma": idioma, "etapa": etapa, "video": video, "resumen": resumen.strip(), "podcast": podcast.strip()}


def historial(eventos, idioma):
    return [e for e in logica.vigentes(eventos) if e["tipo"] == "revision" and e["idioma"] == idioma]


def estado(plan, eventos, idioma):
    """Qué se puede hacer al completar la etapa.

    paso: «estudiar» (faltan sesiones), «revision» (escribir la prueba), «evaluacion» (falta que Claude la evalúe), «decidir» (elegir una opción) o «fin».
    opciones: etapas a las que se puede ir; se guardan como evento «avance» con de=etapa y a=opción.
    """
    p = logica.progreso(plan, eventos, idioma)
    etapa, meta = p["etapa"], plan["idiomas"][idioma]["revisiones"].get(str(p["etapa"]))
    def ultima(tipo):
        return next((e for e in reversed(logica.vigentes(eventos)) if e["tipo"] == tipo and e["idioma"] == idioma
                     and e["etapa"] == etapa and e["ts"] > p["desde"]), None)

    hecha, escrita = ultima("revision"), ultima("prueba")
    res = {"paso": "estudiar", "etapa": etapa, "meta": meta, "revision": hecha, "prueba": escrita, "propone": None, "opciones": []}
    if not p["completa"]:
        return res
    if meta and not hecha:
        return {**res, "paso": "evaluacion" if escrita else "revision"}
    propone = hecha["propone"] if hecha else destino(plan, idioma, etapa, "ok")
    opciones = {etapa, propone} | (set() if p["ultima"] else {etapa + 1})
    return {**res, "paso": "decidir" if propone else "fin", "propone": propone, "opciones": sorted(opciones - {None})}


def refuerzo(plan, eventos, idioma):
    """Motivo por el que la etapa actual va con refuerzo («revision» o «entendido»), o None."""
    p = logica.progreso(plan, eventos, idioma)
    previas = historial(eventos, idioma)
    if previas and previas[-1]["veredicto"] == "bajo" and previas[-1]["etapa"] == p["etapa"] - 1:
        return "revision"
    notas = [e["entendido"] for e in logica.vigentes(eventos)
             if e["tipo"] == "sesion" and e["idioma"] == idioma and e["ts"] > p["desde"]
             and e.get("entendido") is not None]
    return "entendido" if len(notas) >= MIN_SESIONES_REFUERZO and sum(notas) / len(notas) < 50 else None

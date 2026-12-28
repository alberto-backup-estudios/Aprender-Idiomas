"""Datos de la página Progreso (F3 de ESPECIFICACION.md). Lógica pura sobre la lista de eventos."""
from datetime import date, timedelta

import logica
import revisiones


def lunes(dia):
    return dia - timedelta(days=dia.weekday())


def sumar(eventos):
    """Las tarjetas del otro idioma suman minutos, pero no cuentan como sesión."""
    sesiones = [e for e in eventos if e["tipo"] == "sesion"]
    notas = [e["entendido"] for e in sesiones if e.get("entendido") is not None]
    return {"minutos": sum(e.get("minutos") or 0 for e in eventos), "sesiones": len(sesiones),
            "entendido": round(sum(notas) / len(notas)) if notas else None}


def _estudio(eventos, idioma):
    return [e for e in logica.vigentes(eventos) if e["tipo"] in ("sesion", "anki_cruzado") and e["idioma"] == idioma]


def semanas(plan, eventos, hoy, cantidad=8):
    """Una fila por semana (lunes a domingo) e idioma, de la más antigua a la actual, con ceros si no hubo estudio."""
    inicio = lunes(hoy) - timedelta(weeks=cantidad - 1)
    grupos = {}
    for idioma in plan["idiomas"]:
        for e in _estudio(eventos, idioma):
            grupos.setdefault((lunes(date.fromisoformat(e["fecha"])), idioma), []).append(e)
    return [{"semana": s.isoformat(), "idioma": idioma, **sumar(grupos.get((s, idioma), []))}
            for s in (inicio + timedelta(weeks=i) for i in range(cantidad)) for idioma in plan["idiomas"]]


def progreso(plan, eventos, hoy, cantidad=8):
    filas = semanas(plan, eventos, hoy, cantidad)
    actual = lunes(hoy).isoformat()
    return {"racha": logica.racha(plan, eventos, hoy), "semanas": filas,
            "idiomas": {c: {"total": sumar(_estudio(eventos, c)),
                            "semana": next(f for f in filas if f["semana"] == actual and f["idioma"] == c),
                            "etapa": logica.progreso(plan, eventos, c),
                            "refuerzo": revisiones.refuerzo(plan, eventos, c),
                            "revisiones": revisiones.historial(eventos, c)} for c in plan["idiomas"]}}

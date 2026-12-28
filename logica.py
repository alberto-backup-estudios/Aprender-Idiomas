"""Lógica pura: todo el estado se deduce de la lista de eventos."""
from datetime import datetime, timedelta

CAMPOS_EDITABLES = ("tema", "gramatica", "meta")
ESTUDIO = ("sesion", "anki_cruzado", "avance", "prueba", "revision", "repaso")


def inicio(eventos):
    """Fecha (AAAA-MM-DD) del último evento «reinicio», o None."""
    return max(((e["ts"], e["fecha"]) for e in eventos if e["tipo"] == "reinicio"), default=(None, None))[1]


def _dia(e):
    return e.get("fecha") or e.get("dia") or datetime.fromisoformat(e["ts"]).astimezone().date().isoformat()


def vigentes(eventos):
    """Eventos que cuentan: sin borrados ni repetidos, y sin el estudio anterior al último reinicio."""
    desde = inicio(eventos)
    borrados = {e["ref"] for e in eventos if e["tipo"] == "borrar"}
    unicos = {e["id"]: e for e in eventos if e["tipo"] not in ("borrar", "reinicio") and e["id"] not in borrados
              and not (desde and e["tipo"] in ESTUDIO and _dia(e) < desde)}
    return sorted(unicos.values(), key=lambda e: (e["ts"], e["id"]))


def que_toca(plan, dia):
    """Devuelve (idioma principal, idioma del Anki cruzado); (None, None) si es descanso."""
    principal = plan["calendario"][str(dia.weekday())]
    if principal is None:
        return None, None
    return principal, next(c for c in plan["idiomas"] if c != principal)


def progreso(plan, eventos, idioma):
    """Etapa actual y sesiones hechas desde el último avance."""
    total = len(plan["idiomas"][idioma]["etapas"])
    etapa, hechas, desde = 1, 0, ""
    for e in vigentes(eventos):
        if e.get("idioma") != idioma:
            continue
        if e["tipo"] == "sesion":
            hechas += 1
        # Si los dos PCs registran el mismo avance, el segundo ya no parte de la etapa actual.
        elif e["tipo"] == "avance" and e["de"] == etapa and 1 <= e["a"] <= total:
            etapa, hechas, desde = e["a"], 0, e["ts"]
    objetivo = plan["idiomas"][idioma]["sesiones_por_etapa"]
    return {"etapa": etapa, "hechas": hechas, "objetivo": objetivo, "desde": desde,
            "completa": hechas >= objetivo, "ultima": etapa == total}


def etapas(plan, eventos, idioma):
    """Etapas del plan con las ediciones de Alberto aplicadas."""
    res = [dict(x) for x in plan["idiomas"][idioma]["etapas"]]
    for e in vigentes(eventos):
        if e["tipo"] == "edicion" and e["idioma"] == idioma:
            res[e["etapa"] - 1].update({k: v for k, v in e["cambios"].items() if k in CAMPOS_EDITABLES})
    return res


def recursos(plan, idioma, etapa):
    return [r for r in plan["idiomas"][idioma]["recursos"] if r["desde"] <= etapa <= r["hasta"]]


def del_dia(eventos, tipo, idioma, dia):
    return [e for e in vigentes(eventos)
            if e["tipo"] == tipo and e["idioma"] == idioma and e["fecha"] == dia.isoformat()]


def racha(plan, eventos, hoy):
    hechos = {(e["fecha"], e["idioma"]) for e in vigentes(eventos) if e["tipo"] == "sesion"}
    if not hechos:
        return 0
    primero = min(f for f, _ in hechos)
    dia, n = hoy, 0
    while dia.isoformat() >= primero:
        idioma, _ = que_toca(plan, dia)
        if idioma:
            if (dia.isoformat(), idioma) in hechos:
                n += 1
            elif dia != hoy:
                break
        dia -= timedelta(days=1)
    return n

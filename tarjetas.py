"""Repetición espaciada (variante simple de SM-2). El estado se deduce de los repasos registrados."""
from datetime import date, timedelta

from logica import vigentes

NUEVAS_POR_DIA = 15
MADURA = 21
NOTAS = {"otra": "Otra vez", "dificil": "Difícil", "bien": "Bien", "facil": "Fácil"}


def responder(estado, nota, dia):
    """Nuevo estado de la tarjeta tras responder. estado=None si es nueva."""
    e = dict(estado or {"dias": 0, "facilidad": 2.5, "primera": dia.isoformat()})
    e["veces"] = e.get("veces", 0) + 1
    e["dia"] = dia.isoformat()
    if nota == "sabida":
        return {**e, "sabida": True}
    antes, f = e["dias"], e["facilidad"]
    if nota == "otra":
        dias, f = 0, f - 0.2
    elif antes == 0:
        dias = 4 if nota == "facil" else 1
    elif nota == "dificil":
        dias, f = max(antes + 1, round(antes * 1.2)), f - 0.15
    elif nota == "bien":
        dias = max(antes + 1, round(antes * f))
    else:
        dias, f = max(antes + 2, round(antes * f * 1.3)), f + 0.15
    e.update(dias=min(dias, 365), facilidad=max(1.3, f), vence=(dia + timedelta(days=min(dias, 365))).isoformat())
    return e


def estados(repasos):
    res = {}
    for r in vigentes(repasos):
        res[r["tarjeta"]] = responder(res.get(r["tarjeta"]), r["nota"], date.fromisoformat(r["dia"]))
        res[r["tarjeta"]]["ts"] = r["ts"]
    return res


def resumen(mazo, est, hoy, max_nuevas):
    """Pendientes de hoy y conteos del mazo; `siguiente` es None cuando no queda nada."""
    h = hoy.isoformat()
    mias = [(t, est[t["id"]]) for t in mazo if t["id"] in est]
    activas = [(t, e) for t, e in mias if not e.get("sabida")]
    pendientes = sorted((x for x in activas if x[1]["vence"] <= h), key=lambda x: (x[1]["vence"], x[1]["ts"]))
    nuevas_hoy = sum(e["primera"] == h for _, e in activas)
    por_ver = [t for t in mazo if t["id"] not in est][:max(0, max_nuevas - nuevas_hoy)]
    # Las falladas hoy vuelven al final, para que pasen unos minutos antes de verlas otra vez.
    falladas = [t for t, e in pendientes if e["dia"] == h]
    cola = [t for t, e in pendientes if e["dia"] != h] or por_ver or falladas
    siguiente = cola[0] if cola else None
    return {"siguiente": siguiente, "pendientes": len(pendientes), "nuevas": len(por_ver), "nuevas_hoy": nuevas_hoy,
            "maduras": sum(e["dias"] >= MADURA for _, e in activas), "aprendiendo": len(activas),
            "sabidas": len(mias) - len(activas), "total": len(mazo)}


def plazo(dias):
    return "hoy" if dias == 0 else "1 día" if dias == 1 else f"{dias} días" if dias < 60 else f"{round(dias / 30)} meses"

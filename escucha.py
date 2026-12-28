"""Qué escuchar en cada sesión, con videos concretos elegidos en escucha.json. Lógica pura."""
import json
from pathlib import Path

import logica

GUIA = {
    "Escucha intensiva": "Míralo 3 veces: sin leer el texto, leyéndolo y otra vez sin leer. Es el mismo video en dos sesiones seguidas.",
    "Escucha extensa": "Míralo de corrido, sin parar. Basta con seguir la idea general.",
    "Escuchar": "Primero sin leer el texto, después leyéndolo y, si queda tiempo, otra vez sin leer.",
}


def cargar():
    return json.loads((Path(__file__).parent / "escucha.json").read_text(encoding="utf-8"))


def _con_enlace(v):
    return {**v, "url": f"https://www.youtube.com/watch?v={v['id']}"}


def de_sesion(datos, idioma, etapa, sesion):
    """Bloques de escucha de una sesión (desde 1). Si hay más sesiones que las previstas, vuelve a empezar."""
    lista = datos["etapas"][idioma][str(etapa)]
    return [{"bloque": b, "guia": GUIA[b], "videos": [_con_enlace(v) for v in videos]}
            for b, videos in lista[(sesion - 1) % len(lista)].items()]


def de_hoy(datos, plan, eventos, idioma, hoy):
    """Lo que toca según el avance. Si la sesión de hoy ya se registró, sigue mostrando la de hoy."""
    p = logica.progreso(plan, eventos, idioma)
    registradas = [e for e in logica.del_dia(eventos, "sesion", idioma, hoy) if e["ts"] > p["desde"]]
    sesion = p["hechas"] + (0 if registradas else 1)
    return {"etapa": p["etapa"], "sesion": sesion, "objetivo": p["objetivo"], "hecha": bool(registradas),
            "bloques": de_sesion(datos, idioma, p["etapa"], sesion)}


def de_revision(datos, idioma, etapa):
    """Videos para la prueba de la revisión: {"video": ..., "podcast": ...}; vacío si la etapa no tiene."""
    return {k: _con_enlace(v) for k, v in datos["revisiones"][idioma].get(str(etapa), {}).items()}

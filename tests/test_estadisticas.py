from datetime import date

import estadisticas
from test_logica import ev, ses

HOY = date(2026, 12, 30)


def test_semanas(plan):
    e = [{**ses("it", "2026-12-21"), "minutos": 45, "entendido": 40},
         {**ses("it", "2026-12-27"), "minutos": 25, "entendido": 61},
         {**ses("it", "2026-12-28"), "minutos": 45, "entendido": None},
         ev("anki_cruzado", idioma="it", fecha="2026-12-29", minutos=5),
         {**ses("it", "2026-10-01"), "minutos": 45, "entendido": 10}]
    f = [x for x in estadisticas.semanas(plan, e, HOY) if x["idioma"] == "it"]
    assert len(f) == 8 and f[0]["semana"] == "2026-11-09" and f[0]["minutos"] == 0 and f[0]["entendido"] is None
    assert f[-2] == {"semana": "2026-12-21", "idioma": "it", "minutos": 70, "sesiones": 2, "entendido": 50}
    assert f[-1] == {"semana": "2026-12-28", "idioma": "it", "minutos": 50, "sesiones": 1, "entendido": None}
    p = estadisticas.progreso(plan, e, HOY)["idiomas"]["it"]
    assert p["total"] == {"minutos": 165, "sesiones": 4, "entendido": 37}
    assert p["semana"]["minutos"] == 50 and p["etapa"]["hechas"] == 4


def test_sin_datos_y_borrados(plan):
    s = {**ses("de", "2026-12-29"), "minutos": 45, "entendido": 50}
    for e in ([], [s, ev("borrar", ref=s["id"])]):
        p = estadisticas.progreso(plan, e, HOY)
        assert p["racha"] == 0 and len(p["semanas"]) == 16
        assert p["idiomas"]["de"]["total"] == {"minutos": 0, "sesiones": 0, "entendido": None}
        assert p["idiomas"]["de"]["revisiones"] == []

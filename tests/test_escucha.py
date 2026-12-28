import re
from datetime import date

import escucha
from test_logica import ev, ses

DATOS = escucha.cargar()


def test_datos_completos(plan):
    for c, p in plan["idiomas"].items():
        bloques = {b["nombre"] for b in p["rutina"] if b["nombre"].startswith("Escuch") or b["nombre"].startswith("Escucha")}
        assert set(DATOS["etapas"][c]) == {str(n) for n in range(1, 13)}
        for sesiones in DATOS["etapas"][c].values():
            assert len(sesiones) == p["sesiones_por_etapa"]
            for s in sesiones:
                assert set(s) == bloques
                for videos in s.values():
                    assert videos and all(re.fullmatch(r"[\w-]{11}", v["id"]) and v["titulo"] and v["seg"] > 0 for v in videos)
                    assert 180 <= sum(v["seg"] for v in videos) <= 1600
        assert set(DATOS["revisiones"][c]) == set(p["revisiones"])


def test_videos_de_revision_no_vistos_antes():
    for c, etapas in DATOS["etapas"].items():
        usados = {v["id"] for ss in etapas.values() for s in ss for vs in s.values() for v in vs}
        for r in DATOS["revisiones"][c].values():
            assert not usados & {v["id"] for v in r.values()}


def test_de_hoy_sigue_el_avance(plan):
    hoy = date(2027, 1, 6)
    ids = lambda r: [v["id"] for b in r["bloques"] for v in b["videos"]]
    r = escucha.de_hoy(DATOS, plan, [], "it", hoy)
    assert (r["etapa"], r["sesion"], r["hecha"]) == (1, 1, False)
    assert r["bloques"][0]["videos"][0]["url"].startswith("https://www.youtube.com/watch?v=")
    e = [ses("it", "2027-01-04")]
    segunda = escucha.de_hoy(DATOS, plan, e, "it", hoy)
    assert segunda["sesion"] == 2 and ids(segunda) != ids(r)
    e.append(ses("it", "2027-01-06"))
    hecha = escucha.de_hoy(DATOS, plan, e, "it", hoy)
    assert (hecha["sesion"], hecha["hecha"]) == (2, True) and ids(hecha) == ids(segunda)
    e.append(ev("avance", idioma="it", de=1, a=2))
    assert escucha.de_hoy(DATOS, plan, e, "it", hoy)["etapa"] == 2


def test_sesiones_de_mas_y_revision():
    assert escucha.de_sesion(DATOS, "de", 1, 4) == escucha.de_sesion(DATOS, "de", 1, 1)
    assert set(escucha.de_revision(DATOS, "it", 4)) == {"video", "podcast"}
    assert set(escucha.de_revision(DATOS, "de", 4)) == {"video"} and escucha.de_revision(DATOS, "de", 3) == {}

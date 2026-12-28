import pytest

import logica
import revisiones
import youtube
from test_logica import ev, ses


def revisar(plan, idioma, etapa, video, maduras):
    return ev("revision", fecha="2026-12-28", **revisiones.evaluar(plan, idioma, etapa, video, maduras))


def en_etapa(idioma, etapa, sesiones):
    return [ev("avance", idioma=idioma, de=i, a=i + 1) for i in range(1, etapa)] + [ses(idioma) for _ in range(sesiones)]


@pytest.mark.parametrize("video,maduras,esperado", [
    (35, 340, "ok"), (34, 340, "bajo"), (35, 339, "bajo"), (25, 300, "bajo"), (24, 400, "muy_bajo"),
    (40, 299, "muy_bajo"), (100, 1000, "ok")])
def test_veredicto(plan, video, maduras, esperado):
    assert revisiones.veredicto(plan["idiomas"]["it"]["revisiones"]["4"], video, maduras) == esperado


def test_criterio_fase_2(plan):
    e = en_etapa("it", 4, 6)
    assert revisiones.estado(plan, e, "it")["paso"] == "revision"
    e.append(revisar(plan, "it", 4, 20, 400))
    s = revisiones.estado(plan, e, "it")
    assert (s["paso"], s["revision"]["veredicto"], s["propone"], s["opciones"]) == ("decidir", "muy_bajo", 4, [4, 5])
    e.append(ev("avance", idioma="it", de=4, a=4))
    assert revisiones.estado(plan, e, "it")["paso"] == "estudiar"
    e += [ses("it") for _ in range(6)]
    assert revisiones.estado(plan, e, "it")["paso"] == "revision"


def test_aleman_repite_dos_etapas(plan):
    e = en_etapa("de", 4, 3) + [revisar(plan, "de", 4, 15, 100)]
    s = revisiones.estado(plan, e, "de")
    assert (s["propone"], s["opciones"]) == (3, [3, 4, 5])
    e.append(ev("avance", idioma="de", de=4, a=3))
    assert logica.progreso(plan, e, "de")["etapa"] == 3


def test_estado_sin_revision_y_final(plan):
    assert revisiones.estado(plan, [ses("de")], "de")["paso"] == "estudiar"
    s = revisiones.estado(plan, en_etapa("de", 1, 3), "de")
    assert (s["paso"], s["propone"], s["opciones"]) == ("decidir", 2, [1, 2])
    fin = en_etapa("de", 12, 3) + [revisar(plan, "de", 12, 50, 800)]
    s = revisiones.estado(plan, fin, "de")
    assert (s["paso"], s["opciones"]) == ("fin", [12])


def test_revision_borrada(plan):
    e = en_etapa("it", 4, 6) + [revisar(plan, "it", 4, 40, 400)]
    e.append(ev("borrar", ref=e[-1]["id"]))
    assert revisiones.estado(plan, e, "it")["paso"] == "revision"


def test_evaluar_rechaza(plan):
    for args in ((3, 40, 400), (4, 101, 400), (4, -1, 400), (4, 40, -1)):
        with pytest.raises(ValueError):
            revisiones.evaluar(plan, "it", *args)


def test_refuerzo(plan):
    e = en_etapa("it", 4, 6) + [revisar(plan, "it", 4, 30, 400), ev("avance", idioma="it", de=4, a=5)]
    assert revisiones.refuerzo(plan, e, "it") == "revision"
    assert revisiones.refuerzo(plan, e + [ev("avance", idioma="it", de=5, a=6)], "it") is None
    bajas = [{**ses("de"), "entendido": x} for x in (40, 50, 45)]
    assert revisiones.refuerzo(plan, bajas[:2], "de") is None
    assert revisiones.refuerzo(plan, bajas, "de") == "entendido"
    assert revisiones.refuerzo(plan, bajas + [ev("avance", idioma="de", de=1, a=2)], "de") is None


def test_refuerzo_baja_el_nivel():
    assert (youtube.nivel(2, [], 5), youtube.nivel(2, [], 5, True), youtube.nivel(1, [], 1, True)) == (1, 0, 0)
    dificil = [{"veredicto": "dificil", "etapa": 9}] * 3
    assert youtube.nivel(3, dificil, 9, True) == 1

from datetime import date

import logica

n = 0


def ev(tipo, **k):
    global n
    n += 1
    return {"id": str(n), "ts": f"{n:06d}", "tipo": tipo, **k}


def ses(idioma, fecha="2026-12-22"):
    return ev("sesion", idioma=idioma, fecha=fecha)


def test_plan_completo(plan):
    for c, sesiones in (("it", 6), ("de", 3)):
        p = plan["idiomas"][c]
        assert [e["numero"] for e in p["etapas"]] == list(range(1, 13))
        assert all(e["tema"] and e["gramatica"] and e["meta"] for e in p["etapas"])
        assert p["sesiones_por_etapa"] == sesiones and sum(b["min"] for b in p["rutina"]) == 45
        assert set(p["revisiones"]) == {"4", "8", "12"}
    assert sum(b["min_corta"] for b in plan["idiomas"]["it"]["rutina"]) == 25


def test_que_toca(plan):
    esperado = ["it", "de", "it", "de", "it", "de", None]
    assert [logica.que_toca(plan, date(2026, 12, 21 + i))[0] for i in range(7)] == esperado
    assert logica.que_toca(plan, date(2026, 12, 22)) == ("de", "it")


def test_avance_por_sesiones(plan):
    e = [ses("de"), ses("de"), ses("it")]
    assert not logica.progreso(plan, e, "de")["completa"]
    e.append(ses("de"))
    assert logica.progreso(plan, e, "de")["completa"]
    e.append(ev("avance", idioma="de", de=1, a=2))
    p = logica.progreso(plan, e, "de")
    assert (p["etapa"], p["hechas"]) == (2, 0)
    e.append(ev("avance", idioma="de", de=1, a=2))
    assert logica.progreso(plan, e, "de")["etapa"] == 2


def test_repetir_y_borrar(plan):
    s = [ses("de") for _ in range(3)]
    assert logica.progreso(plan, s + [ev("borrar", ref=s[0]["id"])], "de")["hechas"] == 2
    p = logica.progreso(plan, s + [ev("avance", idioma="de", de=1, a=1)], "de")
    assert (p["etapa"], p["hechas"]) == (1, 0)


def test_racha(plan):
    e = [ses("de", "2026-12-24"), ses("it", "2026-12-25"), ses("de", "2026-12-26")]
    assert logica.racha(plan, e, date(2026, 12, 27)) == 3
    assert logica.racha(plan, e, date(2026, 12, 28)) == 3
    assert logica.racha(plan, e, date(2026, 12, 29)) == 0
    assert logica.racha(plan, [ses("de", "2026-12-28")], date(2026, 12, 28)) == 0


def test_edicion(plan):
    e = [ev("edicion", idioma="it", etapa=2, cambios={"tema": "Amigos", "numero": 99})]
    x = logica.etapas(plan, e, "it")[1]
    assert (x["tema"], x["numero"]) == ("Amigos", 2)
    assert plan["idiomas"]["it"]["etapas"][1]["tema"] == "Familia"


def test_reinicio(plan):
    viejo = [ses("it", "2026-12-21"), ev("avance", idioma="it", de=1, a=2), ev("edicion", idioma="it", etapa=2, cambios={"tema": "X"})]
    viejo[1]["ts"] = "2026-12-21T15:00:00+00:00"
    r = {**ev("reinicio", fecha="2027-01-04"), "ts": "2026-12-28T15:00:00+00:00"}
    e = viejo + [r, ses("it", "2026-12-30")]
    p = logica.progreso(plan, e, "it")
    assert logica.inicio(e) == "2027-01-04" and logica.inicio(viejo) is None
    assert (p["etapa"], p["hechas"]) == (1, 0) and logica.racha(plan, e, date(2027, 1, 4)) == 0
    assert logica.etapas(plan, e, "it")[1]["tema"] == "X"
    assert logica.progreso(plan, e + [ses("it", "2027-01-04")], "it")["hechas"] == 1

from datetime import date, timedelta

import tarjetas as sr
from preparar_mazos import corregir_articulos, partir_ejemplo

HOY = date(2026, 12, 22)


def test_plazos_crecen_y_vuelven():
    e, dia, dias = None, HOY, []
    for _ in range(5):
        e = sr.responder(e, "bien", dia)
        dias.append(e["dias"])
        dia += timedelta(days=e["dias"])
    assert dias == [1, 2, 5, 12, 30]
    e = sr.responder(e, "otra", dia)
    assert e["dias"] == 0 and e["vence"] == dia.isoformat()
    assert sr.responder(e, "bien", dia)["dias"] == 1


def test_orden_de_botones():
    for previo in (None, {"dias": 1, "facilidad": 2.5}, {"dias": 10, "facilidad": 1.3}):
        d = [sr.responder(previo, n, HOY)["dias"] for n in sr.NOTAS]
        assert d == sorted(d)


def test_resumen():
    mazo = [{"id": str(i)} for i in range(30)]
    rep = [{"id": f"r{i}", "ts": f"{i:03d}", "tipo": "repaso", "tarjeta": str(i), "nota": n, "dia": HOY.isoformat()}
           for i, n in enumerate(["bien", "otra", "sabida"])]
    r = sr.resumen(mazo, sr.estados(rep), HOY, 15)
    assert (r["pendientes"], r["nuevas"], r["nuevas_hoy"], r["sabidas"]) == (1, 13, 2, 1)
    assert r["siguiente"]["id"] == "3"
    assert sr.resumen(mazo, sr.estados(rep), HOY, 2)["siguiente"]["id"] == "1"
    assert sr.resumen(mazo, sr.estados(rep), HOY + timedelta(days=1), 0)["pendientes"] == 2
    assert sr.resumen(mazo, {}, HOY, 0)["siguiente"] is None


def test_limpieza_italiano():
    assert corregir_articulos("Il scienziato vede il specchio e un studente") == "Lo scienziato vede lo specchio e uno studente"
    assert corregir_articulos("Il sole e un zaino") == "Il sole e uno zaino"
    assert partir_ejemplo("Ho un gatto. (Tengo un gato.)") == ("Ho un gatto.", "Tengo un gato.")




def test_reinicio_deja_las_tarjetas_como_nuevas():
    r = [{"id": "1", "ts": "2026-12-21T19:00:00+00:00", "tipo": "repaso", "tarjeta": "a", "nota": "bien", "dia": "2026-12-21"},
         {"id": "2", "ts": "2026-12-28T19:00:00+00:00", "tipo": "reinicio", "fecha": "2027-01-04"},
         {"id": "3", "ts": "2027-01-04T19:00:00+00:00", "tipo": "repaso", "tarjeta": "b", "nota": "bien", "dia": "2027-01-04"}]
    assert set(sr.estados(r)) == {"b"}

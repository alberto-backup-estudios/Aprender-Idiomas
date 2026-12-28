import json
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).parent.parent / "app.py")


@pytest.fixture
def abrir(tmp_path, monkeypatch):
    import datos
    monkeypatch.setattr(datos, "LOCAL", tmp_path / "datos")
    drive = tmp_path / "Idiomas" / "Avance"
    drive.mkdir(parents=True)
    monkeypatch.setattr(datos, "carpeta_drive", lambda: drive)
    monkeypatch.setenv("YOUTUBE_API_KEY", "")
    monkeypatch.setattr("youtube.RAIZ", tmp_path)
    for carpeta in ("Italiano", "Aleman"):
        (drive.parent / carpeta).mkdir()
        mazo = [{"id": f"{carpeta}{i}", "palabra": f"palabra{i}", "frase": "f", "es": f"traducción{i}", "frase_es": "g",
                 "nota": "", "audio": None} for i in range(3)]
        (drive.parent / carpeta / "mazo.json").write_text(json.dumps({"apkg": "x", "tarjetas": mazo}), encoding="utf-8")

    def _abrir(dia):
        monkeypatch.setenv("IDIOMAS_HOY", dia)
        at = AppTest.from_file(APP, default_timeout=30).run()
        assert not at.exception
        return at
    return _abrir


def boton(at, texto):
    return next(b for b in at.button if b.label.startswith(texto))


def registrar(at):
    at.checkbox[0].check()
    boton(at, "Registrar sesión").click().run()
    assert not at.exception
    assert any("Hecho" in s.value for s in at.success)


def test_martes_aleman_y_avance(abrir):
    at = abrir("2026-12-22")
    assert "Alemán" in at.header[0].value and "etapa 1" in at.header[0].value
    assert len(at.checkbox) == 4
    for dia in ("2026-12-22", "2026-12-24", "2026-12-26"):
        at = abrir(dia)
        registrar(at)
    boton(at, "Pasar a la etapa 2").click().run()
    assert "etapa 2" in at.header[0].value


def test_exige_un_bloque_y_deshacer(abrir):
    at = abrir("2026-12-21")
    boton(at, "Registrar sesión").click().run()
    assert at.error
    registrar(at)
    boton(at, "Deshacer").click().run()
    assert not at.success


def test_domingo_descanso(abrir):
    assert abrir("2026-12-27").header[0].value == "Descanso"


def test_estudiar_tarjetas(abrir):
    at = abrir("2026-12-22")
    boton(at, "Estudiar tarjetas: 0 por repasar y 3 nuevas").click().run()
    assert "palabra0" in at.markdown[0].value
    boton(at, "Ya la sé").click().run()
    for nota in ("Otra vez", "Bien", "Bien"):
        boton(at, "Ver respuesta").click().run()
        boton(at, nota).click().run()
        assert not at.exception
    assert any("Listo por hoy" in s.value for s in at.success)
    boton(at, "Deshacer").click().run()
    assert not at.success
    at = abrir("2026-12-23")
    boton(at, "Repasar").click().run()
    assert at.metric[0].value == "2" and at.metric[1].value == "0"


def test_casillas_se_conservan_al_cambiar_de_pagina(abrir):
    at = abrir("2026-12-22")
    at.checkbox[1].check().run()
    boton(at, "Estudiar").click().run()
    at.session_state["pagina"] = "Hoy"
    at.run()
    assert at.checkbox[1].value


def test_videos_sin_clave(abrir):
    at = abrir("2026-12-22")
    at.session_state["pagina"] = "Videos"
    at.run()
    assert not at.exception and at.info
    assert any("youtube.com/results" in m.value for m in at.markdown)


def reiniciar(tmp_path, fecha):
    import datos
    datos.Registro(drive=tmp_path / "Idiomas" / "Avance").agregar("reinicio", fecha=fecha)


def enlaces(at):
    return [m.value for m in at.markdown if "youtube.com/watch" in m.value]


def test_hoy_escuchar_primero_con_los_videos_de_la_sesion(abrir):
    import escucha
    for dia, idioma, orden in (("2026-12-21", "it", ["Escucha intensiva", "Escucha extensa", "Repaso de tarjetas"]),
                               ("2026-12-22", "de", ["Escuchar", "Tarjetas", "Leer"])):
        at = abrir(dia)
        assert [c.label for c in at.checkbox][:3] == [f"**{i}. {n}**" for i, n in enumerate(orden, 1)]
        esperados = [v["url"] for b in escucha.de_sesion(escucha.cargar(), idioma, 1, 1) for v in b["videos"]]
        assert len(enlaces(at)) == len(esperados)
        assert all(u in m for u, m in zip(esperados, enlaces(at)))
        assert not any("/@" in m.value for m in at.markdown)


def test_el_bloque_se_guarda_sin_numero(abrir, tmp_path):
    import datos
    registrar(abrir("2026-12-22"))
    e = datos.Registro(drive=tmp_path / "Idiomas" / "Avance").leer()[-1]
    assert e["bloques"][0]["nombre"] == "Escuchar"


def test_antes_del_inicio_solo_se_ven_videos(abrir, tmp_path):
    reiniciar(tmp_path, "2027-01-04")
    for dia in ("2026-12-29", "2027-01-03"):
        at = abrir(dia)
        assert at.header[0].value == "Empiezas el lunes 4 de enero"
        assert enlaces(at) and not at.checkbox and not at.button
        at.session_state["pagina"] = "Tarjetas"
        at.run()
        assert not at.exception and at.info and not at.button
    at = abrir("2027-01-04")
    assert "Italiano" in at.header[0].value and at.checkbox


def test_plan_muestra_los_videos_por_sesion(abrir):
    at = abrir("2026-12-22")
    at.session_state["pagina"] = "Plan"
    at.run()
    assert not enlaces(at)
    at.toggle(key="vid_it_1").set_value(True).run()
    assert not at.exception and len(enlaces(at)) >= 6


def completar(tmp_path, plan, idioma, etapa, entendido=60, hasta=None):
    """Deja la etapa completa, con el avance desde la 1."""
    import datos
    r = datos.Registro(drive=tmp_path / "Idiomas" / "Avance")
    for i in range(1, etapa):
        r.agregar("avance", idioma=idioma, de=i, a=i + 1)
    for _ in range(hasta or plan["idiomas"][idioma]["sesiones_por_etapa"]):
        r.agregar("sesion", idioma=idioma, fecha="2026-12-14", etapa=etapa, minutos=45, entendido=entendido, bloques=[])
    return r


def textos(at):
    return " ".join(m.value for m in [*at.markdown, *at.caption, *at.info, *at.text])


def test_revision_completa(abrir, tmp_path, plan):
    import revisiones
    r = completar(tmp_path, plan, "it", 4)
    at = abrir("2026-12-21")
    assert not any(b.label.startswith("Pasar a la etapa") for b in at.button)
    boton(at, "Enviar la prueba").click().run()
    assert at.error
    at.text_area[0].set_value("Salen a cenar").run()
    boton(at, "Enviar la prueba").click().run()
    assert at.error, "falta el podcast"
    at.session_state["pagina"] = "Plan"
    at.run()
    at.session_state["pagina"] = "Hoy"
    at.run()
    assert at.text_area[0].value == "Salen a cenar", "el borrador se conserva al cambiar de página"
    at.text_area[1].set_value("Dos amigos conversan").run()
    boton(at, "Enviar la prueba").click().run()
    assert not at.exception and not at.text_area
    p = [e for e in r.leer() if e["tipo"] == "prueba"][-1]
    assert (p["etapa"], p["resumen"], p["podcast"], p["fecha"]) == (4, "Salen a cenar", "Dos amigos conversan", "2026-12-21")
    assert "Abre una sesión de Claude" in textos(at) and "Salen a cenar" in textos(at)
    assert not any(b.label.startswith("Pasar a la etapa") for b in at.button)

    r.agregar("revision", fecha="2026-12-21", **revisiones.evaluar(plan, "it", 4, 30, 120, True, "Captaste el tema."))
    at = abrir("2026-12-21")
    assert "Entendiste 30 % (meta 40 %)" in textos(at) and "Captaste el tema." in textos(at)
    assert "no cambia el resultado" in textos(at)
    boton(at, "Pasar a la etapa 5").click().run()
    assert "etapa 5" in at.header[0].value and not at.exception
    at.session_state["pagina"] = "Videos"
    at.run()
    assert "va con refuerzo" in textos(at)


def test_revision_muy_baja_en_aleman_propone_volver(abrir, tmp_path, plan):
    import revisiones
    r = completar(tmp_path, plan, "de", 4)
    at = abrir("2026-12-22")
    assert len(at.text_area) == 1, "alemán no tiene podcast"
    r.agregar("revision", fecha="2026-12-22", **revisiones.evaluar(plan, "de", 4, 5, 100))
    at = abrir("2026-12-22")
    assert [b.label for b in at.button if "etapa" in b.label] == ["Volver a la etapa 3", "Repetir la etapa", "Pasar a la etapa 5"]
    boton(at, "Volver a la etapa 3").click().run()
    assert "etapa 3" in at.header[0].value


def test_fin_del_plan(abrir, tmp_path, plan):
    import revisiones
    r = completar(tmp_path, plan, "de", 12)
    r.agregar("revision", fecha="2026-12-22", **revisiones.evaluar(plan, "de", 12, 60, 900))
    at = abrir("2026-12-22")
    assert any("Terminaste" in s.value for s in at.success)


def test_progreso(abrir, tmp_path, plan):
    at = abrir("2026-12-22")
    at.session_state["pagina"] = "Progreso"
    at.run()
    assert not at.exception and textos(at).count("Todavía no hay sesiones") == 2
    completar(tmp_path, plan, "it", 1, entendido=40, hasta=3)
    at = abrir("2026-12-22")
    at.session_state["pagina"] = "Progreso"
    at.run()
    assert not at.exception
    assert [m.value for m in at.metric][1:] == ["2 h 15 min", "0 min", "40 %"]
    assert "Etapa con refuerzo" in textos(at)
    completar(tmp_path, plan, "it", 1, hasta=5)
    at = abrir("2026-12-21")
    assert at.get("progress")[0].proto.text == "6 de 6 sesiones (y 2 más) de la etapa"

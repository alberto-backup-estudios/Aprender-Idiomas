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

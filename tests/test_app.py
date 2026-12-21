from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).parent.parent / "app.py")


@pytest.fixture
def abrir(tmp_path, monkeypatch):
    import datos
    monkeypatch.setattr(datos, "LOCAL", tmp_path / "datos")
    monkeypatch.setattr(datos, "carpeta_drive", lambda: None)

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

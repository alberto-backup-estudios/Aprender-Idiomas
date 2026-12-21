from datos import Registro, carpeta_drive


def test_dos_pcs_comparten(tmp_path):
    drive = tmp_path / "drive"
    drive.mkdir()
    a = Registro(tmp_path / "a", drive, "OFICINA")
    b = Registro(tmp_path / "b", drive, "CASA")
    a.agregar("sesion", nota="ñandú")
    b.agregar("sesion", nota="casa")
    assert {e["nota"] for e in a.leer()} == {e["nota"] for e in b.leer()} == {"ñandú", "casa"}
    assert len(list(drive.iterdir())) == 2


def test_sin_drive_y_luego_con_drive(tmp_path):
    Registro(tmp_path / "a", None, "OFICINA").agregar("sesion", nota="1")
    drive = tmp_path / "drive"
    drive.mkdir()
    Registro(tmp_path / "a", drive, "OFICINA").leer()
    assert len(Registro(tmp_path / "b", drive, "CASA").leer()) == 1


def test_recupera_desde_drive(tmp_path):
    drive = tmp_path / "drive"
    drive.mkdir()
    Registro(tmp_path / "a", drive, "OFICINA").agregar("sesion", nota="1")
    nuevo = Registro(tmp_path / "otro", drive, "OFICINA")
    nuevo.agregar("sesion", nota="2")
    assert [e["nota"] for e in nuevo.leer()] == ["1", "2"]


def test_encuentra_carpeta_propia_o_compartida(tmp_path, monkeypatch):
    monkeypatch.delenv("IDIOMAS_DRIVE", raising=False)
    assert carpeta_drive([tmp_path / "no_existe", tmp_path]) is None
    compartida = tmp_path / ".shortcut-targets-by-id" / "abc" / "Backup-Estudios-IA" / "Idiomas" / "Avance"
    compartida.mkdir(parents=True)
    assert carpeta_drive([tmp_path]) == compartida
    propia = tmp_path / "Mi unidad" / "Backup-Estudios-IA" / "Idiomas" / "Avance"
    propia.mkdir(parents=True)
    assert carpeta_drive([tmp_path]) == propia

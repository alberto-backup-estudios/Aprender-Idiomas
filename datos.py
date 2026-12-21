"""Registro en archivos: uno por PC, solo se agregan líneas.

Cada PC escribe únicamente su archivo, así Drive nunca tiene dos versiones del mismo.
La copia compartida va en Backup-Estudios-IA\\Idiomas\\Avance de Google Drive (o en IDIOMAS_DRIVE), si existe.
"""
import json
import os
import platform
import string
import uuid
from datetime import datetime, timezone
from pathlib import Path

LOCAL = Path(os.environ.get("IDIOMAS_DATOS") or Path(__file__).parent / "datos")


def carpeta_drive(unidades=None):
    """Busca la carpeta en Drive para escritorio: propia (Mi unidad) o compartida por otra cuenta."""
    if os.environ.get("IDIOMAS_DRIVE"):
        fija = Path(os.environ["IDIOMAS_DRIVE"])
        return fija if fija.is_dir() else None
    destino = "Backup-Estudios-IA/Idiomas/Avance"
    for u in unidades or [Path(f"{x}:/") for x in string.ascii_uppercase[3:]]:
        try:
            for c in [u / "Mi unidad" / destino, *sorted(u.glob(f".shortcut-targets-by-id/*/{destino}"))]:
                if c.is_dir():
                    return c
        except OSError:
            pass
    return None


def leer_archivo(ruta):
    try:
        lineas = ruta.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return []
    return [json.loads(x) for x in lineas if x.strip()]


def guardar_archivo(ruta, eventos):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_suffix(".tmp")
    tmp.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in eventos), encoding="utf-8")
    os.replace(tmp, ruta)


class Registro:
    def __init__(self, local=None, drive=None, pc=None, prefijo="registro"):
        self.local = Path(local or LOCAL)
        self.drive = Path(drive) if drive else None
        self.pc = pc or platform.node()
        self.prefijo = prefijo
        self.nombre = f"{prefijo}_{self.pc}.jsonl"

    def _propios(self):
        """Une la copia local y la de Drive de este PC, y repone la que esté incompleta."""
        aqui = leer_archivo(self.local / self.nombre)
        if not self.drive:
            return aqui
        alla = leer_archivo(self.drive / self.nombre)
        union = sorted({e["id"]: e for e in alla + aqui}.values(), key=lambda e: e["ts"])
        if len(union) != len(aqui):
            guardar_archivo(self.local / self.nombre, union)
        if len(union) != len(alla):
            guardar_archivo(self.drive / self.nombre, union)
        return union

    def leer(self):
        eventos = self._propios()
        if self.drive:
            for ruta in sorted(self.drive.glob(f"{self.prefijo}_*.jsonl")):
                if ruta.name != self.nombre:
                    eventos = eventos + leer_archivo(ruta)
        return eventos

    def agregar(self, tipo, sincronizar=True, **campos):
        evento = {"id": uuid.uuid4().hex, "ts": datetime.now(timezone.utc).isoformat(), "pc": self.pc,
                  "tipo": tipo, **campos}
        self.local.mkdir(parents=True, exist_ok=True)
        with open(self.local / self.nombre, "a", encoding="utf-8") as f:
            f.write(json.dumps(evento, ensure_ascii=False) + "\n")
        if sincronizar:
            self._propios()
        return evento

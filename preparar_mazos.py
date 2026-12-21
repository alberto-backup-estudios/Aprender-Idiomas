"""Convierte los mazos de Anki (.apkg) guardados en Drive en los mazo.json que usa la app.

Uso: .venv\\Scripts\\python preparar_mazos.py
Alemán: Goethe A1 + traduccion_goethe_es.txt (id|palabra|frase, en el orden de estudio).
Italiano: 4350 Palabras, sin repetidas y con los artículos corregidos.
"""
import html
import json
import re
import sqlite3
import tempfile
import zipfile
from pathlib import Path

from datos import carpeta_drive

ARTICULOS = {"il": "lo", "un": "uno", "del": "dello", "al": "allo", "dal": "dallo", "nel": "nello", "sul": "sullo",
             "i": "gli", "dei": "degli", "ai": "agli"}
SONIDO = re.compile(r"\[sound:([^\]]+)\]")


def limpiar(texto):
    texto = re.sub(r"<[^>]+>", " ", SONIDO.sub(" ", texto))
    return re.sub(r"\s+", " ", html.unescape(texto)).strip()


def corregir_articulos(frase):
    def cambio(m):
        nuevo = ARTICULOS[m.group(1).lower()]
        return (nuevo.capitalize() if m.group(1)[0].isupper() else nuevo) + " " + m.group(2)
    patron = r"\b(" + "|".join(ARTICULOS) + r")\s+((?:s[bcdfghlmnpqrtv]|z|gn|ps)\w+)"
    return re.sub(patron, cambio, frase, flags=re.I).replace("bluro", "blu")


def partir_ejemplo(texto):
    m = re.match(r"^(.*?)\s*\((.*)\)\W*$", texto)
    return (m.group(1).strip(' "'), m.group(2).strip()) if m else (texto, "")


def leer_apkg(ruta):
    with zipfile.ZipFile(ruta) as z:
        base = "collection.anki21" if "collection.anki21" in z.namelist() else "collection.anki2"
        media = {nombre: numero for numero, nombre in json.loads(z.read("media")).items()}
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "c.db"
            db.write_bytes(z.read(base))
            con = sqlite3.connect(db)
            notas = [(i, f.split("\x1f")) for i, f in con.execute(
                "select n.id, n.flds from notes n join cards c on c.nid = n.id where c.ord = 0 order by c.due, n.id")]
            con.close()
    return notas, media


def audio(campo, media):
    m = SONIDO.search(campo)
    return media.get(html.unescape(m.group(1))) if m else None


def aleman(notas, media, traduccion):
    por_id = {c[0][-5:]: c for _, c in notas}
    res = []
    for linea in traduccion.splitlines():
        i, palabra, frase = linea.split("|")
        c = por_id[i]
        res.append({"id": "de" + i, "palabra": limpiar(c[1]), "frase": limpiar(c[2]), "es": palabra,
                    "frase_es": frase, "nota": "", "audio": audio(c[6], media)})
    return res


def italiano(notas, media):
    vistos, res = set(), []
    for i, c in notas:
        palabra, es, nota = limpiar(c[0]), limpiar(c[1]), limpiar(c[4])
        frase, frase_es = partir_ejemplo(limpiar(c[3]))
        clave = (palabra.lower(), re.sub(r"\(.*?\)", "", es).strip().lower())
        if clave in vistos:
            continue
        vistos.add(clave)
        res.append({"id": f"it{i}", "palabra": palabra[:1].lower() + palabra[1:], "frase": corregir_articulos(frase),
                    "es": es[:1].lower() + es[1:], "frase_es": frase_es, "nota": nota, "audio": audio(c[0], media)})
    return res


def guardar(carpeta, apkg, tarjetas):
    (carpeta / "mazo.json").write_text(json.dumps({"apkg": apkg.name, "tarjetas": tarjetas}, ensure_ascii=False),
                                       encoding="utf-8")
    con_audio = sum(t["audio"] is not None for t in tarjetas)
    print(f"{carpeta.name}: {len(tarjetas)} tarjetas, {con_audio} con audio")


def main():
    raiz = carpeta_drive().parent
    apkg = next((raiz / "Aleman").glob("Goethe*.apkg"))
    notas, media = leer_apkg(apkg)
    traduccion = (raiz / "Aleman" / "traduccion_goethe_es.txt").read_text(encoding="utf-8")
    guardar(raiz / "Aleman", apkg, aleman(notas, media, traduccion))
    apkg = next((raiz / "Italiano").glob("4350*.apkg"))
    guardar(raiz / "Italiano", apkg, italiano(*leer_apkg(apkg)))


if __name__ == "__main__":
    main()

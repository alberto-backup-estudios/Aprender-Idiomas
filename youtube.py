"""Recomendador de vídeos por reglas (sección 8 de ESPECIFICACION.md). Sin IA y sin acceso a la cuenta de YouTube."""
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path

BASE = "https://www.googleapis.com/youtube/v3/"
RAIZ = Path(__file__).parent
CACHE_DIAS = 7
PRESUPUESTO = 3000
AFINIDAD = {"util": 1, "no_util": -1}


class ErrorYouTube(Exception):
    pass


def clave():
    if os.environ.get("YOUTUBE_API_KEY"):
        return os.environ["YOUTUBE_API_KEY"]
    try:
        for linea in (RAIZ / ".env").read_text(encoding="utf-8-sig").splitlines():
            nombre, _, valor = linea.partition("=")
            if nombre.strip() == "YOUTUBE_API_KEY":
                return valor.strip().strip("\"'") or None
    except FileNotFoundError:
        pass
    return None


def pedir(metodo, llave, **parametros):
    # La clave va en un encabezado para que nunca aparezca en una URL ni en un mensaje de error.
    r = urllib.request.Request(BASE + metodo + "?" + urllib.parse.urlencode(parametros),
                               headers={"X-Goog-Api-Key": llave})
    try:
        with urllib.request.urlopen(r, timeout=20) as f:
            return json.load(f)
    except urllib.error.HTTPError as e:
        motivo = {400: "la clave no es válida", 403: "clave sin permiso o cuota del día agotada"}.get(e.code)
        raise ErrorYouTube(motivo or f"error {e.code}") from None
    except (urllib.error.URLError, TimeoutError):
        raise ErrorYouTube("sin conexión") from None


def segundos(iso):
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    return sum(int(x or 0) * k for x, k in zip(m.groups(), (86400, 3600, 60, 1))) if m else 0


def bloque(seg):
    return "intensiva" if 180 <= seg < 600 else "extensa" if 600 <= seg <= 1800 else ""


def nivel(fase, valoraciones, etapa, refuerzo=False):
    """Índice del nivel que se busca: baja o sube un escalón tras 3 avisos en la misma etapa; con refuerzo, baja uno."""
    v = [x["veredicto"] for x in valoraciones if x.get("etapa") == etapa]
    d, f = v.count("dificil"), v.count("facil")
    ajuste = -1 if d >= 3 and d > f else 1 if f >= 3 and f > d else 0
    return max(0, min(2, fase - 1 + max(-1, ajuste - refuerzo)))


def consultas(cfg, etapa, nivel_, interes=""):
    b, tema = cfg["base"], cfg["etapas"][etapa - 1]["buscar"]
    n = cfg["niveles"][nivel_][0]
    return [f"{b} {n} {tema}", f"{cfg['canales'][0].replace('Easy', 'Easy ')} {tema}",
            f"{b} comprehensible input {n} {interes}".strip()]


def contiene(texto, palabras):
    return any(re.search(rf"(?<!\w){re.escape(p)}(?!\w)", texto) for p in palabras)


def perfil(valoraciones):
    afinidad, bloqueados, vistos = {}, set(), set()
    for v in valoraciones:
        if v["veredicto"] == "canal_no":
            bloqueados.add(v["canal"])
        else:
            vistos.add(v["youtube_id"])
        a = afinidad.get(v["canal"], 0) + AFINIDAD.get(v["veredicto"], 0)
        afinidad[v["canal"]] = max(-2, min(2, a))
    return afinidad, bloqueados, vistos


def sirve(v, cfg, idioma, bloqueados, vistos):
    if v["id"] in vistos or v["canal"] in bloqueados or not 120 <= v["seg"] <= 2400:
        return False
    if v["idioma"] and v["idioma"].split("-")[0] != idioma:
        return False
    titulo = v["titulo"].lower()
    return not contiene(titulo, cfg["otros"]) and (v["confianza"] or not contiene(titulo, cfg["excluir"]))


def puntaje(v, cfg, etapa, fase, nivel_, afinidad, hoy):
    titulo = v["titulo"].lower()
    texto = titulo + " " + v["descripcion"].lower()
    confianza = v["confianza"] and etapa >= cfg["confianza_desde"]
    p = 25 * confianza + 10 * afinidad.get(v["canal"], 0) + 15 * v["subtitulos"]
    p += 15 * contiene(texto, cfg["niveles"][nivel_])
    p -= 15 * (fase == 1 and contiene(texto, cfg["alto"]))
    p += 10 * bool(bloque(v["seg"])) + 10 * contiene(titulo, cfg["etapas"][etapa - 1]["claves"])
    p += 5 * (v["vistas"] > 10000)
    p -= 10 * (hoy.year - int(v["publicado"][:4]) > 8)
    return max(0, min(100, p))


def elegir(videos, cantidad=4):
    """Los mejores, con al menos uno de cada bloque si los hay."""
    orden = sorted(videos, key=lambda v: -v["puntaje"])
    res = orden[:cantidad]
    for b in ("intensiva", "extensa"):
        if not any(bloque(v["seg"]) == b for v in res):
            otro = next((v for v in orden[cantidad:] if bloque(v["seg"]) == b), None)
            if otro:
                res[-1 if b == "intensiva" else -2] = otro
    return sorted(res, key=lambda v: -v["puntaje"])


def buscar(idioma, cfg, etapa, nivel_, llave, interes="", pedir=pedir):
    """Devuelve (candidatos, unidades de cuota usadas)."""
    ids, unidades, confiables = [], 0, set()
    for q in consultas(cfg, etapa, nivel_, interes):
        r = pedir("search", llave, part="snippet", type="video", q=q, relevanceLanguage=idioma, maxResults=25,
                  safeSearch="moderate")
        unidades += 100
        ids += [x["id"]["videoId"] for x in r.get("items", [])]
    for canal in cfg["canales"]:
        r = pedir("channels", llave, part="contentDetails", forHandle="@" + canal)
        unidades += 1
        for c in r.get("items", []):
            confiables.add(c["id"])
            lista = pedir("playlistItems", llave, part="contentDetails", maxResults=10,
                          playlistId=c["contentDetails"]["relatedPlaylists"]["uploads"])
            unidades += 1
            ids += [x["contentDetails"]["videoId"] for x in lista.get("items", [])]
    ids, res = list(dict.fromkeys(ids)), []
    for i in range(0, len(ids), 50):
        r = pedir("videos", llave, part="snippet,contentDetails,statistics", id=",".join(ids[i:i + 50]))
        unidades += 1
        for x in r.get("items", []):
            s = x["snippet"]
            res.append({"id": x["id"], "titulo": s["title"], "canal": s["channelId"], "canal_nombre": s["channelTitle"],
                        "descripcion": s.get("description", "")[:1000], "publicado": s["publishedAt"],
                        "idioma": s.get("defaultAudioLanguage"), "seg": segundos(x["contentDetails"].get("duration")),
                        "subtitulos": x["contentDetails"].get("caption") == "true",
                        "vistas": int(x.get("statistics", {}).get("viewCount", 0)),
                        "miniatura": s.get("thumbnails", {}).get("medium", {}).get("url"),
                        "confianza": s["channelId"] in confiables})
    return res, unidades


class Buscador:
    """Guarda los candidatos 7 días en este PC y cuenta la cuota usada."""

    def __init__(self, carpeta):
        self.ruta = Path(carpeta) / "videos.json"
        try:
            self.datos = json.loads(self.ruta.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.datos = {"busquedas": {}, "cuota": {}}

    def usadas(self, hoy):
        return self.datos["cuota"].get(hoy.isoformat(), 0)

    def candidatos(self, idioma, etapa, hoy):
        b = self.datos["busquedas"].get(f"{idioma}{etapa}")
        if b and date.fromisoformat(b["dia"]) > hoy - timedelta(days=CACHE_DIAS):
            return b["videos"]
        return None

    def actualizar(self, idioma, cfg, etapa, nivel_, llave, hoy, interes="", pedir=pedir):
        if self.usadas(hoy) + 350 > PRESUPUESTO:
            raise ErrorYouTube("ya usaste el presupuesto de búsquedas de hoy")
        nuevos, unidades = buscar(idioma, cfg, etapa, nivel_, llave, interes, pedir)
        antes = {v["id"]: v for v in self.candidatos(idioma, etapa, hoy) or []}
        antes.update({v["id"]: v for v in nuevos})
        self.datos["busquedas"][f"{idioma}{etapa}"] = {"dia": hoy.isoformat(), "videos": list(antes.values())}
        self.datos["cuota"] = {hoy.isoformat(): self.usadas(hoy) + unidades}
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        self.ruta.write_text(json.dumps(self.datos, ensure_ascii=False), encoding="utf-8")

    def recomendados(self, idioma, cfg, etapa, fase, valoraciones, hoy, cantidad=4, refuerzo=False):
        afinidad, bloqueados, vistos = perfil(valoraciones)
        n = nivel(fase, valoraciones, etapa, refuerzo)
        res = [{**v, "puntaje": puntaje(v, cfg, etapa, fase, n, afinidad, hoy)}
               for v in self.candidatos(idioma, etapa, hoy) or [] if sirve(v, cfg, idioma, bloqueados, vistos)]
        return elegir(res, cantidad)

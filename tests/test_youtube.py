import json
from datetime import date, timedelta
from pathlib import Path

import pytest

import youtube as yt

CFG = json.loads((Path(__file__).parent.parent / "busquedas.json").read_text(encoding="utf-8"))
HOY = date(2026, 12, 22)


def v(i="a", **k):
    return {"id": i, "titulo": "La famiglia italiana per principianti", "canal": "c", "canal_nombre": "C", "descripcion": "",
            "publicado": "2024-01-01T00:00:00Z", "idioma": "it", "seg": 400, "subtitulos": True, "vistas": 20000,
            "miniatura": None, "confianza": False, **k}


def falso_api(metodo, llave, **p):
    if metodo == "search":
        return {"items": [{"id": {"videoId": f"v{i}"}} for i in range(6)]}
    if metodo == "channels":
        return {"items": [{"id": "easy", "contentDetails": {"relatedPlaylists": {"uploads": "U"}}}]}
    if metodo == "playlistItems":
        return {"items": [{"contentDetails": {"videoId": "e1"}}]}
    return {"items": [{"id": i, "snippet": {"title": "Italiano facile", "channelId": "easy" if i == "e1" else "c" + i,
                                            "channelTitle": "X", "publishedAt": "2025-01-01T00:00:00Z"},
                       "contentDetails": {"duration": "PT12M5S" if i == "v0" else "PT5M", "caption": "true"},
                       "statistics": {"viewCount": "5"}} for i in p["id"].split(",")]}


def test_configuracion():
    assert all(len(CFG[c]["etapas"]) == 12 and len(CFG[c]["niveles"]) == 3 for c in ("it", "de"))


def test_duracion():
    assert [yt.segundos(x) for x in ("PT1H2M3S", "PT45S", "P0D", None)] == [3723, 45, 0, 0]


def test_filtros():
    s = lambda x: yt.sirve(x, CFG["it"], "it", {"malo"}, {"visto"})
    assert s(v()) and s(v(idioma=None)) and s(v(titulo="Learn Italian in the street", confianza=True))
    assert not any(s(x) for x in (v(seg=60), v(seg=3000), v(idioma="en-US"), v(canal="malo"), v("visto"),
                                  v(titulo="Learn Italian fast"),
                                  v(titulo="Saluti in francese per principianti")))


def test_puntaje():
    p = lambda x, af={}: yt.puntaje(x, CFG["it"], 2, 1, 0, af, HOY)
    assert p(v()) == 55
    assert p(v(confianza=True)) == 80 and p(v(), {"c": -2}) == 35 and p(v(publicado="2015-01-01T00:00:00Z")) == 45
    assert p(v(titulo="La famiglia C1 per principianti")) == 40
    assert yt.puntaje(v(titulo="Pronuncia per principianti", confianza=True), CFG["it"], 1, 1, 0, {}, HOY) == 55


def test_opiniones():
    vals = [{"youtube_id": str(i), "canal": "c", "veredicto": "util", "etapa": 5} for i in range(4)]
    vals.append({"youtube_id": "z", "canal": "d", "veredicto": "canal_no", "etapa": 5})
    af, bloq, vistos = yt.perfil(vals)
    assert af["c"] == 2 and bloq == {"d"} and len(vistos) == 4
    dif = [{"veredicto": "dificil", "etapa": 5}] * 3
    assert (yt.nivel(2, dif, 5), yt.nivel(2, dif, 6), yt.nivel(1, [], 1)) == (0, 1, 0)


def test_busqueda_cache_y_cuota(tmp_path):
    b = yt.Buscador(tmp_path)
    b.actualizar("it", CFG["it"], 1, 0, "k", HOY, pedir=falso_api)
    b = yt.Buscador(tmp_path)
    assert b.usadas(HOY) == 303
    r = b.recomendados("it", CFG["it"], 1, 1, [], HOY)
    assert len(r) == 4 and {yt.bloque(x["seg"]) for x in r} == {"intensiva", "extensa"}
    assert b.candidatos("it", 1, HOY + timedelta(days=7)) is None
    b.datos["cuota"][HOY.isoformat()] = 2900
    with pytest.raises(yt.ErrorYouTube):
        b.actualizar("it", CFG["it"], 1, 0, "k", HOY, pedir=falso_api)


def test_clave_desde_env(tmp_path, monkeypatch):
    monkeypatch.delenv("YOUTUBE_API_KEY", raising=False)
    monkeypatch.setattr(yt, "RAIZ", tmp_path)
    assert yt.clave() is None
    (tmp_path / ".env").write_text("YOUTUBE_API_KEY=prueba\n", encoding="utf-8")
    assert yt.clave() == "prueba"

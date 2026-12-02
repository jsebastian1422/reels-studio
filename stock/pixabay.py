"""Búsqueda y descarga de clips libres en Pixabay (con caché local).

Uso: python -m stock.pixabay --buscar "city night"   # prueba de búsqueda
La descarga para un reel la hace stock.descargar, que elige la fuente según las claves de .env.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import requests

from core import config
from core.config import STOCK_CACHE

API = "https://pixabay.com/api/videos/"
TAMANOS = ("large", "medium", "small")


def _clave(consulta: str) -> str:
    return "pixabay-" + hashlib.sha1(consulta.strip().lower().encode()).hexdigest()[:12]


def buscar(consulta: str, por_pagina: int = 30) -> list[dict]:
    clave = config.env("PIXABAY_API_KEY")
    if not clave:
        raise RuntimeError("Falta PIXABAY_API_KEY en .env")
    r = requests.get(API, params={"key": clave, "q": consulta[:100], "video_type": "film", "safesearch": "true",
                                  "per_page": por_pagina}, timeout=30)
    if r.status_code == 400 and "key" in r.text.lower():
        raise RuntimeError("Pixabay rechazó la clave: revisa PIXABAY_API_KEY")
    r.raise_for_status()
    return r.json().get("hits", [])


def mejor_archivo(video: dict) -> dict | None:
    """Prefiere archivos verticales; si no hay, uno horizontal de al menos 1080 px de alto (Remotion lo recorta a 9:16)."""
    archivos = [video["videos"][t] for t in TAMANOS if video.get("videos", {}).get(t, {}).get("url")]
    verticales = [f for f in archivos if f["height"] > f["width"]]
    if verticales:
        return min(verticales, key=lambda f: abs(f["height"] - 1920) + (5000 if f["height"] > 2160 else 0))
    horizontales = [f for f in archivos if f["height"] >= 1080]
    return min(horizontales, key=lambda f: f["height"]) if horizontales else None


def ordenar(hits: list[dict]) -> list[dict]:
    """Los clips verticales primero, luego los horizontales (Pixabay casi no tiene filtro de orientación en video)."""
    def vertical(h: dict) -> bool:
        f = mejor_archivo(h)
        return bool(f and f["height"] > f["width"])
    return sorted(hits, key=lambda h: not vertical(h))


def descargar(consulta: str, evitar: set | None = None) -> dict:
    """Devuelve {ruta, fuente, id, autor, url}. Usa la caché si la consulta ya se descargó."""
    STOCK_CACHE.mkdir(parents=True, exist_ok=True)
    evitar = evitar or set()
    meta_path = STOCK_CACHE / f"{_clave(consulta)}.json"
    if meta_path.exists():
        meta = json.loads(meta_path.read_text())
        if Path(meta["ruta"]).exists() and meta["id"] not in evitar:
            return meta
    for v in ordenar(buscar(consulta)):
        vid = f"pixabay-{v['id']}"
        f = mejor_archivo(v)
        if vid in evitar or not f:
            continue
        ruta = STOCK_CACHE / f"{vid}.mp4"
        if not ruta.exists():
            with requests.get(f["url"], stream=True, timeout=120) as r:
                r.raise_for_status()
                tmp = ruta.with_suffix(".part")
                with open(tmp, "wb") as fh:
                    for bloque in r.iter_content(1 << 20):
                        fh.write(bloque)
                tmp.rename(ruta)
        meta = {"consulta": consulta, "ruta": str(ruta), "fuente": "Pixabay", "id": vid,
                "autor": v.get("user"), "url": v.get("pageURL"), "vertical": f["height"] > f["width"]}
        meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2))
        return meta
    raise RuntimeError(f"Pixabay no devolvió clips para: {consulta}")


def main() -> None:
    p = argparse.ArgumentParser(prog="stock.pixabay")
    p.add_argument("--buscar", required=True)
    a = p.parse_args()
    try:
        for v in ordenar(buscar(a.buscar))[:8]:
            f = mejor_archivo(v)
            print(v["id"], f"{v.get('duration')} s", f and f"{f['width']}x{f['height']}", v.get("pageURL"))
    except (RuntimeError, requests.RequestException) as e:
        sys.exit(f"Error de stock: {e}")


if __name__ == "__main__":
    main()

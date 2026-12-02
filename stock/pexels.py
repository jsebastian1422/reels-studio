"""Búsqueda y descarga de clips verticales libres en Pexels (con caché local).

Uso: python -m stock.pexels --buscar "city night"   # prueba de búsqueda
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

API = "https://api.pexels.com/videos/search"


def _clave(consulta: str) -> str:
    return hashlib.sha1(consulta.strip().lower().encode()).hexdigest()[:12]


def buscar(consulta: str, por_pagina: int = 10) -> list[dict]:
    if not config.PEXELS_API_KEY:
        raise RuntimeError("Falta PEXELS_API_KEY en .env")
    r = requests.get(
        API,
        headers={"Authorization": config.PEXELS_API_KEY},
        params={"query": consulta, "orientation": "portrait", "size": "medium", "per_page": por_pagina, "locale": "es-ES"},
        timeout=30,
    )
    r.raise_for_status()
    return r.json().get("videos", [])


def mejor_archivo(video: dict) -> dict | None:
    """Prefiere archivos verticales cercanos a 1080×1920 sin pasar de 4K (ahorra disco y render)."""
    candidatos = [
        f for f in video.get("video_files", [])
        if f.get("width") and f.get("height") and f["height"] > f["width"] and f.get("file_type") == "video/mp4"
    ]
    if not candidatos:
        return None
    return min(candidatos, key=lambda f: abs(f["height"] - 1920) + (5000 if f["height"] > 2160 else 0))


def descargar(consulta: str, evitar: set | None = None) -> dict:
    """Devuelve {ruta, fuente, id, autor, url}. Usa la caché si la consulta ya se descargó."""
    STOCK_CACHE.mkdir(parents=True, exist_ok=True)
    meta_path = STOCK_CACHE / f"{_clave(consulta)}.json"
    if meta_path.exists():
        meta = json.loads(meta_path.read_text())
        if Path(meta["ruta"]).exists() and meta["id"] not in (evitar or set()):
            return meta
    for v in buscar(consulta):
        if f"pexels-{v['id']}" in (evitar or set()):
            continue
        f = mejor_archivo(v)
        if not f:
            continue
        ruta = STOCK_CACHE / f"pexels-{v['id']}.mp4"
        if not ruta.exists():
            with requests.get(f["link"], stream=True, timeout=120) as r:
                r.raise_for_status()
                tmp = ruta.with_suffix(".part")
                with open(tmp, "wb") as fh:
                    for bloque in r.iter_content(1 << 20):
                        fh.write(bloque)
                tmp.rename(ruta)
        meta = {"consulta": consulta, "ruta": str(ruta), "fuente": "Pexels", "id": f"pexels-{v['id']}",
                "autor": v.get("user", {}).get("name"), "url": v.get("url")}
        meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2))
        return meta
    raise RuntimeError(f"Pexels no devolvió clips verticales para: {consulta}")


def main() -> None:
    p = argparse.ArgumentParser(prog="stock.pexels")
    p.add_argument("--buscar", required=True)
    a = p.parse_args()
    try:
        for v in buscar(a.buscar, 5):
            f = mejor_archivo(v)
            print(v["id"], v.get("duration"), f and f"{f['width']}x{f['height']}", v.get("url"))
    except (RuntimeError, requests.RequestException) as e:
        sys.exit(f"Error de stock: {e}")


if __name__ == "__main__":
    main()

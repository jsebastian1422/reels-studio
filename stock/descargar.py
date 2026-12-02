"""Descarga los fondos "stock" de escenas.json desde la fuente configurada.

Uso: python -m stock.descargar salida/<id>

Fuente: STOCK_FUENTE en .env (pixabay | pexels). Si está vacío, se usa la primera que tenga clave
(Pixabay primero: Pexels pausó la emisión de claves nuevas en 2026).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import requests

from core import config
from stock import pexels, pixabay

FUENTES = {"pixabay": (pixabay, "PIXABAY_API_KEY"), "pexels": (pexels, "PEXELS_API_KEY")}


def fuente():
    elegida = config.env("STOCK_FUENTE").lower()
    if elegida:
        if elegida not in FUENTES:
            raise RuntimeError(f"STOCK_FUENTE desconocida: {elegida} (usa pixabay o pexels)")
        return FUENTES[elegida][0]
    for modulo, clave in FUENTES.values():
        if config.env(clave):
            return modulo
    raise RuntimeError("No hay clave de stock: agrega PIXABAY_API_KEY (o PEXELS_API_KEY) en .env")


def descargar_reel(carpeta: Path) -> list[dict]:
    escenas = json.loads((carpeta / "escenas.json").read_text())
    modulo = fuente()
    usados: set[str] = set()
    resultados = []
    for e in escenas["escenas"]:
        if e["fondo"]["tipo"] != "stock":
            continue
        m = modulo.descargar(e["fondo"]["consulta_o_ruta"], evitar=usados)
        usados.add(m["id"])
        resultados.append({"segmento": e["segmento"], **m})
    (carpeta / "stock.json").write_text(json.dumps(resultados, ensure_ascii=False, indent=2))
    return resultados


def main() -> None:
    p = argparse.ArgumentParser(prog="stock.descargar")
    p.add_argument("carpeta")
    a = p.parse_args()
    try:
        r = descargar_reel(Path(a.carpeta))
        print(json.dumps({"clips": len(r), "fuentes": sorted({c["fuente"] for c in r})}))
    except (RuntimeError, requests.RequestException) as e:
        sys.exit(f"Error de stock: {e}")


if __name__ == "__main__":
    main()

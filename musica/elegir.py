"""Selección de pista por ambiente y duración, sin repetir las usadas en los últimos 5 reels.

Uso:
  python -m musica.elegir salida/<id>                 # escribe pista_id en escenas.json y la atribución en copy.txt
  python -m musica.elegir --ambiente energico --duracion 32
  python -m musica.elegir --catalogar                 # agrega a catalogo.json las pistas nuevas de musica/pistas/
  python -m musica.elegir --validar                   # revisa licencias y archivos del catálogo
"""
from __future__ import annotations

import argparse
import json
import random
import subprocess
import sys
from pathlib import Path

from core.config import AMBIENTES, CATALOGO, MUSICA
from core.db import conexion, migrar

NO_REPETIR = 5
CAMPOS = ("id", "archivo", "titulo", "autor", "fuente", "url_fuente", "licencia", "requiere_atribucion", "ambiente", "duracion_s")


def cargar() -> list[dict]:
    return json.loads(CATALOGO.read_text()) if CATALOGO.exists() else []


def guardar(cat: list[dict]) -> None:
    CATALOGO.write_text(json.dumps(cat, ensure_ascii=False, indent=2))


def recientes(cuenta: str | None = None) -> set[str]:
    migrar()
    with conexion() as con:
        filas = con.execute(
            "SELECT pista_id FROM videos WHERE pista_id IS NOT NULL AND (? IS NULL OR cuenta=?) ORDER BY creado_en DESC LIMIT ?",
            (cuenta, cuenta, NO_REPETIR),
        ).fetchall()
    return {f["pista_id"] for f in filas}


def pista_valida(p: dict) -> list[str]:
    errores = [f"falta {c}" for c in CAMPOS if p.get(c) in (None, "", [])]
    if not (MUSICA / p.get("archivo", "")).exists():
        errores.append("archivo no encontrado")
    if p.get("licencia", "").upper().startswith("PENDIENTE"):
        errores.append("licencia sin confirmar")
    if any(a not in AMBIENTES for a in p.get("ambiente", [])):
        errores.append("ambiente desconocido")
    return errores


def elegir(ambiente: str, duracion_s: float, cuenta: str | None = None) -> dict:
    cat = [p for p in cargar() if not pista_valida(p)]
    aptas = [p for p in cat if ambiente in p["ambiente"] and p["duracion_s"] >= duracion_s]
    if not aptas:
        raise RuntimeError(f"No hay pistas válidas para ambiente '{ambiente}' de al menos {duracion_s:.0f} s")
    usadas = recientes(cuenta)
    frescas = [p for p in aptas if p["id"] not in usadas]
    if not frescas:
        raise RuntimeError(f"Todas las pistas aptas para '{ambiente}' se usaron en los últimos {NO_REPETIR} reels")
    return random.choice(frescas)


def linea_atribucion(p: dict) -> str:
    return f"🎵 Música: \"{p['titulo']}\" de {p['autor']} ({p['fuente']}) — {p['url_fuente']}"


def duracion_audio(ruta: Path) -> float:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(ruta)],
        capture_output=True, text=True, check=True,
    )
    return round(float(r.stdout.strip()), 1)


def catalogar() -> list[str]:
    """Agrega las pistas nuevas con licencia PENDIENTE: Claude Code completa los metadatos y Sebastian confirma la licencia."""
    cat = cargar()
    conocidos = {p["archivo"] for p in cat}
    nuevos = []
    for f in sorted((MUSICA / "pistas").glob("*")):
        if f.suffix.lower() not in (".mp3", ".wav", ".m4a") or f"pistas/{f.name}" in conocidos:
            continue
        cat.append({
            "id": f.stem, "archivo": f"pistas/{f.name}", "titulo": f.stem.replace("-", " ").replace("_", " "),
            "autor": "", "fuente": "", "url_fuente": "", "licencia": "PENDIENTE",
            "requiere_atribucion": False, "ambiente": [], "bpm": None, "duracion_s": duracion_audio(f),
        })
        nuevos.append(f.name)
    guardar(cat)
    return nuevos


def aplicar_a_reel(carpeta: Path) -> dict | None:
    escenas_path = carpeta / "escenas.json"
    escenas = json.loads(escenas_path.read_text())
    m = escenas["musica"]
    if not m["requiere_ambientacion"]:
        m["pista_id"] = None
        escenas_path.write_text(json.dumps(escenas, ensure_ascii=False, indent=2))
        return None
    meta = json.loads((carpeta / "meta.json").read_text())
    segs = json.loads((carpeta / "voz_segmentos.json").read_text())
    pista = next((p for p in cargar() if p["id"] == m.get("pista_id") and not pista_valida(p)), None)
    if not pista or pista["duracion_s"] < segs["duracion_s"]:
        pista = elegir(m["ambiente"], segs["duracion_s"] + 1.5, meta["cuenta"])
    m["pista_id"] = pista["id"]
    escenas_path.write_text(json.dumps(escenas, ensure_ascii=False, indent=2))
    copy_path = carpeta / "copy.txt"
    if pista["requiere_atribucion"] and copy_path.exists():
        texto = copy_path.read_text().rstrip()
        linea = linea_atribucion(pista)
        if linea not in texto:
            copy_path.write_text(f"{texto}\n\n{linea}\n")
    return pista


def main() -> None:
    p = argparse.ArgumentParser(prog="musica.elegir")
    p.add_argument("carpeta", nargs="?")
    p.add_argument("--ambiente", choices=AMBIENTES)
    p.add_argument("--duracion", type=float)
    p.add_argument("--catalogar", action="store_true")
    p.add_argument("--validar", action="store_true")
    a = p.parse_args()
    try:
        if a.catalogar:
            nuevos = catalogar()
            print(f"{len(nuevos)} pistas nuevas con licencia PENDIENTE" + (": " + ", ".join(nuevos) if nuevos else ""))
        elif a.validar:
            cat = cargar()
            malas = {pp["id"]: pista_valida(pp) for pp in cat if pista_valida(pp)}
            por_ambiente = {am: sum(1 for pp in cat if am in pp.get("ambiente", []) and pp["id"] not in malas) for am in AMBIENTES}
            print(json.dumps({"total": len(cat), "validas": len(cat) - len(malas), "por_ambiente": por_ambiente,
                              "con_problemas": malas}, ensure_ascii=False, indent=2))
            sys.exit(0 if not malas and len(cat) >= 20 else 1)
        elif a.carpeta:
            pista = aplicar_a_reel(Path(a.carpeta))
            print(json.dumps({"pista_id": pista["id"] if pista else None}))
        elif a.ambiente and a.duracion:
            print(json.dumps(elegir(a.ambiente, a.duracion), ensure_ascii=False, indent=2))
        else:
            p.error("Indica la carpeta del reel, --ambiente y --duracion, --catalogar o --validar")
    except RuntimeError as e:
        sys.exit(f"Error de música: {e}")


if __name__ == "__main__":
    main()

"""Hito 6: el revisor rechaza un reel fuera de 9:16, sin audio, con subtítulos desfasados o mayor a 90 s.

Uso: python -m tests.probar_revisor <id de un reel aprobado técnicamente>
Crea copias temporales del reel en salida/, las daña a propósito y verifica que el revisor las rechace.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys

from core.config import SALIDA
from core.revisar import revisar


def copia(base: str, caso: str) -> str:
    nuevo = f"{base}-prueba-{caso}"
    destino = SALIDA / nuevo
    shutil.rmtree(destino, ignore_errors=True)
    shutil.copytree(SALIDA / base, destino, ignore=shutil.ignore_patterns("versiones", "voz_partes", "recursos"))
    for nombre in ("meta.json", "guion.json"):
        d = json.loads((destino / nombre).read_text())
        d["id"] = nuevo
        (destino / nombre).write_text(json.dumps(d, ensure_ascii=False))
    return nuevo


def ffmpeg(*args: str) -> None:
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True)


def main() -> None:
    base = sys.argv[1]
    nombre = json.loads((SALIDA / base / "meta.json").read_text())["video"]  # reel.mp4 o reel_vN.mp4
    video = SALIDA / base / nombre
    casos = {}

    rid = copia(base, "cuadrado")
    ffmpeg("-i", str(video), "-vf", "scale=1080:1080,setsar=1", "-c:a", "copy", str(SALIDA / rid / nombre))
    casos[rid] = "resolución"

    rid = copia(base, "sin-audio")
    ffmpeg("-i", str(video), "-c:v", "copy", "-an", str(SALIDA / rid / nombre))
    casos[rid] = "sin audio"

    rid = copia(base, "desfase")
    p = SALIDA / rid / "palabras.json"
    palabras = json.loads(p.read_text())
    for w in palabras:  # subtítulos 400 ms tarde
        w["inicio"] = round(w["inicio"] + 0.4, 3)
        w["fin"] = round(w["fin"] + 0.4, 3)
    p.write_text(json.dumps(palabras, ensure_ascii=False))
    props = json.loads((SALIDA / rid / "props.json").read_text())
    props["palabras"] = palabras
    (SALIDA / rid / "props.json").write_text(json.dumps(props, ensure_ascii=False))
    casos[rid] = "desfasados"

    rid = copia(base, "largo")
    ffmpeg("-stream_loop", "4", "-i", str(video), "-t", "95", "-c", "copy", str(SALIDA / rid / nombre))
    casos[rid] = "fuera de 7–90 s"

    ok = True
    for rid, esperado in casos.items():
        r = revisar(rid)
        detectado = any(esperado in f for f in r["fallos"])
        ok &= detectado and not r["aprobado"]
        print(f"{'✓' if detectado else '✗'} {rid.rsplit('-prueba-', 1)[1]:<10} → {'; '.join(r['fallos'])}")
        shutil.rmtree(SALIDA / rid)
    print("\nHito 6:", "CUMPLE" if ok else "NO CUMPLE")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()

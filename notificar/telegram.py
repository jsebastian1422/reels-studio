"""Envío de video, textos y alertas por la Bot API de Telegram (solo peticiones salientes).

Uso:
  python -m notificar.telegram texto "mensaje"
  python -m notificar.telegram revision <id>        # MP4 + copy + id + versión
  python -m notificar.telegram aprobado <id>        # MP4 final + copy y hashtags listos para pegar
  python -m notificar.telegram error <paso> "mensaje" [--id <id>]
  python -m notificar.telegram prueba
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import requests

from core import config
from core.config import LOGS

LIMITE_BYTES = 49 * 1024 * 1024  # la Bot API acepta hasta 50 MB por archivo
LIMITE_CAPTION = 1024


def _url(metodo: str) -> str:
    if not config.TELEGRAM_BOT_TOKEN or not config.TELEGRAM_CHAT_ID:
        raise RuntimeError("Faltan TELEGRAM_BOT_TOKEN o TELEGRAM_CHAT_ID en .env")
    return f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/{metodo}"


def _post(metodo: str, data: dict, files: dict | None = None) -> dict:
    r = requests.post(_url(metodo), data={"chat_id": config.TELEGRAM_CHAT_ID, **data}, files=files, timeout=300)
    cuerpo = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
    if not cuerpo.get("ok"):
        # Nunca se incluye la URL (contiene el token) en el error
        raise RuntimeError(f"Telegram rechazó {metodo}: {cuerpo.get('description', r.status_code)}")
    return cuerpo


def texto(mensaje: str) -> None:
    for i in range(0, len(mensaje), 4000):
        _post("sendMessage", {"text": mensaje[i : i + 4000], "disable_web_page_preview": "true"})


def recomprimir(video: Path) -> Path:
    """Baja el bitrate hasta caber en el límite de la Bot API."""
    dur = float(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(video)],
        capture_output=True, text=True, check=True).stdout)
    kbps = int((LIMITE_BYTES * 8 * 0.92) / dur / 1000) - 128
    salida = video.with_name(video.stem + "_telegram.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-c:v", "libx264", "-b:v", f"{kbps}k",
                    "-maxrate", f"{kbps}k", "-bufsize", f"{2 * kbps}k", "-c:a", "aac", "-b:a", "128k",
                    "-movflags", "+faststart", str(salida)], check=True)
    return salida


def video(ruta: Path, caption: str) -> None:
    if ruta.stat().st_size > LIMITE_BYTES:
        ruta = recomprimir(ruta)
    with open(ruta, "rb") as fh:
        _post("sendVideo", {"caption": caption[:LIMITE_CAPTION], "supports_streaming": "true",
                            "width": 1080, "height": 1920}, files={"video": (ruta.name, fh, "video/mp4")})


def _datos_reel(reel_id: str) -> tuple[dict, Path, str]:
    c = config.SALIDA / reel_id
    meta = json.loads((c / "meta.json").read_text())
    copy = (c / "copy.txt").read_text().strip() if (c / "copy.txt").exists() else ""
    return meta, c / meta["video"], copy


def revision(reel_id: str) -> None:
    meta, mp4, copy = _datos_reel(reel_id)
    video(mp4, f"🎬 Listo para revisar\n{reel_id} · v{meta['version']} · cuenta {meta['cuenta']}\n\n"
               f"Responde por Remote Control: /aprobar · /cambios \"…\" · /rechazar \"…\"")
    texto(f"📝 Copy ({reel_id} v{meta['version']}):\n\n{copy}")


def aprobado(reel_id: str) -> None:
    meta, mp4, copy = _datos_reel(reel_id)
    nota_audio = ("Agrega el audio de tendencia desde la app al subirlo." if meta.get("audio_app")
                  else "Súbelo tal cual (sin audio de la app).")
    video(mp4, f"✅ Aprobado — {reel_id} v{meta['version']}\n\nSúbelo como Reel de prueba y activa la etiqueta de IA.\n{nota_audio}")
    texto(copy)  # mensaje aparte, solo el copy y hashtags, listo para copiar y pegar


def error(paso: str, mensaje: str, reel_id: str | None = None) -> None:
    resumen = mensaje.strip().splitlines()[-1][:500] if mensaje.strip() else "sin detalle"
    texto(f"⚠️ Error en el paso «{paso}»" + (f" del reel {reel_id}" if reel_id else "") + f"\n{resumen}")


def avisar_seguro(funcion, *args) -> bool:
    """Para llamadas desde otros módulos: un fallo de Telegram no debe tumbar el pipeline."""
    try:
        funcion(*args)
        return True
    except Exception as e:  # noqa: BLE001
        LOGS.mkdir(exist_ok=True)
        with open(LOGS / "telegram.log", "a") as fh:
            fh.write(f"{funcion.__name__}: {e}\n")
        print(f"⚠ Telegram no disponible: {e}", file=sys.stderr)
        return False


def main() -> None:
    p = argparse.ArgumentParser(prog="notificar.telegram")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("texto"); s.add_argument("mensaje")
    s = sub.add_parser("revision"); s.add_argument("id")
    s = sub.add_parser("aprobado"); s.add_argument("id")
    s = sub.add_parser("error"); s.add_argument("paso"); s.add_argument("mensaje"); s.add_argument("--id")
    sub.add_parser("prueba")
    a = p.parse_args()
    try:
        if a.cmd == "texto":
            texto(a.mensaje)
        elif a.cmd == "revision":
            revision(a.id)
        elif a.cmd == "aprobado":
            aprobado(a.id)
        elif a.cmd == "error":
            error(a.paso, a.mensaje, a.id)
        elif a.cmd == "prueba":
            texto("✅ Reels Studio conectado a Telegram.")
        print("enviado")
    except (RuntimeError, requests.RequestException, FileNotFoundError) as e:
        sys.exit(f"Error de Telegram: {e}")


if __name__ == "__main__":
    main()

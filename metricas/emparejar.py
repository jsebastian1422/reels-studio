"""Vincula los reels publicados en Instagram con su registro en reels.db.

Uso:
  python -m metricas.emparejar pendientes                  # dudas de emparejamiento abiertas
  python -m metricas.emparejar asignar <media_id> <id>     # respuesta de Sebastian a una duda
  python -m metricas.emparejar descartar <media_id>        # el reel publicado no salió de Reels Studio
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
import unicodedata
from datetime import datetime, timedelta

from core import reel
from core.config import SALIDA
from core.db import ahora, conexion, migrar

UMBRAL_ALTO = 0.80
UMBRAL_DUDA = 0.45
VENTAJA_MINIMA = 0.10
VENTANA_DIAS = 7


def normalizar(t: str) -> str:
    t = unicodedata.normalize("NFKD", (t or "").lower()).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9#@ ]", " ", t)).strip()


def similitud(a: str, b: str) -> float:
    return difflib.SequenceMatcher(a=normalizar(a), b=normalizar(b), autojunk=False).ratio()


def _fecha(iso: str) -> datetime:
    return datetime.fromisoformat(iso.replace("Z", "+00:00").replace("+0000", "+00:00"))


def fecha_aprobacion(reel_id: str) -> datetime | None:
    meta = reel.leer_meta(reel_id)
    aprob = [e["en"] for e in meta["estados"] if e["estado"] == "aprobado"]
    return _fecha(aprob[-1]) if aprob else None


def candidatos(cuenta: str, caption: str, publicado: str) -> list[dict]:
    with conexion() as con:
        filas = con.execute("SELECT id, copy FROM videos WHERE estado='aprobado' AND cuenta=?", (cuenta,)).fetchall()
    pub = _fecha(publicado)
    res = []
    for f in filas:
        aprob = fecha_aprobacion(f["id"])
        copy_path = SALIDA / f["id"] / "copy.txt"
        copy = copy_path.read_text() if copy_path.exists() else (f["copy"] or "")
        en_ventana = aprob is not None and aprob - timedelta(hours=1) <= pub <= aprob + timedelta(days=VENTANA_DIAS)
        res.append({"id": f["id"], "similitud": round(similitud(caption, copy), 3), "en_ventana": en_ventana})
    return sorted(res, key=lambda c: (c["en_ventana"], c["similitud"]), reverse=True)


def vincular(reel_id: str, media_id: str, publicado: str) -> None:
    with conexion() as con:
        con.execute("UPDATE videos SET media_id=?, publicado_en=? WHERE id=?", (media_id, publicado, reel_id))
        con.execute("DELETE FROM emparejamientos_pendientes WHERE media_id=?", (media_id,))
    reel.cambiar_estado(reel_id, "publicado")


def emparejar(cuenta: str, media: dict) -> str | None:
    """Intenta vincular un reel publicado. Devuelve el id vinculado, o None si quedó pendiente o no aplica."""
    migrar()
    with conexion() as con:
        if con.execute("SELECT 1 FROM videos WHERE media_id=?", (media["id"],)).fetchone():
            return None
        pendiente = con.execute("SELECT candidatos FROM emparejamientos_pendientes WHERE media_id=?", (media["id"],)).fetchone()
    if pendiente and pendiente["candidatos"] == "descartado":
        return None
    cands = candidatos(cuenta, media.get("caption", ""), media["timestamp"])
    if not cands:
        return None
    en_ventana = [c for c in cands if c["en_ventana"]]
    mejor = en_ventana[0] if en_ventana else None
    segundo = en_ventana[1]["similitud"] if len(en_ventana) > 1 else 0.0
    if mejor and mejor["similitud"] >= UMBRAL_ALTO and mejor["similitud"] - segundo >= VENTAJA_MINIMA:
        vincular(mejor["id"], media["id"], media["timestamp"])
        return mejor["id"]

    dudosos = [c for c in cands if c["similitud"] >= UMBRAL_DUDA or c["en_ventana"]][:5]
    if not dudosos or pendiente:
        return None  # sin relación con ningún reel aprobado, o ya se preguntó
    with conexion() as con:
        con.execute(
            "INSERT OR REPLACE INTO emparejamientos_pendientes (media_id, cuenta, caption, publicado_en, candidatos, creado_en) VALUES (?,?,?,?,?,?)",
            (media["id"], cuenta, media.get("caption", ""), media["timestamp"], json.dumps(dudosos), ahora()),
        )
    from notificar.telegram import avisar_seguro, texto

    lineas = "\n".join(f"• {c['id']} (similitud {c['similitud']:.0%}{'' if c['en_ventana'] else ', fuera de ventana'})" for c in dudosos)
    avisar_seguro(texto, (
        f"❓ No pude emparejar un reel publicado en «{cuenta}» ({media.get('permalink', media['id'])}).\n"
        f"Caption: {(media.get('caption') or '')[:200]}\n\nCandidatos:\n{lineas}\n\n"
        f"Responde por Remote Control: «el reel {media['id']} es <id>» o «no es de Reels Studio»."
    ))
    return None


def main() -> None:
    p = argparse.ArgumentParser(prog="metricas.emparejar")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("pendientes")
    s = sub.add_parser("asignar"); s.add_argument("media_id"); s.add_argument("id")
    s = sub.add_parser("descartar"); s.add_argument("media_id")
    a = p.parse_args()
    migrar()
    if a.cmd == "pendientes":
        with conexion() as con:
            filas = [dict(f) for f in con.execute(
                "SELECT * FROM emparejamientos_pendientes WHERE candidatos != 'descartado'").fetchall()]
        for f in filas:
            f["candidatos"] = json.loads(f["candidatos"])
        print(json.dumps(filas, ensure_ascii=False, indent=2) if filas else "Sin dudas de emparejamiento.")
    elif a.cmd == "asignar":
        with conexion() as con:
            f = con.execute("SELECT publicado_en FROM emparejamientos_pendientes WHERE media_id=?", (a.media_id,)).fetchone()
        if not f:
            sys.exit("Ese media_id no está entre las dudas pendientes")
        vincular(a.id, a.media_id, f["publicado_en"])
        print(f"{a.id} vinculado a {a.media_id} y marcado como publicado")
    elif a.cmd == "descartar":
        with conexion() as con:
            con.execute("UPDATE emparejamientos_pendientes SET candidatos='descartado' WHERE media_id=?", (a.media_id,))
        print("Descartado")


if __name__ == "__main__":
    main()

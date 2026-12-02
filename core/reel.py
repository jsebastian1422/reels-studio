"""Ciclo de vida de un reel: carpeta, meta.json, estados, versiones y registro en SQLite.

Uso:
  python -m core.reel crear "tema" [--cuenta slug]          -> imprime el id
  python -m core.reel registrar <id>                         -> guarda/actualiza la fila desde guion.json
  python -m core.reel estado <id> <estado> [--motivo "..."]
  python -m core.reel cambio <id> "instrucción"              -> abre una nueva versión
  python -m core.reel activo [--cuenta slug]                 -> id del reel activo
  python -m core.reel activar <id>
  python -m core.reel audio-app <id> <0|1>
  python -m core.reel listar [--cuenta slug]
  python -m core.reel info <id>
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from datetime import date
from pathlib import Path

from core import config
from core.config import DATA, ESTADOS, SALIDA
from core.db import ahora, conexion, migrar
from core.esquemas import slug as hacer_slug

ACTIVO = DATA / "reel_activo.json"

# Transiciones permitidas (sección 4 del contrato). "error" es alcanzable desde cualquier estado.
TRANSICIONES = {
    "borrador": {"en_revision", "rechazado"},
    "en_revision": {"cambios", "aprobado", "rechazado"},
    "cambios": {"en_revision", "rechazado"},
    "aprobado": {"publicado", "cambios", "rechazado"},
    "publicado": set(),
    "rechazado": set(),
    "error": {"borrador", "cambios", "en_revision", "rechazado"},
}


def carpeta(reel_id: str) -> Path:
    return SALIDA / reel_id


def nombre_video(version: int) -> str:
    return "reel.mp4" if version <= 1 else f"reel_v{version}.mp4"


def leer_meta(reel_id: str) -> dict:
    p = carpeta(reel_id) / "meta.json"
    if not p.exists():
        raise FileNotFoundError(f"No existe el reel {reel_id}")
    return json.loads(p.read_text())


def guardar_meta(meta: dict) -> None:
    (carpeta(meta["id"]) / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2))


def crear(tema: str, cuenta: str | None = None) -> str:
    cuenta = cuenta or config.cuenta_defecto()
    base = f"{date.today().isoformat()}_{hacer_slug(tema)}"
    reel_id, n = base, 2
    while carpeta(reel_id).exists():
        reel_id, n = f"{base}-{n}", n + 1
    carpeta(reel_id).mkdir(parents=True)
    meta = {
        "id": reel_id,
        "cuenta": cuenta,
        "tema": tema,
        "estado": "borrador",
        "version": 1,
        "video": nombre_video(1),
        "creado_en": ahora(),
        "estados": [{"estado": "borrador", "en": ahora()}],
        "historial": [{"version": 1, "instruccion": "versión inicial", "en": ahora()}],
        "intentos_revision": 0,
        "audio_app": None,
    }
    guardar_meta(meta)
    activar(reel_id)
    return reel_id


def registrar(reel_id: str) -> None:
    """Crea o actualiza la fila de `videos` con los datos de guion.json y escenas.json."""
    migrar()
    meta = leer_meta(reel_id)
    c = carpeta(reel_id)
    guion = json.loads((c / "guion.json").read_text())
    escenas = json.loads((c / "escenas.json").read_text()) if (c / "escenas.json").exists() else {}
    copy = (c / "copy.txt").read_text() if (c / "copy.txt").exists() else guion["copy"]
    with conexion() as con:
        con.execute(
            """INSERT INTO videos (id, cuenta, creado_en, tema, formato, gancho, plantilla, version, estado, copy, pista_id)
               VALUES (?,?,?,?,?,?,?,?,?,?,?)
               ON CONFLICT(id) DO UPDATE SET tema=excluded.tema, formato=excluded.formato, gancho=excluded.gancho,
                 plantilla=excluded.plantilla, version=excluded.version, copy=excluded.copy, pista_id=excluded.pista_id""",
            (
                reel_id, meta["cuenta"], meta["creado_en"], guion["tema"], guion["formato"],
                guion["gancho"]["voz"], escenas.get("plantilla"), meta["version"], meta["estado"], copy,
                (escenas.get("musica") or {}).get("pista_id"),
            ),
        )


def cambiar_estado(reel_id: str, nuevo: str, motivo: str | None = None, forzar: bool = False) -> dict:
    if nuevo not in ESTADOS:
        raise ValueError(f"Estado inválido: {nuevo}")
    meta = leer_meta(reel_id)
    actual = meta["estado"]
    if not forzar and nuevo != "error" and nuevo != actual and nuevo not in TRANSICIONES[actual]:
        raise ValueError(f"Transición no permitida: {actual} → {nuevo}")
    meta["estado"] = nuevo
    meta["estados"].append({"estado": nuevo, "en": ahora(), **({"motivo": motivo} if motivo else {})})
    guardar_meta(meta)
    migrar()
    with conexion() as con:
        existe = con.execute("SELECT 1 FROM videos WHERE id=?", (reel_id,)).fetchone()
        if existe:
            con.execute(
                "UPDATE videos SET estado=?, motivo_rechazo=COALESCE(?, motivo_rechazo) WHERE id=?",
                (nuevo, motivo if nuevo == "rechazado" else None, reel_id),
            )
    if nuevo in ("rechazado", "publicado") and reel_activo(meta["cuenta"]) == reel_id:
        desactivar(meta["cuenta"])
    return meta


def nueva_version(reel_id: str, instruccion: str) -> dict:
    """Archiva los archivos de la versión actual y abre la siguiente."""
    meta = leer_meta(reel_id)
    c = carpeta(reel_id)
    v = meta["version"]
    archivo = c / "versiones" / f"v{v}"
    archivo.mkdir(parents=True, exist_ok=True)
    for nombre in ("guion.json", "escenas.json", "copy.txt", "props.json", "revision.json"):
        if (c / nombre).exists():
            shutil.copy2(c / nombre, archivo / nombre)
    meta["version"] = v + 1
    meta["video"] = nombre_video(v + 1)
    meta["intentos_revision"] = 0
    meta["historial"].append({"version": v + 1, "instruccion": instruccion, "en": ahora()})
    guardar_meta(meta)
    cambiar_estado(reel_id, "cambios", forzar=meta["estado"] == "error")
    with conexion() as con:
        con.execute(
            "INSERT INTO cambios (video_id, version, instruccion, creado_en) VALUES (?,?,?,?)",
            (reel_id, v + 1, instruccion, ahora()),
        )
        con.execute("UPDATE videos SET version=? WHERE id=?", (v + 1, reel_id))
    activar(reel_id)
    return meta


def _activos() -> dict:
    return json.loads(ACTIVO.read_text()) if ACTIVO.exists() else {}


def activar(reel_id: str) -> None:
    meta = leer_meta(reel_id)
    d = _activos()
    d[meta["cuenta"]] = reel_id
    ACTIVO.parent.mkdir(parents=True, exist_ok=True)
    ACTIVO.write_text(json.dumps(d, indent=2))


def desactivar(cuenta: str) -> None:
    d = _activos()
    d.pop(cuenta, None)
    ACTIVO.write_text(json.dumps(d, indent=2))


def reel_activo(cuenta: str | None = None) -> str | None:
    rid = _activos().get(cuenta or config.cuenta_defecto())
    return rid if rid and carpeta(rid).exists() else None


def marcar_audio_app(reel_id: str, valor: bool) -> None:
    meta = leer_meta(reel_id)
    meta["audio_app"] = valor
    guardar_meta(meta)
    with conexion() as con:
        con.execute("UPDATE videos SET audio_app=? WHERE id=?", (int(valor), reel_id))


def listar(cuenta: str | None = None) -> dict[str, list[dict]]:
    """Agrupa por estado combinando carpetas de salida/ (fuente de verdad del estado) y la base de datos."""
    grupos: dict[str, list[dict]] = {e: [] for e in ESTADOS}
    for meta_path in sorted(SALIDA.glob("*/meta.json")):
        m = json.loads(meta_path.read_text())
        if cuenta and m["cuenta"] != cuenta:
            continue
        grupos.setdefault(m["estado"], []).append(
            {"id": m["id"], "cuenta": m["cuenta"], "version": m["version"], "tema": m["tema"]}
        )
    return grupos


def _main() -> None:
    p = argparse.ArgumentParser(prog="core.reel")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("crear"); s.add_argument("tema"); s.add_argument("--cuenta")
    s = sub.add_parser("registrar"); s.add_argument("id")
    s = sub.add_parser("estado"); s.add_argument("id"); s.add_argument("estado"); s.add_argument("--motivo")
    s = sub.add_parser("cambio"); s.add_argument("id"); s.add_argument("instruccion")
    s = sub.add_parser("activo"); s.add_argument("--cuenta")
    s = sub.add_parser("activar"); s.add_argument("id")
    s = sub.add_parser("audio-app"); s.add_argument("id"); s.add_argument("valor", choices=["0", "1"])
    s = sub.add_parser("listar"); s.add_argument("--cuenta")
    s = sub.add_parser("info"); s.add_argument("id")
    a = p.parse_args()

    try:
        if a.cmd == "crear":
            print(crear(a.tema, a.cuenta))
        elif a.cmd == "registrar":
            registrar(a.id); print(f"Registrado {a.id}")
        elif a.cmd == "estado":
            m = cambiar_estado(a.id, a.estado, a.motivo); print(f"{a.id}: {m['estado']}")
        elif a.cmd == "cambio":
            m = nueva_version(a.id, a.instruccion); print(f"{a.id}: versión {m['version']} ({m['video']})")
        elif a.cmd == "activo":
            rid = reel_activo(a.cuenta)
            if not rid:
                sys.exit("No hay reel activo")
            print(rid)
        elif a.cmd == "activar":
            activar(a.id); print(f"Activo: {a.id}")
        elif a.cmd == "audio-app":
            marcar_audio_app(a.id, a.valor == "1"); print("ok")
        elif a.cmd == "listar":
            migrar()
            grupos = listar(a.cuenta)
            activo = reel_activo(a.cuenta)
            vacio = True
            for estado in ESTADOS:
                if grupos.get(estado):
                    vacio = False
                    print(f"\n{estado.upper()} ({len(grupos[estado])})")
                    for r in grupos[estado]:
                        marca = " ← activo" if r["id"] == activo else ""
                        print(f"  - {r['id']}  v{r['version']}  [{r['cuenta']}]{marca}")
            if vacio:
                print("No hay reels todavía. Crea uno con /nuevo-reel \"tema\".")
        elif a.cmd == "info":
            print(json.dumps(leer_meta(a.id), ensure_ascii=False, indent=2))
    except (ValueError, FileNotFoundError) as e:
        sys.exit(f"Error: {e}")


if __name__ == "__main__":
    _main()

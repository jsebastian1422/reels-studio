"""Acceso a SQLite y migraciones.

Uso: python -m core.db init
"""
from __future__ import annotations

import sqlite3
import sys
from contextlib import contextmanager
from datetime import datetime, timezone

from core.config import DB_PATH

MIGRACIONES = [
    # 1: esquema inicial del contrato
    """
    CREATE TABLE IF NOT EXISTS videos (
      id               TEXT PRIMARY KEY,
      cuenta           TEXT NOT NULL DEFAULT 'principal',
      creado_en        TEXT NOT NULL,
      tema             TEXT NOT NULL,
      formato          TEXT NOT NULL,
      gancho           TEXT NOT NULL,
      duracion_s       REAL,
      plantilla        TEXT,
      version          INTEGER DEFAULT 1,
      estado           TEXT NOT NULL,
      motivo_rechazo   TEXT,
      copy             TEXT,
      media_id         TEXT UNIQUE,
      publicado_en     TEXT,
      es_reel_prueba   INTEGER DEFAULT 1,
      pista_id         TEXT,
      audio_app        INTEGER DEFAULT 0
    );
    CREATE TABLE IF NOT EXISTS lecturas (
      id                   INTEGER PRIMARY KEY AUTOINCREMENT,
      media_id             TEXT NOT NULL REFERENCES videos(media_id),
      leido_en             TEXT NOT NULL,
      horas_desde_pub      REAL NOT NULL,
      vistas               INTEGER,
      alcance              INTEGER,
      tiempo_prom_s        REAL,
      tiempo_total_s       REAL,
      me_gusta             INTEGER,
      comentarios          INTEGER,
      guardados            INTEGER,
      compartidos          INTEGER,
      seguidores_ganados   INTEGER
    );
    CREATE TABLE IF NOT EXISTS cambios (
      id          INTEGER PRIMARY KEY AUTOINCREMENT,
      video_id    TEXT NOT NULL REFERENCES videos(id),
      version     INTEGER NOT NULL,
      instruccion TEXT NOT NULL,
      creado_en   TEXT NOT NULL
    );
    """,
    # 2: estado de cuentas (bloqueo por token inválido) y emparejamientos pendientes
    """
    CREATE TABLE IF NOT EXISTS cuentas_estado (
      cuenta        TEXT PRIMARY KEY,
      bloqueada     INTEGER NOT NULL DEFAULT 0,
      motivo        TEXT,
      actualizado_en TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS emparejamientos_pendientes (
      media_id      TEXT PRIMARY KEY,
      cuenta        TEXT NOT NULL,
      caption       TEXT,
      publicado_en  TEXT,
      candidatos    TEXT,
      creado_en     TEXT NOT NULL
    );
    CREATE INDEX IF NOT EXISTS idx_lecturas_media ON lecturas(media_id);
    CREATE INDEX IF NOT EXISTS idx_videos_estado ON videos(estado);
    """,
]


def ahora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def conectar() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con


@contextmanager
def conexion():
    con = conectar()
    try:
        yield con
        con.commit()
    finally:
        con.close()


def migrar() -> int:
    with conexion() as con:
        actual = con.execute("PRAGMA user_version").fetchone()[0]
        for i, sql in enumerate(MIGRACIONES[actual:], start=actual + 1):
            con.executescript(sql)
            con.execute(f"PRAGMA user_version = {i}")
        return len(MIGRACIONES)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "init":
        print(f"Base de datos lista en {DB_PATH} (versión de esquema {migrar()})")
    else:
        print("Uso: python -m core.db init")

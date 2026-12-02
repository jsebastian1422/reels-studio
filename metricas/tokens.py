"""Verificación del token de Instagram por cuenta (sin renovación: token de usuario del sistema).

Uso: python -m metricas.tokens [--cuenta slug]     # sin --cuenta verifica todas
"""
from __future__ import annotations

import argparse
import sys
from datetime import date

import requests

from core import config
from core.db import ahora, conexion, migrar

DIAS_AVISO = 7


class ErrorGraph(RuntimeError):
    def __init__(self, mensaje: str, codigo: int | None = None):
        super().__init__(mensaje)
        self.codigo = codigo


def graph(ruta: str, token: str, params: dict | None = None) -> dict:
    """GET a la Graph API. Los mensajes de error nunca incluyen el token."""
    url = ruta if ruta.startswith("http") else f"{config.api_base()}/{ruta.lstrip('/')}"
    try:
        r = requests.get(url, params={**(params or {}), "access_token": token}, timeout=40)
    except requests.RequestException as e:
        raise ErrorGraph(f"sin conexión con la Graph API ({type(e).__name__})") from None
    cuerpo = r.json() if "json" in r.headers.get("content-type", "") else {}
    if r.status_code >= 400 or "error" in cuerpo:
        err = cuerpo.get("error", {})
        raise ErrorGraph(str(err.get("message", f"HTTP {r.status_code}")).replace(token, "***"), err.get("code"))
    return cuerpo


def estado_cuenta(slug: str) -> dict | None:
    migrar()
    with conexion() as con:
        fila = con.execute("SELECT * FROM cuentas_estado WHERE cuenta=?", (slug,)).fetchone()
    return dict(fila) if fila else None


def marcar(slug: str, bloqueada: bool, motivo: str | None = None) -> None:
    migrar()
    with conexion() as con:
        con.execute(
            """INSERT INTO cuentas_estado (cuenta, bloqueada, motivo, actualizado_en) VALUES (?,?,?,?)
               ON CONFLICT(cuenta) DO UPDATE SET bloqueada=excluded.bloqueada, motivo=excluded.motivo, actualizado_en=excluded.actualizado_en""",
            (slug, int(bloqueada), motivo, ahora()),
        )


def pasos_regenerar(slug: str) -> str:
    p = slug.upper()
    return (
        f"Pasos para regenerar el token de «{slug}»:\n"
        "1. developers.facebook.com → app Reels Studio Metricas → Casos de uso → Instagram → "
        "API setup with Unified login.\n"
        "2. Configuración «Metricas solo lectura» → Generar token de acceso (el clic debe hacerlo Sebastian).\n"
        f"3. Pega el token en .env como {p}_IG_ACCESS_TOKEN y deja {p}_IG_TOKEN_EXPIRA vacío.\n"
        "4. Si el token se filtró, revócalo primero desde el portafolio comercial J Sebastian Villada.\n"
        "5. Ejecuta /sondeo para reanudar."
    )


def verificar(slug: str, avisar: bool = True) -> bool:
    """True si la cuenta puede sincronizar. Detiene la cuenta y avisa si el token es inválido (190)."""
    from notificar.telegram import avisar_seguro, texto

    c = config.cuenta(slug)
    if not c.token or not c.ig_user_id:
        print(f"[{slug}] falta {slug.upper()}_IG_ACCESS_TOKEN o {slug.upper()}_IG_USER_ID en .env", file=sys.stderr)
        return False
    try:
        datos = graph(c.ig_user_id, c.token, {"fields": "username"})
    except ErrorGraph as e:
        if e.codigo == 190:
            ya_bloqueada = (estado_cuenta(slug) or {}).get("bloqueada")
            marcar(slug, True, f"token inválido o revocado (190): {e}")
            if avisar and not ya_bloqueada:
                avisar_seguro(texto, f"🔒 Token inválido o revocado en la cuenta «{slug}». Se detuvo su sync.\n\n{pasos_regenerar(slug)}")
            print(f"[{slug}] token inválido (190): sync detenido", file=sys.stderr)
        else:
            print(f"[{slug}] error de la Graph API: {e}", file=sys.stderr)
        return False

    marcar(slug, False)
    # El token de sistema no vence: con TOKEN_EXPIRA vacío no hay ninguna lógica de renovación.
    if not c.sin_vencimiento:
        dias = (date.fromisoformat(c.token_expira) - date.today()).days
        if dias <= DIAS_AVISO and avisar:
            avisar_seguro(texto, f"⏳ El token de «{slug}» vence en {dias} días ({c.token_expira}). "
                                 f"Regenéralo a mano desde el panel.\n\n{pasos_regenerar(slug)}")
    print(f"[{slug}] token válido (@{datos.get('username')})" + ("" if c.sin_vencimiento else f", vence {c.token_expira}"))
    return True


def main() -> None:
    p = argparse.ArgumentParser(prog="metricas.tokens")
    p.add_argument("--cuenta")
    p.add_argument("--sin-aviso", action="store_true")
    a = p.parse_args()
    slugs = [a.cuenta] if a.cuenta else config.cuentas()
    resultados = [verificar(s, not a.sin_aviso) for s in slugs]
    sys.exit(0 if all(resultados) else 1)


if __name__ == "__main__":
    main()

"""Carga de .env, rutas del proyecto y configuración por cuenta."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

RAIZ = Path(__file__).resolve().parent.parent
load_dotenv(RAIZ / ".env")

DATA = RAIZ / "data"
SALIDA = RAIZ / "salida"
LOGS = RAIZ / "logs"
DB_PATH = DATA / "reels.db"
REMOTION = RAIZ / "remotion"
STOCK_CACHE = RAIZ / "stock" / "cache"
MUSICA = RAIZ / "musica"
CATALOGO = MUSICA / "catalogo.json"

ESTADOS = ("borrador", "en_revision", "cambios", "aprobado", "publicado", "rechazado", "error")
FORMATOS = ("lista", "tip", "dato", "historia")
AMBIENTES = ("energico", "tranquilo", "inspirador", "tension", "divertido")


def env(nombre: str, defecto: str = "") -> str:
    valor = os.getenv(nombre, defecto)
    # Permite comentarios en línea en .env (VAR=valor   # comentario)
    return valor.split("#", 1)[0].strip() if valor else defecto


IG_APP_ID = env("IG_APP_ID")
IG_APP_SECRET = env("IG_APP_SECRET")
IG_API_HOST = env("IG_API_HOST", "https://graph.facebook.com").rstrip("/")
IG_API_VERSION = env("IG_API_VERSION")

TELEGRAM_BOT_TOKEN = env("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = env("TELEGRAM_CHAT_ID")
PEXELS_API_KEY = env("PEXELS_API_KEY")

TTS_DEVICE = env("TTS_DEVICE", "mps")
TTS_MUESTRA = RAIZ / env("TTS_MUESTRA", "voz/muestras/referencia.wav")
RENDER_CONCURRENCIA = int(env("RENDER_CONCURRENCIA", "4") or 4)

os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", env("PYTORCH_ENABLE_MPS_FALLBACK", "1"))


def api_base() -> str:
    """URL base de la Graph API, con versión si está configurada."""
    return f"{IG_API_HOST}/{IG_API_VERSION}" if IG_API_VERSION else IG_API_HOST


def cuentas() -> list[str]:
    return [c.strip() for c in env("CUENTAS", "principal").split(",") if c.strip()]


def cuenta_defecto() -> str:
    return env("CUENTA_DEFECTO", "principal")


@dataclass
class Cuenta:
    slug: str
    ig_user_id: str
    token: str
    token_expira: str  # vacío = token de sistema sin vencimiento

    @property
    def sin_vencimiento(self) -> bool:
        return not self.token_expira


def cuenta(slug: str | None = None) -> Cuenta:
    slug = slug or cuenta_defecto()
    if slug not in cuentas():
        raise ValueError(f"La cuenta '{slug}' no está en CUENTAS ({', '.join(cuentas())})")
    p = slug.upper()
    return Cuenta(
        slug=slug,
        ig_user_id=env(f"{p}_IG_USER_ID"),
        token=env(f"{p}_IG_ACCESS_TOKEN"),
        token_expira=env(f"{p}_IG_TOKEN_EXPIRA"),
    )


def dir_cuenta(slug: str | None = None) -> Path:
    """Con una sola cuenta se usan los archivos únicos de data/; con varias, data/cuentas/<slug>/."""
    if len(cuentas()) <= 1:
        return DATA
    d = DATA / "cuentas" / (slug or cuenta_defecto())
    d.mkdir(parents=True, exist_ok=True)
    return d


def marca_path(slug: str | None = None) -> Path:
    return dir_cuenta(slug) / "marca.md"


def aprendizajes_path(slug: str | None = None) -> Path:
    return dir_cuenta(slug) / "aprendizajes.md"

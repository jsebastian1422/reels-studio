"""Validación de guion.json y escenas.json.

Uso: python -m core.esquemas salida/<id>
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from jsonschema import Draft202012Validator

from core.config import AMBIENTES, FORMATOS

_texto = {"type": "string", "minLength": 1}
_segmento_guion = {
    "type": "object",
    "required": ["voz", "pantalla"],
    "properties": {"voz": _texto, "pantalla": {"type": "string"}},
}

GUION = {
    "type": "object",
    "required": ["id", "tema", "formato", "duracion_objetivo_s", "gancho", "cuerpo", "cierre", "copy", "hashtags"],
    "properties": {
        "id": {"type": "string", "pattern": r"^\d{4}-\d{2}-\d{2}_[a-z0-9-]+$"},
        "tema": _texto,
        "formato": {"enum": list(FORMATOS)},
        "duracion_objetivo_s": {"type": "number", "minimum": 7, "maximum": 90},
        "gancho": _segmento_guion,
        "cuerpo": {"type": "array", "minItems": 1, "items": _segmento_guion},
        "cierre": {
            "type": "object",
            "required": ["voz", "pantalla", "cta"],
            "properties": {"voz": _texto, "pantalla": {"type": "string"}, "cta": _texto},
        },
        "copy": {"type": "string", "minLength": 1, "maxLength": 2200},
        "hashtags": {"type": "array", "items": {"type": "string", "pattern": r"^#?\S+$"}},
        "aprendizajes_citados": {"type": "array", "items": {"type": "string"}},
    },
}

ESCENAS = {
    "type": "object",
    "required": ["plantilla", "fps", "resolucion", "musica", "escenas"],
    "properties": {
        "plantilla": {"enum": list(FORMATOS)},
        "fps": {"const": 30},
        "resolucion": {"const": [1080, 1920]},
        "musica": {
            "type": "object",
            "required": ["requiere_ambientacion", "ambiente", "pista_id", "volumen"],
            "properties": {
                "requiere_ambientacion": {"type": "boolean"},
                "ambiente": {"enum": [*AMBIENTES, None]},
                "pista_id": {"type": ["string", "null"]},
                "volumen": {"type": "number", "minimum": 0, "maximum": 1},
            },
        },
        "escenas": {
            "type": "array",
            "minItems": 2,
            "items": {
                "type": "object",
                "required": ["segmento", "fondo", "texto_pantalla", "estilo"],
                "properties": {
                    "segmento": {"type": "string", "pattern": r"^(gancho|cuerpo\[\d+\]|cierre)$"},
                    "fondo": {
                        "type": "object",
                        "required": ["tipo", "consulta_o_ruta"],
                        "properties": {
                            "tipo": {"enum": ["stock", "color", "clip_propio", "animacion"]},
                            "consulta_o_ruta": _texto,
                        },
                    },
                    "texto_pantalla": {"type": "string"},
                    "estilo": {"type": "string"},
                },
            },
        },
    },
}


def _errores(esquema: dict, datos: dict) -> list[str]:
    v = Draft202012Validator(esquema)
    return [f"{'/'.join(map(str, e.path)) or '(raíz)'}: {e.message}" for e in v.iter_errors(datos)]


def validar_guion(datos: dict) -> list[str]:
    return _errores(GUION, datos)


def validar_escenas(datos: dict, guion: dict | None = None) -> list[str]:
    errores = _errores(ESCENAS, datos)
    if errores:
        return errores
    m = datos["musica"]
    if m["requiere_ambientacion"] and not m["ambiente"]:
        errores.append("musica.ambiente es obligatorio cuando requiere_ambientacion es true")
    for e in datos["escenas"]:
        if e["fondo"]["tipo"] == "animacion":
            from animaciones.catalogo import validar as validar_animacion

            error = validar_animacion(e["fondo"]["consulta_o_ruta"])
            if error:
                errores.append(f"{e['segmento']}: {error}")
    if guion:
        validos = {"gancho", "cierre"} | {f"cuerpo[{i}]" for i in range(len(guion["cuerpo"]))}
        usados = [e["segmento"] for e in datos["escenas"]]
        for s in usados:
            if s not in validos:
                errores.append(f"escena con segmento inexistente en el guion: {s}")
        faltan = validos - set(usados)
        if faltan:
            errores.append(f"segmentos del guion sin escena: {', '.join(sorted(faltan))}")
        if usados and usados[0] != "gancho":
            errores.append("la primera escena debe ser el gancho")
        if datos["plantilla"] != guion["formato"]:
            errores.append(f"plantilla '{datos['plantilla']}' no coincide con el formato del guion '{guion['formato']}'")
    return errores


def validar_carpeta(carpeta: Path) -> dict[str, list[str]]:
    res: dict[str, list[str]] = {}
    guion = None
    g = carpeta / "guion.json"
    if g.exists():
        guion = json.loads(g.read_text())
        res["guion.json"] = validar_guion(guion)
        if not res["guion.json"] and guion["id"] != carpeta.name:
            res["guion.json"].append(f"id '{guion['id']}' no coincide con la carpeta '{carpeta.name}'")
    e = carpeta / "escenas.json"
    if e.exists():
        res["escenas.json"] = validar_escenas(json.loads(e.read_text()), guion)
    return res


def slug(texto: str, largo: int = 50) -> str:
    import unicodedata

    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    t = re.sub(r"[^a-z0-9]+", "-", t).strip("-")
    return t[:largo].rstrip("-") or "reel"


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Uso: python -m core.esquemas salida/<id>")
    resultado = validar_carpeta(Path(sys.argv[1]))
    ok = True
    for archivo, errs in resultado.items():
        if errs:
            ok = False
            print(f"✗ {archivo}")
            for e in errs:
                print(f"   - {e}")
        else:
            print(f"✓ {archivo}")
    if not resultado:
        print("No hay guion.json ni escenas.json en la carpeta")
        ok = False
    sys.exit(0 if ok else 1)

"""Catálogo de animaciones para fondos `animacion`: escenas dibujadas con código, íconos de Lucide y Lottie.

Sintaxis de `consulta_o_ruta` en escenas.json:
  "galaxia"                      escena del catálogo
  "icono:telescope"              ícono de Lucide que se dibuja solo (nombre en kebab-case)
  "icono:telescope@nebulosa"     … sobre una escena de fondo
  "lottie:orbita-luna"           animación Lottie del catálogo
  "lottie:orbita-luna@galaxia"   … sobre una escena de fondo

Uso:
  python -m animaciones.catalogo --listar            # catálogo para el director
  python -m animaciones.catalogo --iconos espacio    # busca íconos por palabra (en inglés)
  python -m animaciones.catalogo --catalogar         # agrega los .json nuevos de animaciones/lottie/ con licencia PENDIENTE
  python -m animaciones.catalogo --validar
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

DIR = Path(__file__).resolve().parent
CATALOGO = DIR / "catalogo.json"
ICONOS = DIR / "iconos.txt"
CAMPOS_LOTTIE = ("id", "archivo", "titulo", "autor", "fuente", "url_fuente", "licencia")
MAX_LOTTIE_BYTES = 2 * 1024 * 1024  # los datos viajan dentro de props.json


def cargar() -> dict:
    return json.loads(CATALOGO.read_text())


def guardar(cat: dict) -> None:
    CATALOGO.write_text(json.dumps(cat, ensure_ascii=False, indent=2))


def iconos() -> set[str]:
    return set(ICONOS.read_text().split())


def problemas_lottie(item: dict) -> list[str]:
    errores = [f"falta {c}" for c in CAMPOS_LOTTIE if not item.get(c)]
    ruta = DIR / item.get("archivo", "")
    if not ruta.exists():
        errores.append("archivo no encontrado")
    elif ruta.stat().st_size > MAX_LOTTIE_BYTES:
        errores.append("archivo de más de 2 MB")
    if str(item.get("licencia", "")).upper().startswith("PENDIENTE"):
        errores.append("licencia sin confirmar")
    return errores


def separar(consulta: str) -> tuple[str, str | None]:
    principal, _, base = consulta.strip().partition("@")
    return principal.strip(), (base.strip() or None)


def validar(consulta: str) -> str | None:
    """Devuelve un mensaje de error, o None si la consulta es válida."""
    cat = cargar()
    escenas = {e["id"] for e in cat["escenas"]}
    principal, base = separar(consulta)
    if base and base not in escenas:
        return f"escena de fondo inexistente: {base}"
    if principal.startswith("icono:"):
        nombre = principal[6:]
        return None if nombre in iconos() else f"ícono de Lucide inexistente: {nombre} (busca con --iconos)"
    if principal.startswith("lottie:"):
        item = next((l for l in cat["lottie"] if l["id"] == principal[7:]), None)
        if not item:
            return f"Lottie inexistente en el catálogo: {principal[7:]}"
        errores = problemas_lottie(item)
        return f"Lottie {item['id']}: {', '.join(errores)}" if errores else None
    if base:
        return "el sufijo @fondo solo aplica a icono: y lottie:"
    return None if principal in escenas else f"escena animada inexistente: {principal}"


def resolver(consulta: str) -> dict:
    """Traduce la consulta al fondo que recibe Remotion en props.json."""
    error = validar(consulta)
    if error:
        raise ValueError(error)
    principal, base = separar(consulta)
    fondo: dict = {"tipo": "animacion", "escena": None, "icono": None, "lottie": None, "base": base}
    if principal.startswith("icono:"):
        fondo["icono"] = principal[6:]
    elif principal.startswith("lottie:"):
        item = next(l for l in cargar()["lottie"] if l["id"] == principal[7:])
        fondo["lottie"] = json.loads((DIR / item["archivo"]).read_text())
    else:
        fondo["escena"] = principal
    return fondo


def catalogar() -> list[str]:
    cat = cargar()
    conocidos = {l["archivo"] for l in cat["lottie"]}
    nuevos = []
    for f in sorted((DIR / "lottie").glob("*.json")):
        archivo = f"lottie/{f.name}"
        if archivo in conocidos:
            continue
        datos = json.loads(f.read_text())
        if "layers" not in datos:
            print(f"⚠ {f.name} no parece un Lottie (sin 'layers'); se omite", file=sys.stderr)
            continue
        cat["lottie"].append({"id": f.stem, "archivo": archivo, "titulo": datos.get("nm") or f.stem, "autor": "",
                              "fuente": "", "url_fuente": "", "licencia": "PENDIENTE", "etiquetas": []})
        nuevos.append(f.name)
    guardar(cat)
    return nuevos


def main() -> None:
    p = argparse.ArgumentParser(prog="animaciones.catalogo")
    p.add_argument("--listar", action="store_true")
    p.add_argument("--iconos", metavar="PALABRA")
    p.add_argument("--catalogar", action="store_true")
    p.add_argument("--validar", action="store_true")
    a = p.parse_args()
    cat = cargar()
    if a.listar:
        print("ESCENAS (consulta = id)")
        for e in cat["escenas"]:
            print(f"  {e['id']:<18} {e['descripcion']}  [{', '.join(e['etiquetas'])}]")
        print("\nLOTTIE (consulta = lottie:<id>[@escena])")
        for l in cat["lottie"]:
            estado = "" if not problemas_lottie(l) else f"  ⚠ {', '.join(problemas_lottie(l))}"
            print(f"  {l['id']:<18} {l['titulo']}  [{', '.join(l.get('etiquetas', []))}]{estado}")
        print(f"\nÍCONOS (consulta = icono:<nombre>[@escena]): {len(iconos())} de Lucide. Busca con --iconos <palabra en inglés>")
    elif a.iconos:
        print("\n".join(sorted(n for n in iconos() if a.iconos.lower() in n)) or "Sin coincidencias")
    elif a.catalogar:
        nuevos = catalogar()
        print(f"{len(nuevos)} Lottie nuevos con licencia PENDIENTE" + (": " + ", ".join(nuevos) if nuevos else ""))
    elif a.validar:
        malos = {l["id"]: problemas_lottie(l) for l in cat["lottie"] if problemas_lottie(l)}
        print(json.dumps({"escenas": len(cat["escenas"]), "lottie": len(cat["lottie"]), "iconos": len(iconos()),
                          "lottie_con_problemas": malos}, ensure_ascii=False, indent=2))
        sys.exit(1 if malos else 0)
    else:
        p.print_help()


if __name__ == "__main__":
    main()

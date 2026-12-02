"""mlx-whisper: audio → palabras con tiempos (JSON).

Uso: python -m subtitulos.whisper salida/<id>          # voz.wav → palabras.json
     python -m subtitulos.whisper --audio x.wav --salida y.json
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import unicodedata
from pathlib import Path

from core import config

MODELO = config.env("WHISPER_MODELO", "mlx-community/whisper-large-v3-turbo")


def transcribir(audio: Path, texto_guia: str | None = None) -> list[dict]:
    import mlx_whisper

    r = mlx_whisper.transcribe(
        str(audio),
        path_or_hf_repo=MODELO,
        language="es",
        word_timestamps=True,
        # El texto del guion como contexto mejora la ortografía de nombres propios y términos técnicos.
        initial_prompt=texto_guia[:800] if texto_guia else None,
        condition_on_previous_text=False,
    )
    palabras = []
    for seg in r.get("segments", []):
        for w in seg.get("words", []):
            t = w["word"].strip()
            if t:
                palabras.append({"palabra": t, "inicio": round(float(w["start"]), 3), "fin": round(float(w["end"]), 3)})
    # Garantiza tiempos monótonos (whisper a veces solapa por milisegundos)
    for a, b in zip(palabras, palabras[1:]):
        if b["inicio"] < a["fin"]:
            a["fin"] = b["inicio"] = round((a["fin"] + b["inicio"]) / 2, 3)
    return palabras


def texto_guion(carpeta: Path) -> str | None:
    g = carpeta / "guion.json"
    if not g.exists():
        return None
    d = json.loads(g.read_text())
    return " ".join([d["gancho"]["voz"], *(s["voz"] for s in d["cuerpo"]), d["cierre"]["voz"]])


SIMILITUD_MIN = 0.75
LARGO_MAX = 1.35  # más palabras de las esperadas = repetición o alucinación


def _norm(t: str) -> list[str]:
    t = unicodedata.normalize("NFKD", t.lower()).encode("ascii", "ignore").decode()
    return [w for w in re.sub(r"[^a-z0-9 ]", " ", t).split() if w]


def palabras_por_segmento(palabras: list[dict], segmentos: list[dict]) -> dict[str, list[dict]]:
    """Asigna cada palabra al segmento de voz que contiene su punto medio (o al más cercano)."""
    por_seg: dict[str, list[dict]] = {s["segmento"]: [] for s in segmentos}
    for w in palabras:
        medio = (w["inicio"] + w["fin"]) / 2
        destino = min(segmentos, key=lambda s: 0 if s["inicio"] <= medio <= s["fin"]
                      else min(abs(medio - s["inicio"]), abs(medio - s["fin"])))
        por_seg[destino["segmento"]].append(w)
    return por_seg


def comparar_con_guion(carpeta: Path) -> dict[str, float]:
    """Segmentos cuya voz no coincide con el texto del guion → {segmento: similitud}."""
    vs = json.loads((carpeta / "voz_segmentos.json").read_text())
    palabras = json.loads((carpeta / "palabras.json").read_text())
    malos = {}
    for seg, ws in palabras_por_segmento(palabras, vs["segmentos"]).items():
        esperado = _norm(next(s["texto"] for s in vs["segmentos"] if s["segmento"] == seg))
        oido = _norm(" ".join(w["palabra"] for w in ws))
        sim = difflib.SequenceMatcher(a=esperado, b=oido, autojunk=False).ratio()
        if sim < SIMILITUD_MIN or len(oido) > len(esperado) * LARGO_MAX:
            malos[seg] = round(sim, 2)
    return malos


def main() -> None:
    p = argparse.ArgumentParser(prog="subtitulos.whisper")
    p.add_argument("carpeta", nargs="?")
    p.add_argument("--audio")
    p.add_argument("--salida")
    a = p.parse_args()
    if a.carpeta:
        c = Path(a.carpeta)
        audio, salida, guia = c / "voz.wav", c / "palabras.json", texto_guion(c)
    elif a.audio:
        audio, salida, guia = Path(a.audio), Path(a.salida or Path(a.audio).with_suffix(".json")), None
    else:
        p.error("Indica la carpeta del reel o --audio")
    palabras = transcribir(audio, guia)
    salida.write_text(json.dumps(palabras, ensure_ascii=False, indent=1))
    print(json.dumps({"salida": str(salida), "palabras": len(palabras)}))


if __name__ == "__main__":
    main()

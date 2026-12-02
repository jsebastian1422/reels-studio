"""Revisión técnica de un reel (criterios de la sección 9 del contrato).

Uso: python -m core.revisar <id> [--video ruta.mp4] [--sin-whisper]
Escribe revision.json en la carpeta del reel. Código de salida 0 = aprobado técnico, 1 = con fallos.
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import statistics
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

from core import reel
from core.config import SALIDA
from core.esquemas import validar_carpeta

PICO_MAX_DB = -1.0
DESFASE_MAX_S = 0.150
TOLERANCIA_DURACION = 0.15
MARGEN_VOZ_DB = 12.0
HUECO_MAX_SUBS_S = 2.5
SUB_ALTO_PX = 260  # alto reservado para el bloque de subtítulos (ver componentes/Subtitulos.tsx)


def sondear(video: Path) -> dict:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(video)],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def niveles_audio(video: Path) -> tuple[float | None, float | None]:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(video), "-map", "0:a:0", "-af", "volumedetect", "-f", "null", "-"],
                       capture_output=True, text=True)
    pico = re.search(r"max_volume:\s*(-?[\d.]+) dB", r.stderr)
    medio = re.search(r"mean_volume:\s*(-?[\d.]+) dB", r.stderr)
    return (float(pico.group(1)) if pico else None, float(medio.group(1)) if medio else None)


def _norm(t: str) -> str:
    t = unicodedata.normalize("NFKD", t.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", t)


def desfase_subtitulos(video: Path, palabras: list[dict]) -> float | None:
    """Re-transcribe el audio final y compara los inicios de palabra contra palabras.json (mediana del desfase)."""
    from subtitulos.whisper import transcribir

    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "audio.wav"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-vn", "-ac", "1", "-ar", "16000", str(wav)], check=True)
        reales = transcribir(wav)
    a = [_norm(w["palabra"]) for w in palabras]
    b = [_norm(w["palabra"]) for w in reales]
    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    difs = [abs(palabras[blk.a + k]["inicio"] - reales[blk.b + k]["inicio"])
            for blk in sm.get_matching_blocks() for k in range(blk.size) if a[blk.a + k]]
    return round(statistics.median(difs), 3) if len(difs) >= 3 else None


def revisar(reel_id: str, video: Path | None = None, usar_whisper: bool = True) -> dict:
    c = SALIDA / reel_id
    meta = reel.leer_meta(reel_id)
    video = video or c / meta["video"]
    fallos: list[str] = []
    datos: dict = {}

    def chequear(condicion: bool, mensaje: str) -> None:
        if not condicion:
            fallos.append(mensaje)

    for archivo, errs in validar_carpeta(c).items():
        fallos += [f"{archivo}: {e}" for e in errs]
    guion = json.loads((c / "guion.json").read_text())
    props = json.loads((c / "props.json").read_text()) if (c / "props.json").exists() else None
    palabras = json.loads((c / "palabras.json").read_text()) if (c / "palabras.json").exists() else []

    if not video.exists():
        fallos.append(f"no existe el video {video.name}")
        return {"aprobado": False, "fallos": fallos, "datos": datos}

    info = sondear(video)
    v = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    dur = float(info["format"]["duration"])
    datos["duracion_s"] = round(dur, 2)

    # Formato
    if v:
        num, den = map(int, v["r_frame_rate"].split("/"))
        fps = num / den
        datos.update(resolucion=f"{v['width']}x{v['height']}", fps=round(fps, 2), codec_video=v["codec_name"])
        chequear((v["width"], v["height"]) == (1080, 1920), f"resolución {v['width']}×{v['height']} (se exige 1080×1920, 9:16)")
        chequear(abs(fps - 30) < 0.01, f"{fps:.2f} fps (se exigen 30)")
    else:
        fallos.append("el archivo no tiene pista de video")

    # Duración
    objetivo = guion["duracion_objetivo_s"]
    chequear(7 <= dur <= 90, f"duración {dur:.1f} s fuera de 7–90 s")
    chequear(abs(dur - objetivo) <= objetivo * TOLERANCIA_DURACION,
             f"duración {dur:.1f} s fuera de ±15 % del objetivo ({objetivo} s → {objetivo * 0.85:.1f}–{objetivo * 1.15:.1f} s)")

    # Audio
    if not a:
        fallos.append("sin audio")
    else:
        pico, medio = niveles_audio(video)
        datos.update(pico_db=pico, volumen_medio_db=medio, codec_audio=a["codec_name"])
        chequear(medio is not None and medio > -45, f"audio prácticamente silencioso (medio {medio} dB)")
        chequear(pico is not None and pico <= PICO_MAX_DB, f"pico de audio {pico} dBFS (máximo {PICO_MAX_DB} dBFS)")

    # Subtítulos
    chequear(len(palabras) > 0, "palabras.json vacío: no hay subtítulos")
    if palabras:
        chequear(palabras[-1]["fin"] <= dur + 0.05, "hay subtítulos después del final del video")
        huecos = [round(b["inicio"] - x["fin"], 2) for x, b in zip(palabras, palabras[1:]) if b["inicio"] - x["fin"] > HUECO_MAX_SUBS_S]
        chequear(not huecos, f"huecos sin subtítulos de {huecos} s")
        chequear(palabras[0]["inicio"] < 1.5, f"los subtítulos empiezan tarde ({palabras[0]['inicio']} s)")
    if (c / "voz_segmentos.json").exists() and palabras:
        from subtitulos.whisper import comparar_con_guion

        malos = comparar_con_guion(c)
        chequear(not malos, f"la voz no coincide con el guion en {', '.join(f'{k} ({v:.0%})' for k, v in malos.items())}")
    if props:
        z = props["zonaSegura"]
        sub_y = props["alto"] * 0.66
        chequear(z["arriba"] >= 220 and z["abajo"] >= 400, "la zona segura configurada es menor a la interfaz de Instagram")
        chequear(sub_y + SUB_ALTO_PX / 2 <= props["alto"] - z["abajo"], "los subtítulos invaden la zona inferior de la interfaz")
        chequear(props["palabras"] == palabras, "props.json tiene subtítulos distintos a palabras.json (render desactualizado)")
    if usar_whisper and palabras and a:
        desfase = desfase_subtitulos(video, palabras)
        datos["desfase_subtitulos_s"] = desfase
        chequear(desfase is not None, "no se pudo medir el desfase de subtítulos (transcripción no coincide con el texto)")
        if desfase is not None:
            chequear(desfase < DESFASE_MAX_S, f"subtítulos desfasados {int(desfase * 1000)} ms (máximo 150 ms)")

    # Gancho
    if props:
        e0 = props["escenas"][0]
        chequear(e0["segmento"] == "gancho" and e0["texto"].strip(), "la primera escena no muestra el gancho en pantalla")
        chequear(e0["fin"] >= 3.0 or len(props["escenas"]) == 1, f"el gancho está en pantalla solo {e0['fin']:.1f} s (mínimo 3 s)")

    # Copy
    copy = (c / "copy.txt").read_text() if (c / "copy.txt").exists() else ""
    chequear(bool(copy.strip()), "copy.txt vacío o inexistente")
    chequear(len(copy) <= 2200, f"copy de {len(copy)} caracteres (máximo 2200)")

    # Música
    escenas = json.loads((c / "escenas.json").read_text()) if (c / "escenas.json").exists() else {}
    m = escenas.get("musica") or {}
    if m.get("requiere_ambientacion"):
        from musica.elegir import cargar, linea_atribucion, pista_valida

        pista = next((p for p in cargar() if p["id"] == m.get("pista_id")), None)
        if not pista:
            fallos.append(f"pista {m.get('pista_id')} no registrada en el catálogo")
        else:
            problemas = pista_valida(pista)
            chequear(not problemas, f"pista {pista['id']} inválida: {', '.join(problemas)}")
            if pista["requiere_atribucion"]:
                chequear(linea_atribucion(pista) in copy, "falta la atribución de la música en el copy")
        if props and props.get("musica"):
            margen = props["musica"]["margenDb"]
            datos["margen_voz_musica_db"] = margen
            chequear(margen >= MARGEN_VOZ_DB, f"la voz queda solo {margen} dB por encima de la música (mínimo 12 dB)")

    resultado = {"aprobado": not fallos, "fallos": fallos, "datos": datos, "video": video.name, "version": meta["version"]}
    (c / "revision.json").write_text(json.dumps(resultado, ensure_ascii=False, indent=2))
    if fallos:
        meta["intentos_revision"] = meta.get("intentos_revision", 0) + 1
        reel.guardar_meta(meta)
    return resultado


def main() -> None:
    p = argparse.ArgumentParser(prog="core.revisar")
    p.add_argument("id")
    p.add_argument("--video")
    p.add_argument("--sin-whisper", action="store_true")
    a = p.parse_args()
    r = revisar(a.id, Path(a.video) if a.video else None, not a.sin_whisper)
    print(json.dumps(r, ensure_ascii=False, indent=2))
    sys.exit(0 if r["aprobado"] else 1)


if __name__ == "__main__":
    main()

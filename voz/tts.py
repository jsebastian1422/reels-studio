"""Chatterbox Multilingual: texto → voz.wav con la voz clonada de Sebastian.

Uso:
  python -m voz.tts salida/<id>                     # lee guion.json, escribe voz.wav y voz_segmentos.json
  python -m voz.tts salida/<id> --rehacer "gancho,cuerpo[1]" --semilla 7   # regenera solo esos segmentos
  python -m voz.tts --texto "Hola..." --salida prueba.wav
Opciones:
  --muestra ruta.wav           muestra de referencia (por defecto TTS_MUESTRA)
  --permitir-voz-defecto       si no hay muestra, usa la voz incluida en el modelo (solo pruebas)

Cada ejecución corre en su propio proceso: al terminar, el modelo sale de memoria antes del render.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import wave
from pathlib import Path

import numpy as np

from core import config

PAUSA_FRASE_S = 0.22
PAUSA_SEGMENTO_S = 0.38
PICO_OBJETIVO = 10 ** (-3 / 20)  # −3 dBFS: deja margen para la mezcla con música
MAX_CARACTERES = 260


def frases(texto: str) -> list[str]:
    """Divide en frases para que Chatterbox no recorte ni alucine en textos largos."""
    partes = [p.strip() for p in re.split(r"(?<=[.!?¿¡…])\s+", texto.strip()) if p.strip()]
    salida: list[str] = []
    for p in partes:
        while len(p) > MAX_CARACTERES:
            corte = p.rfind(",", 0, MAX_CARACTERES)
            corte = corte if corte > 40 else p.rfind(" ", 0, MAX_CARACTERES)
            salida.append(p[: corte + 1].strip())
            p = p[corte + 1 :].strip()
        salida.append(p)
    return salida


def segmentos_guion(guion: dict) -> list[tuple[str, str]]:
    segs = [("gancho", guion["gancho"]["voz"])]
    segs += [(f"cuerpo[{i}]", s["voz"]) for i, s in enumerate(guion["cuerpo"])]
    segs.append(("cierre", guion["cierre"]["voz"]))
    return segs


def cargar_modelo():
    import torch  # noqa: F401  (import tardío: solo este paso carga PyTorch)
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS

    ckpt = config.env("TTS_CHECKPOINT_DIR")
    # El dispositivo va como texto ("mps"/"cpu"): con torch.device falla al deserializar checkpoints CUDA.
    dispositivo = config.TTS_DEVICE
    if ckpt:
        return ChatterboxMultilingualTTS.from_local(Path(ckpt).expanduser(), dispositivo)
    return ChatterboxMultilingualTTS.from_pretrained(dispositivo)


def recortar_silencio(audio: np.ndarray, sr: int, umbral: float = 0.01, max_pausa_s: float = 0.35) -> np.ndarray:
    """Quita el silencio de los bordes y acorta las pausas internas largas que a veces genera Chatterbox."""
    idx = np.where(np.abs(audio) > umbral)[0]
    if len(idx) == 0:
        return audio
    margen = int(0.04 * sr)
    audio = audio[max(0, idx[0] - margen) : min(len(audio), idx[-1] + margen)]
    ventana = int(0.02 * sr)
    n = len(audio) // ventana
    if n == 0:
        return audio
    activo = np.abs(audio[: n * ventana]).reshape(n, ventana).max(axis=1) > umbral
    max_ventanas = int(max_pausa_s * sr / ventana)
    partes, i = [], 0
    while i < n:
        j = i
        while j < n and activo[j] == activo[i]:
            j += 1
        bloque = audio[i * ventana : j * ventana]
        if not activo[i] and (j - i) > max_ventanas:
            bloque = bloque[: max_ventanas * ventana]
        partes.append(bloque)
        i = j
    partes.append(audio[n * ventana :])
    return np.concatenate(partes)


def generar(modelo, texto: str, muestra: Path | None) -> np.ndarray:
    kwargs = {"language_id": "es", "exaggeration": 0.5, "cfg_weight": 0.5}
    if muestra:
        kwargs["audio_prompt_path"] = str(muestra)
    wav = modelo.generate(texto, **kwargs)
    return recortar_silencio(wav.squeeze().detach().cpu().numpy().astype(np.float32), modelo.sr)


def escribir_wav(ruta: Path, audio: np.ndarray, sr: int, normalizar: bool = True) -> None:
    if normalizar:
        pico = float(np.max(np.abs(audio))) or 1.0
        audio = audio * (PICO_OBJETIVO / pico)
    pcm = (np.clip(audio, -1, 1) * 32767).astype(np.int16)
    with wave.open(str(ruta), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())


def resolver_muestra(ruta: str | None, permitir_defecto: bool) -> Path | None:
    muestra = Path(ruta) if ruta else config.TTS_MUESTRA
    if muestra.exists():
        return muestra
    if permitir_defecto:
        print(f"⚠ No existe la muestra {muestra}; se usa la voz por defecto del modelo (solo pruebas).", file=sys.stderr)
        return None
    sys.exit(f"Falta la muestra de voz {muestra}. Graba 1–3 min de voz limpia en voz/muestras/ (ver README).")


def leer_wav(ruta: Path) -> tuple[np.ndarray, int]:
    with wave.open(str(ruta), "rb") as w:
        sr = w.getframerate()
        datos = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
    return datos.astype(np.float32) / 32767, sr


def nombre_parte(segmento: str) -> str:
    return segmento.replace("[", "_").replace("]", "") + ".wav"


def sintetizar_reel(carpeta: Path, muestra: Path | None, rehacer: list[str] | None = None, semilla: int | None = None) -> dict:
    """Genera una parte de audio por segmento en voz_partes/ y las ensambla en voz.wav.

    Con `rehacer`, solo regenera esos segmentos (los demás se reutilizan): así se corrigen
    alucinaciones de Chatterbox sin rehacer todo el audio.
    """
    import torch

    guion = json.loads((carpeta / "guion.json").read_text())
    segs = segmentos_guion(guion)
    partes_dir = carpeta / "voz_partes"
    partes_dir.mkdir(exist_ok=True)
    pendientes = [n for n, _ in segs if rehacer is None or n in rehacer or not (partes_dir / nombre_parte(n)).exists()]

    t0 = time.time()
    sr = None
    if pendientes:
        if semilla is not None:
            torch.manual_seed(semilla)
        modelo = cargar_modelo()
        sr = modelo.sr
        for nombre, texto in segs:
            if nombre not in pendientes:
                continue
            trozos = []
            for j, f in enumerate(frases(texto)):
                if j > 0:
                    trozos.append(np.zeros(int(PAUSA_FRASE_S * sr), dtype=np.float32))
                trozos.append(generar(modelo, f, muestra))
            escribir_wav(partes_dir / nombre_parte(nombre), np.clip(np.concatenate(trozos), -1, 1), sr, normalizar=False)
        del modelo

    # Ensamblado: partes en orden, con pausa entre segmentos
    audio_total: list[np.ndarray] = []
    segmentos = []
    cursor = 0
    for i, (nombre, texto) in enumerate(segs):
        a, sr = leer_wav(partes_dir / nombre_parte(nombre))
        if i > 0:
            audio_total.append(np.zeros(int(PAUSA_SEGMENTO_S * sr), dtype=np.float32))
            cursor += int(PAUSA_SEGMENTO_S * sr)
        segmentos.append({"segmento": nombre, "texto": texto, "inicio": round(cursor / sr, 3), "fin": round((cursor + len(a)) / sr, 3)})
        audio_total.append(a)
        cursor += len(a)
    audio = np.concatenate(audio_total)
    escribir_wav(carpeta / "voz.wav", audio, sr)
    previo = json.loads((carpeta / "voz_segmentos.json").read_text()) if (carpeta / "voz_segmentos.json").exists() else {}
    info = {
        "sr": sr,
        "duracion_s": round(len(audio) / sr, 3),
        "segundos_proceso": round(time.time() - t0, 1) + (previo.get("segundos_proceso", 0) if rehacer else 0),
        "dispositivo": config.TTS_DEVICE,
        "muestra": str(muestra) if muestra else None,
        "regenerados": (previo.get("regenerados", []) + pendientes) if rehacer else [],
        "segmentos": segmentos,
    }
    (carpeta / "voz_segmentos.json").write_text(json.dumps(info, ensure_ascii=False, indent=2))
    return info


def main() -> None:
    p = argparse.ArgumentParser(prog="voz.tts")
    p.add_argument("carpeta", nargs="?")
    p.add_argument("--texto")
    p.add_argument("--salida", default="logs/prueba_voz.wav")
    p.add_argument("--muestra")
    p.add_argument("--permitir-voz-defecto", action="store_true")
    p.add_argument("--rehacer", help="segmentos a regenerar, separados por coma")
    p.add_argument("--semilla", type=int)
    a = p.parse_args()
    muestra = resolver_muestra(a.muestra, a.permitir_voz_defecto)

    if a.texto:
        modelo = cargar_modelo()
        t0 = time.time()
        partes = []
        for i, f in enumerate(frases(a.texto)):
            if i:
                partes.append(np.zeros(int(PAUSA_FRASE_S * modelo.sr), dtype=np.float32))
            partes.append(generar(modelo, f, muestra))
        audio = np.concatenate(partes)
        escribir_wav(Path(a.salida), audio, modelo.sr)
        dur = len(audio) / modelo.sr
        seg = time.time() - t0
        print(json.dumps({"salida": a.salida, "duracion_s": round(dur, 2), "segundos_proceso": round(seg, 1),
                          "factor_tiempo_real": round(seg / dur, 2), "dispositivo": config.TTS_DEVICE}))
    elif a.carpeta:
        rehacer = [x.strip() for x in a.rehacer.split(",")] if a.rehacer else None
        info = sintetizar_reel(Path(a.carpeta), muestra, rehacer, a.semilla)
        print(json.dumps({k: v for k, v in info.items() if k != "segmentos"}))
    else:
        p.error("Indica la carpeta del reel o --texto")


if __name__ == "__main__":
    main()

"""Ejecuta los pasos del editor en secuencia: voz → subtítulos → stock → música → props → render.

Uso: python -m core.producir <id> [--desde paso] [--hasta paso] [--permitir-voz-defecto]
Pasos: voz, subtitulos, stock, musica, props, render

Los pasos pesados (voz, subtítulos, render) corren en subprocesos separados y nunca en paralelo:
así el modelo de voz sale de memoria antes del render (regla de 16 GB).
Si un paso falla, el reel queda en estado `error` y se avisa por Telegram.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

from core import config, reel
from core.config import RAIZ, REMOTION, SALIDA
from core.db import ahora, conexion

PASOS = ["voz", "subtitulos", "stock", "musica", "props", "render"]
PY = sys.executable
FPS = 30
COLA_FINAL_S = 0.9       # el cierre/CTA queda en pantalla un momento después de la última palabra
GANCHO_MIN_S = 3.0
VOL_DUCK = 0.06
MARGEN_VOZ_DB = 12.0
LIMITE_PICO = 0.85        # ≈ −1,4 dBFS antes del AAC, para cumplir el pico máximo de −1 dBFS
REINTENTOS_VOZ = 2        # regeneraciones de segmentos cuya voz no coincide con el guion

ESTILO_DEFECTO = {
    "color_primario": "#FFD60A",
    "color_secundario": "#0A84FF",
    "color_fondo": "#111111",
    "color_texto": "#FFFFFF",
    "tipografia_titulos": "Avenir Next, Helvetica Neue, Arial, sans-serif",
    "tipografia_texto": "Avenir Next, Helvetica Neue, Arial, sans-serif",
    "usuario": "",
}


def correr(cmd: list[str], paso: str, log: Path) -> str:
    with open(log, "a") as fh:
        fh.write(f"\n[{ahora()}] {paso}: {' '.join(cmd)}\n")
    r = subprocess.run(cmd, cwd=RAIZ, capture_output=True, text=True, env={**os.environ})
    with open(log, "a") as fh:
        fh.write(r.stdout[-5000:] + r.stderr[-5000:])
    if r.returncode != 0:
        detalle = (r.stderr.strip() or r.stdout.strip() or f"código {r.returncode}").splitlines()
        raise RuntimeError(detalle[-1] if detalle else f"falló {paso}")
    return r.stdout


def leer_estilo(cuenta: str) -> dict:
    """Lee el bloque ```json estilo``` de marca.md (colores, tipografías, usuario)."""
    p = config.marca_path(cuenta)
    estilo = dict(ESTILO_DEFECTO)
    if p.exists():
        m = re.search(r"```json\s+estilo\s*\n(.*?)```", p.read_text(), re.S)
        if m:
            estilo.update(json.loads(m.group(1)))
    return estilo


def volumen_medio_db(ruta: Path) -> float:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(ruta), "-af", "volumedetect", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.search(r"mean_volume:\s*(-?[\d.]+) dB", r.stderr)
    return float(m.group(1)) if m else -20.0


def enlazar(origen: Path, destino: Path) -> None:
    destino.parent.mkdir(parents=True, exist_ok=True)
    if destino.exists():
        destino.unlink()
    try:
        os.link(origen, destino)  # mismo disco: no duplica espacio
    except OSError:
        shutil.copy2(origen, destino)


def tiempos_escenas(escenas: list[dict], segs: list[dict], palabras: list[dict], dur_voz: float) -> list[tuple[float, float]]:
    """Inicio y fin de cada escena a partir de palabras.json (agrupadas por segmento de voz)."""
    from subtitulos.whisper import palabras_por_segmento

    por_seg = palabras_por_segmento(palabras, segs)

    def inicio_seg(nombre: str) -> float:
        ws = por_seg.get(nombre) or []
        if ws:
            return max(0.0, ws[0]["inicio"] - 0.08)
        s = next((s for s in segs if s["segmento"] == nombre), None)
        return s["inicio"] if s else 0.0

    # Agrupa escenas consecutivas del mismo segmento y reparte su tiempo
    grupos: list[tuple[str, list[int]]] = []
    for i, e in enumerate(escenas):
        if grupos and grupos[-1][0] == e["segmento"]:
            grupos[-1][1].append(i)
        else:
            grupos.append((e["segmento"], [i]))
    total = dur_voz + COLA_FINAL_S
    inicios = [0.0] + [inicio_seg(g[0]) for g in grupos[1:]]
    if len(inicios) > 1 and inicios[1] < GANCHO_MIN_S:
        inicios[1] = min(GANCHO_MIN_S, (inicios[2] if len(inicios) > 2 else total) - 0.5)
    fines = inicios[1:] + [total]

    resultado: list[tuple[float, float]] = [(0.0, 0.0)] * len(escenas)
    for (nombre, idxs), a, b in zip(grupos, inicios, fines):
        paso = (b - a) / len(idxs)
        for k, i in enumerate(idxs):
            resultado[i] = (round(a + k * paso, 3), round(a + (k + 1) * paso, 3))
    return resultado


def construir_props(carpeta: Path) -> dict:
    meta = reel.leer_meta(carpeta.name)
    guion = json.loads((carpeta / "guion.json").read_text())
    escenas = json.loads((carpeta / "escenas.json").read_text())
    vs = json.loads((carpeta / "voz_segmentos.json").read_text())
    palabras = json.loads((carpeta / "palabras.json").read_text())
    stock = {s["segmento"]: s for s in json.loads((carpeta / "stock.json").read_text())} if (carpeta / "stock.json").exists() else {}
    estilo = leer_estilo(meta["cuenta"])
    recursos = carpeta / "recursos"
    if recursos.exists():
        shutil.rmtree(recursos)

    tiempos = tiempos_escenas(escenas["escenas"], vs["segmentos"], palabras, vs["duracion_s"])
    lista_props = []
    for i, (e, (ini, fin)) in enumerate(zip(escenas["escenas"], tiempos)):
        f = e["fondo"]
        fondo: dict = {"tipo": "color", "valor": estilo["color_fondo"]}
        if f["tipo"] == "color":
            fondo = {"tipo": "color", "valor": f["consulta_o_ruta"] if f["consulta_o_ruta"].startswith("#") else estilo["color_fondo"]}
        elif f["tipo"] == "stock" and e["segmento"] in stock:
            nombre = f"recursos/fondo_{i}.mp4"
            enlazar(Path(stock[e["segmento"]]["ruta"]), carpeta / nombre)
            fondo = {"tipo": "video", "src": nombre}
        elif f["tipo"] == "animacion":
            from animaciones.catalogo import resolver

            fondo = resolver(f["consulta_o_ruta"])
        elif f["tipo"] == "clip_propio":
            origen = Path(f["consulta_o_ruta"]).expanduser()
            origen = origen if origen.is_absolute() else RAIZ / origen
            if not origen.exists():
                raise RuntimeError(f"No existe el clip propio {origen}")
            nombre = f"recursos/fondo_{i}{origen.suffix.lower()}"
            enlazar(origen, carpeta / nombre)
            fondo = {"tipo": "video", "src": nombre}
        seg = e["segmento"]
        indice = int(seg[7:-1]) if seg.startswith("cuerpo[") else None
        lista_props.append({"segmento": seg, "indice": indice, "inicio": ini, "fin": fin,
                            "texto": e["texto_pantalla"], "estilo": e.get("estilo", ""), "fondo": fondo})

    duracion = lista_props[-1]["fin"]
    musica = None
    m = escenas["musica"]
    if m["requiere_ambientacion"] and m.get("pista_id"):
        from musica.elegir import cargar as cargar_catalogo

        pista = next(p for p in cargar_catalogo() if p["id"] == m["pista_id"])
        origen = config.MUSICA / pista["archivo"]
        nombre = f"recursos/musica{origen.suffix.lower()}"
        enlazar(origen, carpeta / nombre)
        # Ajusta el ducking para que la voz quede al menos 12 dB por encima de la música
        voz_db, pista_db = volumen_medio_db(carpeta / "voz.wav"), volumen_medio_db(origen)
        duck_max = 10 ** ((voz_db - pista_db - MARGEN_VOZ_DB - 1.0) / 20)
        musica = {"src": nombre, "volumen": float(m.get("volumen", 0.15)), "volumenDuck": round(min(VOL_DUCK, duck_max), 4),
                  "fadeIn": 0.5, "fadeOut": 1.0, "pistaId": pista["id"],
                  "margenDb": round(voz_db - (pista_db + 20 * math.log10(min(VOL_DUCK, duck_max))), 1)}

    props = {
        "id": meta["id"], "version": meta["version"], "plantilla": escenas["plantilla"], "fps": FPS,
        "ancho": 1080, "alto": 1920, "duracionFrames": math.ceil(duracion * FPS), "duracionS": round(duracion, 3),
        "voz": "voz.wav", "palabras": palabras, "escenas": lista_props, "musica": musica, "estilo": estilo,
        "cta": guion["cierre"]["cta"],
        # Zona segura de Instagram: arriba ~250 px y abajo ~420 px los tapa la interfaz
        "zonaSegura": {"arriba": 260, "abajo": 440, "lados": 70},
    }
    (carpeta / "props.json").write_text(json.dumps(props, ensure_ascii=False, indent=1))
    return props


def render(carpeta: Path, log: Path) -> Path:
    meta = reel.leer_meta(carpeta.name)
    final = carpeta / meta["video"]
    crudo = carpeta / f".render_{meta['version']}.mp4"
    cli = REMOTION / "node_modules" / ".bin" / "remotion"
    correr([str(cli), "render", str(REMOTION / "src" / "index.ts"), "Reel", str(crudo),
            f"--props={carpeta / 'props.json'}", f"--public-dir={carpeta}",
            f"--concurrency={config.RENDER_CONCURRENCIA}", "--codec=h264", "--audio-codec=aac",
            "--pixel-format=yuv420p", "--log=error"], "render", log)
    # Limitador de picos: garantiza el máximo de −1 dBFS sin tocar el video
    correr(["ffmpeg", "-y", "-loglevel", "error", "-i", str(crudo), "-c:v", "copy",
            "-af", f"alimiter=limit={LIMITE_PICO}:level=false,aresample=48000", "-c:a", "aac", "-b:a", "192k",
            "-movflags", "+faststart", str(final)], "audio", log)
    crudo.unlink(missing_ok=True)
    return final


VELOCIDAD = config.DATA / "velocidad_voz.json"
VELOCIDAD_DEFECTO = 2.2  # palabras por segundo, incluyendo pausas, mientras no haya mediciones
MEDICIONES = 10


def registrar_velocidad(carpeta: Path) -> float:
    """Guarda la velocidad real de la voz (palabras del guion / duración del audio) para que el guionista calibre."""
    from subtitulos.whisper import texto_guion

    vs = json.loads((carpeta / "voz_segmentos.json").read_text())
    palabras = len((texto_guion(carpeta) or "").split())
    duracion_natural = vs["duracion_s"] * vs.get("ritmo", 1.0)  # sin el ajuste de ritmo
    velocidad = round(palabras / duracion_natural, 2)
    datos = json.loads(VELOCIDAD.read_text()) if VELOCIDAD.exists() else {"mediciones": []}
    previas = [m for m in datos["mediciones"] if m["reel"] != carpeta.name]  # una medición por reel (la última)
    datos["mediciones"] = (previas + [{"reel": carpeta.name, "palabras_por_s": velocidad,
                                                   "muestra": vs.get("muestra"), "en": ahora()}])[-MEDICIONES:]
    # Solo cuentan las mediciones con la misma muestra de voz (la velocidad cambia con la voz de referencia)
    misma = [m["palabras_por_s"] for m in datos["mediciones"] if m.get("muestra") == vs.get("muestra")]
    datos["promedio"] = round(sum(misma) / len(misma), 2)
    datos["muestra"] = vs.get("muestra")
    VELOCIDAD.write_text(json.dumps(datos, ensure_ascii=False, indent=2))
    return velocidad


RITMO_LIBRE = 0.05        # dentro de ±5 % del objetivo la voz se deja tal cual
RITMO_MAX = 0.10          # ajuste máximo de velocidad (imperceptible con atempo, que conserva el tono)


def ajustar_ritmo(carpeta: Path, log: Path) -> float:
    """Acelera o frena la voz (sin cambiar el tono) para cuadrar la duración objetivo del guion. Devuelve el factor."""
    guion = json.loads((carpeta / "guion.json").read_text())
    vs_path = carpeta / "voz_segmentos.json"
    vs = json.loads(vs_path.read_text())
    objetivo_voz = guion["duracion_objetivo_s"] - COLA_FINAL_S
    factor = vs["duracion_s"] / objetivo_voz
    if abs(factor - 1) <= RITMO_LIBRE:
        return 1.0
    factor = round(min(1 + RITMO_MAX, max(1 - RITMO_MAX, factor)), 3)
    wav = carpeta / "voz.wav"
    tmp = carpeta / "voz_ritmo.wav"
    correr(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-af", f"atempo={factor}", str(tmp)], "ritmo", log)
    tmp.replace(wav)
    for s in vs["segmentos"]:
        s["inicio"], s["fin"] = round(s["inicio"] / factor, 3), round(s["fin"] / factor, 3)
    vs["duracion_s"] = round(vs["duracion_s"] / factor, 3)
    vs["ritmo"] = factor
    vs_path.write_text(json.dumps(vs, ensure_ascii=False, indent=2))
    return factor


def verificar_voz(carpeta: Path, log: Path, voz_defecto: bool) -> None:
    """Chatterbox a veces inventa frases o repite: regenera los segmentos cuya transcripción no coincide con el guion."""
    from subtitulos.whisper import comparar_con_guion

    for intento in range(1, REINTENTOS_VOZ + 1):
        malos = comparar_con_guion(carpeta)
        if not malos:
            return
        print(f"  ↻ voz distinta al guion en {', '.join(malos)}; regenerando (intento {intento})", flush=True)
        cmd = [PY, "-m", "voz.tts", str(carpeta), "--rehacer", ",".join(malos), "--semilla", str(intento * 101)]
        correr(cmd + (["--permitir-voz-defecto"] if voz_defecto else []), "voz", log)
        correr([PY, "-m", "subtitulos.whisper", str(carpeta)], "subtitulos", log)
    malos = comparar_con_guion(carpeta)
    if malos:
        # No se detiene: el revisor lo marcará como fallo y decidirá con el resto de criterios
        print(f"  ⚠ la voz sigue sin coincidir con el guion en {', '.join(malos)}", flush=True)


def producir(reel_id: str, desde: str = "voz", hasta: str = "render", voz_defecto: bool = False) -> None:
    carpeta = SALIDA / reel_id
    log = config.LOGS / f"{reel_id}.log"
    config.LOGS.mkdir(exist_ok=True)
    pasos = PASOS[PASOS.index(desde) : PASOS.index(hasta) + 1]
    tiempos = {}
    for paso in pasos:
        t0 = time.time()
        print(f"▶ {paso}…", flush=True)
        try:
            if paso == "voz":
                cmd = [PY, "-m", "voz.tts", str(carpeta)] + (["--permitir-voz-defecto"] if voz_defecto else [])
                correr(cmd, paso, log)
            elif paso == "subtitulos":
                correr([PY, "-m", "subtitulos.whisper", str(carpeta)], paso, log)
                verificar_voz(carpeta, log, voz_defecto)
                # La calibración usa la velocidad natural (antes de ajustar el ritmo)
                print(f"  · velocidad de la voz: {registrar_velocidad(carpeta)} palabras/s", flush=True)
                factor = ajustar_ritmo(carpeta, log)
                if factor != 1.0:
                    print(f"  · ritmo ajustado ×{factor} para cuadrar la duración objetivo", flush=True)
                    correr([PY, "-m", "subtitulos.whisper", str(carpeta)], paso, log)
            elif paso == "stock":
                escenas = json.loads((carpeta / "escenas.json").read_text())
                if any(e["fondo"]["tipo"] == "stock" for e in escenas["escenas"]):
                    correr([PY, "-m", "stock.descargar", str(carpeta)], paso, log)
                else:
                    (carpeta / "stock.json").write_text("[]")
            elif paso == "musica":
                correr([PY, "-m", "musica.elegir", str(carpeta)], paso, log)
            elif paso == "props":
                construir_props(carpeta)
            elif paso == "render":
                print(f"  → {render(carpeta, log).relative_to(RAIZ)}")
        except Exception as e:  # noqa: BLE001
            from notificar.telegram import avisar_seguro, error

            try:
                reel.cambiar_estado(reel_id, "error", motivo=f"{paso}: {e}")
            except Exception:  # noqa: BLE001
                pass
            avisar_seguro(error, paso, str(e), reel_id)
            sys.exit(f"✗ Falló el paso «{paso}»: {e}\n  Detalle en logs/{reel_id}.log")
        tiempos[paso] = round(time.time() - t0, 1)
        print(f"  ✓ {paso} ({tiempos[paso]} s)", flush=True)
    meta = reel.leer_meta(reel_id)
    meta.setdefault("tiempos", {})[f"v{meta['version']}"] = tiempos
    reel.guardar_meta(meta)
    if "render" in pasos:
        reel.registrar(reel_id)
        with conexion() as con:
            con.execute("UPDATE videos SET duracion_s=? WHERE id=?",
                        (json.loads((carpeta / "props.json").read_text())["duracionS"], reel_id))


def main() -> None:
    p = argparse.ArgumentParser(prog="core.producir")
    p.add_argument("id")
    p.add_argument("--desde", choices=PASOS, default="voz")
    p.add_argument("--hasta", choices=PASOS, default="render")
    p.add_argument("--permitir-voz-defecto", action="store_true")
    a = p.parse_args()
    producir(a.id, a.desde, a.hasta, a.permitir_voz_defecto)


if __name__ == "__main__":
    main()

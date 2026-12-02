# Reels Studio

Genera reels de Instagram de principio a fin en el Mac (M5, 16 GB) con Claude Code: idea, guion, voz clonada, subtítulos, render, revisión técnica, entrega por Telegram, métricas y aprendizaje continuo. Sebastian solo aprueba, pide cambios y sube el video desde la app como **Reel de prueba**.

Contrato: `../contrato-reels-studio-claude-code.md` (v1.4, variante solo Claude Code).

## Instalación

Requisitos: macOS con Homebrew, Python 3.11+, Node.js 20+, ffmpeg y Claude Code reciente (`claude --version`).

```bash
cd reels-studio
python3.11 -m venv .venv
.venv/bin/pip install -r requirements.txt     # chatterbox-tts, mlx-whisper, torch (MPS)
(cd remotion && npm install)
cp .env.example .env                           # y completa los valores (ver abajo)
.venv/bin/python -m core.db init
```

La primera ejecución de voz y subtítulos descarga los modelos de Hugging Face (`ResembleAI/chatterbox`, `mlx-community/whisper-large-v3-turbo`) a `~/.cache/huggingface`. Deja al menos 60 GB libres en disco.

## Pasos pendientes de Sebastian

Los pasos 1 a 5 de la configuración de Meta ya están hechos (sección 8 del contrato).

1. **Token de Instagram.** En la app *Reels Studio Metricas* → Casos de uso → Instagram → *API setup with Unified login* → configuración «Metricas solo lectura» → **Generar token** (el clic lo haces tú: abre una ventana emergente). Pégalo en `.env` como `PRINCIPAL_IG_ACCESS_TOKEN` y deja `PRINCIPAL_IG_TOKEN_EXPIRA` vacío. Copia el App Secret (Configuración → Básica) en `IG_APP_SECRET`.
2. **Probar el token:**
   ```bash
   .venv/bin/python -m metricas.metricas cuenta     # debe mostrar "username": "soyvillada_js"
   ```
   (equivale al `curl` de la sección 8 del contrato, sin dejar el token en el historial de la terminal).
3. **Telegram.** Crea el bot con @BotFather → `TELEGRAM_BOT_TOKEN`. Escríbele cualquier mensaje y abre `https://api.telegram.org/bot<TOKEN>/getUpdates` para ver tu `chat.id` → `TELEGRAM_CHAT_ID`. Prueba: `.venv/bin/python -m notificar.telegram prueba`.
4. **Clips de stock (Pixabay).** Crea una cuenta gratuita en pixabay.com, inicia sesión y abre pixabay.com/api/docs: tu clave aparece en la sección *Parameters* (`key`). Pégala en `.env` como `PIXABAY_API_KEY`. Prueba: `.venv/bin/python -m stock.pixabay --buscar "city night"`.
   *Pexels* sigue soportado (`PEXELS_API_KEY`), pero pausó la emisión de claves nuevas en 2026. `STOCK_FUENTE` fuerza una de las dos; vacío = la primera con clave.
5. **Voz.** Graba entre 1 y 3 minutos de voz limpia (lugar silencioso, sin música, a ritmo natural, en el tono de tus reels) y guárdala como `voz/muestras/referencia.wav` (WAV mono, 24 kHz o más). Prueba del hito 2:
   ```bash
   .venv/bin/python -m voz.tts --texto "Texto de unos treinta segundos…" --salida logs/prueba_voz.wav
   ```
   Imprime el tiempo de proceso. Escúchala y apruébala al oído.
   *Opcional:* si consigues un checkpoint de Chatterbox afinado para español latinoamericano, pon su carpeta en `TTS_CHECKPOINT_DIR` (con los mismos archivos que el modelo oficial: `ve.pt`, `t3_mtl23ls_v2.safetensors`, `s3gen.pt`, `grapheme_mtl_merged_expanded_v1.json`).
6. **Marca.** Completa `data/marca.md` (nicho, público, tono, temas, referencias) y el bloque `json estilo` con tus colores y tipografías.
7. **Música.** Descarga 20–30 pistas (4–6 por ambiente: energico, tranquilo, inspirador, tension, divertido) de Pixabay Music o de YouTube Audio Library en `musica/pistas/` y ejecuta:
   ```bash
   .venv/bin/python -m musica.elegir --catalogar    # agrega las pistas con licencia PENDIENTE
   ```
   Luego pídele a Claude Code que complete `musica/catalogo.json` (título, autor, fuente, URL, licencia, ambiente) y confirma la licencia de cada fuente. Valida con `--validar`.
8. **Sync diario.** Con el token listo: `programar/instalar.sh` (agente de launchd a las 9:00; si el Mac está dormido, corre al despertar). Prueba inmediata: `launchctl kickstart -k gui/$(id -u)/com.reelsstudio.sync && tail logs/sync.log`.
9. **Disponibilidad.** Ajustes del Sistema → Batería/Energía: evita el reposo automático con la pantalla apagada mientras trabajas desde el celular, o envuelve la sesión con `caffeinate -dimsu`.

## Uso diario

```bash
cd reels-studio
caffeinate -dimsu claude --remote-control reels-studio
```
Activa las notificaciones push en `/config`. Desde la app de Claude en el celular:

| Comando | Qué hace |
|---|---|
| `/nuevo-reel "tema"` | Pipeline completo. Sin tema: 3 ideas y espera tu elección |
| `/cambios "instrucción"` | Nueva versión del reel activo (solo re-ejecuta lo afectado) y reenvío por Telegram |
| `/aprobar` | Pregunta si agregarás audio desde la app, marca `aprobado` y envía el MP4 final + copy |
| `/rechazar "motivo"` | Marca `rechazado`; el motivo alimenta al analista |
| `/sondeo` | Sync de métricas + analista + resumen por Telegram |
| `/estado` | Reels por estado |

Todos aceptan `--cuenta <slug>`. Puedes adjuntar clips grabados con el celular: el director los usa como `clip_propio` (guárdalos en `clips/`).

Al subir: **Reel de prueba** y **etiqueta de IA** activada (la voz es clonada).

## Animaciones (fondos ilustrados)

Además de color, stock y clips propios, cada escena puede tener un fondo `animacion` hecho por Remotion, sin internet ni claves. Catálogo en `animaciones/catalogo.json`:

- **14 escenas dibujadas con código** (tema espacio): cielo-estrellado, nebulosa, galaxia, sistema-solar, planeta-tierra, planeta-marte, planeta-jupiter, planeta-saturno, luna, sol, agujero-negro, cohete, astronauta, asteroides. Código en `remotion/src/animaciones/escenas/`.
- **Íconos que se dibujan solos:** cualquiera de los 2.351 íconos de Lucide (licencia ISC). `icono:telescope` o `icono:telescope@nebulosa`. Busca con `python -m animaciones.catalogo --iconos rocket`.
- **Lottie:** animaciones de ilustradores. Descárgalas en formato **Lottie JSON** (por ejemplo de lottiefiles.com, revisando la licencia de cada una) en `animaciones/lottie/` y ejecuta `python -m animaciones.catalogo --catalogar`; luego completa autor, fuente y licencia en el catálogo (o pídeselo a Claude Code) y valida con `--validar`. Incluye 2 de prueba hechas para el proyecto.

Vista rápida del catálogo: `python -m animaciones.catalogo --listar`. Para un nicho nuevo, pídele a Claude Code escenas nuevas en `remotion/src/animaciones/escenas/` y regístralas en `index.tsx` y en el catálogo.

## Varias cuentas

1. Haz la cuenta profesional, invítala como evaluadora de Instagram en la app y acepta la invitación.
2. Genera su token con «Metricas solo lectura».
3. En `.env`: agrega su slug a `CUENTAS` (p. ej. `principal,segunda`) y su bloque `SEGUNDA_IG_USER_ID`, `SEGUNDA_IG_ACCESS_TOKEN`, `SEGUNDA_IG_TOKEN_EXPIRA`.
4. Con más de una cuenta, la marca y los aprendizajes viven en `data/cuentas/<slug>/`. Mueve los de `data/` a `data/cuentas/principal/`.

## Estructura

```
core/        config, db (SQLite + migraciones), esquemas, reel (estados/versiones), producir (pipeline), revisar (criterios técnicos)
voz/         tts.py (Chatterbox, una parte por segmento en voz_partes/), muestras/
subtitulos/  whisper.py (mlx-whisper, tiempos por palabra + verificación contra el guion)
stock/       descargar.py (elige la fuente), pixabay.py, pexels.py (clips con caché en stock/cache/)
musica/      elegir.py, catalogo.json, pistas/
remotion/    composición Reel + plantillas lista, tip, dato, historia + animaciones (escenas, íconos, Lottie)
animaciones/ catalogo.json, catalogo.py, iconos.txt, lottie/
metricas/    metricas.py (sync + informe), emparejar.py, tokens.py
notificar/   telegram.py
programar/   agente de launchd + instalar.sh + sync.sh
tests/       probar_revisor.py (hito 6), probar_metricas.py (hito 8 simulado)
data/        reels.db, marca.md, aprendizajes.md
salida/      una carpeta por reel
```

## Cómo se valida cada hito

| # | Cómo |
|---|---|
| 1 | `python -m core.db init` y `/estado` |
| 2 | `python -m voz.tts --texto "…"` con tu muestra; imprime el tiempo real |
| 3 | `python -m core.revisar <id>` mide el desfase de subtítulos re-transcribiendo el audio final |
| 4 | `cd remotion && npm run studio` (props de ejemplo) o un `/nuevo-reel` por plantilla |
| 4b | `python -m musica.elegir --validar` (≥ 20 pistas válidas); el revisor mide el margen voz/música |
| 5–7 | `/nuevo-reel "tema"`, luego `/cambios "…"` |
| 6 | `python -m tests.probar_revisor <id>` |
| 8 | `python -m tests.probar_metricas <id>` (simulado) y luego `/sondeo` con reels reales |
| 9 | `programar/instalar.sh` y `logs/sync.log` |
| 10 | `/sondeo` con ≥ 5 reels con lectura de 72 h |

## Decisiones de implementación

- **Pasos pesados en subprocesos separados** (`core/producir.py`): voz, Whisper y render nunca coinciden en memoria; el modelo de voz se libera antes del render.
- **Verificación de la voz:** Chatterbox a veces inventa o repite frases. Tras Whisper se compara cada segmento con el guion; los que no coinciden se regeneran con otra semilla (hasta 2 veces). El revisor también lo comprueba.
- **Tiempos de escena** calculados desde `palabras.json` agrupado por segmento; el gancho se sostiene al menos 3 s.
- **Ducking** en Remotion a partir de los tiempos de palabra (0,15 → 0,06), con el volumen ajustado para garantizar al menos 12 dB de margen. Fundido de entrada de 0,5 s y de salida de 1 s.
- **Pico de audio:** limitador final con ffmpeg (sin recodificar el video) para cumplir −1 dBFS.
- **Métricas:** si la API rechaza una métrica para Reels (p. ej. `follows`), se omite, se registra y el analista la reporta como limitación. Los nombres se validaron contra la API vigente; confirma con datos reales si los Reels de prueba devuelven métricas.

## Rendimiento medido en el M5

- Voz: ~97 s de proceso para 24,5 s de audio (≈ 4× tiempo real en MPS) → 30 s de voz ≈ 2 min (meta: < 3 min). Medido con la voz por defecto del modelo; repite la medición con tu muestra.
- Whisper (turbo): ~4 s para un reel de 22 s.
- Render: 10–22 s para un reel de 22 s con concurrencia 4.
- Velocidad de habla: ~1,9 palabras/s contando pausas (el guionista lo usa para cuadrar la duración).

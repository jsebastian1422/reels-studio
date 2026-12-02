---
description: Aplica cambios al reel activo, re-ejecuta solo los pasos afectados y lo reenvía por Telegram
argument-hint: "\"instrucción\" [--cuenta slug] [--id reel]"
---

Aplica este cambio al reel activo: $ARGUMENTS

1. Identifica el reel: `--id` si viene; si no, `.venv/bin/python -m core.reel activo --cuenta <slug>`. Si no hay reel activo, muestra `/estado` y pregunta cuál.
2. Abre la nueva versión: `.venv/bin/python -m core.reel cambio <id> "<instrucción>"` (archiva la versión anterior en `versiones/`, registra el cambio en la base y en `meta.json`, y fija el nuevo nombre `reel_vN.mp4`).
3. Clasifica el cambio y delega solo lo necesario:
   - Texto de voz, estructura, duración → `guionista` (y luego `director` si cambian segmentos) → producir desde `voz`.
   - Texto en pantalla, estilo, plantilla, colores → `director` → producir desde `props`.
   - Fondos o clips → `director` → producir desde `stock`.
   - Música (agregar, quitar, cambiar ambiente) → `director` → producir desde `musica`.
   - Solo copy o hashtags → `guionista` reescribe `copy.txt`; no se re-renderiza: copia el video anterior al nuevo nombre con `cp`.
   Comando de producción: `.venv/bin/python -m core.producir <id> --desde <paso>`.
4. `.venv/bin/python -m core.revisar <id>` (mismas reglas de reintento que `/nuevo-reel`).
5. `.venv/bin/python -m core.reel estado <id> en_revision` y `.venv/bin/python -m notificar.telegram revision <id>`.
6. Notificación push: "Reel <id> v<N> listo para revisar". Resume qué cambió y qué pasos se re-ejecutaron.

---
description: Lista los reels por estado (borrador, en revisión, aprobado, publicado, error…)
argument-hint: "[--cuenta slug]"
---

1. Ejecuta `.venv/bin/python -m core.reel listar $ARGUMENTS`.
2. Muestra el resultado tal cual, agrupado por estado, marcando el reel activo.
3. Si hay reels en `error`, muestra el último motivo de cada uno (`.venv/bin/python -m core.reel info <id>` → `estados`).
4. Si hay dudas de emparejamiento abiertas (`.venv/bin/python -m metricas.emparejar pendientes`), menciónalas.

---
description: Rechaza el reel activo y guarda el motivo como señal para el analista
argument-hint: "\"motivo\" [--cuenta slug] [--id reel]"
---

Rechaza el reel con este motivo: $ARGUMENTS

1. Identifica el reel (`--id` o `.venv/bin/python -m core.reel activo --cuenta <slug>`).
2. Si no viene motivo, pídelo en una línea: es la señal más valiosa para el analista.
3. `.venv/bin/python -m core.reel estado <id> rechazado --motivo "<motivo>"`
4. Agrega el motivo a la sección "Preferencias de Sebastian" del `aprendizajes.md` de la cuenta como hipótesis (o refuerza una existente, sumando el id como evidencia).
5. Confirma en una línea y ofrece `/nuevo-reel` con un ángulo que evite el motivo del rechazo.

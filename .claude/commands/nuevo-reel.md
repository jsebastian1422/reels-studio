---
description: Genera un reel de principio a fin (idea → guion → escenas → voz → subtítulos → render → revisión → Telegram)
argument-hint: "\"tema\" [--cuenta slug]"
---

Ejecuta el pipeline completo de Reels Studio para: $ARGUMENTS

Sigue estos pasos en orden. Usa `.venv/bin/python` para todos los scripts. Determina la cuenta (`--cuenta` o `CUENTA_DEFECTO` del `.env`).

1. **Idea.** Usa el subagente `estratega`.
   - Sin tema: presenta las 3 ideas y **espera** a que Sebastian elija (envía también una notificación push: "3 ideas listas, elige una"). No sigas hasta tener la elección.
   - Con tema: elige el ángulo recomendado por el estratega y continúa sin esperar.
2. **Carpeta.** `.venv/bin/python -m core.reel crear "<tema>" --cuenta <slug>` → imprime el `<id>`.
3. **Guion.** Subagente `guionista` con la idea elegida y el `<id>`. Debe dejar `guion.json` y `copy.txt` validados.
4. **Dirección.** Subagente `director` → `escenas.json` validado. Luego `.venv/bin/python -m core.reel registrar <id>`.
5. **Producción.** Subagente `editor` → `.venv/bin/python -m core.producir <id>`.
6. **Revisión.** Subagente `revisor` → `.venv/bin/python -m core.revisar <id>`.
   - Si falla: pasa los fallos al `director` (o al `guionista` si son de duración o copy), vuelve a producir desde el paso necesario y revisa otra vez. **Máximo 2 reintentos.** Si sigue fallando: `.venv/bin/python -m core.reel estado <id> error --motivo "<resumen>"`, `.venv/bin/python -m notificar.telegram error revision "<resumen>" --id <id>`, notificación push de error, y detente.
7. **Entrega.**
   - `.venv/bin/python -m core.reel estado <id> en_revision`
   - `.venv/bin/python -m notificar.telegram revision <id>` (MP4 + copy + id + versión)
   - Notificación push: "Reel <id> listo para revisar".
8. Resume en 4 líneas: id, duración, plantilla, si lleva música, y los comandos disponibles: `/aprobar`, `/cambios "…"`, `/rechazar "…"`.

Si cualquier paso falla, el reel queda en `error`, se avisa por Telegram (los scripts ya lo hacen) y se envía una notificación push de error.

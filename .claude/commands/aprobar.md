---
description: Aprueba el reel activo y envía por Telegram el MP4 final y el copy listos para subir
argument-hint: "[--cuenta slug] [--id reel]"
---

Aprueba el reel: $ARGUMENTS

1. Identifica el reel (`--id` o `.venv/bin/python -m core.reel activo --cuenta <slug>`). Debe estar en `en_revision`.
2. Pregunta a Sebastian: **"¿Le vas a agregar audio desde la app de Instagram al subirlo? (sí/no)"** y espera la respuesta.
   - Registra la respuesta: `.venv/bin/python -m core.reel audio-app <id> 1` (sí) o `0` (no).
   - Si dice que sí y el reel tiene música local (`escenas.json → musica.requiere_ambientacion: true`), adviértele que se mezclarán ambas y ofrece generar una versión sin música con `/cambios "quitar la música"` antes de aprobar.
3. `.venv/bin/python -m core.reel estado <id> aprobado`
4. `.venv/bin/python -m notificar.telegram aprobado <id>` (MP4 final + copy y hashtags en un mensaje aparte, listos para pegar).
5. Recuérdale en 3 líneas:
   - Subirlo desde la app como **Reel de prueba**.
   - Activar la **etiqueta de IA** (lleva voz clonada).
   - El sync de métricas lo detectará y lo pasará a `publicado` solo (por el copy); si hay duda, preguntará por Telegram.

---
description: Sincroniza métricas de Instagram, ejecuta el analista, actualiza aprendizajes.md y envía el resumen
argument-hint: "[--cuenta slug]"
---

Sondeo de métricas: $ARGUMENTS

1. Sync: `.venv/bin/python -m metricas.metricas sync` (o `--cuenta <slug>`). Verifica el token de cada cuenta, empareja reels publicados y guarda lecturas.
   - Cuenta `bloqueada` (token inválido, error 190): ya se avisó por Telegram con los pasos para regenerarlo. Repítelos a Sebastian y sigue con las demás cuentas.
2. Dudas de emparejamiento: `.venv/bin/python -m metricas.emparejar pendientes`. Si hay, muéstralas y pregunta. Con la respuesta usa `asignar <media_id> <id>` o `descartar <media_id>`.
3. Para cada cuenta con datos, usa el subagente `analista` (una cuenta por vez; nunca mezcles cuentas). Le pasas la cuenta; él lee `metricas.metricas informe --cuenta <slug>` y actualiza el `aprendizajes.md` de esa cuenta.
4. Envía por Telegram el resumen de cada cuenta: top 3, bottom 3 y 2–3 recomendaciones (`.venv/bin/python -m notificar.telegram texto "…"`).
5. Si hay menos de 5 reels con lectura de 72 h, dilo: los hallazgos son todavía hipótesis.
6. Resume aquí lo enviado y los aprendizajes nuevos.

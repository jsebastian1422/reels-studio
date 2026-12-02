# Reels Studio

Proyecto de Claude Code que genera reels de Instagram de principio a fin en el Mac de Sebastian (M5, 16 GB), mide su desempeño y aprende de él. Sebastian solo aprueba, pide cambios y sube el video final desde la app de Instagram como **Reel de prueba**. Contrato de referencia: `../contrato-reels-studio-claude-code.md` (v1.4).

## Convenciones
- Idioma de trabajo y de contenido: **español latinoamericano**.
- Cada reel vive en su carpeta `salida/AAAA-MM-DD_slug/` y en la tabla `videos` de `data/reels.db`. Ningún paso trabaja fuera de esa carpeta.
- Cada cambio pedido genera una nueva versión (`reel_v2.mp4`, …) y se registra en `meta.json` y en la tabla `cambios`. La versión anterior queda en `salida/<id>/versiones/vN/`.
- Los secretos solo se leen desde `.env`, y solo los lee el código. **Nunca** los leas, los escribas en código, logs ni mensajes.
- Antes de escribir un guion, el guionista y el director leen la marca y los aprendizajes de la cuenta.
- Si un paso falla, se notifica por Telegram con el error resumido y el reel queda en estado `error` (`core.producir` lo hace solo).
- Todo script se ejecuta con `.venv/bin/python -m <modulo>` desde la raíz.

## Cuentas
- Cuentas en `.env` → `CUENTAS`; por defecto `CUENTA_DEFECTO`. Todos los comandos aceptan `--cuenta <slug>`.
- Con una cuenta: `data/marca.md` y `data/aprendizajes.md`. Con varias: `data/cuentas/<slug>/marca.md` y `data/cuentas/<slug>/aprendizajes.md`.
- El analista nunca mezcla aprendizajes entre cuentas.

## Flujo
`/nuevo-reel` → estratega → guionista (`guion.json`, `copy.txt`) → director (`escenas.json`) → editor (`core.producir`: voz → subtítulos → stock → música → props → render) → revisor (`core.revisar`, máx. 2 reintentos) → Telegram + notificación push → Sebastian decide con `/aprobar`, `/cambios` o `/rechazar`.

Estados: `borrador` → `en_revision` → (`cambios` → `en_revision`)* → `aprobado` → `publicado` | `rechazado` | `error`. El paso a `publicado` lo hace `metricas/emparejar.py`.

## Herramientas del proyecto
| Tarea | Comando |
|---|---|
| Crear reel / estados / versiones | `python -m core.reel crear|registrar|estado|cambio|activo|audio-app|listar|info` |
| Validar JSON | `python -m core.esquemas salida/<id>` |
| Producir | `python -m core.producir <id> [--desde paso]` |
| Revisar | `python -m core.revisar <id>` |
| Telegram | `python -m notificar.telegram texto|revision|aprobado|error` |
| Stock | `python -m stock.descargar salida/<id>`, `python -m stock.pixabay --buscar "…"` |
| Animaciones | `python -m animaciones.catalogo --listar|--iconos <palabra>|--catalogar|--validar` |
| Música | `python -m musica.elegir --catalogar|--validar` |
| Métricas | `python -m metricas.metricas sync|informe|cuenta`, `python -m metricas.tokens`, `python -m metricas.emparejar pendientes|asignar|descartar` |

## Memoria (16 GB)
Los pasos pesados (voz, Whisper, render) corren en secuencia y en subprocesos separados: nunca lances dos a la vez. El render usa `RENDER_CONCURRENCIA=4`.

## Notificaciones
- **Push** (Remote Control): cuando un reel está listo para revisar, cuando se necesita una decisión de Sebastian y cuando hay un error.
- **Telegram**: solo archivos y avisos (ver `notificar/telegram.py`).

## Seguridad
- La app de Meta es de solo lectura (`instagram_basic`, `instagram_manage_insights`); el proyecto no publica ni borra.
- Las muestras de voz no salen de la máquina. No las leas ni las copies fuera de `voz/muestras/`.
- Todo reel con voz clonada es contenido con IA: recuerda a Sebastian activar la etiqueta de IA al subirlo.

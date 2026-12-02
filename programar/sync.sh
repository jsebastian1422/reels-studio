#!/bin/zsh
# Ejecutado por launchd: sync de métricas de todas las cuentas, con registro en logs/
RAIZ="${0:A:h:h}"
cd "$RAIZ" || exit 1
mkdir -p logs
echo "=== $(date '+%Y-%m-%d %H:%M:%S') sync programado ===" >> logs/sync.log
"$RAIZ/.venv/bin/python" -m metricas.metricas sync >> logs/sync.log 2>&1
codigo=$?
echo "=== fin (código $codigo) ===" >> logs/sync.log
exit $codigo

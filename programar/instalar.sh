#!/bin/zsh
# Instala (o reinstala) el agente de launchd del sync diario.
# Uso: programar/instalar.sh [--desinstalar]
set -e
RAIZ="${0:A:h:h}"
DESTINO="$HOME/Library/LaunchAgents/com.reelsstudio.sync.plist"
ETIQUETA="gui/$(id -u)/com.reelsstudio.sync"

launchctl bootout "$ETIQUETA" 2>/dev/null || true
if [[ "$1" == "--desinstalar" ]]; then
  rm -f "$DESTINO"
  echo "Agente desinstalado."
  exit 0
fi
mkdir -p "$HOME/Library/LaunchAgents" "$RAIZ/logs"
chmod +x "$RAIZ/programar/sync.sh"
sed "s|__RAIZ__|$RAIZ|g" "$RAIZ/programar/com.reelsstudio.sync.plist" > "$DESTINO"
plutil -lint "$DESTINO" >/dev/null
launchctl bootstrap "gui/$(id -u)" "$DESTINO"
echo "Agente instalado: sync diario a las 9:00 (se recupera al despertar el Mac)."
echo "Prueba inmediata: launchctl kickstart -k $ETIQUETA && tail -f $RAIZ/logs/sync.log"

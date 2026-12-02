"""Hito 8 (sin red): sync, emparejamiento, lecturas y token inválido (190) contra una Graph API simulada.

Uso: python -m tests.probar_metricas <id de un reel con copy.txt>
Usa una base de datos temporal; no toca data/reels.db. El reel se pasa por aprobado y luego se restaura su meta.json.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import threading
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

PUBLICADO = (datetime.now(timezone.utc) - timedelta(hours=80)).strftime("%Y-%m-%dT%H:%M:%S+0000")
ESTADO = {"caption": ""}


class GraphFalsa(BaseHTTPRequestHandler):
    def log_message(self, *a):  # silencio
        pass

    def responder(self, codigo: int, cuerpo: dict) -> None:
        datos = json.dumps(cuerpo).encode()
        self.send_response(codigo)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(datos)))
        self.end_headers()
        self.wfile.write(datos)

    def do_GET(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        partes = u.path.strip("/").split("/")[1:]  # sin la versión
        if q.get("access_token") != "bueno":
            return self.responder(401, {"error": {"code": 190, "message": "Error validating access token"}})
        if len(partes) == 1:
            return self.responder(200, {"id": partes[0], "username": "soyvillada_js"})
        if partes[1] == "media":
            return self.responder(200, {"data": [
                {"id": "900001", "caption": ESTADO["caption"], "media_type": "VIDEO", "media_product_type": "REELS",
                 "timestamp": PUBLICADO, "permalink": "https://instagram.com/reel/x"},
                {"id": "900002", "caption": "foto vieja", "media_type": "IMAGE", "media_product_type": "FEED", "timestamp": PUBLICADO},
            ]})
        if partes[1] == "insights":
            if "follows" in q["metric"]:
                return self.responder(400, {"error": {"code": 100, "message": "(#100) metric[8] must be one of the following values"}})
            valores = {"views": 1520, "reach": 1100, "ig_reels_avg_watch_time": 9800, "ig_reels_video_view_total_time": 14896000,
                       "likes": 85, "comments": 7, "saved": 31, "shares": 12}
            return self.responder(200, {"data": [{"name": m, "values": [{"value": valores[m]}]} for m in q["metric"].split(",")]})
        self.responder(404, {"error": {"code": 803, "message": "no existe"}})


def main() -> None:
    rid = sys.argv[1]
    servidor = HTTPServer(("127.0.0.1", 0), GraphFalsa)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    tmp = Path(tempfile.mkdtemp())
    os.environ.update(IG_API_HOST=f"http://127.0.0.1:{servidor.server_port}", IG_API_VERSION="v26.0",
                      PRINCIPAL_IG_ACCESS_TOKEN="bueno", PRINCIPAL_IG_TOKEN_EXPIRA="", TELEGRAM_BOT_TOKEN="", TELEGRAM_CHAT_ID="")

    from core import config, db
    config.IG_API_HOST, config.IG_API_VERSION = os.environ["IG_API_HOST"], "v26.0"
    config.TELEGRAM_BOT_TOKEN = config.TELEGRAM_CHAT_ID = ""
    db.DB_PATH = tmp / "prueba.db"
    from core import reel
    from metricas import metricas, tokens

    carpeta = config.SALIDA / rid
    respaldo = (carpeta / "meta.json").read_text()
    ok = True

    def check(cond: bool, texto: str) -> None:
        nonlocal ok
        ok &= cond
        print(f"{'✓' if cond else '✗'} {texto}")

    try:
        meta = json.loads(respaldo)
        meta["estado"] = "en_revision"
        reel.guardar_meta(meta)
        reel.registrar(rid)
        meta = reel.cambiar_estado(rid, "aprobado")
        meta["estados"][-1]["en"] = (datetime.now(timezone.utc) - timedelta(hours=90)).isoformat(timespec="seconds")
        reel.guardar_meta(meta)  # aprobado 10 h antes de publicarse
        ESTADO["caption"] = (carpeta / "copy.txt").read_text().strip()[:300]  # Instagram guarda el copy pegado

        check(config.cuenta("principal").sin_vencimiento, "TOKEN_EXPIRA vacío = token sin vencimiento (sin renovación)")
        r = metricas.sync_cuenta("principal")
        check(r["estado"] == "ok" and r["emparejados"] == [rid], f"emparejar.py vincula el reel publicado ({r['emparejados']})")
        check(reel.leer_meta(rid)["estado"] == "publicado", "el reel pasa a publicado")
        check(r["reels"] == 1, "solo cuenta media de tipo REELS")
        check(r["lecturas"] == 1, "metricas.py guarda una lectura")
        with db.conexion() as con:
            l = dict(con.execute("SELECT * FROM lecturas").fetchone())
        check(l["vistas"] == 1520 and abs(l["tiempo_prom_s"] - 9.8) < 1e-6, f"valores y conversión ms→s ({l['vistas']} vistas, {l['tiempo_prom_s']} s)")
        check("follows" in metricas._no_soportadas, "una métrica rechazada por la API se omite y se registra")
        inf = metricas.informe("principal")
        check(inf["publicados_con_72h"] == 1 and "24h" in inf["reels"][0]["lecturas"],
              "informe con lecturas de referencia (24 h y 72 h)")

        os.environ["PRINCIPAL_IG_ACCESS_TOKEN"] = "revocado"
        r = metricas.sync_cuenta("principal")
        check(r["estado"] == "bloqueada" and r["lecturas"] == 0, "token inválido (190): se detiene el sync de la cuenta")
        check(bool(tokens.estado_cuenta("principal")["bloqueada"]), "la cuenta queda marcada como bloqueada")
        log_tg = config.LOGS / "telegram.log"
        check(log_tg.exists() and "texto" in log_tg.read_text().splitlines()[-1],
              "se intenta el aviso por Telegram (sin credenciales queda en logs/telegram.log)")
        os.environ["PRINCIPAL_IG_ACCESS_TOKEN"] = "bueno"
        check(metricas.sync_cuenta("principal")["estado"] == "ok" and not tokens.estado_cuenta("principal")["bloqueada"],
              "con un token nuevo la cuenta se desbloquea")
    finally:
        (carpeta / "meta.json").write_text(respaldo)
        reel.activar(rid)
        servidor.shutdown()
        shutil.rmtree(tmp, ignore_errors=True)
    print("\nHito 8 (simulado):", "CUMPLE" if ok else "NO CUMPLE")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()

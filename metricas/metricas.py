"""Sync de métricas con la Instagram Graph API (solo lectura) e informe para el analista.

Uso:
  python -m metricas.metricas sync [--cuenta slug]
  python -m metricas.metricas informe [--cuenta slug]     # JSON con lecturas 24 h / 72 h / 7 d y características
  python -m metricas.metricas cuenta [--cuenta slug]      # prueba de acceso (username, media_count)
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone

from core import config
from core.config import LOGS, SALIDA
from core.db import ahora, conexion, migrar
from metricas.emparejar import emparejar
from metricas.tokens import ErrorGraph, estado_cuenta, graph, verificar

DIAS_ATRAS = 30
REFERENCIAS_H = {"24h": 24, "72h": 72, "7d": 168}

# Métricas de Reels en la Graph API (validadas contra la documentación vigente al implementar).
# Clave = nombre en la API, valor = (columna en `lecturas`, factor de conversión)
METRICAS = {
    "views": ("vistas", 1),
    "reach": ("alcance", 1),
    "ig_reels_avg_watch_time": ("tiempo_prom_s", 0.001),          # la API devuelve milisegundos
    "ig_reels_video_view_total_time": ("tiempo_total_s", 0.001),  # milisegundos
    "likes": ("me_gusta", 1),
    "comments": ("comentarios", 1),
    "saved": ("guardados", 1),
    "shares": ("compartidos", 1),
    "follows": ("seguidores_ganados", 1),  # puede no estar disponible para Reels: se omite si la API la rechaza
}


def log(mensaje: str) -> None:
    LOGS.mkdir(exist_ok=True)
    linea = f"[{ahora()}] {mensaje}"
    print(linea)
    with open(LOGS / "sync.log", "a") as fh:
        fh.write(linea + "\n")


def reels_recientes(c: config.Cuenta) -> list[dict]:
    desde = int((datetime.now(timezone.utc) - timedelta(days=DIAS_ATRAS)).timestamp())
    params = {"fields": "id,caption,media_type,media_product_type,timestamp,permalink", "since": desde, "limit": 50}
    datos = graph(f"{c.ig_user_id}/media", c.token, params)
    media = list(datos.get("data", []))
    while datos.get("paging", {}).get("next"):
        datos = graph(datos["paging"]["next"], c.token)
        media += datos.get("data", [])
    return [m for m in media if m.get("media_product_type") == "REELS"]


_no_soportadas: set[str] = set()


def insights(media_id: str, token: str) -> dict:
    """Pide todas las métricas juntas; si la API rechaza alguna, las pide una por una y recuerda las no soportadas."""
    pedir = [m for m in METRICAS if m not in _no_soportadas]

    def leer(nombres: list[str]) -> dict:
        datos = graph(f"{media_id}/insights", token, {"metric": ",".join(nombres)})
        return {d["name"]: (d.get("values") or [{}])[0].get("value", d.get("total_value", {}).get("value")) for d in datos.get("data", [])}

    try:
        return leer(pedir)
    except ErrorGraph as e:
        if e.codigo == 190:
            raise
    valores = {}
    for m in pedir:
        try:
            valores.update(leer([m]))
        except ErrorGraph as e:
            if e.codigo == 190:
                raise
            _no_soportadas.add(m)
            log(f"métrica no disponible para Reels: {m} ({e})")
    return valores


def guardar_lectura(media_id: str, publicado_en: str, valores: dict) -> None:
    pub = datetime.fromisoformat(publicado_en.replace("Z", "+00:00").replace("+0000", "+00:00"))
    horas = (datetime.now(timezone.utc) - pub).total_seconds() / 3600
    cols = {"media_id": media_id, "leido_en": ahora(), "horas_desde_pub": round(horas, 2)}
    for api, (col, factor) in METRICAS.items():
        if valores.get(api) is not None:
            cols[col] = valores[api] * factor if factor != 1 else valores[api]
    with conexion() as con:
        con.execute(f"INSERT INTO lecturas ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})", list(cols.values()))


def sync_cuenta(slug: str) -> dict:
    resumen = {"cuenta": slug, "reels": 0, "emparejados": [], "lecturas": 0, "estado": "ok"}
    if not verificar(slug):
        bloqueo = estado_cuenta(slug) or {}
        resumen["estado"] = "bloqueada" if bloqueo.get("bloqueada") else "sin acceso"
        log(f"[{slug}] sync omitido: {resumen['estado']}")
        return resumen
    c = config.cuenta(slug)
    try:
        media = reels_recientes(c)
        resumen["reels"] = len(media)
        for m in media:
            vinculado = emparejar(slug, m)
            if vinculado:
                resumen["emparejados"].append(vinculado)
                log(f"[{slug}] {vinculado} vinculado a {m['id']} → publicado")
        with conexion() as con:
            propios = {r["media_id"]: r["publicado_en"] for r in con.execute(
                "SELECT media_id, publicado_en FROM videos WHERE cuenta=? AND media_id IS NOT NULL", (slug,))}
        for m in media:
            if m["id"] in propios:
                guardar_lectura(m["id"], propios[m["id"]] or m["timestamp"], insights(m["id"], c.token))
                resumen["lecturas"] += 1
    except ErrorGraph as e:
        if e.codigo == 190:
            verificar(slug)  # marca la cuenta como bloqueada y avisa
            resumen["estado"] = "bloqueada"
        else:
            resumen["estado"] = f"error: {e}"
        log(f"[{slug}] {resumen['estado']}")
        return resumen
    log(f"[{slug}] {resumen['reels']} reels en {DIAS_ATRAS} días, {resumen['lecturas']} lecturas guardadas")
    return resumen


def lectura_cercana(lecturas: list[dict], horas: float) -> dict | None:
    """La lectura más cercana a la referencia, solo si ya pasó ese tiempo (±20 %)."""
    aptas = [l for l in lecturas if l["horas_desde_pub"] >= horas * 0.8]
    return min(aptas, key=lambda l: abs(l["horas_desde_pub"] - horas)) if aptas else None


def informe(cuenta: str | None = None) -> dict:
    migrar()
    with conexion() as con:
        videos = [dict(v) for v in con.execute(
            "SELECT * FROM videos WHERE (? IS NULL OR cuenta=?) ORDER BY creado_en", (cuenta, cuenta))]
        lecturas = [dict(l) for l in con.execute("SELECT * FROM lecturas ORDER BY leido_en")]
        cambios = [dict(c) for c in con.execute("SELECT * FROM cambios")]
    salida = []
    for v in videos:
        ls = [l for l in lecturas if l["media_id"] == v["media_id"]] if v["media_id"] else []
        refs = {}
        for nombre, h in REFERENCIAS_H.items():
            l = lectura_cercana(ls, h)
            if l:
                alcance = l["alcance"] or 0
                refs[nombre] = {**{k: l[k] for k in ("horas_desde_pub", "vistas", "alcance", "tiempo_prom_s", "me_gusta",
                                                    "comentarios", "guardados", "compartidos", "seguidores_ganados")},
                                "retencion": round(l["tiempo_prom_s"] / v["duracion_s"], 3) if l["tiempo_prom_s"] and v["duracion_s"] else None,
                                "tasa_guardado": round((l["guardados"] or 0) / alcance, 4) if alcance else None,
                                "tasa_compartido": round((l["compartidos"] or 0) / alcance, 4) if alcance else None}
        escenas_path = SALIDA / v["id"] / "escenas.json"
        estilo = None
        if escenas_path.exists():
            estilo = [e.get("estilo") for e in json.loads(escenas_path.read_text())["escenas"]]
        musica = "app" if v["audio_app"] else ("local" if v["pista_id"] else "sin_musica")
        salida.append({
            "id": v["id"], "cuenta": v["cuenta"], "estado": v["estado"], "tema": v["tema"], "formato": v["formato"],
            "plantilla": v["plantilla"], "gancho": v["gancho"], "duracion_s": v["duracion_s"], "musica": musica,
            "pista_id": v["pista_id"], "version_final": v["version"], "motivo_rechazo": v["motivo_rechazo"],
            "cambios_pedidos": [c["instruccion"] for c in cambios if c["video_id"] == v["id"]],
            "es_reel_prueba": bool(v["es_reel_prueba"]), "estilos": estilo, "lecturas": refs,
        })
    con_72h = sum(1 for r in salida if "72h" in r["lecturas"])
    return {"generado_en": ahora(), "cuenta": cuenta, "reels": salida,
            "publicados_con_72h": con_72h, "metricas_no_soportadas": sorted(_no_soportadas)}


def main() -> None:
    p = argparse.ArgumentParser(prog="metricas.metricas")
    p.add_argument("accion", choices=["sync", "informe", "cuenta"])
    p.add_argument("--cuenta")
    a = p.parse_args()
    migrar()
    if a.accion == "sync":
        slugs = [a.cuenta] if a.cuenta else config.cuentas()
        resumenes = [sync_cuenta(s) for s in slugs]
        print(json.dumps(resumenes, ensure_ascii=False, indent=2))
        sys.exit(0 if all(r["estado"] == "ok" for r in resumenes) else 1)
    elif a.accion == "informe":
        print(json.dumps(informe(a.cuenta), ensure_ascii=False, indent=2))
    elif a.accion == "cuenta":
        c = config.cuenta(a.cuenta)
        try:
            print(json.dumps(graph(c.ig_user_id, c.token, {"fields": "username,media_count"}), indent=2))
        except ErrorGraph as e:
            sys.exit(f"Error ({e.codigo}): {e}")


if __name__ == "__main__":
    main()

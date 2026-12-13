#!/usr/bin/env python3
"""Actualiza data/productos.json leyendo las tiendas de fuentes.json.

Uso:
  python scraper/run.py                       # todas las fuentes activas
  python scraper/run.py --fuente "Soccer Store" --probar   # prueba sin guardar
"""
import argparse
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from classify import clasificar  # noqa: E402
from common import BloqueadoPorRobots  # noqa: E402
from platforms import LECTORES  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "data" / "productos.json"
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]


def hacer_id(url, nombre):
    return hashlib.sha1((url + "|" + nombre).encode()).hexdigest()[:12]


def leer_fuente(fuente):
    lector = LECTORES[fuente["plataforma"]]
    crudos = lector(fuente)
    listos = []
    for p in crudos:
        c = clasificar(p["nombre"], fuente["cond_defecto"])
        if c is None or p["precio"] <= 0:
            continue
        listos.append({**p, **c, "tienda": fuente["tienda"]})
    return listos


def fusionar(anteriores, nuevos, hoy, dias_vencimiento):
    """Actualiza precios, guarda historial y retira lo que dejó de verse."""
    por_id = {p["id"]: p for p in anteriores}
    for n in nuevos:
        pid = hacer_id(n["url"], n["nombre"])
        viejo = por_id.get(pid)
        hist = (viejo or {}).get("historial", [])
        if not hist or hist[-1][1] != n["precio"]:
            hist = (hist + [[hoy, n["precio"]]])[-30:]
        por_id[pid] = {
            "id": pid, "nombre": n["nombre"], "grupo": n["grupo"], "tipo": n["tipo"],
            "temporada": n["temporada"], "condicion": n["condicion"], "tienda": n["tienda"],
            "precio": n["precio"], "precio_lista": n["precio_lista"], "url": n["url"],
            "visto": hoy, "historial": hist,
        }
    limite = (dt.date.fromisoformat(hoy) - dt.timedelta(days=dias_vencimiento)).isoformat()
    vigentes = [p for p in por_id.values() if p.get("visto", hoy) >= limite]
    retirados = len(por_id) - len(vigentes)
    return vigentes, retirados


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fuente", help="solo esta tienda (nombre exacto)")
    ap.add_argument("--probar", action="store_true", help="muestra resultados sin guardar")
    args = ap.parse_args()

    cfg = json.loads((Path(__file__).parent / "fuentes.json").read_text(encoding="utf-8"))
    hoy = dt.date.today().isoformat()
    todos, resumen = [], []

    for f in cfg["fuentes"]:
        if args.fuente and f["tienda"] != args.fuente:
            continue
        if not f.get("activa", True) and not args.fuente:
            continue
        print(f"→ {f['tienda']} ({f['plataforma']})")
        try:
            items = leer_fuente(f)
        except BloqueadoPorRobots as e:
            print(f"  bloqueado por robots.txt: {e}")
            items = []
        except Exception as e:  # noqa: BLE001
            print(f"  ERROR: {type(e).__name__}: {e}")
            items = []
        print(f"  {len(items)} productos")
        resumen.append((f["tienda"], len(items)))
        todos += items

    if args.probar:
        for p in todos[:8]:
            print(json.dumps(p, ensure_ascii=False))
        return 0

    previo = json.loads(DATOS.read_text(encoding="utf-8")) if DATOS.exists() else {"productos": []}
    vigentes, retirados = fusionar(previo["productos"], todos, hoy, cfg.get("dias_vencimiento", 10))
    ahora = dt.datetime.now(dt.timezone.utc)
    salida = {
        "actualizado": ahora.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "actualizado_texto": f"{ahora.day} de {MESES[ahora.month - 1]} de {ahora.year}",
        "productos": sorted(vigentes, key=lambda p: (p["tienda"], p["nombre"])),
    }
    DATOS.parent.mkdir(exist_ok=True)
    DATOS.write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\nTotal: {len(vigentes)} productos ({retirados} retirados por no verse en "
          f"{cfg.get('dias_vencimiento', 10)} días)")
    sin_datos = [t for t, n in resumen if n == 0]
    if sin_datos:
        print("ATENCIÓN: sin resultados en:", ", ".join(sin_datos))
    return 0


if __name__ == "__main__":
    sys.exit(main())

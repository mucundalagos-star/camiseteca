"""Pruebas que no necesitan internet. Ejecutar: python scraper/test_offline.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from classify import clasificar  # noqa: E402
from platforms import _productos_de_html  # noqa: E402
from run import fusionar  # noqa: E402

fallos = 0


def igual(nombre, obtenido, esperado):
    global fallos
    ok = obtenido == esperado
    fallos += 0 if ok else 1
    print(("OK   " if ok else "FALLA"), nombre, "" if ok else f"-> {obtenido!r} (esperado {esperado!r})")


# --- clasificador
c = clasificar("Camiseta RETRO Boca Juniors 2008 Riquelme IMPORTADA", "S")
igual("retro boca", (c["tipo"], c["grupo"], c["temporada"], c["condicion"]), ("Retro", "Liga Argentina", "2008", "I"))
c = clasificar("Camiseta Argentina Adidas Afa titular 2026 hombre", "O")
igual("argentina titular", (c["tipo"], c["grupo"], c["temporada"], c["condicion"]), ("Titular", "Selección", "2026", "O"))
c = clasificar("Kit Niño 26/27 Palmeiras Titular Flaco Lopez IMPORTADO", "S")
igual("kit niño", (c["tipo"], c["grupo"], c["temporada"]), ("Niños", "Resto del mundo", "26/27"))
c = clasificar("Camiseta Argentinos Juniors Umbro oficial 24/25", "O")
igual("argentinos juniors no es selección", c["grupo"], "Liga Argentina")
c = clasificar("Camiseta Inter Miami alternativa blanca 2027 #10 Messi", "S")
igual("inter miami", c["grupo"], "Resto del mundo")
igual("short", clasificar("Short Argentina Originals 2026", "O")["tipo"], "Shorts")
igual("campera", clasificar("Campera Boca Stadium", "O")["tipo"], "Pantalones, buzos y camperas")
igual("kit estampa", clasificar("Kit estampa Boca 26/27 Paredes", "O")["tipo"], "Kits de estampa")
igual("medias", clasificar("Medias River Originals alternativa 26/27", "O")["tipo"], "Accesorios")
igual("botines se ignoran", clasificar("Botines Adidas Predator", "O"), None)
igual("alternativa", clasificar("Camiseta Barcelona alternativa 25/26 Nike", "O")["tipo"], "Suplente")
igual("1998/00 es retro", clasificar("Camiseta Independiente 1998/00 titular", "S")["tipo"], "Retro")

# --- lector Tiendanube (estructura típica: tarjeta con enlace, nombre y precio)
HTML = """
<div class="grid">
 <div class="item"><a href="/productos/camiseta-retro-santos-2012-neymar/?x=1" title="Camiseta Santos Retro 2012 Neymar Jr">
   Camiseta Santos Retro 2012 Neymar Jr</a>
   <div>$32.500,00 23% OFF $25.000,00 3 cuotas sin interés de $8.333,33</div></div>
 <div class="item"><a href="/productos/camiseta-boca-2026/">Camiseta Boca 2026 IMPORTADA</a>
   <div>$65.000,00 3 cuotas sin interés de $21.666,67</div></div>
 <div class="item"><a href="/productos/camiseta-sin-stock/">Camiseta agotada</a>
   <div>Sin stock $50.000,00</div></div>
</div>"""
res = _productos_de_html(HTML, "https://tienda.com.ar/categoria/", "/productos/")
por = {p["url"]: p for p in res}
igual("tiendanube cantidad", len(res), 2)
p = por["https://tienda.com.ar/productos/camiseta-retro-santos-2012-neymar/"]
igual("precio con oferta", (p["precio"], p["precio_lista"]), (25000, 32500))
p = por["https://tienda.com.ar/productos/camiseta-boca-2026/"]
igual("precio sin oferta (ignora cuotas)", (p["precio"], p["precio_lista"]), (65000, 0))

# --- fusión: historial y vencimiento
viejo = [{"id": "a", "nombre": "X", "grupo": "g", "tipo": "Titular", "temporada": "2026", "condicion": "O",
          "tienda": "T", "precio": 100, "precio_lista": 0, "url": "u", "visto": "2026-12-01",
          "historial": [["2026-12-01", 100]]}]
from run import hacer_id  # noqa: E402

viejo[0]["id"] = hacer_id("u", "X")
nuevo = [{"nombre": "X", "grupo": "g", "tipo": "Titular", "temporada": "2026", "condicion": "O",
          "tienda": "T", "precio": 80, "precio_lista": 100, "url": "u"}]
v, r = fusionar(viejo, nuevo, "2026-12-12", 10)
igual("baja de precio en historial", v[0]["historial"], [["2026-12-01", 100], ["2026-12-12", 80]])
v, r = fusionar(viejo, [], "2026-12-20", 10)
igual("se retira lo que no se ve hace más de 10 días", (len(v), r), (0, 1))

print("\nFallos:", fallos)
sys.exit(1 if fallos else 0)

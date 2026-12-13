"""Un lector por plataforma de tienda. Cada uno devuelve una lista de
{"nombre", "precio", "precio_lista", "url"} (solo productos con stock)."""
import html
import re
from urllib.parse import quote, urljoin, urlparse

from bs4 import BeautifulSoup

from common import pedir, precios_en

MAX_PAGINAS = 15


# ---------------------------------------------------------------- HTML genérico
def _productos_de_html(codigo, base, fragmento):
    """Busca enlaces que contengan `fragmento` (ej. '/productos/') y toma el
    precio del contenedor más chico que tenga precio y un solo producto."""
    sopa = BeautifulSoup(codigo, "html.parser")
    enlaces = {}
    for a in sopa.select(f'a[href*="{fragmento}"]'):
        url = urljoin(base, a["href"]).split("?")[0].split("#")[0]
        if url.rstrip("/").endswith(fragmento.strip("/")):
            continue
        enlaces.setdefault(url, []).append(a)

    salida = []
    for url, anchors in enlaces.items():
        nombre = ""
        for a in anchors:
            for cand in (a.get("title") or "", a.get_text(" ", strip=True)):
                cand = re.sub(r"\s+", " ", cand).strip()
                if cand and "$" not in cand and "carrito" not in cand.lower() and len(cand) > len(nombre):
                    nombre = cand
        tarjeta = None
        nodo = anchors[0]
        for _ in range(7):
            nodo = nodo.parent
            if nodo is None:
                break
            hrefs = {urljoin(base, x["href"]).split("?")[0] for x in nodo.select(f'a[href*="{fragmento}"]')}
            if len(hrefs) > 1:
                break
            if precios_en(nodo.get_text(" ", strip=True)):
                tarjeta = nodo
                break
        if not nombre or tarjeta is None:
            continue
        texto = tarjeta.get_text(" ", strip=True)
        if re.search(r"sin stock|agotado", texto, re.I):
            continue
        precios = precios_en(texto)
        precio = precios[-1]
        lista = max(precios) if len(precios) > 1 and max(precios) > precio else 0
        salida.append({"nombre": nombre, "precio": precio, "precio_lista": lista, "url": url})
    return salida


def _paginas_html(url_categoria, fragmento, max_paginas):
    """Recorre /page/N/ hasta que no aparezcan productos nuevos."""
    vistos, resultado = set(), []
    base = url_categoria.rstrip("/") + "/"
    for n in range(1, max_paginas + 1):
        url = base if n == 1 else f"{base}page/{n}/"
        codigo = pedir(url)
        if not codigo:
            break
        productos = _productos_de_html(codigo, url, fragmento)
        nuevos = [p for p in productos if p["url"] not in vistos]
        if not nuevos:
            break
        vistos.update(p["url"] for p in nuevos)
        resultado.extend(nuevos)
    return resultado


# ---------------------------------------------------------------- Tiendanube
def tiendanube(fuente):
    """Soccer Store, Libero, Tienda de Casacas, Area Nueve, Tomydeportes..."""
    salida = []
    for cat in fuente["categorias"]:
        salida += _paginas_html(cat, "/productos/", fuente.get("max_paginas", MAX_PAGINAS))
    return salida


# ---------------------------------------------------------------- WooCommerce
def woocommerce(fuente):
    """LeGolf. Usa la Store API pública de WooCommerce; si no está, lee el HTML."""
    base = fuente["base"].rstrip("/")
    try:
        return _woo_api(base, fuente["categorias"], fuente.get("max_paginas", 30))
    except Exception as e:  # noqa: BLE001
        print(f"  [{fuente['tienda']}] Store API no disponible ({e}); uso HTML")
        salida = []
        for cat in fuente["categorias_html"]:
            salida += _paginas_html(cat, "/producto/", fuente.get("max_paginas", 30))
        return salida


def _woo_api(base, slugs, max_paginas):
    cats = pedir(f"{base}/wp-json/wc/store/v1/products/categories?per_page=100", json_=True) or []
    ids = [c["id"] for c in cats if c.get("slug") in slugs]
    if not ids:
        raise ValueError("categoría no encontrada")
    salida = []
    for pag in range(1, max_paginas + 1):
        url = f"{base}/wp-json/wc/store/v1/products?per_page=100&page={pag}&category={','.join(map(str, ids))}"
        lote = pedir(url, json_=True)
        if not lote:
            break
        for p in lote:
            if not p.get("is_in_stock", True):
                continue
            pr = p.get("prices", {})
            dec = 10 ** int(pr.get("currency_minor_unit", 2))
            precio = round(int(pr.get("price", 0)) / dec)
            lista = round(int(pr.get("regular_price", 0)) / dec)
            if precio <= 0:
                continue
            salida.append({"nombre": html.unescape(p["name"]), "precio": precio,
                           "precio_lista": lista if lista > precio else 0, "url": p["permalink"]})
        if len(lote) < 100:
            break
    return salida


# ---------------------------------------------------------------- VTEX
def vtex(fuente):
    """Templo del Fútbol. Usa la búsqueda pública de catálogo de VTEX."""
    base = fuente["base"].rstrip("/")
    salida = []
    for ruta in fuente["rutas"]:
        for desde in range(0, 2500, 50):
            url = (f"{base}/api/catalog_system/pub/products/search/{quote(ruta, safe='/')}"
                   f"?_from={desde}&_to={desde + 49}&O=OrderByReleaseDateDESC")
            lote = pedir(url, json_=True)
            if not lote:
                break
            for p in lote:
                try:
                    oferta = p["items"][0]["sellers"][0]["commertialOffer"]
                except (KeyError, IndexError):
                    continue
                if oferta.get("AvailableQuantity", 0) <= 0 or not oferta.get("Price"):
                    continue
                precio = round(oferta["Price"])
                lista = round(oferta.get("ListPrice") or 0)
                link = p.get("link") or urljoin(base, "/" + p["linkText"] + "/p")
                salida.append({"nombre": p["productName"], "precio": precio,
                               "precio_lista": lista if lista > precio else 0, "url": link})
            if len(lote) < 50:
                break
    return salida


LECTORES = {"tiendanube": tiendanube, "woocommerce": woocommerce, "vtex": vtex}

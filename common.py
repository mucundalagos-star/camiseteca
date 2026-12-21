"""Utilidades comunes: pedidos HTTP educados, respeto de robots.txt y lectura de precios."""
import os
import re
import time
import urllib.robotparser
from urllib.parse import urlparse

import requests

# El contacto es la dirección del repositorio de GitHub (la completa GitHub Actions sola).
_repo = os.environ.get("GITHUB_REPOSITORY")
USER_AGENT = "CamisetecaBot/1.0 (comparador de precios" + (f"; +https://github.com/{_repo})" if _repo else ")")
PAUSA = 1.5  # segundos entre pedidos al mismo sitio

_sesion = requests.Session()
_sesion.headers.update({"User-Agent": USER_AGENT, "Accept-Language": "es-AR,es;q=0.9"})
_robots = {}
_ultimo = {}


class BloqueadoPorRobots(Exception):
    pass


def _permitido(url):
    p = urlparse(url)
    base = f"{p.scheme}://{p.netloc}"
    if base not in _robots:
        rp = urllib.robotparser.RobotFileParser()
        try:
            r = _sesion.get(base + "/robots.txt", timeout=15)
            rp.parse(r.text.splitlines() if r.status_code == 200 else [])
        except requests.RequestException:
            rp.parse([])
        _robots[base] = rp
    return _robots[base].can_fetch(USER_AGENT, url)


def pedir(url, json_=False, headers=None, reintentos=2):
    """Descarga una URL. Respeta robots.txt y espera entre pedidos."""
    if not _permitido(url):
        raise BloqueadoPorRobots(url)
    host = urlparse(url).netloc
    espera = PAUSA - (time.time() - _ultimo.get(host, 0))
    if espera > 0:
        time.sleep(espera)
    for intento in range(reintentos + 1):
        try:
            r = _sesion.get(url, timeout=25, headers=headers or {})
            _ultimo[host] = time.time()
            if r.status_code == 404:
                return None
            r.raise_for_status()
            return r.json() if json_ else r.text
        except requests.RequestException:
            if intento == reintentos:
                raise
            time.sleep(3 * (intento + 1))


PRECIO = re.compile(r"\$\s?([\d\.]+),(\d{2})")


def a_numero(txt):
    """'$159.999,00' -> 159999"""
    m = PRECIO.search(txt)
    return int(m.group(1).replace(".", "")) if m else None


def precios_en(texto):
    """Lista de precios (enteros) de un texto, sin contar las cuotas."""
    texto = re.sub(r"\d+\s+cuotas?[^$]*\$\s?[\d\.]+,\d{2}", " ", texto, flags=re.I)
    return [int(a.replace(".", "")) for a, _ in PRECIO.findall(texto)]

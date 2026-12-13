"""Clasifica un producto por su nombre (mismas categorías que usa la página)."""
import re

SELECCIONES = (
    "argentina|afa|seleccion|selección|brasil|alemania|italia|francia|españa|espana|portugal|uruguay|"
    "inglaterra|holanda|croacia|mexico|méxico|japon|japón|corea|senegal|nigeria|chile|peru|perú|colombia|"
    "belgica|bélgica|marruecos|noruega|gales|argelia|camerun|camerún|paraguay|ecuador|estados unidos"
)
CLUBES_AR = (
    "boca|river|racing|independiente|san lorenzo|velez|vélez|estudiantes|gimnasia|lanus|lanús|talleres|"
    "belgrano|newell|rosario central|banfield|huracan|huracán|argentinos|platense|defensa y justicia|tigre|"
    "godoy cruz|instituto|union|unión|colon|colón|atletico tucuman|atlético tucumán|quilmes|ferro|almagro|"
    "riestra|sarmiento|barracas|nueva chicago|chacarita|all boys|aldosivi|san martin|san martín|almirante brown"
)
EUROPA = (
    "real madrid|barcelona|psg|paris|bayern|juventus|milan|inter|chelsea|arsenal|liverpool|manchester|"
    "tottenham|atletico de madrid|atlético de madrid|dortmund|ajax|roma|napoli|lazio|fiorentina|sporting|"
    "benfica|porto|marsella|marseille|como|aston villa|newcastle|west ham|leverkusen|everton|leeds"
)
RESTO = (
    "inter miami|al nassr|al hilal|palmeiras|flamengo|santos|corinthians|botafogo|vasco|fluminense|"
    "cerro porteño|cerro porteno|colo colo|america de mexico|américa|monterrey|tigres|lafc|la galaxy"
)


def _tiene(patron, txt):
    return re.search(r"(?<![a-záéíóúñ])(?:%s)(?![a-záéíóúñ])" % patron, txt) is not None


def tipo(nombre):
    """Devuelve el tipo de producto o None si no nos interesa (botines, etc.)."""
    n = nombre.lower()
    if re.search(r"botin|botín|zapatilla|guante|short de arquero", n) and "short" not in n:
        return None
    if "estampa" in n:
        return "Kits de estampa"
    if re.search(r"\bshort|bermuda", n):
        return "Shorts"
    if re.search(r"campera|buzo|pantal[oó]n|conjunto|rompeviento|chaqueta|jogging|canguro", n):
        return "Pantalones, buzos y camperas"
    if re.search(r"remera|pre[\s-]?match|eqt|musculosa|chomba", n) and "kit" not in n:
        return "Remeras y prematch"
    if re.search(r"medias|pelota|canillera|billetera|chinela|ojota|mochila|bolso|gorra|bufanda|gorro|riñonera", n):
        return "Accesorios"
    # camisetas
    anio = temporada(nombre)
    if re.search(r"ni[ñn]o|ni[ñn]a|\bjunior\b|infantil", n):
        return "Niños"
    if "arquero" in n or "goalkeeper" in n:
        return "Arquero"
    if re.search(r"retro|vintage|hist[oó]rica", n):
        return "Retro"
    if anio and _inicio(anio) and _inicio(anio) < 2015:
        return "Retro"
    if re.search(r"tercer|3rd|third", n):
        return "Tercera"
    if re.search(r"alternativ|suplente|away|visitante", n):
        return "Suplente"
    if re.search(r"edici[oó]n|especial|aniversario|conmemorativ|icons", n):
        return "Especial"
    return "Titular"


def _inicio(anio):
    """Año en que empieza la temporada: '97/98' -> 1997, '2006' -> 2006."""
    if re.fullmatch(r"\d{2}/\d{2}", anio):
        y = int(anio[:2])
        return (2000 if y <= 40 else 1900) + y
    return int(anio) if re.fullmatch(r"\d{4}", anio) else None


def temporada(nombre):
    n = nombre.lower()
    m = re.search(r"(?<!\d)(\d{2})/(\d{2})(?!\d)", n)
    if m:
        return f"{m.group(1)}/{m.group(2)}"
    m = re.search(r"(19\d{2}|20\d{2})\s*[/-]\s*(\d{2,4})(?!\d)", n)
    if m:
        return f"{m.group(1)[2:]}/{m.group(2)[-2:]}"
    m = re.search(r"(?<!\d)(19\d{2}|20\d{2})(?!\d)", n)
    return m.group(1) if m else ""


def grupo(nombre):
    n = nombre.lower()
    if _tiene(RESTO, n):
        return "Resto del mundo"
    if _tiene(CLUBES_AR, n):
        return "Liga Argentina"
    if _tiene(SELECCIONES, n):
        return "Selección"
    if _tiene(EUROPA, n):
        return "Europa"
    return "Resto del mundo"


def condicion(nombre, por_defecto):
    """O = original, I = importada, S = sin confirmar."""
    n = nombre.lower()
    if "importad" in n or re.search(r"\bimp\b", n):
        return "I"
    return por_defecto


def clasificar(nombre, cond_defecto):
    t = tipo(nombre)
    if t is None:
        return None
    es_camiseta = t in ("Titular", "Suplente", "Tercera", "Arquero", "Retro", "Niños", "Especial")
    return {
        "tipo": t,
        "grupo": grupo(nombre),
        "temporada": temporada(nombre) if es_camiseta else "",
        "condicion": condicion(nombre, cond_defecto),
    }

"""Los idiomas y acentos de la fábrica, en un solo sitio (los usan voz.py, fabrica.py y el panel).

Son los que tenían narrador masculino nativo en el catálogo de Cartesia (20-11-2026; la voz es ahora de ElevenLabs) y cuyos
subtítulos de una palabra funcionan: quedan fuera el chino, el japonés y el tailandés (se escriben sin espacios entre
palabras) y el coreano (pide una fuente de varios megas). Las letras de cada alfabeto están en `motor/fuentes/fuentes.css`.

Cada acento lleva:
  idioma, nativo   el nombre del idioma en español y en el suyo
  acento           el país o la variante
  bandera          el código ISO del país, para su dibujo (panel/web/banderas/)
  locale           el de la tabla original de Cartesia; ElevenLabs solo recibe el idioma base (`language_code`) y el acento lo
                   pone la voz
  voz_acento       el acento de las voces que valen (se busca en los idiomas verificados de las voces de ElevenLabs)
  guion            cómo se le pide el guion al guionista
  pps              las palabras por segundo de la casa en ese idioma (solo los medidos); en los demás, la voz va a su ritmo
                   natural con las pausas recortadas, y solo se acelera para caber en el tope

    python idiomas.py                 la lista
    python idiomas.py voces de-DE     los narradores de ese acento en tu cuenta de ElevenLabs
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
import unicodedata
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

# clave: (idioma, nativo, acento, bandera, locale (de la tabla de Cartesia) o None, acento de la voz, cómo se pide el guion)
_TABLA = [
    ("es-ES", "Español", "Español", "España", "es", "es-ES", "es-ES", "español de España"),
    ("es-MX", "Español", "Español", "México", "mx", "es-MX", "es-MX", "español de Latinoamérica (neutro, voz mexicana)"),
    ("es-AR", "Español", "Español", "Argentina", "ar", None, "es-AR", "español de Argentina (rioplatense, con voseo)"),
    ("es-CO", "Español", "Español", "Colombia", "co", None, "es-CO", "español de Colombia"),
    ("es-DO", "Español", "Español", "República Dominicana", "do", None, "es-DO", "español de la República Dominicana"),
    ("es-PA", "Español", "Español", "Panamá", "pa", None, "es-PA", "español de Panamá"),
    ("es-PR", "Español", "Español", "Puerto Rico", "pr", None, "es-PR", "español de Puerto Rico"),
    ("es-BO", "Español", "Español", "Bolivia", "bo", None, "es-BO", "español de Bolivia"),
    ("en", "Inglés", "English", "Estados Unidos", "us", None, "en-US", "inglés americano"),
    ("en-GB", "Inglés", "English", "Reino Unido", "gb", "en-GB", "en-GB", "inglés británico"),
    ("en-AU", "Inglés", "English", "Australia", "au", "en-AU", "en-AU", "inglés australiano"),
    ("en-CA", "Inglés", "English", "Canadá", "ca", "en-CA", "en-CA", "inglés de Canadá"),
    ("en-IE", "Inglés", "English", "Irlanda", "ie", "en-IE", "en-IE", "inglés de Irlanda"),
    ("en-IN", "Inglés", "English", "India", "in", "en-IN", "en-IN", "inglés de la India"),
    ("en-SG", "Inglés", "English", "Singapur", "sg", "en-SG", "en-SG", "inglés de Singapur"),
    ("en-ZA", "Inglés", "English", "Sudáfrica", "za", "en-ZA", "en-ZA", "inglés de Sudáfrica"),
    ("pt-BR", "Portugués", "Português", "Brasil", "br", "pt-BR", "pt-BR", "portugués de Brasil"),
    ("pt-PT", "Portugués", "Português", "Portugal", "pt", "pt-PT", "pt-PT", "portugués de Portugal"),
    ("fr-FR", "Francés", "Français", "Francia", "fr", "fr-FR", "fr-FR", "francés de Francia"),
    ("fr-CA", "Francés", "Français", "Canadá", "ca", "fr-CA", "fr-CA", "francés de Quebec"),
    ("fr-MA", "Francés", "Français", "Marruecos", "ma", None, "fr-MA", "francés de Marruecos"),
    ("de-DE", "Alemán", "Deutsch", "Alemania", "de", "de-DE", "de-DE", "alemán"),
    ("it-IT", "Italiano", "Italiano", "Italia", "it", "it-IT", "it-IT", "italiano"),
    ("nl-NL", "Neerlandés", "Nederlands", "Países Bajos", "nl", "nl-NL", "nl-NL", "neerlandés de los Países Bajos"),
    ("pl-PL", "Polaco", "Polski", "Polonia", "pl", "pl-PL", "pl-PL", "polaco"),
    ("sv-SE", "Sueco", "Svenska", "Suecia", "se", "sv-SE", "sv-SE", "sueco"),
    ("da-DK", "Danés", "Dansk", "Dinamarca", "dk", "da-DK", "da-DK", "danés"),
    ("no-NO", "Noruego", "Norsk", "Noruega", "no", "no-NO", "no-NO", "noruego (bokmål)"),
    ("fi-FI", "Finés", "Suomi", "Finlandia", "fi", "fi-FI", "fi-FI", "finés"),
    ("cs-CZ", "Checo", "Čeština", "Chequia", "cz", "cs-CZ", "cs-CZ", "checo"),
    ("sk-SK", "Eslovaco", "Slovenčina", "Eslovaquia", "sk", "sk-SK", "sk-SK", "eslovaco"),
    ("hu-HU", "Húngaro", "Magyar", "Hungría", "hu", "hu-HU", "hu-HU", "húngaro"),
    ("ro-RO", "Rumano", "Română", "Rumanía", "ro", "ro-RO", "ro-RO", "rumano"),
    ("hr-HR", "Croata", "Hrvatski", "Croacia", "hr", "hr-HR", "hr-HR", "croata"),
    ("bg-BG", "Búlgaro", "Български", "Bulgaria", "bg", "bg-BG", "bg-BG", "búlgaro"),
    ("ru-RU", "Ruso", "Русский", "Rusia", "ru", "ru-RU", "ru-RU", "ruso"),
    ("uk-UA", "Ucraniano", "Українська", "Ucrania", "ua", "uk-UA", "uk-UA", "ucraniano"),
    ("el-GR", "Griego", "Ελληνικά", "Grecia", "gr", "el-GR", "el-GR", "griego"),
    ("tr-TR", "Turco", "Türkçe", "Turquía", "tr", "tr-TR", "tr-TR", "turco"),
    ("ar-SA", "Árabe", "العربية", "Arabia Saudí", "sa", None, "ar-SA", "árabe estándar moderno"),
    ("he-IL", "Hebreo", "עברית", "Israel", "il", "he-IL", "he-IL", "hebreo"),
    ("ka-GE", "Georgiano", "ქართული", "Georgia", "ge", "ka-GE", "ka-GE", "georgiano"),
    ("hi-IN", "Hindi", "हिन्दी", "India", "in", "hi-IN", "hi-IN", "hindi"),
    ("mr-IN", "Maratí", "मराठी", "India", "in", "mr-IN", "mr-IN", "maratí"),
    ("bn-BD", "Bengalí", "বাংলা", "Bangladés", "bd", None, "bn-BD", "bengalí"),
    ("gu-IN", "Guyaratí", "ગુજરાતી", "India", "in", "gu-IN", "gu-IN", "guyaratí"),
    ("pa-IN", "Panyabí", "ਪੰਜਾਬੀ", "India", "in", "pa-IN", "pa-IN", "panyabí (gurmukhi)"),
    ("or-IN", "Oriya", "ଓଡ଼ିଆ", "India", "in", "or-IN", "or-IN", "oriya"),
    ("ta-IN", "Tamil", "தமிழ்", "India", "in", "ta-IN", "ta-IN", "tamil"),
    ("te-IN", "Telugu", "తెలుగు", "India", "in", "te-IN", "te-IN", "telugu"),
    ("kn-IN", "Canarés", "ಕನ್ನಡ", "India", "in", "kn-IN", "kn-IN", "canarés"),
    ("ml-IN", "Malayalam", "മലയാളം", "India", "in", "ml-IN", "ml-IN", "malayalam"),
    ("ur-IN", "Urdu", "اردو", "India", "in", "ur-IN", "ur-IN", "urdu"),
    ("id-ID", "Indonesio", "Bahasa Indonesia", "Indonesia", "id", "id-ID", "id-ID", "indonesio"),
    ("ms-MY", "Malayo", "Bahasa Melayu", "Malasia", "my", "ms-MY", "ms-MY", "malayo"),
    ("tl-PH", "Tagalo", "Tagalog", "Filipinas", "ph", "tl-PH", "tl-PH", "tagalo (filipino)"),
    ("vi-VN", "Vietnamita", "Tiếng Việt", "Vietnam", "vn", "vi-VN", "vi-VN", "vietnamita"),
]
PPS_CASA = {"es-ES": 3.7, "es-MX": 3.7, "en": 3.7}     # medidos con las voces de la casa (voz.py)

IDIOMAS = {k: {"idioma": i, "nativo": n, "acento": a, "bandera": b, "locale": loc, "voz_acento": va, "guion": g,
               "base": k.split("-")[0], "pps": PPS_CASA.get(k),
               "nombre": f"{i} ({a})", "corto": k.split("-")[-1].upper() if "-" in k else "EN"}
           for k, i, n, a, b, loc, va, g in _TABLA}
# es-MX se llama México, como su bandera y como el resto de la lista, que va por países (el dueño, 20-11-2026); el guion
# sigue siendo el español neutro de Latinoamérica con voz mexicana (formato/BIBLIA.md § 3.6)

CACHE = Path(os.environ.get("FABRICA_CACHE") or Path.home() / ".cache" / "fabrica-shorts")
CATALOGO = CACHE / "voces-elevenlabs.json"
UNA_SEMANA = 7 * 86400
# lo que dice la ficha de un buen narrador de shorts
NARRADOR = re.compile(r"narrat|story|document|explain|confident|energetic|engag|warm|deep|clear|friendly|casual|conversational", re.I)


def catalogo(forzar: bool = False) -> list[dict]:
    """Las voces de tu cuenta de ElevenLabs (GET /v2/voices, todas sus páginas), guardadas una semana. Sin clave o sin red, las
    que haya guardadas."""
    if not forzar and CATALOGO.is_file() and time.time() - CATALOGO.stat().st_mtime < UNA_SEMANA:
        return json.loads(CATALOGO.read_text(encoding="utf-8"))
    try:
        from claves import clave
        cab = {"xi-api-key": clave("ELEVENLABS_API_KEY"), "User-Agent": "fabrica-shorts/0.1"}
        todas, token = [], None
        for _ in range(60):
            url = "https://api.elevenlabs.io/v2/voices?page_size=100" + (f"&next_page_token={token}" if token else "")
            with urllib.request.urlopen(urllib.request.Request(url, headers=cab), timeout=40) as r:
                d = json.loads(r.read())
            todas += d.get("voices") or []
            token = d.get("next_page_token")
            if not d.get("has_more") or not token:
                break
        CATALOGO.parent.mkdir(parents=True, exist_ok=True)
        CATALOGO.write_text(json.dumps(todas, ensure_ascii=False), encoding="utf-8")
        return todas
    except Exception:
        return json.loads(CATALOGO.read_text(encoding="utf-8")) if CATALOGO.is_file() else []


def _nombre(v: dict) -> str:
    n = unicodedata.normalize("NFKD", (v.get("name") or "").split(" - ")[0].split("(")[0]).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", n.lower()).strip("-") or v["voice_id"][:8]


def vale(v: dict, codigo: str) -> int | None:
    """Si una voz de ElevenLabs vale para ese acento: None si no es masculina o no tiene ese idioma; si vale, cuánto (0: su
    acento exacto; 1: el idioma con otro acento o sin acento dicho)."""
    i = IDIOMAS.get(codigo)
    lab = v.get("labels") or {}
    if not i or str(lab.get("gender") or "").lower() != "male":
        return None
    verif = v.get("verified_languages") or []
    if any((l.get("locale") or "").lower() == i["voz_acento"].lower() for l in verif):
        return 0
    if any((l.get("language") or "") == i["base"] for l in verif) or lab.get("language") == i["base"]:
        return 1
    if i["base"] == "en" and not verif and not lab.get("language"):     # las prediseñadas antiguas: inglés sin decirlo
        return 1
    return None


def voces_de(codigo: str, cuantas: int = 4) -> dict[str, str]:
    """Los narradores de un acento en tu cuenta: masculinos y con ese idioma, primero los de su acento y los que su ficha
    describe como narradores."""
    buenas = []
    for v in catalogo():
        nota = vale(v, codigo)
        if nota is None:
            continue
        lab = v.get("labels") or {}
        ficha = f"{v.get('name') or ''} {v.get('description') or ''} {lab.get('use_case') or ''} {lab.get('descriptive') or ''}"
        buenas.append((nota, 0 if NARRADOR.search(ficha) else 1, v.get("name") or "", v))
    salida = {}
    for *_, v in sorted(buenas, key=lambda x: x[:3]):
        n = _nombre(v)
        if n not in salida:
            salida[n] = v["voice_id"]
        if len(salida) >= cuantas:
            break
    return salida


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) > 2 and sys.argv[1] == "voces":
        for n, vid in voces_de(sys.argv[2], 10).items():
            print(f"{vid}  {n}")
    else:
        for k, i in IDIOMAS.items():
            print(f"{k:6} {i['nombre']:34} {i['nativo']:18} {'locale ' + i['locale'] if i['locale'] else 'idioma ' + i['base']}")

"""La voz de un short: del guion a `voz.wav` y `palabras.json`, con ElevenLabs.

    python voz.py <carpeta del vídeo> --idioma <acento> [--voz nombre|id] [--modelo id] [--pps 3.7] [--pausa-max 0.18] [--rehacer]
                                     (los acentos: python idiomas.py)
                                      [--duracion-max 59.5]   el tope del vídeo; por defecto, el de su encargo.json (0: sin tope)
    python voz.py <carpeta del vídeo> --pps 3.8              solo volver a apretar (no gasta crédito)
    python voz.py voces [--idioma es-ES]                    las voces de la casa para cada idioma
    python voz.py catalogo es-MX [palabra]                  las voces masculinas de ese idioma en tu cuenta de ElevenLabs

Lee `<carpeta>/guion.txt` (lo que se dice, tal cual; las cifras, mejor en letra) y escribe en `<carpeta>/voz/`:
  voz-elevenlabs.wav, palabras-elevenlabs.json   lo que devolvió ElevenLabs (pasado a 44,1 kHz), sin apretar (apretar otra
                                                  vez no la vuelve a llamar)
  voz.wav, palabras.json                     la voz final (44,1 kHz mono) y la marca de cada palabra: [{i, texto, ini, fin}]
  voz.json                                   qué voz, qué ritmo, cuánto dura
y, si el vídeo ya tiene su `escena/`, una copia de palabras.json dentro (el motor la lee de ahí).

ElevenLabs: POST /v1/text-to-speech/{voz}/with-timestamps, que devuelve el audio en base64 y el tiempo de cada carácter
(`alignment`); aquí se agrupan en palabras por los espacios. El audio se pide en PCM a 24 kHz (el de 44,1 kHz exige el plan
Pro; si lo tienes, ELEVENLABS_FORMATO=pcm_44100 en claves.env) y se pasa a 44,1 kHz con ffmpeg. La clave, ELEVENLABS_API_KEY
(claves.py); la voz por defecto, ELEVENLABS_VOZ si está, y si no la primera de la casa de ese idioma.

El ritmo se aprieta con `atempo` de ffmpeg (conserva el tono), no con el `speed` de la voz. Y las pausas largas se recortan
por el centro hasta `--pausa-max`: en un short cada pausa es un hueco por el que se va el pulgar. Las pausas se miden en el
propio audio (no entre las marcas de las palabras, que el TTS alarga). El formato de referencia va a 3,7 palabras por
segundo, sin pausas de más de un cuarto de segundo, y ese es el objetivo en los tres idiomas medidos.

**El tope de duración** (el dueño, 19-11-2026: un vídeo nunca llega a 60 s, para poder publicarse en todas partes). Si el
vídeo tiene tope (`duracion_max` en su encargo.json, o `--duracion-max`) y la voz, al ritmo de la casa, se pasa por poco, se
acelera lo justo para caber, hasta un 12 % más (de 3,7 a 4,1 palabras por segundo, lo más rápido de la referencia), con
el mismo `atempo`: estira el tiempo sin tocar el tono, y en una sola pasada desde la voz de ElevenLabs, no sobre la ya
apretada. Si ni así cabe, **no escribe voz.wav ni palabras.json** y sale con 3 diciendo cuántas palabras sobran: se recorta
el guion y se vuelve a lanzar. La duración del vídeo es la de la voz más 0,35 s de cola (lo mismo que cuenta mezcla.py).
"""
from __future__ import annotations

import array
import base64
import json
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from claves import clave  # noqa: E402

API = "https://api.elevenlabs.io"
# eleven_multilingual_v2: el más estable en narración larga y con marcas por carácter. No admite `language_code` (el idioma
# lo saca del texto); los demás (eleven_v3, eleven_flash_v2_5) sí, y se les pasa. Otro: --modelo <id>.
MODELO = "eleven_multilingual_v2"
SIN_LANGUAGE_CODE = {"eleven_multilingual_v2"}
ATEMPO_MAX = 1.3        # hasta dónde se aprieta para llegar al ritmo de la casa
ACELERA_MAX = 1.12      # y cuánto más, encima, para que un vídeo que se pasa por poco quepa en su tope (un vídeo de 66 s)
ATEMPO_TOPE = 1.46      # ATEMPO_MAX x ACELERA_MAX: de ahí no pasa nunca
COLA = 0.35             # lo que dura el vídeo después de la última palabra (el mismo de mezcla.py)
import idiomas  # noqa: E402
# el ritmo de la casa, en los tres idiomas medidos; en los demás la voz va a su ritmo natural (con las pausas recortadas) y solo
# se acelera para caber en el tope
PPS = {k: i["pps"] for k, i in idiomas.IDIOMAS.items()}

# Las voces de la casa por idioma; la primera es la de por defecto (ELEVENLABS_VOZ en claves.env manda sobre ella). Las de
# inglés son voces prediseñadas de ElevenLabs. Para los acentos sin voces aquí se buscan en tu cuenta las masculinas con ese
# idioma verificado (idiomas.voces_de); si no hay ninguna, las de inglés, que con el modelo multilingüe hablan cualquier
# idioma. Otra cualquiera vale con --voz <id> (python voz.py catalogo es-ES las lista).
VOCES = {
    "en": {"brian": "nPczCjzI2devNBz1zQrb", "daniel": "onwK4e9ZLuTAKqWW03F9", "adam": "pNInz6obpgDQGcFmaJgB"},
}


def _cabeceras() -> dict:
    return {"xi-api-key": clave("ELEVENLABS_API_KEY"), "Content-Type": "application/json", "User-Agent": "fabrica-shorts/0.1"}


def _formato() -> tuple[str, int]:
    formato = clave("ELEVENLABS_FORMATO", obligatoria=False) or "pcm_24000"
    m = re.fullmatch(r"pcm_(\d+)", formato)
    if not m:
        sys.exit(f"ELEVENLABS_FORMATO={formato}: tiene que ser PCM (pcm_24000, pcm_44100…)")
    return formato, int(m.group(1))


def a_palabras(alin: dict) -> list[dict]:
    """De las marcas por carácter de ElevenLabs a palabras: lo que hay entre espacios, del inicio de su primera letra al final
    de la última. Los signos sueltos («—», «¿» separado) no son palabra: se pegan a la de al lado, para que ningún subtítulo
    sea solo un signo."""
    letras = alin.get("characters") or []
    inis = alin.get("character_start_times_seconds") or []
    fines = alin.get("character_end_times_seconds") or []
    if not (len(letras) == len(inis) == len(fines)):
        sys.exit("ElevenLabs devolvió unas marcas de caracteres incoherentes")
    palabras, actual = [], None
    for c, a, b in zip(letras, inis, fines):
        if c.isspace():
            actual = None
            continue
        if actual is None:
            actual = {"texto": "", "ini": float(a), "fin": float(b)}
            palabras.append(actual)
        actual["texto"] += c
        actual["fin"] = max(actual["fin"], float(b))
    limpias: list[dict] = []
    pendiente = ""                              # signos sueltos al principio: van delante de la primera palabra
    for p in palabras:
        if not re.search(r"\w", p["texto"]):
            if limpias:
                limpias[-1]["texto"] += " " + p["texto"]
                limpias[-1]["fin"] = max(limpias[-1]["fin"], p["fin"])
            else:
                pendiente += p["texto"] + " "
            continue
        if pendiente:
            p["texto"], pendiente = pendiente + p["texto"], ""
        limpias.append(p)
    return limpias


def locuta(texto: str, voz_id: str, idioma: str, modelo: str = MODELO) -> tuple[bytes, list[dict], int]:
    """El audio (PCM de 16 bits, mono, a la frecuencia que devuelve) y las palabras con su tiempo, de una sola llamada."""
    formato, sr = _formato()
    cuerpo = {"text": texto, "model_id": modelo}
    if modelo not in SIN_LANGUAGE_CODE:
        cuerpo["language_code"] = idioma.split("-")[0]
    url = f"{API}/v1/text-to-speech/{urllib.parse.quote(voz_id)}/with-timestamps?output_format={formato}"
    req = urllib.request.Request(url, data=json.dumps(cuerpo).encode(), headers=_cabeceras(), method="POST")
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            d = json.loads(r.read())
    except urllib.error.HTTPError as e:
        cuerpo_err = e.read()[:400].decode("utf-8", "replace")
        pista = {401: " (la clave no vale: ELEVENLABS_API_KEY en claves.env)",
                 403: " (¿formato o modelo fuera de tu plan? pcm_44100 pide el plan Pro)",
                 404: " (no existe esa voz en tu cuenta: python voz.py catalogo <idioma>)"}.get(e.code, "")
        sys.exit(f"ElevenLabs {e.code}{pista}: {cuerpo_err}")
    except urllib.error.URLError as e:
        sys.exit(f"ElevenLabs no contesta: {e.reason}")
    audio = base64.b64decode(d.get("audio_base64") or "")
    alin = d.get("alignment") or d.get("normalized_alignment")
    if not audio or not alin:
        sys.exit("ElevenLabs no devolvió audio o no devolvió las marcas de los caracteres")
    palabras = a_palabras(alin)
    if not palabras:
        sys.exit("ElevenLabs no devolvió ninguna palabra")
    return audio, palabras, sr


def _wav(ruta: Path, pcm: bytes, sr: int = 44100) -> None:
    with wave.open(str(ruta), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm)


def _ffmpeg(*args: object) -> None:
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", *[str(a) for a in args]], capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"ffmpeg: {r.stderr[-600:]}")


def aprieta(cruda: Path, palabras: list[dict], salida: Path, factor: float, pausa_max: float | None) -> list[dict]:
    """La voz a `factor` de velocidad y con las pausas recortadas; devuelve las palabras con sus tiempos nuevos."""
    _ffmpeg("-i", cruda, "-af", f"atempo={factor:.4f}", "-ar", 44100, "-ac", 1, "-c:a", "pcm_s16le", salida)
    pal = [{**p, "ini": p["ini"] / factor, "fin": p["fin"] / factor} for p in palabras]
    if pausa_max is not None:
        with wave.open(str(salida), "rb") as w:
            sr = w.getframerate()
            muestras = array.array("h", w.readframes(w.getnframes()))
        # Los silencios se miden EN EL AUDIO, no entre las marcas de las palabras: el «fin» que da el TTS se alarga más allá
        # del sonido, y con las marcas las pausas reales quedaban más largas que lo pedido (lo midió con silencedetect el
        # agente del primer vídeo en español, 19-11-2026). Silencio: por debajo de -34 dB del pico, en tramos de 10 ms.
        paso = max(1, sr // 100)
        niveles = []
        for k in range(0, len(muestras), paso):
            tramo = muestras[k:k + paso]
            niveles.append(max(max(tramo), -min(tramo)) if len(tramo) else 0)
        umbral = (max(niveles) or 1) * 0.025            # -32 dB bajo el pico: silencio y respiración floja
        cortes = []                                     # (desde_s, cuanto_s), en el tiempo de antes del recorte
        k, n = 0, len(niveles)
        while k < n:
            if niveles[k] >= umbral:
                k += 1
                continue
            j = k
            while j < n and niveles[j] < umbral:
                j += 1
            a, b = k * paso / sr, j * paso / sr
            if k == 0:                                  # antes de la primera palabra: la voz empieza en el fotograma 1
                if b > 0.05:
                    cortes.append((0.0, b - 0.03))
            elif j >= n:                                # después de la última: el vídeo acaba en su última palabra
                if b - a > 0.2:
                    cortes.append((a + 0.15, b - a - 0.15))
            elif b - a > pausa_max + 0.02:              # del centro: la respiración de los dos lados se queda
                cortes.append((a + pausa_max / 2, b - a - pausa_max))
            k = j
        fuera, previo = array.array("h"), 0
        rampa = int(sr * 0.004)                         # 4 ms de fundido a cada lado de un corte: sin chasquido
        for desde, quita in cortes:
            i0, i1 = int(desde * sr), int((desde + quita) * sr)
            trozo = muestras[previo:i0]
            for r in range(min(rampa, len(trozo))):
                trozo[-1 - r] = int(trozo[-1 - r] * r / rampa)
            fuera.extend(trozo)
            for r in range(min(rampa, len(muestras) - i1)):
                muestras[i1 + r] = int(muestras[i1 + r] * r / rampa)
            previo = i1
        fuera.extend(muestras[previo:])
        _wav(salida, fuera.tobytes(), sr)

        def nuevo(x: float) -> float:                   # un instante, sin lo cortado antes de él (y al borde, si cae dentro)
            t = x
            for d, q in cortes:
                if x >= d + q:
                    t -= q
                elif x > d:
                    t -= x - d
            return max(0.0, t)
        for p in pal:
            p["ini"], p["fin"] = nuevo(p["ini"]), nuevo(p["fin"])
            p["fin"] = max(p["fin"], p["ini"])
    _reparte(pal)
    return [{"i": i, "texto": p["texto"], "ini": round(p["ini"], 3), "fin": round(p["fin"], 3)} for i, p in enumerate(pal)]


def _reparte(pal: list[dict]) -> None:
    """El TTS puede devolver palabras cortas («the», «a», «en») con duración cero, pegadas al arranque de la siguiente
    («the» 2,454-2,454; «whole» 2,454-2,680). Aquí cada grupo así se reparte su tramo según las letras de cada palabra, para
    que todas tengan su hueco: un subtítulo de duración cero no se vería nunca."""
    i = 0
    while i < len(pal):
        j = i
        while j + 1 < len(pal) and pal[j]["fin"] - pal[j]["ini"] < 0.005 and abs(pal[j + 1]["ini"] - pal[j]["ini"]) < 0.005:
            j += 1
        if j > i:
            ini, fin = pal[i]["ini"], pal[j]["fin"]
            pesos = [len(re.sub(r"\W", "", p["texto"])) + 1.5 for p in pal[i:j + 1]]
            t = ini
            for p, w in zip(pal[i:j + 1], pesos):
                p["ini"] = t
                t += (fin - ini) * w / sum(pesos)
                p["fin"] = t
        i = j + 1


def _pps(palabras: list[dict]) -> float:
    return len(palabras) / max(0.1, palabras[-1]["fin"] - palabras[0]["ini"])


def _arg(nombre: str, defecto: str | None = None) -> str | None:
    return sys.argv[sys.argv.index(nombre) + 1] if nombre in sys.argv else defecto


def _tope(video: Path) -> float | None:
    """El tope de duración del vídeo, en segundos: --duracion-max o el `duracion_max` de su encargo.json. Sin él (o con 0),
    no hay tope: los vídeos anteriores a la regla siguen saliendo como salían."""
    dado = _arg("--duracion-max")
    if dado is None and (video / "encargo.json").is_file():
        dado = json.loads((video / "encargo.json").read_text(encoding="utf-8")).get("duracion_max")
    return float(dado) if dado and float(dado) > 0 else None


def _voz_de(idioma: str, pedida: str | None) -> tuple[str, str]:
    casa = VOCES.get(idioma) or idiomas.voces_de(idioma) or VOCES["en"]
    pedida = pedida or clave("ELEVENLABS_VOZ", obligatoria=False)
    if not pedida:
        nombre = next(iter(casa))
        return nombre, casa[nombre]
    if pedida.lower() in casa:
        return pedida.lower(), casa[pedida.lower()]
    for nombre, voz_id in casa.items():      # el id de una voz de la casa (lo que guarda voz.json): su nombre
        if voz_id == pedida:
            return nombre, voz_id
    return pedida, pedida               # un id de tu cuenta


def catalogo(idioma: str, palabra: str = "") -> None:
    """Las voces masculinas de tu cuenta (las tuyas, las guardadas de la biblioteca y las prediseñadas) para ese idioma."""
    for v in idiomas.catalogo(forzar=True):
        if idiomas.vale(v, idioma) is None:
            continue
        lab = v.get("labels") or {}
        texto = f"{v.get('name')} {v.get('description') or ''} {' '.join(map(str, lab.values()))}"
        if palabra.lower() in texto.lower():
            print(f"{v['voice_id']}  {v.get('name')} [{lab.get('accent') or '-'}]: {(v.get('description') or '')[:110]}")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    if "--help" in sys.argv or "-h" in sys.argv:      # pedir ayuda no graba (ni gasta) una voz
        print(__doc__)
        return
    if sys.argv[1] == "voces":
        for idi, casa in VOCES.items():
            if _arg("--idioma") in (None, idi):
                print(f"{idi}: " + ", ".join(f"{n}{' (por defecto)' if i == 0 else ''}" for i, n in enumerate(casa)))
        return
    if sys.argv[1] == "catalogo":
        catalogo(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "")
        return
    video = Path(sys.argv[1]).resolve()
    guion = video / "guion.txt"
    if not guion.is_file():
        sys.exit(f"no hay {guion}")
    dvoz = video / "voz"
    dvoz.mkdir(exist_ok=True)
    ficha_ruta = dvoz / "voz.json"
    ficha = json.loads(ficha_ruta.read_text(encoding="utf-8")) if ficha_ruta.exists() else {}
    idioma = _arg("--idioma", ficha.get("idioma"))
    if idioma not in idiomas.IDIOMAS:
        sys.exit("falta --idioma: uno de los de `python herramientas/idiomas.py`")
    # una ficha de antes del cambio a ElevenLabs guarda una voz de Cartesia, que aquí no existe: se olvida
    previa = ficha.get("voz_id") if str(ficha.get("modelo") or "").startswith("eleven") else None
    modelo = _arg("--modelo", ficha.get("modelo") if previa else None) or MODELO
    nombre, voz_id = _voz_de(idioma, _arg("--voz", previa))
    texto = " ".join(linea.strip() for linea in guion.read_text(encoding="utf-8").splitlines() if linea.strip())
    cruda, crudas = dvoz / "voz-elevenlabs.wav", dvoz / "palabras-elevenlabs.json"
    pedir = ("--rehacer" in sys.argv or not cruda.exists() or not crudas.exists() or previa != voz_id
             or ficha.get("modelo") != modelo or ficha.get("texto") != texto)
    if pedir:
        pcm, palabras, sr = locuta(texto, voz_id, idioma, modelo)
        if sr == 44100:
            _wav(cruda, pcm)
        else:                                   # a 44,1 kHz, como todo lo demás de la fábrica
            tmp = dvoz / "voz-elevenlabs-orig.wav"
            _wav(tmp, pcm, sr)
            _ffmpeg("-i", tmp, "-af", "aresample=44100:resampler=soxr", "-ar", 44100, "-ac", 1, "-c:a", "pcm_s16le", cruda)
            tmp.unlink(missing_ok=True)
        crudas.write_text(json.dumps(palabras, ensure_ascii=False, indent=1), encoding="utf-8")
    palabras = json.loads(crudas.read_text(encoding="utf-8"))
    natural = _pps(palabras)
    objetivo = float(_arg("--pps", str(ficha.get("pps_objetivo") or PPS.get(idioma) or 0)))
    pausa = float(_arg("--pausa-max", str(ficha.get("pausa_max") if ficha.get("pausa_max") is not None else 0.18)))
    # primero las pausas (suben solas el ritmo) y después el atempo que falte, hasta ATEMPO_MAX
    salida = dvoz / "voz.wav"
    sin_pausas = aprieta(cruda, palabras, salida, 1.0, pausa)
    factor = round(min(ATEMPO_MAX, max(1.0, objetivo / _pps(sin_pausas))), 3)
    final = aprieta(cruda, palabras, salida, factor, pausa)
    # El tope del vídeo. Las pausas ya recortadas no encogen con el atempo, así que la cuenta no es exacta a la primera: se
    # prueba, se mide y se corrige, apuntando 0,1 s por debajo.
    tope = _tope(video)
    casa, dura_casa, cabe = factor, final[-1]["fin"], True
    if tope and dura_casa + COLA > tope:
        for _ in range(6):
            factor = round(factor * final[-1]["fin"] / (tope - COLA - 0.1) + 0.0005, 3)
            if factor > casa * ACELERA_MAX + 0.0005 or factor > ATEMPO_TOPE:
                cabe = False
                break
            final = aprieta(cruda, palabras, salida, factor, pausa)
            if final[-1]["fin"] + COLA <= tope:
                break
        else:
            cabe = False
    ficha = {"idioma": idioma, "voz": nombre, "voz_id": voz_id, "modelo": modelo, "texto": texto, "palabras": len(final),
             "pps_natural": round(natural, 2), "pps_objetivo": objetivo, "atempo": factor, "pausa_max": pausa,
             "pps": round(_pps(final), 2), "duracion": final[-1]["fin"], "caracteres": len(texto)}
    if tope:
        ficha |= {"tope": tope, "atempo_casa": casa, "acelerada": round(factor / casa, 3), "cabe": cabe}
    if not cabe:
        # No cabe ni acelerada: la voz larga se queda para oírla, pero sin voz.wav ni palabras.json no se pasa la puerta 3.
        larga = aprieta(cruda, palabras, dvoz / "voz-larga.wav", casa, pausa)
        (dvoz / "palabras-larga.json").write_text(json.dumps(larga, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        salida.unlink(missing_ok=True)
        (dvoz / "palabras.json").unlink(missing_ok=True)
        ficha |= {"atempo": casa, "acelerada": 1.0, "pps": round(_pps(larga), 2), "duracion": larga[-1]["fin"]}
        ficha_ruta.write_text(json.dumps(ficha, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        quedan = int(len(larga) * (tope - COLA - 0.5) / dura_casa)
        print(f"✗ {video.name}: con {len(larga)} palabras el vídeo dura {dura_casa + COLA:.1f} s al ritmo de la casa y su tope es "
              f"{tope:g} s. Acelerar la voz más de un {round((ACELERA_MAX - 1) * 100)} % se nota, así que no se hace: quita unas "
              f"{len(larga) - quedan} palabras del guion (que quede en unas {quedan}) y vuelve a lanzar. No se han escrito "
              f"voz.wav ni palabras.json; la voz larga está en voz/voz-larga.wav.")
        sys.exit(3)
    (dvoz / "palabras.json").write_text(json.dumps(final, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    if (video / "escena").is_dir():         # la escena lleva su copia: el motor la lee de su propia carpeta
        (video / "escena" / "palabras.json").write_text(json.dumps(final, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    ficha_ruta.write_text(json.dumps(ficha, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for resto in ("voz-larga.wav", "palabras-larga.json"):
        (dvoz / resto).unlink(missing_ok=True)
    aviso = "" if ficha["pps"] >= objetivo - 0.15 else f"  ⚠ no llega a {objetivo} ni a x{ATEMPO_MAX}: acorta frases o cambia de voz"
    if factor > casa:
        aviso += (f"\n  la voz se pasaba ({dura_casa + COLA:.1f} s de vídeo, tope {tope:g}): acelerada un "
                  f"{(factor / casa - 1) * 100:.1f} % más, sin cambiar el tono. Con unas "
                  f"{len(final) - int(len(final) * (tope - COLA - 0.5) / dura_casa)} palabras menos no haría falta.")
    en_video = f" (el vídeo, {ficha['duracion'] + COLA:.2f} s)" if tope else ""
    print(f"{video.name}: voz {nombre}{' (pedida a ElevenLabs)' if pedir else ''} · {len(final)} palabras · "
          f"{natural:.2f} pal/s natural → x{factor} → {ficha['pps']} pal/s · dura {ficha['duracion']:.2f} s{en_video}{aviso}")


if __name__ == "__main__":
    main()

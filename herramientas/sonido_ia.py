"""La música y los efectos de un short generados con ElevenLabs (cuando no está la biblioteca `sonidos/`).

    python sonido_ia.py <carpeta del vídeo> --calcular     cuántos créditos costaría (no llama a nadie)
    python sonido_ia.py <carpeta del vídeo> --simular      todo el recorrido con tonos de prueba, en <carpeta>/tmp/sim/ (0 créditos)
    python sonido_ia.py <carpeta del vídeo> --gastar       genera de verdad lo que falte en <carpeta>/audio/ (GASTA créditos)
    python sonido_ia.py plan                               el plan de tu cuenta y los créditos que quedan (no gasta)

Lee `<carpeta>/sonido_ia.json`:
    {"musica": {"prompt": "...", "segundos": 60},
     "sonidos": {"golpe": {"prompt": "...", "segundos": 1.0}, ...},
     "efectos": [{"sonido": "golpe", "palabra": 11, "db": 0, "antes": 0.05, "recorta": 1.0}, ...]}
y escribe `<carpeta>/sonido.json` (la forma que lee mezcla.py). Cada sonido se genera una sola vez y se reutiliza; un
fichero que ya está no se vuelve a pedir (bórralo para rehacerlo).

Todo lo que se genera de verdad se guarda además en `sonidos_ia/` (la biblioteca propia, fuera de git): un .mp3 y su .json
con el prompt. El vídeo siguiente que pida el mismo nombre con el mismo prompt y la misma duración lo copia de ahí, a 0
créditos. `python sonido_ia.py lista` enseña lo que hay.

Precios (consultados el 02-12-2026): efectos, 40 créditos por segundo con duración fijada; música, unos 900 por minuto
(varía algo según el plan). La API de música exige un plan de pago.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from claves import clave  # noqa: E402

API = "https://api.elevenlabs.io/v1"
POR_S_EFECTO, POR_S_MUSICA = 40, 15
PROPIA = Path(__file__).resolve().parents[1] / "sonidos_ia"


def _guardado(nombre: str, f: dict) -> Path | None:
    """El mismo sonido (nombre, prompt y duración) ya generado para otro vídeo, si está."""
    for ficha in sorted(PROPIA.glob(f"{nombre}*.json")):
        d = json.loads(ficha.read_text(encoding="utf-8"))
        if d.get("prompt") == f["prompt"] and float(d.get("segundos", 0)) == float(f["segundos"]) and ficha.with_suffix(".mp3").is_file():
            return ficha.with_suffix(".mp3")
    return None


def _guarda(nombre: str, tipo: str, f: dict, ruta: Path) -> None:
    PROPIA.mkdir(exist_ok=True)
    n, base = 1, nombre
    while (PROPIA / f"{base}.mp3").is_file():          # otro prompt con el mismo nombre: no se pisa
        n += 1
        base = f"{nombre}-{n}"
    shutil.copyfile(ruta, PROPIA / f"{base}.mp3")
    (PROPIA / f"{base}.json").write_text(json.dumps({"tipo": tipo, "prompt": f["prompt"], "segundos": f["segundos"]},
                                                    ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def _pide(ruta: str, cuerpo: dict | None = None) -> bytes:
    req = urllib.request.Request(API + ruta, data=json.dumps(cuerpo).encode() if cuerpo else None,
                                 headers={"xi-api-key": clave("ELEVENLABS_API_KEY"), "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        sys.exit(f"ElevenLabs {ruta}: {e.code} {e.read()[:300].decode('utf-8', 'replace')}")


def _cosas(plan: dict) -> list[tuple[str, str, dict]]:
    """[(nombre, 'musica'|'efecto', ficha)]"""
    r = [("musica", "musica", plan["musica"])] if plan.get("musica") else []
    return r + [(n, "efecto", f) for n, f in plan.get("sonidos", {}).items()]


def coste(plan: dict, audio: Path) -> int:
    total = 0
    for nombre, tipo, f in _cosas(plan):
        if (audio / f"{nombre}.mp3").is_file():
            continue
        if _guardado(nombre, f):
            print(f"  {nombre:14} ya está en sonidos_ia/  ·     0 créditos")
            continue
        c = round(float(f["segundos"]) * (POR_S_MUSICA if tipo == "musica" else POR_S_EFECTO))
        total += c
        print(f"  {nombre:14} {float(f['segundos']):5.1f} s  ≈ {c:5} créditos")
    print(f"total por generar: ≈ {total} créditos")
    return total


def genera(video: Path, plan: dict, destino: Path, simular: bool) -> None:
    audio = destino / "audio"
    audio.mkdir(parents=True, exist_ok=True)
    usados = {e["sonido"] for e in plan.get("efectos", [])}
    faltan = usados - set(plan.get("sonidos", {}))
    if faltan:
        sys.exit(f"efectos que nombran sonidos sin definir: {sorted(faltan)}")
    for i, (nombre, tipo, f) in enumerate(_cosas(plan)):
        ruta, seg = audio / f"{nombre}.mp3", float(f["segundos"])
        if ruta.is_file():
            continue
        previo = None if simular else _guardado(nombre, f)
        if previo:
            shutil.copyfile(previo, ruta)
            print(f"  {nombre}: de sonidos_ia/ (0 créditos)")
            continue
        if simular:
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"sine=frequency={220 + 60 * i}:duration={seg}",
                            "-q:a", "5", str(ruta)], check=True)
        elif tipo == "musica":
            ruta.write_bytes(_pide("/music", {"prompt": f["prompt"], "music_length_ms": int(seg * 1000), "force_instrumental": True}))
        else:
            ruta.write_bytes(_pide("/sound-generation", {"text": f["prompt"], "duration_seconds": seg, "prompt_influence": 0.5}))
        if not simular:
            _guarda(nombre, tipo, f, ruta)
        print(f"  {nombre}: {'simulado' if simular else 'generado'}")
    sonido = {"efectos": [{**{k: v for k, v in e.items() if k != "sonido"}, "archivo": f"audio/{e['sonido']}.mp3"}
                          for e in plan.get("efectos", [])]}
    if plan.get("musica"):
        sonido["musica"] = {"archivo": "audio/musica.mp3", "desde": 0, "db": 0}
    (destino / "sonido.json").write_text(json.dumps(sonido, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) > 1 and sys.argv[1] == "plan":
        d = json.loads(_pide("/user/subscription"))
        print(f"plan {d.get('tier')} · usados {d.get('character_count')} de {d.get('character_limit')} créditos")
        return
    if len(sys.argv) > 1 and sys.argv[1] == "lista":
        for ficha in sorted(PROPIA.glob("*.json")):
            d = json.loads(ficha.read_text(encoding="utf-8"))
            print(f"{ficha.stem:16} {d['tipo']:7} {float(d['segundos']):5.1f} s  {d['prompt']}")
        return
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    video = Path(sys.argv[1]).resolve()
    plan = json.loads((video / "sonido_ia.json").read_text(encoding="utf-8"))
    if "--calcular" in sys.argv:
        coste(plan, video / "audio")
    elif "--simular" in sys.argv:
        sim = video / "tmp" / "sim"
        shutil.rmtree(sim, ignore_errors=True)
        sim.mkdir(parents=True)
        shutil.copytree(video / "voz", sim / "voz")
        shutil.copyfile(video / "encargo.json", sim / "encargo.json")
        genera(video, plan, sim, True)
        r = subprocess.run([sys.executable, str(Path(__file__).with_name("mezcla.py")), str(sim), "--solo-audio"])
        sys.exit(r.returncode)
    elif "--gastar" in sys.argv:
        coste(plan, video / "audio")
        genera(video, plan, video, False)
        print(f"✓ {video / 'sonido.json'}")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()

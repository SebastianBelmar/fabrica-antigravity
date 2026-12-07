# Fábrica Anti-Gravity

Fábrica de **shorts animados con IA** (vertical, menos de 60 s): le das una idea, un enlace o solo un nicho y una IA
(Antigravity, Claude Code u otra) investiga la historia, escribe el guion, genera la voz, monta las escenas 3D, elige música
y efectos y deja el vídeo listo para Shorts, TikTok y Reels, con su descripción y sus créditos.

Este repositorio es **solo la estructura base**: el motor, el panel, las herramientas y las instrucciones de las IAs. No
trae vídeos, renders, claves ni datos de nadie: los creas tú.

---

## Instalación rápida (Windows)

### 1. Requisitos

| Qué | Para qué | Cómo |
|---|---|---|
| **Python 3.10+** | orquestador, panel y herramientas (no hay `pip install`: solo biblioteca estándar) | `winget install Python.Python.3.11` |
| **Node.js 20+** | el motor de render (HyperFrames se baja solo con `npx` la primera vez) | `winget install OpenJS.NodeJS.LTS` |
| **ffmpeg** (con `ffprobe`) | mezcla y montaje | `winget install Gyan.FFmpeg` |
| **Git** | clonar el repositorio | `winget install Git.Git` |
| **Clave de ElevenLabs** | voz, y música/efectos IA | [elevenlabs.io](https://elevenlabs.io) → Developers → API keys |
| Una IA de código (Antigravity, Claude Code…) | es el "director" de cada vídeo | la que prefieras |
| Una GPU *(recomendado, no obligatorio)* | el render es WebGL y corre **en tu propio PC**: con GPU un short tarda minutos; sin GPU, Chrome pinta por software en el procesador (mucho más lento, ver abajo) | opcional |
| `numpy` *(opcional)* | control extra de fotogramas sueltos | `pip install numpy` |

**¿Y sin GPU?** El render local no exige NVIDIA ni tarjeta dedicada. Sin tarjeta, Chrome usa SwiftShader (WebGL en el
procesador) y el motor baja solo la calidad. Es unas 100 veces más lento por fotograma (medido: 2 s frente a 20 ms), así que un
short de 58 s puede tardar del orden de una hora, y `manos.py` corta el render final a los 40 minutos (`limite` en
`render_local`, súbelo si lo necesitas). El render completo por software no está probado; el proyecto solo se probó en
Windows 11 con una RTX 3060 Ti. Alquilar GPU en vast.ai (`--vast`) es opcional.

Cierra y vuelve a abrir la terminal tras instalar para que `python`, `node` y `ffmpeg` queden en el PATH. Compruébalo:

```powershell
python --version; node --version; ffmpeg -version
```

### 2. Clonar y poner tu clave

```powershell
git clone https://github.com/SebastianBelmar/fabrica-antigravity.git
cd fabrica-antigravity
copy claves.env.example claves.env
notepad claves.env
```

En `claves.env` sustituye `pon_aqui_tu_clave` por tu clave de ElevenLabs:

```
ELEVENLABS_API_KEY=tu_clave_real
```

`claves.env` está en `.gitignore` (igual que cualquier otro `.env`): **no se sube nunca al repositorio**. Comprueba que la
fábrica la ve (no muestra el valor, solo los 4 últimos caracteres):

```powershell
python herramientas/claves.py
```

*(Opcional)* `VAST_API_KEY=...` en el mismo fichero solo si quieres renderizar en máquinas de [vast.ai](https://vast.ai)
(`--vast`) en vez de en tu GPU.

### 3. Arrancar

**Panel web** (crear encargos, ver el progreso de cada vídeo):

```powershell
python panel/servidor.py
```

o doble clic en `Abrir Fabrica.cmd`. Se abre en <http://127.0.0.1:8420>; la primera vez te pide crear una contraseña.

**Desde la terminal** (sin panel):

```powershell
python fabrica.py nuevo mi-primer-video --idioma es-ES --nicho "ciencia curiosa" --idea "por qué el cielo es azul"
python fabrica.py contexto mi-primer-video
python fabrica.py preparar mi-primer-video
```

`nuevo` crea `videos/mi-primer-video/` (esa carpeta no existe hasta que creas el primer vídeo) con su encargo, su escena,
su `ESTADO.md` y su `PROMPT_ANTIGRAVITY.md`. Abre la carpeta del proyecto en tu IA y dile que siga ese prompt.

---

## Si eres una IA y acabas de clonar este repositorio

Lee en este orden y no te saltes nada:

1. `AGENTS.md` (o `GEMINI.md` si eres Antigravity, `CLAUDE.md` si eres Claude Code): las reglas que valen siempre.
2. `CONTEXTO.md`: arquitectura y protocolo de traspaso entre IAs.
3. `formato/BIBLIA.md`: qué hace que el formato funcione (guion, imagen, sonido) y la lista de comprobación.
4. `.agents/skills/short-animado/SKILL.md` (o `.claude/skills/short-animado/SKILL.md`): el procedimiento de un vídeo, en
   8 puertas, de la idea al máster. Los subagentes especialistas están en `.agents/agents/` (o `.claude/agents/`).
5. `motor/API.md`: la API del motor de render.

Pasos para dejar el entorno listo:

1. Verifica requisitos: `python --version`, `node --version`, `ffmpeg -version`. Si falta alguno, instálalo (tabla de arriba).
2. Si no existe `claves.env`, cópialo de `claves.env.example` y **pide al usuario que ponga su `ELEVENLABS_API_KEY`**.
3. Comprueba la clave con `python herramientas/claves.py`.
4. Prueba que el orquestador responde: `python fabrica.py estado`. Con la carpeta `videos/` vacía o inexistente, no lista nada.
5. Crea el primer vídeo con `python fabrica.py nuevo ...` y sigue el `SKILL.md`.

Reglas que importan al clonar:

- **Nunca abras, leas, imprimas ni subas `claves.env` ni ningún `.env`.** Las herramientas leen la clave solas con
  `herramientas/claves.py`.
- En Windows el intérprete es `python` (no `python3`) y las órdenes se lanzan desde la raíz del repositorio.
- Lo que cuesta dinero se usa con cabeza: `python herramientas/sonido_ia.py` siempre con `--calcular` y `--simular` antes
  de `--gastar`; la voz (`voz.py`) gasta caracteres.
- Ningún vídeo llega a 60 s (tope de `59.5` s, garantizado por `voz.py`, `mezcla.py` y `hoja.py qa`).
- Un vídeo vive en su carpeta `videos/<nombre>/` y no se escribe fuera de ella; el estado se anota en su `ESTADO.md`.

---

## Qué NO viene en el repositorio (y por qué)

| Se queda fuera | Motivo |
|---|---|
| `claves.env` y cualquier `.env` | tus claves son tuyas |
| `videos/` | los vídeos, renders y proyectos de cada usuario |
| `sonidos_ia/` | caché de música/efectos IA que generas con tu cuenta |
| `sonidos/`, `biblioteca/` | biblioteca de sonido de varios GB (opcional: sin ella, `sonido_ia.py` genera con ElevenLabs) |
| `panel/datos/`, `cupo.jsonl` | contraseña, ajustes y gasto del panel de cada usuario |
| `formato/referencias/` | material de estudio privado |
| `motor/demo/renders/`, `motor/demo/fotos*/` | salidas de las pruebas del motor |

## Cómo está hecho

- `fabrica.py`: orquestador. Crea un vídeo, mantiene su estado en disco y prepara el prompt para la IA que lo produce.
- `panel/`: panel web local (Python estándar + HTML/CSS/JS sin compilar).
- `motor/`: el motor de render (three.js sobre HyperFrames): mundos 3D de dibujos, personajes, cámara y subtítulos.
- `herramientas/`: voz (`voz.py`, ElevenLabs), sonido (`sonido_ia.py`, `sonido.py`), fotos de comprobación (`fotos.py`),
  render (`manos.py`), mezcla (`mezcla.py`), hoja de control (`hoja.py`) e idiomas (`idiomas.py`).
- `formato/`: la biblioteca del formato y la plantilla de estado.
- `.agents/` y `.claude/`: skill y subagentes para Antigravity y para Claude Code.

## Créditos

three.js (MIT), las tipografías Nunito y Noto Sans (SIL OFL 1.1), las banderas de flag-icons (MIT) y los iconos de marca de
Simple Icons (CC0) y de cada servicio. Las marcas son de sus dueños. Detalle en `motor/CREDITOS.md`.

> **Nota:** `panel/instalar.sh` y `panel/empaquetar.py` son el instalador para una VPS Ubuntu del proyecto original y apuntan a
> servidores que no son de este repositorio. Para uso local en Windows no los necesitas: usa los pasos de arriba.

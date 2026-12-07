# Contexto vivo del proyecto (`fabrica-antigravity`)

Fábrica de shorts configurada para operar con **Antigravity** y permitir alternar con otras IAs (Claude Code, OpenCode, etc.) manteniendo el progreso y las decisiones en disco.

## Estado actual de la arquitectura

- **Entorno**: Windows local, sin Docker. `ffmpeg` instalado; render local en GPU (HyperFrames via `herramientas/manos.py`; `--vast` opcional).
- **Voz**: `herramientas/voz.py` migrado a **ElevenLabs** (salida `voz/voz.wav` 44,1 kHz mono y `voz/palabras.json` `[{i, texto, ini, fin}]`, tope `59.5` s).
- **Música y efectos**:
  - `herramientas/sonido_ia.py` (ElevenLabs + caché local `sonidos_ia/`; usar `--calcular` y `--simular` antes de `--gastar`).
  - `herramientas/sonido.py` (biblioteca opcional `sonidos/`, no incluida en el repositorio).
- **Orquestación y panel**:
  - `fabrica.py` soporta modo **Antigravity** por defecto (`nuevo`, `preparar`, `contexto`, `estado`, `seguir`, `producir`, `lanzar`) y modo compatible con `claude` si se pasa `--ia claude`.
  - `panel/` adaptado para crear encargos, ver progreso y preparar prompts/contexto de Antigravity sin exigir una cuenta de Claude conectada cuando el modelo elegido es `antigravity`.

## Cómo retomar un vídeo sin perder contexto ni tiempo

1. Desde terminal o desde la IA activa, ejecuta:
   `python fabrica.py contexto <nombre>`
2. Lee (o deja que la IA lea) `videos/<nombre>/ESTADO.md` y `videos/<nombre>/PROMPT_ANTIGRAVITY.md` (si existe).
3. Al avanzar de puerta o antes de cambiar de IA, actualiza `videos/<nombre>/ESTADO.md` con:
   - Puerta actual y checklist de puertas
   - Decisiones ya tomadas (gancho, guion, reparto, platós, cambios aplicados)
   - Siguiente paso exacto

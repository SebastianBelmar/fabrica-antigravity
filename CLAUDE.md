# La fábrica de shorts (compatibilidad Claude Code + Multi-IA)

Las reglas universales, el mapa actual del proyecto y el protocolo unificado de contexto viven en `AGENTS.md` y `CONTEXTO.md`. Este archivo sincroniza a Claude Code con ese mismo flujo para que puedas alternar entre Antigravity y Claude Code sobre la misma carpeta sin perder el progreso.

## Diferencias operativas actuales (respecto a la versión original)

- **Voz**: `herramientas/voz.py` usa **ElevenLabs** (no Cartesia).
- **Sonido**: usa `herramientas/sonido.py` si `sonidos/sonido.db` está en disco, y `herramientas/sonido_ia.py` (ElevenLabs + caché `sonidos_ia/`) cuando falten efectos o no esté la biblioteca.
- **Render**: corre en la GPU local de este PC (`python herramientas/manos.py render V`); `--vast` es opcional.
- **Estado y traspaso**: antes de empezar o retomar un vídeo, ejecuta `python fabrica.py contexto <nombre>` y lee `videos/<nombre>/ESTADO.md`. Al cerrar cada puerta o pausar, actualiza `videos/<nombre>/ESTADO.md` indicando `Última IA: Claude` y la siguiente acción exacta.

## Mapa rápido para Claude Code

- Reglas comunes y protocolo multi-IA: `AGENTS.md` y `CONTEXTO.md`
- Formato: `formato/BIBLIA.md`
- Procedimiento: `.claude/skills/short-animado/SKILL.md` (mantener alineado con `.agents/skills/short-animado/SKILL.md`)
- Subagentes: `.claude/agents/` (`verificador`, `constructor-plato`, `montador-acto`, `sonidista`, `critico`)
- Motor: `motor/API.md`
- En Windows el intérprete es `python` (no `python3`).

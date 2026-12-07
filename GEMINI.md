# Configuración de Antigravity — Fábrica de YouTube

Las reglas generales, el mapa del repositorio y el protocolo multi-IA viven en `AGENTS.md` (también cargado automáticamente). Léelo junto con `CONTEXTO.md` al comenzar una sesión nueva.

## Cómo opera esta fábrica en Antigravity

- **Skill principal**: carga `.agents/skills/short-animado/SKILL.md` siempre que se cree, continúe, corrija o rehaga un vídeo en `videos/<nombre>/`.
- **Retomar rápido sin gastar contexto**: antes de abrir archivos sueltos de un vídeo, ejecuta:
  `python fabrica.py contexto <nombre>`
  Si el usuario creó el encargo desde el panel o CLI, revisa también `videos/<nombre>/PROMPT_ANTIGRAVITY.md` si existe.
- **Mapeo de herramientas en Antigravity**:
  - Archivos: usa `read_file` (también sirve para inspeccionar directamente las hojas de contactos `.jpg` y fotos `.png` de `fotos.py`, `banco.mjs` y `hoja.py`), `write_file` y `edit_file`.
  - Terminal en Windows (PowerShell 5.1): usa `run_command`. No uses sintaxis exclusiva de bash (`&&`, `wc -w`, `pgrep`, `cat <<'EOF'`, `: > fichero`); usa `;`, `python` y cmdlets de PowerShell.
  - Investigación web: usa `search_web` para fuentes e ideas.
- **Subagentes especialistas (`.agents/agents/`)**:
  - Los 5 especialistas son `verificador`, `constructor-plato`, `montador-acto`, `sonidista` y `critico`.
  - La primera vez que necesites uno en la conversación, lee su ficha en `.agents/agents/<nombre>.md` y regístralo con `define_subagent` (con `EnableWriteTools: true`).
  - Lanza tareas independientes en paralelo con `invoke_subagent` en un mismo turno y **termina el turno sin más llamadas a herramientas** para recibir automáticamente sus respuestas (nunca hagas polling en bucle).
- **Traspaso al terminar o pausar**:
  - Actualiza `videos/<nombre>/ESTADO.md` dejando `Última IA: Antigravity` y el siguiente paso exacto para que tú (o cualquier otra IA como Claude Code / OpenCode) pueda retomar en el mismo punto.

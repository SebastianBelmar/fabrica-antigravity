# La fábrica de shorts (Multi-IA)

Sistema que produce shorts animados narrados (personajes 2D en un mundo 3D de dibujos, menos de 60 s) a partir de una idea, un enlace o solo un nicho. El render corre en la GPU local de este PC (HyperFrames / `manos.py`; `--vast` es opcional). La voz y la música/efectos IA usan ElevenLabs.

Este proyecto está configurado para operar tanto desde **Antigravity** como desde **Claude Code** u otra IA compatible, compartiendo el mismo estado de progreso y traspaso en disco para no perder contexto al cambiar de sesión o de herramienta.

## El mapa

| Qué | Dónde |
|---|---|
| Contexto vivo del proyecto (estado general, cambios recientes, pendientes) | `CONTEXTO.md` |
| Reglas específicas de Antigravity / Claude Code | `GEMINI.md` / `CLAUDE.md` |
| Lo que hace que el formato funcione: guion, imagen, sonido y checklist | `formato/BIBLIA.md` |
| Material de estudio propio (si existe; se estudia, nunca se copia) | `formato/referencias/` |
| El procedimiento de un vídeo (8 puertas, de la idea al máster) | `.agents/skills/short-animado/SKILL.md` (y `.claude/skills/short-animado/SKILL.md`) |
| Los cinco subagentes especialistas (`verificador`, `constructor-plato`, `montador-acto`, `sonidista`, `critico`) | `.agents/agents/` (y `.claude/agents/`) |
| El motor de render (`three.js` sobre HyperFrames) | `motor/API.md` |
| Herramientas Python (`voz.py` ElevenLabs, `sonido.py` biblioteca, `sonido_ia.py` ElevenLabs, `fotos.py`, `manos.py`, `mezcla.py`, `hoja.py`, `idiomas.py`) | `herramientas/*.py` (ayuda al inicio de cada archivo) |
| Los vídeos (uno por carpeta) y su estado vivo | `videos/<nombre>/` y `videos/<nombre>/ESTADO.md` |
| Orquestador y continuidad de contexto entre IAs | `python fabrica.py` (`nuevo`, `contexto`, `preparar`, `estado`, `seguir`, `producir`) |
| Panel web local | `Abrir Fabrica.cmd` o `python panel/servidor.py` |

## Reglas que valen siempre

- **Un vídeo vive en su carpeta** (`videos/<nombre>/`) y quien lo hace no escribe fuera de ella. El motor de `motor/` no se toca desde un vídeo: cada vídeo lleva su copia en `escena/motor/`, y las mejoras necesarias al motor se anotan en `INFORME.md`.
- **Nada de la referencia se copia**: ni frases, ni personajes, ni planos, ni se nombra su canal.
- **Lo que se afirma es verdad** y tiene fuente comprobada en `investigacion.md`.
- **Las claves no se leen ni se enseñan**: nunca abrir `claves.env`; las herramientas las leen solas mediante `herramientas/claves.py`.
- **Lo que cuesta dinero se usa con cabeza y se apunta**: llamadas/caracteres de voz (`voz.py`), créditos de `sonido_ia.py` (siempre `--calcular` / `--simular` antes de `--gastar`, reutilizando `sonidos_ia/`), y máquinas si se usa `--vast` (`python herramientas/manos.py limpiar`).
- **En Windows el intérprete es `python`** (nunca `python3`), y las órdenes se ejecutan desde la raíz de la fábrica (la carpeta donde clonaste el repositorio).
- **Ningún vídeo llega a 60 s** (tope de `59.5` s en `encargo.json`), garantizado por `voz.py`, `mezcla.py` y `hoja.py qa`.
- **La atribución de música/efectos** de `sonidos/` va en `renders/descripcion.txt`, nunca dentro del vídeo.

## Protocolo obligatorio de contexto y traspaso entre IAs

Para evitar releer todo o rehacer trabajo al retomar un vídeo en una sesión nueva o cambiar de IA:

1. **Al iniciar o retomar cualquier vídeo**:
   - Ejecuta `python fabrica.py contexto <nombre>` (o lee `CONTEXTO.md` y `videos/<nombre>/ESTADO.md`).
   - Toma ese resumen + los artefactos ya existentes en disco como fuente de verdad; **no rehagas ni re-leas puertas ya cerradas** salvo que una puerta siguiente exija corregir algo.
2. **Formato estándar de `videos/<nombre>/ESTADO.md`** (actualizar al pasar cada puerta y antes de pausar/cerrar):
   - **Resumen rápido**: última IA usada, fecha/hora, puerta actual (0–8), estado (`en_curso` / `pausado` / `bloqueado` / `terminado`) y **siguiente acción exacta**.
   - **Puertas**: checklist `[x]` / `[ ]` de las 8 puertas.
   - **Decisiones tomadas**: gancho elegido, tono, personajes/reparto, platós, recortes de guion (para que la siguiente IA no los rediscuta).
   - **Archivos clave**: rutas generadas y verificadas.
   - **Gasto y recursos**: llamadas a voz, créditos `sonido_ia`, renders realizados.
   - **Notas para la próxima IA / Bloqueos**: qué falta exactamente o qué fallo quedó pendiente.
3. **Al cambiar algo global del proyecto** (motor, herramientas, flujos): actualiza `CONTEXTO.md`.

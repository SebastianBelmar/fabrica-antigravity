---
name: short-animado
description: Procedimiento completo de la fábrica de shorts para producir o continuar un short animado narrado (personajes 2D en mundo 3D de dibujos, < 60 s, subtítulos palabra a palabra) en `videos/<nombre>/`: investigación, guion, voz ElevenLabs, plan de planos, platós, actos, sonido, previa, crítica, máster y QA usando Antigravity y manteniendo el estado multi-IA.
---

# Hacer un short animado (Antigravity)

Trabajas desde la raíz de la fábrica (la carpeta donde clonaste el repositorio). `V` es la carpeta de tu vídeo: `videos/<nombre>/`. Decides con criterio autónomo usando esta skill y `formato/BIBLIA.md`, y dejas cada decisión y avance escritos en `V/ESTADO.md`.

## Paso 0 · Retomar contexto sin desperdiciar tokens

**Antes de empezar o reexplorar archivos**:
1. Ejecuta `python fabrica.py contexto <nombre>` con `run_command` (o lee `V/ESTADO.md` y `V/encargo.json` si ya sabes la puerta).
2. Si existe `V/PROMPT_ANTIGRAVITY.md` (preparado por el panel o `fabrica.py`), léelo.
3. Lee `formato/BIBLIA.md` una sola vez (si no conoces las reglas de la puerta en curso) y, a partir de la puerta 4, consulta `motor/API.md` de forma dirigida (con `StartLine`/`EndLine` o búsqueda con PowerShell `Select-String`, sin releerlo entero en cada turno). Su demo `motor/demo/` es un ejemplo completo funcional.
4. **No rehagas ni re-leas puertas ya cerradas** en `V/ESTADO.md` si sus archivos ya existen y cumplen los criterios.

## Cómo se trabaja aquí (reglas de Antigravity y multi-IA)

- **Ocho puertas, en orden.** Cada una deja artefactos concretos en `V/` y no se pasa a la siguiente hasta cumplir sus criterios. Si una puerta no se puede pasar, se vuelve a la anterior y se corrige.
- **`V/ESTADO.md` siempre al día**: al pasar cada puerta (o antes de pausar/terminar), actualiza `V/ESTADO.md` con este formato estándar para que Antigravity o cualquier otra IA pueda retomar al instante:
  - `## Resumen rápido`: Última IA (`Antigravity`), fecha/hora, puerta actual (`0`–`8`), estado (`en_curso` / `pausado` / `terminado`) y **siguiente acción exacta**.
  - `## Puertas`: checklist `[x]` / `[ ]` de Puerta 1 a Puerta 8.
  - `## Decisiones tomadas`: gancho elegido, tono, reparto, platós, ajustes de guion.
  - `## Archivos clave`: rutas ya generadas.
  - `## Gasto y recursos`: llamadas a voz, créditos `sonido_ia`, renders.
  - `## Notas para la próxima IA / Bloqueos`.
- **Tú diriges; lo paralelizable se reparte en subagentes.** La historia, el guion, el plan de planos y la revisión final son tuyos. Para buscar historias, verificar hechos, levantar platós, montar actos, poner sonido y hacer las críticas:
  1. Lee la ficha del especialista en `.agents/agents/<nombre>.md` (`verificador`, `constructor-plato`, `montador-acto`, `sonidista`, `critico`).
  2. Regístralo una vez en la conversación con `define_subagent` (`EnableWriteTools: true`).
  3. Lanza los subagentes independientes en **paralelo** en el mismo turno con `invoke_subagent` (pasando en `Prompt` el encargo completo: vídeo `V`, ficheros a leer, qué dejar y dónde), y luego **termina tu turno sin más llamadas a herramientas** para que Antigravity te despierte automáticamente cuando respondan. Nunca hagas polling en bucle.
  4. Al volver, verifica tú lo que dejaron antes de dar la puerta por pasada.
- **Inspección visual directa**: `read_file` puede abrir directamente imágenes `.png` y `.jpg`. Mira siempre las hojas de contactos (`fotos.py --hoja`, `hoja.py`) y fotos de banco (`banco.mjs`) antes de aprobar una escena o un render.
- **Lo que cuesta dinero**:
  - Cada llamada a `voz.py` gasta créditos de ElevenLabs (máximo 4 por vídeo: ajusta el guion antes de locutar).
  - `sonido_ia.py --gastar` gasta créditos de ElevenLabs (ejecuta siempre `--calcular` y `--simular` antes, y reutiliza `sonidos_ia/`).
  - El render corre en la GPU local de este PC (`0 $` con `manos.py`; `--vast` es opcional). Máximo 2 previas, 1 final y 1 de repuesto.
  - Las fotos con `fotos.py` no cuestan dinero, pero cada tanda abre un navegador: pide en **una sola tanda** todo lo que quieras mirar (`--at a,b,c`, `--planos`) y usa `--hoja` en vez de fotos sueltas.
- **No escribes fuera de `V/`** (salvo actualizar `CONTEXTO.md` si cambia algo global, o `sonidos_ia/` vía `sonido_ia.py`). `V/escena/motor/` es tu copia del motor: si tiene un bug bloqueante, corrígelo ahí y anótalo con fichero y cambio en `V/INFORME.md`.
- **Windows / PowerShell 5.1**: el intérprete es `python` (nunca `python3`). Usa `;` en vez de `&&`, no uses `wc -w`, `pgrep`, `: > fichero` ni `cat <<'EOF'`. Temporales desechables en `V/tmp/`, no en `/tmp`. Para órdenes largas (render de 5 a 20 min), espera el resultado o usa `NotificationTimeoutSeconds`.

---

## Puerta 1 · La historia (deja `V/investigacion.md`)

Según lo que traiga `V/encargo.json`:
- **Una idea**: investiga con `search_web` hasta saber qué pasó de verdad.
- **Una fuente** (`fuente_url` o `fuente_fichero`): léela entera (`read_file` o `search_web` / Python si es URL). Si es vídeo, trabaja con fuentes escritas sobre él.
- **Solo un nicho**: propón al menos **cinco** historias distintas (puedes lanzar 2–3 subagentes de investigación en paralelo), puntúalas con los cuatro requisitos del § 3.1 de `formato/BIBLIA.md` y quédate con la mejor (deja las descartadas en una línea cada una).

Comprueba el hecho central, el mecanismo y cada cifra en **dos fuentes independientes** y escribe `V/investigacion.md`: historia en cinco líneas; los cuatro requisitos (acto absurdo, quién se ríe, mecanismo y comparación cotidiana, remate); lo comprobado con enlaces; y lo que es leyenda o incierto.

**No pasa si**: falta alguno de los cuatro requisitos o el hecho central tiene una sola fuente.
*(Actualiza `V/ESTADO.md` al pasar).*

---

## Puerta 2 · El guion (deja `V/guion.txt`, `V/guion.md` y `V/verificacion.md`)

1. Si existe `formato/referencias/`, estudia `ganchos.md` y dos o tres guiones de `transcripciones.md` sin copiar ninguna frase. Si no existe, usa la tabla de ganchos de `formato/BIBLIA.md` (§ 3.2).
2. Escribe **tres ganchos** de moldes distintos y elige el que más promete con menos palabras.
3. Redacta el guion según `formato/BIBLIA.md` (§ 3.3 y § 3.6) directamente en el idioma del encargo (no traducido).
4. `V/guion.txt`: **solo lo que dice la voz, una frase por línea**, sin acotaciones ni títulos. Las cifras en letra («doce metros», «thirty-nine feet»).
5. Cuenta las palabras exactas con Python:
   `python -c "from pathlib import Path; print(len(Path('videos/<nombre>/guion.txt').read_text(encoding='utf-8').split()))"`
6. `V/guion.md`: los tres ganchos y por qué ganó uno, el guion con el tramo de cada frase (gancho, situación, burla, escalada, pregunta, mecanismo, remate) y la cuenta exacta de palabras.
7. Lanza al subagente **`verificador`** con el nombre del vídeo y aplica sus correcciones (`V/verificacion.md`).

**No pasa si**: tiene menos de 190 o más de 220 palabras (en `es-MX`/LatAm: 185 a 212); la primera frase no se entiende sola o no es un hecho paradójico; falta la burla en boca de un personaje, la pregunta, el mecanismo con su comparación o el remate; la última frase no es el remate; o el verificador dice «no se sostiene».
*(Actualiza `V/ESTADO.md` al pasar).*

---

## Puerta 3 · La voz (deja `V/voz/voz.wav` y `V/voz/palabras.json`)

```powershell
python herramientas/voz.py V --idioma <el_del_encargo>
```
*(Si `encargo.json` fija `voz`, pásale `--voz <nombre>`. Para listar voces: `python herramientas/voz.py voces` o `python herramientas/idiomas.py voces <acento>`).*

`voz.py` usa **ElevenLabs** y genera `V/voz/voz.wav` (44,1 kHz mono) y `V/voz/palabras.json` (`[{i, texto, ini, fin}]`). **Todo lo demás se sincroniza con el índice `i` de la palabra**, nunca con segundos escritos a mano.

- Lee `V/voz/palabras.json`: si una cifra o nombre salió partido o raro, corrige `guion.txt` como suena y vuelve a locutar.
- **Tope `< 60 s`** (`duracion_max` en `encargo.json`, por defecto `59.5`): si se pasa por poco, `voz.py` acelera hasta x1,12 sin cambiar el tono; si no cabe, sale con error y dice cuántas palabras sobran (recorta una frase de la escalada y vuelve a locutar). Si dura menos de 55 s, añade una frase.
- Si apretó más de x1,2, sonará atropellada: recorta una frase o cambia de voz.
- Reajustar ritmo (`--pps`, `--pausa-max`) no gasta créditos y cambia los segundos pero **no los índices `i`**.

**No pasa si**: la duración final no está dentro del rango válido (en general 55–59,5 s) o el ritmo queda por debajo de 3,5 palabras/s.
*(Actualiza `V/ESTADO.md` al pasar).*

---

## Puerta 4 · El plan de planos (deja `V/planos.md`)

Con `motor/API.md` (§ 14 y catálogo del kit) delante, crea una tabla con **una fila por plano** cubriendo todas las palabras del guion sin huecos:

`| Plano | Palabras (de i a i) | Segundos | Lo que dice | Plató y luz | Lo que se ve (literal) | Personajes y su cara | Cámara y transición | Efecto en pantalla | Sonido |`

Reglas (`formato/BIBLIA.md` § 5):
- **15 a 25 planos**, de 1,5 a 4,5 s cada uno (ninguno > 5 s). El gancho (2–4 s) enseña el acto absurdo desde el primer fotograma.
- **5 a 8 platós**; se vuelve a un plató cuando la historia vuelve ahí. Al menos **dos cambios de luz** con sentido.
- Cada plano enseña lo que dice su frase con el objeto clave en foco.
- Movimiento y reacción en cada plano; quién habla cuando hay diálogo.
- Franja de subtítulos libre (**62 % a 78 % de altura**): sin caras ni objetos clave ahí.
- Pide elementos usando los nombres exactos de `motor/API.md`; marca como piezas nuevas solo lo imprescindible.
- Al final de `V/planos.md`:
  - **Platós**: sitio, luz, piezas (kit + nuevas), **marcas con nombre**, `id` de objetos móviles, planos que lo usan y cámaras.
  - **Reparto**: nombre (una palabra), color, sombrero, rasgo distintivo (color exclusivo para el protagonista).
  - **Actos**: 4 o 5 bloques contiguos (`acto1`, `acto2`…) con sus números de plano.

**No pasa si**: hay < 15 planos, alguna palabra sin plano, > 5 s sin cambio visual o un solo ánimo de luz en todo el vídeo.
*(Actualiza `V/ESTADO.md` al pasar).*

---

## Puerta 5 · La escena (deja `V/escena/` montada, con sus fotos)

**5.1 · Preparación base (tú)**:
- Verifica que los nombres de `planos.md` coinciden con `motor/API.md`.
- En `V/escena/index.html`, fija `data-duration` = `fin` de la última palabra + `0.1`.
- Escribe `V/escena/reparto.js` (`export default { ... }`).
- Escribe `V/escena/historia.js` importando reparto, platós y actos y llamando a `crearCorto({ duracion, palabras: './palabras.json', platos, reparto, planos: [...acto1, ...] })`.
- Si una pieza nueva se repite en varios platós, escríbela tú en `V/escena/piezas/<pieza>.js` antes de lanzar constructores.
- Crea esqueletos mínimos de cada plató y cada acto para comprobar que `python herramientas/fotos.py V --at 1` saca imagen y no pantalla negra.

**5.2 · Platós y sonido en paralelo** (un solo turno lanzando `invoke_subagent`):
- Un **`constructor-plato`** por cada plató (con su ficha completa de `planos.md`). Recuerda exigir prefijo del plató en todas las piezas que registre (`<plato>-<pieza>`) para no tumbar el kit.
- Un **`sonidista`** en paralelo (ejecuta la Puerta 6 mientras tanto).
- Al recibir sus respuestas, inspecciona con `read_file` todas las fotos de `V/escena/fotos-banco/<plato>/` y actualiza en `planos.md` cualquier marca o `id` ajustado.

**5.3 · Actos en paralelo** (un solo turno lanzando `invoke_subagent`):
- Un **`montador-acto`** por cada acto (con sus números de plano).

**5.4 · Ensamblar y verificar (tú)**:
```powershell
python herramientas/fotos.py V --tiempos
python herramientas/fotos.py V --planos --nombre todos
python herramientas/fotos.py V --de 0 --a 3.5 --fps 8 --nombre gancho
python herramientas/fotos.py V --comprobar
```
Inspecciona con `read_file` la hoja `V/fotos/hoja-todos.jpg` y `V/fotos/hoja-gancho.jpg` (y cualquier plano dudoso a tamaño completo): continuidad entre actos, protagonista consistente, escala, franja 62–78 % libre, luz y contraste, tinta visible y subtítulo legible.

**No pasa si**: `--comprobar` falla, hay < 15 planos o alguno > 5 s, o algún plano suspende la lista visual.
*(Actualiza `V/ESTADO.md` al pasar).*

---

## Puerta 6 · El sonido (deja `V/sonido.json` y `V/audio/mezcla.wav`)

Lo ejecuta el `sonidista` en paralelo durante 5.2:
- Si `sonidos/sonido.db` existe, usa `herramientas/sonido.py`; si no existe o falta algún sonido, usa `herramientas/sonido_ia.py` (reutilizando `sonidos_ia/` y pasando `--calcular` / `--simular` antes de `--gastar`).
- Verifica al volver que haya música, 18–25 efectos anclados a palabras `i` donde ocurre algo visible, y que `python herramientas/mezcla.py V --solo-audio` salga a −14 LUFS sin avisos. Si al montar los actos cambió el índice `i` de algún evento, corrige `V/sonido.json` y remezcla.

**No pasa si**: falta música, hay < 10 efectos o `mezcla.py` emite avisos.
*(Actualiza `V/ESTADO.md` al pasar).*

---

## Puerta 7 · La previa y la crítica (deja `V/renders/previa.mp4` y `V/critica-*.json`)

```powershell
python herramientas/manos.py render V --previa
python herramientas/mezcla.py V --render V/renders/previa.mp4
python herramientas/hoja.py V/renders/previa.mp4 --fps 2 -o V/renders/hojas
```
1. Mira con `read_file` todas las hojas de `V/renders/hojas/` según el checklist de Puerta 5 + ritmo.
2. Lanza **tres subagentes `critico` en paralelo** (uno por enfoque: `guion`, `imagen`, `tecnico`, todos con `vuelta 1`).
3. Consolida sus cambios por impacto sin duplicados y **aplícalos tú** directamente en los ficheros de actos/sonido (solo re-llama a `montador-acto` si hay que rehacer un acto entero). Verifica lo tocado con `--hoja` del tramo.
4. **Segunda previa/crítica solo si algún veredicto fue `rehacer`** (y solo con el crítico que dio `rehacer`, usando `vuelta 2`). Antes, aparta la primera vuelta en `V/renders/previa1/` (usando PowerShell `New-Item -ItemType Directory -Force` y `Move-Item`) y anótalo en `ESTADO.md`. **Máximo 2 vueltas.**

**No pasa si**: falla el render o alguna crítica final sigue en `rehacer`.
*(Actualiza `V/ESTADO.md` al pasar).*

---

## Puerta 8 · El máster (deja `V/renders/<nombre>.mp4`, `V/renders/descripcion.txt` y `V/INFORME.md`)

```powershell
python herramientas/manos.py render V
python herramientas/mezcla.py V
python herramientas/hoja.py qa V/renders/<nombre>.mp4
python herramientas/hoja.py V/renders/<nombre>.mp4 --fps 2 -o V/renders/hojas-final
python herramientas/manos.py limpiar
```
1. Inspecciona con `read_file` las hojas finales del máster.
2. Completa `V/renders/descripcion.txt`: arriba, 3 títulos posibles (< 60 caracteres, sin clickbait falso) y descripción de 2 líneas en el idioma del vídeo; debajo, los créditos generados por la mezcla.
3. Escribe `V/INFORME.md` con: historia/gancho y fuentes; medidas (palabras, duración, planos, platós, luces, efectos); gasto (voz, créditos `sonido_ia`, `manos.py gasto --dias 1`, tiempos); resumen de críticas y cambios aplicados/descartados; fallos encontrados y mejoras propuestas para `motor/` o esta skill.
4. Actualiza `V/ESTADO.md` marcando todas las puertas `[x]` y estado `terminado`.

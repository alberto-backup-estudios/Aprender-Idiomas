# Especificación: web para seguir mis planes de idiomas

> **Para Claude Code:** este documento es la especificación completa de la app. Léelo entero antes de escribir código. Empieza por la sección 2 (decisiones abiertas): pregúntale a Alberto las que sigan abiertas y, si no responde, usa el valor por defecto indicado. Construye por fases (sección 11) y no pases a la siguiente sin cumplir los criterios de aceptación de la anterior. Toda la interfaz va en **español**.

Versión 1 · 21 de diciembre de 2026 · Autor: Alberto

---

## 0. Decisiones de Alberto (21 de diciembre de 2026)

> **Esta sección manda** sobre el resto del documento cuando haya diferencias.

- **Dónde corre (cambia D1 a D4)**: Python + **Streamlit** en el computador, en dos PCs (oficina y casa). No se usa en el teléfono. Sin servidor, login, Next.js, Supabase ni Vercel. Se abre con `iniciar.bat`.
- **Datos (cambia la sección 6)**: archivos locales, uno por PC, donde solo se agregan líneas. Cada PC escribe el suyo y la app los lee juntos. Se comparten por Google Drive para escritorio, nunca por este repositorio.
- **IA (cambia D6, 8.5, 8.7 y 9.2)**: **sin API de Anthropic**. Los vídeos se ordenan con reglas (8.4); Claude los evalúa solo en sesiones que pida Alberto, con su suscripción. Sin tarea programada.
- **Vídeos (D5)**: se abren con un enlace a YouTube; la app no accede a la cuenta de YouTube de Alberto.
- **Zona horaria (D9)**: la del PC.
- **Repositorio**: público, por si a alguien le sirve. Sin datos de avance, claves ni correos.
- **Tarjetas (cambia D8)**: se estudian dentro de la app, sin instalar Anki. La repetición espaciada está en `tarjetas.py`, con 15 nuevas al día en el idioma que toca y solo repaso en el otro. Las maduras (21 días o más) se cuentan solas. Los mazos (Goethe A1 traducido al español y 4350 Palabras en italiano) están en Google Drive, no en este repositorio; `preparar_mazos.py` los convierte.
- **Explicaciones en español (28 de diciembre de 2026; cambia 5.2 y 5.5)**: las explicaciones van en español o en el idioma que se aprende, nunca en inglés. Salen Language Transfer y Coffee Break.
- **Qué escuchar (28 de diciembre de 2026)**: cada sesión tiene videos concretos en `escucha.json`, en lugar de enlaces a sitios generales.
- **Revisiones (28 de diciembre de 2026; cambia 5.4 y 7.3)**: Alberto escribe en español lo que entendió y Claude lo evalúa en una sesión, contra la transcripción del vídeo. El veredicto depende solo de lo que entendió; las tarjetas maduras se muestran como dato.
- **Sin cambios**: D7.

---

## 1. Contexto y objetivo

Alberto aprende **italiano** y **alemán** a la vez con un método propio basado en mucha escucha comprensible, vocabulario frecuente con repetición espaciada (Anki) y gramática mínima. Su meta en ambos idiomas es **entender** (escuchar y leer), no hablar con soltura.

Hoy los planes viven en dos documentos. La app debe:

1. Decirle cada día **qué idioma toca y qué hacer**.
2. **Registrar** sus sesiones y su avance.
3. **Mantener el plan al día**: avanzar de etapa, gestionar revisiones y proponer ajustes.
4. **Buscar vídeos en YouTube**, evaluarlos según su etapa y su meta, y **recomendárselos**, aprendiendo de sus valoraciones.

Usuario: una sola persona (Alberto). No hace falta multiusuario, pero el modelo de datos lleva `user_id` para no cerrar esa puerta.

Planes originales (fuente de verdad del contenido, resumidos en la sección 5):
- Italiano: https://claude.ai/artifact/JuVQXR5GrfAh2RXzrkSHbt
- Alemán: https://claude.ai/artifact/98k8Gi3SjMZjJFDoVzghiL

---

## 2. Decisiones abiertas (con valor por defecto)

| # | Decisión | Por defecto | Notas |
|---|---|---|---|
| D1 | Stack | **Next.js (App Router) + TypeScript + Tailwind** | Si Alberto usa otro stack habitualmente, usar el suyo y mantener esta especificación. |
| D2 | Base de datos y login | **Supabase** (Postgres + Auth con enlace mágico por email) | Solo su email puede entrar (variable `ALLOWED_EMAIL`). |
| D3 | Hosting | **Vercel** (plan gratuito) | Cron de Vercel para tareas programadas. |
| D4 | Uso en móvil | **Sí: diseño mobile-first + PWA instalable** | La usará sobre todo con el teléfono mientras escucha. |
| D5 | Clave de YouTube | Alberto la crea (pasos en la sección 9.1) | Sin clave, la sección de vídeos muestra solo los canales recomendados del plan. |
| D6 | Evaluación de vídeos con IA | **Sí, con la API de Anthropic, modelo `claude-opus-5-5`, esfuerzo `low`** | Coste estimado: céntimos a pocos dólares al mes. Alternativa sin coste: solo puntuación por reglas (sección 8.4). Alternativa más barata: `claude-haiku-5-5` si Alberto lo pide. |
| D7 | Transcripciones de YouTube | **Desactivadas en la v1** | La API oficial no deja descargar subtítulos de vídeos ajenos. Las librerías no oficiales se rompen a menudo; dejar como opción futura. |
| D8 | Integración con Anki | **Manual en la v1** (Alberto escribe cuántas tarjetas maduras tiene en cada revisión) | AnkiConnect solo funciona en el computador con Anki abierto; posible v2. |
| D9 | Zona horaria | Preguntar a Alberto; guardar en ajustes | Determina qué día es "hoy". |

---

## 3. Funciones

### 3.1 MVP (v1)

**F1. Hoy toca**
- Pantalla de inicio. Según el día de la semana y el calendario configurado, muestra:
  - Idioma principal del día y su etapa actual (tema, gramática para reconocer, meta de la etapa).
  - La rutina del día por bloques, con minutos y descripción (sección 5.3), con casillas para marcar.
  - Un temporizador opcional por bloque.
  - El recordatorio de **5 min de Anki del otro idioma** (solo repaso).
  - 1 o 2 vídeos recomendados para el bloque de escucha (si hay clave de YouTube).
- Domingo: "Descanso". Opcional: un vídeo por gusto.
- Botón "Hoy no puedo, versión corta" (italiano tiene versión de 25 min).
- Regla del plan: **si se pierde un día, no se recupera**; se sigue con el idioma que toca.

**F2. Registrar sesión**
- Al terminar (o desde un botón), formulario rápido, pensado para móvil, en menos de 30 segundos:
  - Idioma (preseleccionado), fecha (hoy por defecto).
  - Bloques hechos y minutos de cada uno (precargados con la rutina; editables).
  - Material usado: elegir de la lista de recursos del plan, de vídeos recomendados o escribir un enlace.
  - **Cuánto entendí** (0–100 %, deslizador) del material principal.
  - Tarjetas nuevas de Anki hechas (número, opcional).
  - Nota libre (opcional).
- También se registra el Anki de 5 min del otro idioma con una sola casilla.

**F3. Progreso**
- Racha de días cumplidos (domingos no rompen la racha).
- Horas totales y por semana por idioma; gráfico semanal.
- Etapa actual y sesiones hechas de la etapa (barra de progreso).
- Evolución del "cuánto entendí" medio por semana.
- Resultados de las revisiones frente a la meta.

**F4. Plan**
- Vista de cada plan: fases, etapas, la actual destacada, recursos con enlaces.
- **Avance de etapa**: cuando las sesiones de la etapa llegan al objetivo, la app propone pasar a la siguiente. Alberto confirma o elige "repetir".
- Editar manualmente una etapa (tema, metas, recursos).
- Historial de cambios del plan (cada cambio es una versión).

**F5. Revisiones**
- En las etapas de revisión la app abre un asistente con las pruebas del plan (sección 5.4).
- Alberto introduce los resultados (porcentaje entendido, resumen del podcast, tarjetas maduras).
- La app compara con la meta y aplica la regla: **si queda muy por debajo** (más de 15 puntos bajo la meta de escucha o 25 % bajo la de vocabulario), propone **repetir las 2 semanas anteriores**.
- Con IA activada: genera una propuesta de ajuste del plan (sección 8.7) que Alberto acepta, edita o descarta.

**F6. Vídeos recomendados**
- Sección "Vídeos" por idioma con 4 recomendaciones para la etapa actual, cada una con: miniatura, título, canal, duración, nivel estimado, bloque sugerido (escucha intensiva o extensa), puntuación y **una frase en español con el motivo**.
- Botones: "Ver" (abre YouTube), "Visto: útil", "Visto: no útil", "Demasiado difícil", "Demasiado fácil", "No me interesa este canal".
- Botón "Buscar más" (lanza una búsqueda nueva respetando la cuota).
- Lista "Guardados para después".

**F7. Ajustes**
- Calendario semanal (por defecto: italiano lun-mié-vie, alemán mar-jue-sáb, domingo descanso).
- Minutos por sesión (45), Anki cruzado (5 min).
- Zona horaria, idioma de la interfaz (español).
- Temas de interés para la búsqueda de vídeos (por ejemplo: cocina, historia, viajes, fútbol).
- Activar/desactivar evaluación con IA.
- Exportar todos los datos a JSON y CSV.

### 3.2 Después (v2, no construir ahora)
- Notificación diaria (push de la PWA) a la hora elegida.
- Sincronización con Anki vía AnkiConnect.
- Transcripciones para evaluar mejor el nivel de los vídeos.
- Añadir un tercer idioma desde la app reutilizando el método general.
- Resumen semanal por email.

---

## 4. Arquitectura

```
Móvil / navegador (PWA, Next.js)
        │
        ▼
Next.js en Vercel
  ├─ Páginas (Server Components) ── leen Supabase
  ├─ Server Actions ─────────────── registrar sesión, avanzar etapa, feedback
  ├─ /api/videos/search ─────────── YouTube Data API v3 → filtros → Claude → guarda
  ├─ /api/plan/review ───────────── Claude propone ajuste del plan
  └─ /api/cron/weekly ───────────── (Vercel Cron) pre-busca vídeos para la etapa actual
        │
        ▼
Supabase (Postgres + Auth + Row Level Security)
```

- **Las claves (YouTube, Anthropic, service role de Supabase) solo viven en el servidor**, nunca en el cliente.
- Variables de entorno: `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `YOUTUBE_API_KEY`, `ANTHROPIC_API_KEY`, `ALLOWED_EMAIL`, `CRON_SECRET`.
- Row Level Security en todas las tablas: cada fila solo visible para su `user_id`.
- Validación de entradas con Zod en Server Actions y rutas API.

---

## 5. Contenido de los planes (datos semilla)

Cargar todo esto con un script de semilla (`supabase/seed.sql` o `scripts/seed.ts`). La app debe funcionar el primer día sin configurar nada.

### 5.1 Calendario

| Día | Idioma principal | Extra |
|---|---|---|
| Lunes, miércoles, viernes | Italiano, 45 min | 5 min Anki de alemán (solo repaso) |
| Martes, jueves, sábado | Alemán, 45 min | 5 min Anki de italiano (solo repaso) |
| Domingo | Descanso | Opcional: un vídeo por gusto |

### 5.2 Etapas

**Italiano**: 12 etapas de **2 semanas = 6 sesiones** cada una (unas 24 semanas). Fases: 1 = etapas 1–4 (material lento para estudiantes), 2 = 5–8 (italianos reales hablando despacio), 3 = 9–12 (contenido nativo).

| Etapa | Tema | Gramática para reconocer | Meta al terminar | Revisión |
|---|---|---|---|---|
| 1 | Sonidos y saludos | Pronunciación, essere y avere | Distinguir c, g, gli, gn y consonantes dobles al oírlos | |
| 2 | Familia | Artículos, género y plural | Entender a alguien que presenta a su familia | |
| 3 | Rutina diaria | Presente regular, verbos reflexivos | Seguir un vídeo de alguien contando su día | |
| 4 | Comer y comprar | Presente irregular, números | Entender precios y lo que dice un camarero | Revisión 1 |
| 5 | Ciudad y direcciones | Preposiciones articuladas | Seguir indicaciones para llegar a un lugar | |
| 6 | El fin de semana pasado | Passato prossimo con avere | Entender a alguien que cuenta lo que hizo | |
| 7 | Viajes | Passato prossimo con essere | Seguir un relato de viaje de 5 minutos | |
| 8 | Gustos y opiniones | Mi piace, pronombres de objeto | Entender una entrevista de Easy Italian con subtítulos en italiano | Revisión 2 |
| 9 | Recuerdos | Imperfetto, partículas ci y ne | Seguir una historia contada en pasado | |
| 10 | Planes y deseos | Futuro y condicional | Entender un episodio de Podcast Italiano para principiantes sin texto | |
| 11 | Noticias | Congiuntivo básico (penso che…) | Captar la idea principal de una noticia de televisión | |
| 12 | Series y películas | Repaso de lo que más cuesta | Ver un capítulo con subtítulos en italiano y seguir la trama | Revisión final |

**Alemán**: 12 etapas de **1 semana = 3 sesiones** cada una (12 semanas; puede estirarse a 14–15). Fases: 1 = 1–4 (audio guiado), 2 = 5–8 (vídeo con subtítulos), 3 = 9–12 (subtítulos o texto en alemán, quitando apoyos).

| Etapa | Qué escuchar o leer | Aprender a reconocer | Meta de comprensión | Revisión |
|---|---|---|---|---|
| 1 | Language Transfer, pistas 1 a 8 | Sonidos (ü, ö, ei, ie, ch), palabras parecidas al inglés | Leer en voz alta una lista y reconocer 50 palabras | |
| 2 | Language Transfer + Coffee Break German 1–3 | Pronombres, sein y haben, der/die/das | Entender una presentación lenta (nombre, origen, trabajo) | |
| 3 | Coffee Break + Nicos Weg A1, lecciones 1–5 | Presente de verbos comunes, preguntas (wer, was, wo) | Seguir un diálogo de Nicos Weg con subtítulos en alemán | |
| 4 | Nicos Weg A1 + repaso | Números, horas, verbo en segunda posición | Entender precios, horas y fechas | Revisión 1 |
| 5 | Nicos Weg A1 + primeros vídeos de Easy German | Acusativo (den, einen), negación (nicht, kein) | Entender un vídeo corto de Easy German con subtítulos en inglés | |
| 6 | Nicos Weg A1 + Coffee Break | Verbos separables (anrufen, aufstehen) | Reconocer el verbo cuando su prefijo queda al final | |
| 7 | Nicos Weg A1/A2 + Slow German | Perfekt (ich habe gemacht, ich bin gegangen) | Entender a alguien contando qué hizo el fin de semana | |
| 8 | Easy German + Slow German | Dativo (dem, einer) y preposiciones comunes | Entender un episodio de Slow German con transcripción | Revisión 2 |
| 9 | Nicos Weg A2 + Easy German | Verbo al final en subordinadas (weil, dass, wenn) | Seguir una explicación con "weil" sin perderse | |
| 10 | Slow German + noticias lentas de DW | Modales, Präteritum de sein y haben | Entender la idea principal de una noticia lenta | |
| 11 | Easy German con subtítulos en alemán | Palabras compuestas: partirlas | Entender un vídeo de 10 min con subtítulos en alemán | |
| 12 | Repaso libre | Tarjetas difíciles | 5 min de Easy German sin subtítulos | Revisión final |

### 5.3 Rutinas por sesión

**Italiano** (versión 45 / versión 25 min):

| Bloque | 45 | 25 | Qué se hace |
|---|---|---|---|
| Repaso Anki | 10 | 5 | Reconocimiento italiano → significado, unas 15 nuevas |
| Escucha intensiva | 15 | 10 | Audio corto del nivel: sin texto, con texto, otra vez sin texto |
| Escucha extensa | 15 | 10 | Algo más largo por placer, sin parar (podcast, vídeo, serie con subtítulos en italiano) |
| Lectura en voz baja | 5 | 0 | Leer la transcripción murmurando |

Una vez por semana, cambiar la escucha extensa por un capítulo de serie con subtítulos en italiano.

**Alemán** (45 min):

| Bloque | Min | Qué se hace |
|---|---|---|
| Anki | 10 | Reconocimiento alemán → español, unas 15 nuevas |
| Escuchar | 20 | Audio o vídeo del nivel: sin texto, con texto, otra vez sin texto |
| Leer | 10 | Releer la transcripción o un texto corto del mismo nivel |
| Voz alta | 5 | Repetir 4 o 5 frases imitando sonidos (ü, ö, ch, r) |

Semanas 1 y 2 de alemán: solo audio y Anki, sin tareas de gramática.

### 5.4 Revisiones y metas

**Italiano** (pruebas: 5 min de Easy Italian sin subtítulos y anotar % entendido; 10 min de Podcast Italiano sin texto y resumir en español; contar tarjetas maduras de Anki, es decir con intervalo de más de 21 días):

| Revisión | Vídeo | Podcast | Vocabulario |
|---|---|---|---|
| Etapa 4 | 40 % | Idea general de un episodio para principiantes | 400 palabras |
| Etapa 8 | 65 % | Resumen con detalles de un episodio para principiantes | 800 palabras |
| Etapa 12 | 80 % | Idea general de un episodio intermedio | 1.200 palabras |

**Alemán** (pruebas: 5 min de Easy German sin subtítulos y anotar %; tarjetas maduras):

| Revisión | Escucha | Vocabulario |
|---|---|---|
| Etapa 4 | 15 % | 250 palabras |
| Etapa 8 | 35 % | 500 palabras |
| Etapa 12 | 50 % | 800 palabras |

### 5.5 Recursos

| Idioma | Recurso | Para qué | Etapas | Enlace |
|---|---|---|---|---|
| it | Language Transfer, Complete Italian | Base en audio | 1–2 (semanas 1–4) | https://www.languagetransfer.org/ |
| it | Anki | Repetición espaciada | todas | https://apps.ankiweb.net/ |
| it | Coffee Break Italian | Podcast por niveles | 1–3 | https://coffeebreaklanguages.com/ |
| it | Easy Italian (YouTube) | Entrevistas en la calle con subtítulos | 2–12 | https://www.youtube.com/@EasyItalian |
| it | Podcast Italiano | Italiano lento con transcripciones | 3–12 | https://www.podcastitaliano.com/ |
| it | RaiPlay | Series y noticias nativas | 9–12 | https://www.raiplay.it/ |
| de | Language Transfer, Complete German | Base en audio | 1–6 | https://www.languagetransfer.org/ |
| de | Anki | Repetición espaciada con audio | todas | https://apps.ankiweb.net/ |
| de | Coffee Break German | Podcast para principiantes | 1–8 | https://coffeebreaklanguages.com/ |
| de | DW Nicos Weg | Curso en vídeo A1–B1 | 3–12 | https://learngerman.dw.com/ |
| de | Easy German (YouTube) | Entrevistas con subtítulos | 5–12 | https://www.youtube.com/@EasyGerman |
| de | Slow German | Podcast lento | 7–12 | (buscar "Slow German Annik Rubens") |
| de | DW noticias lentas | Noticias leídas despacio | 10–12 | https://learngerman.dw.com/ |

Los canales de YouTube de esta tabla son **canales de confianza** para el recomendador (sección 8.3).

---

## 6. Modelo de datos (Postgres)

Todas las tablas llevan `id uuid pk default gen_random_uuid()`, `user_id uuid references auth.users`, `created_at timestamptz default now()` salvo que se indique.

```sql
languages        (code text pk,  -- 'it', 'de'
                  name text, youtube_lang text, -- 'it', 'de'
                  color text)

plans            (id, user_id, language_code, title, version int, is_active bool,
                  sessions_per_stage int,        -- it: 6, de: 3
                  minutes_per_session int default 45,
                  goal text)                     -- 'entender'

stages           (id, plan_id, number int, phase int, theme text,
                  grammar text, listen_what text, goal text,
                  is_review bool, review_label text)

routine_blocks   (id, plan_id, position int, name text,
                  minutes_full int, minutes_short int, description text)

schedule         (user_id, weekday int,          -- 0=domingo … 6=sábado
                  language_code text null,       -- null = descanso
                  cross_anki_language text null, cross_anki_minutes int default 5)

progress         (user_id, language_code, current_stage_id, stage_started_at date,
                  stage_sessions_done int)

sessions         (id, user_id, language_code, date date, stage_id,
                  kind text,                     -- 'full' | 'short' | 'cross_anki' | 'free'
                  total_minutes int, understood_pct int null,
                  anki_new_cards int null, note text)

session_blocks   (id, session_id, routine_block_id null, name text,
                  minutes int, resource_id null, video_id null, url text null)

resources        (id, plan_id, name, purpose, url, stage_from int, stage_to int,
                  youtube_channel_id text null)

reviews          (id, user_id, language_code, stage_id, date,
                  video_pct int, podcast_summary text null, podcast_ok bool null,
                  mature_cards int, target_video_pct int, target_cards int,
                  verdict text)                  -- 'ok' | 'bajo' | 'muy_bajo'

videos           (youtube_id text pk, title, channel_id, channel_title,
                  duration_sec int, published_at, view_count bigint,
                  like_count bigint null, has_captions bool,
                  default_audio_language text null, thumbnail_url, fetched_at)

video_evaluations(id, user_id, youtube_id, language_code, stage_id,
                  rule_score numeric, ai_score numeric null, final_score numeric,
                  level_estimate text,           -- 'A0','A1','A2','B1','B2','C1'
                  fit_stage int, comprehensibility int, block text,
                  reason_es text, risks text null, model text null,
                  evaluated_at)

video_feedback   (id, user_id, youtube_id, verdict text,
                  -- 'util' | 'no_util' | 'dificil' | 'facil' | 'guardado' | 'descartado'
                  understood_pct int null, created_at)

channel_prefs    (user_id, channel_id, language_code, affinity numeric default 0,
                  blocked bool default false, trusted bool default false)

search_log       (id, user_id, language_code, stage_id, query text,
                  quota_units int, results int, created_at)

plan_changes     (id, plan_id, from_version int, to_version int,
                  source text,                   -- 'manual' | 'revision' | 'ia'
                  summary_es text, diff jsonb, accepted bool)

settings         (user_id pk, timezone text, ai_enabled bool default true,
                  interests text[], youtube_daily_quota_budget int default 3000)
```

---

## 7. Lógica principal

### 7.1 Qué toca hoy
1. `hoy` = fecha actual en la zona horaria de `settings`.
2. `schedule[weekday(hoy)]` da el idioma principal (o descanso) y el Anki cruzado.
3. Etapa = `progress.current_stage_id` de ese idioma.
4. Si ya hay una sesión registrada hoy para ese idioma, mostrar "Hecho" con resumen.

### 7.2 Avance de etapa
- Cada sesión `full` o `short` del idioma suma 1 a `stage_sessions_done`.
- Al llegar a `sessions_per_stage`:
  - Si la etapa **no** es de revisión: banner "Etapa completada. ¿Pasar a la etapa N+1?" con opciones Pasar / Repetir etapa.
  - Si **es** de revisión: abrir el asistente de revisión (F5) antes de permitir pasar.
- Avance por **sesiones hechas**, no por calendario. Un día perdido no adelanta el plan.

### 7.3 Veredicto de revisión
- `diff_video = video_pct - target_video_pct`; `ratio_cards = mature_cards / target_cards`.
- `ok` si `diff_video >= -5` y `ratio_cards >= 0.85`.
- `muy_bajo` si `diff_video < -15` o `ratio_cards < 0.75` → proponer retroceder: italiano 1 etapa (2 semanas), alemán 2 etapas (2 semanas).
- Si no, `bajo` → seguir, pero marcar la siguiente etapa con "refuerzo" (más escucha intensiva y material más lento en las recomendaciones).

### 7.4 Racha
- Un día cuenta como cumplido si tiene una sesión `full` o `short` del idioma que tocaba. Domingos y días de descanso no rompen la racha.

---

## 8. Recomendador de YouTube

### 8.1 Flujo
1. **Generar búsquedas** para (idioma, etapa) con 3–4 consultas en el idioma objetivo, combinando tema de la etapa, nivel y formato. Ejemplos:
   - it, etapa 2: `italiano per principianti famiglia`, `easy italian famiglia sottotitoli`, `comprehensible input italiano principianti`.
   - de, etapa 7: `Deutsch lernen A2 Wochenende Perfekt`, `Easy German Wochenende`, `langsames Deutsch A2`.
   - Añadir los temas de interés de Alberto en una de las consultas.
2. **`search.list`** (100 unidades de cuota cada una): `part=snippet`, `type=video`, `relevanceLanguage=<it|de>`, `maxResults=25`, `safeSearch=moderate`, `videoEmbeddable=true`, `videoDuration` = `medium` para escucha extensa o `short`+`medium` para intensiva.
3. **`videos.list`** (1 unidad por cada 50 vídeos): `part=snippet,contentDetails,statistics` para duración, `contentDetails.caption`, `defaultAudioLanguage`, vistas y likes.
4. **Filtros duros** (descartar):
   - Duración < 2 min (shorts) o > 40 min.
   - `defaultAudioLanguage` presente y distinto del idioma objetivo.
   - Vídeos ya vistos, descartados o marcados "no útil".
   - Canales bloqueados.
   - Vídeos que explican el idioma mayoritariamente en otro idioma (detectar en título: "learn Italian", "in English", "lesson" sin contenido en el idioma; la IA lo confirma en el paso 6).
5. **Puntuación por reglas** (`rule_score`, 0–100), ver 8.4. Quedarse con los 15 mejores.
6. **Evaluación con Claude** (si está activada) de esos 15 en **una sola llamada** (8.5).
7. **Puntuación final** = `0.6 * ai_score + 0.4 * rule_score` (o solo `rule_score` sin IA), más ajustes por feedback (8.6). Guardar en `video_evaluations`. Mostrar los 4 mejores, intentando que haya al menos 1 para escucha intensiva y 1 para extensa.
8. **Caché**: no repetir la búsqueda para la misma (idioma, etapa) durante 7 días salvo "Buscar más". Respetar `youtube_daily_quota_budget` (3.000 unidades por defecto; la cuota de Google es 10.000 al día).

### 8.2 Cuota de YouTube
- Cada búsqueda completa cuesta unas 300–400 unidades (3–4 `search.list` + 1 `videos.list`). Con el presupuesto por defecto caben 7–10 búsquedas al día; de sobra.
- Registrar cada llamada en `search_log` y mostrar en Ajustes las unidades usadas hoy.

### 8.3 Canales de confianza
- Marcar como `trusted` los canales de la tabla 5.5 (resolver su `channel_id` al sembrar con `channels.list?forHandle=@EasyItalian`, etc.).
- Además de buscar, en cada actualización traer los 10 vídeos más recientes de cada canal de confianza que corresponda a la etapa (`playlistItems.list` sobre la lista de subidas del canal, 1 unidad) y pasarlos por el mismo filtro y evaluación.

### 8.4 Puntuación por reglas (`rule_score`)
Sumar y limitar a 0–100:
- +25 si el canal es de confianza; + `affinity * 10` del canal (entre −20 y +20).
- +15 si tiene subtítulos (`caption = true`).
- +15 si el título o la descripción contienen palabras de nivel adecuado (`principianti`, `facile`, `lento`, `A1`, `A2`, `Anfänger`, `langsam`, `einfach`…) según la fase; −15 si sugieren nivel muy alto en fase 1 (`avanzato`, `C1`, `Fortgeschrittene`).
- +10 si la duración encaja con el bloque (intensiva 3–10 min, extensa 10–30 min).
- +10 si el título contiene palabras del tema de la etapa (lista de palabras clave por etapa, generada al sembrar).
- +5 por popularidad razonable (ratio likes/vistas alto o > 10.000 vistas).
- −10 si se publicó hace más de 8 años (audio y estilo antiguos).

### 8.5 Evaluación con Claude
- SDK oficial `@anthropic-ai/sdk`. Modelo `claude-opus-5-5`, `output_config: { effort: "low", format: <JSON schema> }` (salida estructurada). Usar las prácticas actuales de la API: no usar `budget_tokens`, ni `temperature`, ni prefill; manejar `stop_reason === "refusal"` descartando la evaluación IA y usando solo reglas.
- Prompt del sistema (resumen): "Evalúas vídeos de YouTube para un hispanohablante adulto que aprende {idioma} con la meta de **entender**, no hablar. Está en la etapa {n}: tema {tema}, gramática {gramática}, meta {meta}, fase {fase}. Prefiere vídeos hablados en {idioma}, con habla clara y apoyo visual o subtítulos, de un nivel ligeramente por encima de lo que ya entiende (input comprensible). Penaliza vídeos que explican el idioma en inglés o español casi todo el tiempo, música, contenido sin habla y clickbait."
- Entrada por vídeo: id, título, canal, duración, si tiene subtítulos, idioma de audio declarado, descripción (primeros 1.000 caracteres), si el canal es de confianza.
- Salida (array, un elemento por vídeo):

```json
{
  "youtube_id": "string",
  "level_estimate": "A0|A1|A2|B1|B2|C1",
  "fit_stage": 0,
  "comprehensibility": 0,
  "target_language_ratio": 0,
  "block": "intensiva|extensa|ninguno",
  "reason_es": "Una frase en español, máximo 140 caracteres",
  "risks": "string o vacío",
  "score": 0
}
```
  (`fit_stage`, `comprehensibility`, `target_language_ratio` de 0 a 10; `score` de 0 a 100.)
- Coste orientativo: una evaluación de 15 vídeos son unos 6–10 mil tokens de entrada; con 10–20 búsquedas al mes queda en pocos dólares o menos. Mostrar en Ajustes los tokens usados en el mes.

### 8.6 Aprender del feedback
- "Útil": +1 a la afinidad del canal (máx. +2). "No útil": −1. "No me interesa este canal": `blocked = true`.
- "Demasiado difícil" / "Demasiado fácil": guardar; si hay 3 o más de un tipo en la misma etapa, desplazar el nivel objetivo medio escalón en el prompt ("prefiere algo más fácil que A2") y en las palabras clave de nivel.
- Registrar el % entendido cuando lo diga; si la media de una etapa es < 50 %, la etapa se marca "refuerzo" (7.3).

### 8.7 Ajuste del plan con IA (revisiones)
- `/api/plan/review` envía a Claude: plan actual de ese idioma, sesiones de las últimas etapas (minutos, % entendido medio, notas), resultado de la revisión y feedback de vídeos.
- Respuesta estructurada: `{ "summary_es": "...", "changes": [ { "stage_number": n, "field": "theme|grammar|goal|listen_what|sessions", "old": "...", "new": "...", "why_es": "..." } ] }`.
- Se muestra como lista de cambios con casillas. Al aceptar, se crea una nueva versión del plan y una fila en `plan_changes`. Nunca se aplica nada sin confirmación.

---

## 9. Configuración que hará Alberto

### 9.1 Clave de YouTube Data API
1. Entrar en https://console.cloud.google.com/ y crear un proyecto ("idiomas").
2. "APIs y servicios" → "Biblioteca" → activar **YouTube Data API v3**.
3. "Credenciales" → "Crear credenciales" → "Clave de API".
4. Restringir la clave a "YouTube Data API v3".
5. Guardarla en Vercel como `YOUTUBE_API_KEY` (y en `.env.local` para desarrollo).

### 9.2 Clave de Anthropic
1. Entrar en https://platform.claude.com/ con una cuenta de la consola (distinta de claude.ai).
2. Añadir saldo (con 5 USD sobra para meses) y crear una clave API.
3. Guardarla como `ANTHROPIC_API_KEY`. Opcional: fijar un límite de gasto mensual en la consola.

### 9.3 Supabase y Vercel
- Crear proyecto en Supabase, copiar URL, anon key y service role key.
- En Auth, activar email con enlace mágico y poner la URL de Vercel como Site URL.
- Conectar el repositorio a Vercel y cargar las variables de entorno.

---

## 10. Pantallas (mobile-first)

Barra inferior con 4 pestañas: **Hoy · Vídeos · Progreso · Plan**. Ajustes desde el icono de la esquina.

- **Hoy**: tarjeta grande con el idioma (color: italiano verde, alemán amarillo oscuro), etapa y meta; lista de bloques con casillas y temporizador; tarjeta "Anki del otro idioma, 5 min"; 1–2 vídeos sugeridos; botón fijo abajo "Registrar sesión".
- **Registrar**: hoja inferior (bottom sheet) con los campos de F2; todo precargado.
- **Vídeos**: selector de idioma; 4 tarjetas de recomendación; pestaña "Guardados".
- **Progreso**: racha, horas de la semana, gráfico de 8 semanas por idioma, % entendido medio, revisiones frente a metas.
- **Plan**: selector de idioma; línea de etapas con la actual destacada; detalle de etapa; recursos; historial de cambios.
- **Revisión**: asistente de 3 pasos (vídeo, podcast si aplica, tarjetas) y resultado con veredicto.

Accesibilidad: contraste AA, botones de al menos 44 px, funciona sin animaciones. Modo oscuro según el sistema.

---

## 11. Plan de construcción por fases

Hacer commits pequeños. Al final de cada fase, desplegar en Vercel y pedir a Alberto que lo pruebe en el móvil.

**Fase 0: base**
- Proyecto Next.js + TypeScript + Tailwind + Supabase; login con enlace mágico limitado a `ALLOWED_EMAIL`; migraciones del esquema (sección 6) con RLS; script de semilla con todo lo de la sección 5.
- ✅ Alberto entra desde el móvil y ve ambos planes cargados.

**Fase 1: Hoy + Registrar + Plan**
- F1, F2, F4 (sin IA), lógica 7.1, 7.2 y 7.4. PWA instalable.
- ✅ Un martes muestra alemán etapa 1 con su rutina; registrar una sesión tarda menos de 30 s; tras 3 sesiones de alemán propone pasar a la etapa 2.

**Fase 2: Progreso + Revisiones**
- F3 y F5 sin IA; veredicto 7.3.
- ✅ Con datos de prueba, la revisión de la etapa 4 de italiano con 20 % propone repetir.

**Fase 3: Vídeos (sin IA)**
- Sección 8 pasos 1–5, 7 y 8; canales de confianza; feedback 8.6; cron semanal.
- ✅ Para italiano etapa 1 devuelve 4 vídeos en italiano, de 2 a 30 min, sin repetir descartados; la cuota usada se ve en Ajustes.

**Fase 4: IA**
- Evaluación 8.5 y ajuste del plan 8.7; interruptor en Ajustes; registro de tokens.
- ✅ Cada recomendación muestra nivel y motivo en español; desactivar la IA sigue dando recomendaciones.

**Fase 5: pulido**
- Exportar datos, modo oscuro, estados vacíos y errores claros, pruebas.

---

## 12. Calidad y pruebas

- Pruebas unitarias (Vitest) para: qué toca hoy (7.1, incluida la zona horaria y el domingo), avance de etapa (7.2), veredicto (7.3), racha (7.4), `rule_score` (8.4) y filtros (8.1.4).
- Mockear YouTube y Anthropic en las pruebas; nunca llamarlos desde los tests.
- Un test end-to-end (Playwright) del flujo: entrar → Hoy → registrar sesión → ver progreso.
- Si falla la API de YouTube o de Anthropic, la app sigue funcionando y lo dice en una línea.

---

## 13. Fuera de alcance (v1)

Multiusuario, pagos, app nativa, generar tarjetas de Anki, hablar con IA, descargar vídeos.

---

## Anexo: el método general (para reutilizarlo con otros idiomas)

1. **Mucha escucha que se entiende**: material lento y subir la dificultad poco a poco.
2. **Las palabras más frecuentes primero**, en frases.
3. **Repetición espaciada**: Anki a diario, en modo reconocimiento si la meta es entender.
4. **Producir en la medida de la meta**: si es entender, basta con responder mentalmente y repetir en voz baja.
5. **Gramática mínima y a tiempo**, para reconocer, con ejemplos.
6. **Medir cada pocas etapas** con las mismas pruebas.

Lo que más predice el éxito es la constancia: sesiones cortas y regulares rinden más que sesiones largas y aisladas.

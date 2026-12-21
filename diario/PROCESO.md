# Proceso diario — "Al día": salud global e IA

Dos ediciones por día, cada una en su propia página:

| Edición | Página | Hora de corte (Lima) | Lema |
|---|---|---|---|
| Monitor de salud global | `salud-AAAA-MM-DD.html` | 12:00 p. m. | Solo confirmados por fuentes oficiales |
| Monitor de IA global | `ia-AAAA-MM-DD.html` | 11:00 p. m. | Solo fuentes oficiales o medios serios |

Las páginas no se escriben a mano: se escribe un JSON en `diario/ediciones/` y `python3 diario/rebuild.py` genera la página, `diario.html` y el bloque "Al día" de la portada.

## Reglas fijas
- Español, tono sobrio, cifras exactas tal como las da la fuente, con su fecha de corte.
- Solo entra lo que se leyó **en la página misma** (WebFetch), no en un fragmento de buscador.
- Salud: fuentes oficiales (OMS y sus DON, OPS, CDC de EE. UU., ECDC, Africa CDC, UNICEF, MINSA, CDC-Perú, El Peruano, ministerios de salud). Un medio especializado (CIDRAP, STAT, Reuters) solo con `"tipo": "medio"`.
- IA: blogs, salas de prensa, changelogs y notas de versión de las propias empresas; GitHub releases. Un medio serio solo con `"tipo": "medio"`.
- Redes sociales (X, etc.): nunca son fuente. Si algo solo aparece ahí, va a `no_verificado` hasta que una página oficial lo confirme.
- Nada de borradores para redes en la página pública.
- Nunca poner la dirección física de GAPATIC (Durero / San Borja); `rebuild.py` falla si la encuentra.
- Nada se sube al sitio sin el sí de Juanca en el chat.

## Temas que se siguen

Salud (sección "Estado de cada tema"; actualizar cada día, aunque sea "sin novedad" con la última fecha):
ébola en RD Congo (SitRep del Ministerio de Salud y DON de la OMS), ébola en Kenia, H5N1 en EE. UU., polio cVDPV1 en Siria, sarampión en el Perú (MINSA, CDC-Perú, decretos de emergencia), sarampión en las Américas (OPS), emergencia sanitaria por El Niño en el Perú (DS 021-2026-SA, vence a los 90 días del 13 dic 2026). Quitar un tema cuando se declare cerrado y avisarlo ese día; sumar los brotes nuevos que la OMS publique.

IA (una sección por bloque, en este orden): ChatGPT / Codex (OpenAI), Claude (Anthropic), Grok (SpaceXAI), Grok Bot, Hermes (Nous Research), NVIDIA, Copilot (GitHub / Microsoft), Gemini / Google, Muse (Meta), Otras noticias. Si un bloque no tuvo nada, un item `sin-novedad` con el último anuncio confirmado y su fecha.

## Pasos
1. `git fetch origin && git checkout -B diario origin/main`. Si ya existe `diario/ediciones/<tipo>-<hoy>.json` en main, no hacer nada y avisar.
2. Leer la edición anterior del mismo tipo (`diario/ediciones/<tipo>-<ayer>.json`) para saber qué ya se contó.
3. Investigar desde el corte anterior hasta ahora. Para salud: lista de DON de la OMS, último SitRep de ébola, CDC FluView, OPS, El Peruano (normas del MINSA), sala situacional y alertas del CDC-Perú. Para IA: las páginas de cada bloque.
4. Escribir `diario/ediciones/<tipo>-AAAA-MM-DD.json` con este formato:
   ```json
   {
     "tipo": "salud" | "ia",
     "date": "AAAA-MM-DD",
     "slug": "<tipo>-AAAA-MM-DD.html",
     "corte": "Revisado hasta las 12:00 p. m. (Lima)",
     "title": "titular principal, una frase",
     "excerpt": "2-3 frases para la tarjeta de la portada",
     "titulares": "un párrafo con lo más importante",
     "secciones": [
       {"titulo": "Lo confirmado desde la edición anterior", "items": [
         {"etiqueta": "nuevo" | "semana" | "estado" | "sin-novedad",
          "fecha": "18 dic",
          "texto": "qué pasó, con cifras y fecha de corte",
          "fuentes": [{"nombre": "OMS, DON636", "url": "https://...", "tipo": "oficial" | "medio"}]}
       ]}
     ],
     "no_verificado": ["lo que no se pudo confirmar o abrir"],
     "proxima": "martes 22 de diciembre, 12:00 p. m. (Lima)."
   }
   ```
   Salud usa dos secciones: "Lo confirmado desde la edición anterior" y "Estado de cada tema". IA usa una sección por bloque.
   `nuevo` = publicado desde la edición anterior; `semana` = de los últimos 7 días y ya contado o recién encontrado; `estado` = situación vigente de un tema en seguimiento; `sin-novedad` = nada nuevo, con el último dato.
5. `python3 diario/rebuild.py` dos veces: debe imprimir `OK` y la segunda vez no cambiar nada. Valida campos, etiquetas, que cada item tenga fuente https con tipo, y los enlaces internos.
6. Commit con autor Juanca y trailer `Co-Authored-By`, mensaje `Al día (salud|IA): <title>`.
7. Esperar el sí de Juanca. Con su sí: `git fetch`, rebase si main avanzó, push a `main`, y comprobar con WebFetch la página nueva, `diario.html` y la portada en juancarlosgamboabuendia.github.io/GAPATIC.

## Prompt para la tarea programada

> Prepara la edición de hoy de "Al día" (<salud | IA>) de GAPATIC siguiendo `diario/PROCESO.md` del repositorio juancarlosgamboabuendia/GAPATIC. Solo usa lo que leas en páginas oficiales (o medios serios rotulados como medio); lo que solo aparezca en X va a "No verificado". Deja el JSON, la página regenerada y el commit listos en una rama local, sin subir nada, y avisa a Juanca en el chat con el titular, las 3-5 novedades y lo no verificado, preguntándole si se publica.

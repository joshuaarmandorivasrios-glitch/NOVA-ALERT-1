# G-1 — Inventario preliminar de corpus en español

> **Nota de corrección y alcance (2026-12-24):** Este inventario es preliminar y no constituye aprobación. La consulta posterior de la página oficial de CORMA encontró condiciones de uso académico y una prohibición de distribuir, publicar, transferir o vender públicamente los datos sin permiso escrito; aunque la ficha institucional UGent declara CC BY 4.0, la discrepancia debe aclararse por escrito antes de cualquier uso comercial o entrenamiento. Por tanto, CORMA queda bloqueado/pendiente de aclaración, no aprobado. También debe distinguirse **esCorpius** de **esCorpiusDialog**: son recursos diferentes. En esCorpiusDialog, CC BY 4.0 se aplica a metadatos estructurales y derechos de compilación, mientras que el texto reconstruido sigue sujeto a derechos y términos de sus fuentes originales. Véase la matriz de aprobación `docs/G1_MATRIZ_APROBACION_CORPUS.md`, que prevalece para el estado operativo de cada candidato.

**Fecha de revisión:** 2026-12-23  
**Estado:** investigación documental inicial; ninguna fuente descargada ni incorporada al entrenamiento.  
**Propósito:** identificar recursos con texto español y condiciones de reutilización potencialmente compatibles.

## Resumen ejecutivo

El recurso más alineado geográficamente con el objetivo de español hondureño es **Ameresco-Tegucigalpa**: la página oficial muestra 10 conversaciones y 36.114 palabras, pero el corpus publica licencia CC BY-NC-SA 4.0. Esa condición no está aprobada por la política actual de Nova y puede impedir usos comerciales o exigir compartir adaptaciones bajo la misma licencia. Por eso queda bloqueado para entrenamiento hasta definir el uso previsto y revisar las obligaciones.

**CORMA** es una alternativa con licencia CC BY 4.0 registrada y conversación espontánea, pero representa español de Madrid y no Honduras. Es pequeño para preentrenar un modelo generativo. Ningún corpus se autoriza todavía para entrenamiento.

## Candidatos y evaluación inicial

| Recurso | Licencia/condiciones publicadas | Qué aporta | Evaluación para Nova |
|---|---|---|---|
| Ameresco-Tegucigalpa | CC BY-NC-SA 4.0; atribución y compartir adaptaciones bajo la misma licencia; uso no comercial | 10 conversaciones, 36.114 palabras listadas, aprox. 207 minutos, transcripciones por intervención y audio | **Referencia más pertinente para español hondureño**, pero bloqueada para entrenamiento bajo la política actual. No usar hasta decidir si el proyecto tendrá uso comercial y revisar términos/obligaciones. |\n| CORMA — Corpus Oral de Madrid | CC BY 4.0 en Zenodo/UGent; atribución obligatoria | Conversaciones espontáneas y coloquiales; el proyecto informa 106 conversaciones, 485 participantes, 57 horas y 469.860 palabras | Candidato complementario para estudiar diálogo; pequeño y de variedad peninsular. Revisar privacidad, atribución y metadatos antes de cualquier uso. |
| Mozilla Common Voice Spontaneous Speech 6.0 — Spanish | CC0-1.0; no intentar identificar hablantes ni clonar sus voces; no re-alojar/recompartir el dataset | 455 clips, 1,66 horas, 20 hablantes; 47 transcripciones validadas y 235 pendientes | Candidato auxiliar pequeño para estudiar respuestas espontáneas. Diseñado principalmente para ASR; no usar audio para clonar voces ni identificar personas. Las transcripciones pendientes requieren revisión. |
| Tatoeba — frases | CC BY 2.0 France por defecto para frases; requiere atribuir al autor; cada frase puede tener condiciones propias | Oraciones cortas y traducciones aportadas por comunidad | Útil para frases y traducción, no representa diálogo largo. La licencia no está en la allowlist actual del curador; no introducir hasta revisar licencias por frase y actualizar política deliberadamente. |
| Wikipedia en español | Texto generalmente CC BY-SA 4.0 y GFDL, sujeto a excepciones y licencias específicas de contenido importado; atribución y ShareAlike | Conocimiento enciclopédico, redacción formal y vocabulario amplio | Útil como corpus factual/estilo enciclopédico, no como conversación. Exige manejar correctamente atribución y obligaciones ShareAlike; no asumir que cada artículo tiene licencia idéntica. |
| esCorpius | CC BY-NC-ND 4.0 | Corpus web español de gran tamaño; dataset publicado en archivos de varios GB | **Excluir del corpus generativo actual**: las condiciones NoComercial y NoDerivadas no encajan con la política conservadora prevista para entrenamiento/adaptación y distribución. No intentar eludir esas condiciones. |
| Corpus Oral de Referencia del Español Contemporáneo (cor92) | CC BY 4.0 | Aproximadamente 1.200.830 tokens; transcripciones de grabaciones de 1991–1992 | Candidato complementario histórico; verificar acceso, contenido, calidad y diversidad antes de usar. No representa necesariamente el español actual ni Honduras. |

## Fuentes oficiales y fichas consultadas

- Ameresco — conversaciones de Tegucigalpa: https://corpusameresco.org/conversaciones?ciudad=Tegucigalpa\n- Ameresco — licencia general y datos del corpus: https://esvaratenuacion.es/sites/default/files/corpus_book/\n- Ameresco — instrucciones de cita y licencia: https://esvaratenuacion.es/como-citar\n- CORMA — sitio del proyecto: https://www.corma.ugent.be/es/
- CORMA — ficha de transcripciones Zenodo: https://zenodo.org/records/17455998
- CORMA — registro institucional y licencia CC BY 4.0: https://biblio.ugent.be/publication/01KAJQH543CK957JVB83PCAEWF
- Mozilla Common Voice — datasets: https://common-voice.github.io/common-voice-docs/en/datasets/
- Mozilla Common Voice — ficha Spanish Spontaneous Speech 6.0: https://mozilladatacollective.com/datasets/cmxnwjkz100fo06mna177u6rq
- Tatoeba — términos y atribución: https://tatoeba.org/en/terms_of_use
- Wikimedia Foundation — términos de reutilización: https://foundation.wikimedia.org/wiki/ToU
- esCorpius — ficha y licencia: https://huggingface.co/datasets/LHF/escorpius
- COR92 — ficha de Språkbanken: https://spraakbanken.se/en/resources/cor92

## Decisiones y límites

1. **Ameresco-Tegucigalpa es la referencia más relevante para variedad hondureña**, pero su licencia CC BY-NC-SA 4.0 no está aprobada por la allowlist actual. Queda bloqueada para entrenamiento hasta resolver el uso comercial/no comercial y revisar ShareAlike. CORMA sirve como complemento de otra variedad, no como sustituto de Honduras.
2. Common Voice Spontaneous Speech 6.0 es demasiado pequeño y tiene pocas transcripciones validadas para servir como corpus central. Sus condiciones prohíben identificar hablantes, clonar voces y re-alojar el dataset.
3. Tatoeba requiere atribución a nivel de autor/frase y control de licencias individuales. La allowlist actual del curador solo acepta CC0-1.0, CC-BY-4.0, CC-BY-SA-4.0 y dominio público; no ampliar la lista automáticamente.
4. Wikipedia requiere conservar atribución y atender ShareAlike, así como excepciones y textos importados con licencias adicionales.
5. esCorpius se descarta bajo la política actual por CC BY-NC-ND 4.0. Que un dataset sea grande o aparezca en una plataforma de ML no lo hace apto para entrenamiento.
6. El tamaño de CORMA y los demás recursos pequeños no alcanza para preentrenar desde cero un modelo conversacional competitivo. Podrían apoyar evaluación, adaptación limitada o análisis de estilo, según licencia y diseño.
7. No descargar, subir ni entrenar con ningún corpus en esta etapa. Primero verificar condiciones completas, privacidad, procedencia, formato, tamaño y obligaciones de atribución.
8. No usar mensajes privados, perfiles cerrados, scraping indiscriminado ni material social que no tenga permiso explícito para el uso previsto.
9. El objetivo de variedad hondureña/centroamericana requiere recursos específicos con permisos claros; no se debe inferir que el habla de Madrid representa Honduras.

## Siguiente paso

- [ ] Revisar Ameresco-Tegucigalpa: licencia CC BY-NC-SA 4.0, obligaciones ShareAlike, atribución, privacidad y compatibilidad con el uso futuro de Nova.\n- [ ] Revisar CORMA y su documentación de privacidad/consentimiento; determinar si el uso previsto de entrenamiento es compatible.
- [ ] Revisar si los archivos disponibles contienen solo transcripciones y metadatos, y diseñar una extracción que excluya atributos demográficos no necesarios.
- [ ] Buscar recursos centroamericanos/hondureños con licencia y permisos explícitos.
- [ ] Verificar un conjunto de diálogo CC0/CC-BY más amplio y su procedencia.
- [ ] Revisar la política del curador antes de aceptar nuevas familias de licencias.
- [ ] Mantener los corpus de evaluación y los benchmarks actuales fuera del entrenamiento.

**Conclusión:** CORMA es el mejor candidato preliminar para conversación coloquial entre los recursos examinados, pero todavía no se incorpora. El inventario no constituye asesoría legal ni certificación de derechos; cada versión y archivo requiere verificación antes de uso.


## Hallazgo adicional — español hondureño (Ameresco-Tegucigalpa)

La búsqueda de recursos centroamericanos identificó una fuente mucho más pertinente geográficamente: el subcorpus Ameresco de Tegucigalpa. La página oficial lista 10 conversaciones con transcripciones por intervención, con un total de **36.114 palabras** y aproximadamente **207 minutos** según las duraciones publicadas. Las conversaciones incluyen distintos números de participantes y contextos cotidianos.

La licencia general declarada por Ameresco es **Creative Commons BY-NC-SA 4.0**. Por tanto:
- Exige atribución.
- Impone ShareAlike a adaptaciones cubiertas por la licencia.
- Incluye condición NoComercial.
- No está en la allowlist actual del curador (`CC0-1.0`, `CC-BY-4.0`, `CC-BY-SA-4.0`, `PUBLIC-DOMAIN`).
- No se descargó ni se copió ninguna transcripción; no se incorpora al corpus.

**Decisión provisional:** conservarlo como referencia de investigación y posible fuente de evaluación lingüística no comercial, pero bloquear el entrenamiento y la redistribución de derivados hasta una revisión de compatibilidad. No cambiar la allowlist solo para aceptar este corpus. Si Nova pudiera tener monetización o uso comercial futuro, la condición NC es un conflicto material.

Fuentes:
- https://corpusameresco.org/conversaciones?ciudad=Tegucigalpa
- https://esvaratenuacion.es/sites/default/files/corpus_book/
- https://esvaratenuacion.es/como-citar

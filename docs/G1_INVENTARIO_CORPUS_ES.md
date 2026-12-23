# G-1 — Inventario preliminar de corpus en español

**Fecha de revisión:** 2026-12-23  
**Estado:** investigación documental inicial; ninguna fuente descargada ni incorporada al entrenamiento.  
**Propósito:** identificar recursos con texto español y condiciones de reutilización potencialmente compatibles.

## Resumen ejecutivo

El candidato más alineado con el objetivo de estudiar conversación coloquial es **CORMA**, por ser un corpus de habla espontánea y conversaciones cotidianas, con licencia CC BY 4.0 registrada. Sin embargo, es pequeño para preentrenar un modelo generativo y representa español de Madrid, no español hondureño.

La decisión actual es mantenerlo como candidato para análisis lingüístico, evaluación de estilo y posible experimento limitado, sujeto a revisión de privacidad, atribución y términos. No se autoriza aún el entrenamiento.

## Candidatos y evaluación inicial

| Recurso | Licencia/condiciones publicadas | Qué aporta | Evaluación para Nova |
|---|---|---|---|
| CORMA — Corpus Oral de Madrid | CC BY 4.0 en Zenodo/UGent; atribución obligatoria | Conversaciones espontáneas y coloquiales; el proyecto informa 106 conversaciones, 485 participantes, 57 horas y 469.860 palabras | **Candidato prioritario para estudiar diálogo**, pero pequeño y de variedad peninsular. Revisar consentimiento/privacidad, atribución y metadatos antes de cualquier uso. |
| Mozilla Common Voice Spontaneous Speech 6.0 — Spanish | CC0-1.0; no intentar identificar hablantes ni clonar sus voces; no re-alojar/recompartir el dataset | 455 clips, 1,66 horas, 20 hablantes; 47 transcripciones validadas y 235 pendientes | Candidato auxiliar pequeño para estudiar respuestas espontáneas. Diseñado principalmente para ASR; no usar audio para clonar voces ni identificar personas. Las transcripciones pendientes requieren revisión. |
| Tatoeba — frases | CC BY 2.0 France por defecto para frases; requiere atribuir al autor; cada frase puede tener condiciones propias | Oraciones cortas y traducciones aportadas por comunidad | Útil para frases y traducción, no representa diálogo largo. La licencia no está en la allowlist actual del curador; no introducir hasta revisar licencias por frase y actualizar política deliberadamente. |
| Wikipedia en español | Texto generalmente CC BY-SA 4.0 y GFDL, sujeto a excepciones y licencias específicas de contenido importado; atribución y ShareAlike | Conocimiento enciclopédico, redacción formal y vocabulario amplio | Útil como corpus factual/estilo enciclopédico, no como conversación. Exige manejar correctamente atribución y obligaciones ShareAlike; no asumir que cada artículo tiene licencia idéntica. |
| esCorpius | CC BY-NC-ND 4.0 | Corpus web español de gran tamaño; dataset publicado en archivos de varios GB | **Excluir del corpus generativo actual**: las condiciones NoComercial y NoDerivadas no encajan con la política conservadora prevista para entrenamiento/adaptación y distribución. No intentar eludir esas condiciones. |
| Corpus Oral de Referencia del Español Contemporáneo (cor92) | CC BY 4.0 | Aproximadamente 1.200.830 tokens; transcripciones de grabaciones de 1991–1992 | Candidato complementario histórico; verificar acceso, contenido, calidad y diversidad antes de usar. No representa necesariamente el español actual ni Honduras. |

## Fuentes oficiales y fichas consultadas

- CORMA — sitio del proyecto: https://www.corma.ugent.be/es/
- CORMA — ficha de transcripciones Zenodo: https://zenodo.org/records/17455998
- CORMA — registro institucional y licencia CC BY 4.0: https://biblio.ugent.be/publication/01KAJQH543CK957JVB83PCAEWF
- Mozilla Common Voice — datasets: https://common-voice.github.io/common-voice-docs/en/datasets/
- Mozilla Common Voice — ficha Spanish Spontaneous Speech 6.0: https://mozilladatacollective.com/datasets/cmxnwjkz100fo06mna177u6rq
- Tatoeba — términos y atribución: https://tatoeba.org/en/terms_of_use
- Wikimedia Foundation — términos de reutilización: https://foundation.wikimedia.org/wiki/ToU
- esCorpius — ficha y licencia: https://huggingface.co/datasets/LHF/escorpius
- COR92 — ficha de Språkbanken: https://spraakbanken.se/en/resources/cor92

## Decisiones y límites

1. **CORMA es el candidato principal para revisión humana**, no una aprobación de entrenamiento. Su variedad geográfica es Madrid; Nova debe aprender español amplio y no imitar una sola región.
2. Common Voice Spontaneous Speech 6.0 es demasiado pequeño y tiene pocas transcripciones validadas para servir como corpus central. Sus condiciones prohíben identificar hablantes, clonar voces y re-alojar el dataset.
3. Tatoeba requiere atribución a nivel de autor/frase y control de licencias individuales. La allowlist actual del curador solo acepta CC0-1.0, CC-BY-4.0, CC-BY-SA-4.0 y dominio público; no ampliar la lista automáticamente.
4. Wikipedia requiere conservar atribución y atender ShareAlike, así como excepciones y textos importados con licencias adicionales.
5. esCorpius se descarta bajo la política actual por CC BY-NC-ND 4.0. Que un dataset sea grande o aparezca en una plataforma de ML no lo hace apto para entrenamiento.
6. El tamaño de CORMA y los demás recursos pequeños no alcanza para preentrenar desde cero un modelo conversacional competitivo. Podrían apoyar evaluación, adaptación limitada o análisis de estilo, según licencia y diseño.
7. No descargar, subir ni entrenar con ningún corpus en esta etapa. Primero verificar condiciones completas, privacidad, procedencia, formato, tamaño y obligaciones de atribución.
8. No usar mensajes privados, perfiles cerrados, scraping indiscriminado ni material social que no tenga permiso explícito para el uso previsto.
9. El objetivo de variedad hondureña/centroamericana requiere recursos específicos con permisos claros; no se debe inferir que el habla de Madrid representa Honduras.

## Siguiente paso

- [ ] Revisar CORMA y su documentación de privacidad/consentimiento; determinar si el uso previsto de entrenamiento es compatible.
- [ ] Revisar si los archivos disponibles contienen solo transcripciones y metadatos, y diseñar una extracción que excluya atributos demográficos no necesarios.
- [ ] Buscar recursos centroamericanos/hondureños con licencia y permisos explícitos.
- [ ] Verificar un conjunto de diálogo CC0/CC-BY más amplio y su procedencia.
- [ ] Revisar la política del curador antes de aceptar nuevas familias de licencias.
- [ ] Mantener los corpus de evaluación y los benchmarks actuales fuera del entrenamiento.

**Conclusión:** CORMA es el mejor candidato preliminar para conversación coloquial entre los recursos examinados, pero todavía no se incorpora. El inventario no constituye asesoría legal ni certificación de derechos; cada versión y archivo requiere verificación antes de uso.

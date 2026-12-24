# G1 — Matriz de aprobación de fuentes para NOVA

**Fecha de revisión:** 2026-12-24  
**Estado global:** ninguna fuente está aprobada todavía para incorporar al corpus de entrenamiento.  
**Uso previsto:** proyecto con posible monetización y distribución pública; se exige compatibilidad demostrable con uso comercial, además de procedencia, privacidad y atribución.

## Cómo leer esta matriz

- **APROBADO:** revisión de derechos, condiciones, privacidad, procedencia, formato y atribución completada para una versión concreta. Ninguna fuente tiene este estado.
- **PENDIENTE:** puede investigarse, pero no descargarse para entrenamiento ni incorporarse hasta cerrar las comprobaciones indicadas.
- **BLOQUEADO:** las condiciones conocidas chocan con la política comercial actual o falta autorización expresa.
- **DESCARTADO:** no se utilizará bajo la política actual.

La allowlist de `nova_g0/corpus.py` (`CC0-1.0`, `CC-BY-4.0`, `CC-BY-SA-4.0`, `PUBLIC-DOMAIN`) es un filtro técnico inicial, no una aprobación jurídica. Una licencia declarada en un registro no sustituye las condiciones específicas del proyecto, los derechos sobre cada componente, el consentimiento ni las restricciones de acceso.

## Matriz de fuentes

| Fuente / versión | Derechos y alcance observado | Aporte potencial | Estado NOVA | Condiciones para reconsiderar |
|---|---|---|---|---|
| Ameresco — subcorpus Tegucigalpa | CC BY-NC-SA 4.0 según la documentación del proyecto. Incluye condición no comercial y ShareAlike. | Conversación hondureña espontánea; alta pertinencia geográfica. | **BLOQUEADO** | Solo reconsiderar con autorización escrita que cubra expresamente entrenamiento de modelos, adaptación, distribución y uso comercial, o si cambia formalmente el modelo de negocio y se revisan todas las obligaciones. No descargar ni entrenar por ahora. |
| CORMA — transcripciones | La ficha institucional UGent declara CC BY 4.0, pero la página oficial de consulta establece uso exclusivamente académico y prohíbe distribuir, publicar, transferir o vender públicamente los datos sin permiso escrito. La ficha Zenodo muestra además una declaración de copyright, por lo que hay señales que deben reconciliarse. | Conversación coloquial espontánea de Madrid; 106 conversaciones, 485 hablantes, 57 horas y 469.860 palabras en la versión descrita por el proyecto. | **BLOQUEADO / ACLARACIÓN** | Obtener confirmación escrita de los titulares que aclare si el entrenamiento de un modelo destinado a monetización y la distribución del modelo o sus derivados están permitidos, y qué términos prevalecen. La etiqueta CC BY de un registro no basta para ignorar las condiciones oficiales específicas. |
| DIHANA — Zenodo 5572470 | El registro Zenodo describe 900 diálogos, 6.278 turnos de usuario y 225 participantes. El catálogo institucional de la UPV/EHU indica CC BY 4.0, pero hay que confirmar que esa licencia cubre todos los archivos del paquete y revisar la documentación de adquisición y privacidad. | Diálogo espontáneo humano-computadora en dominio restringido de información ferroviaria; útil para actos de diálogo, no para conversación general. | **PENDIENTE** | Verificar derechos del paquete exacto, licencia dentro del archivo, condiciones de uso, consentimiento/anonimización, atribución y tratamiento de audio. Empezar por transcripciones; no usar audio ni metadatos de hablantes innecesarios. |
| esCorpiusDialog v1.3 | CC BY 4.0 cubre metadatos estructurales nuevos y derechos de compilación; el artículo aclara que el contenido reconstruido depende de los derechos y términos de las fuentes originales. Los libros de Project Gutenberg citados se verificaron como dominio público en EE. UU.; esa conclusión no debe extrapolarse a todo el texto ni a otras jurisdicciones. | Diálogos segmentados multilingües, con fuentes de libros, foros, Usenet y subtítulos. | **PENDIENTE POR COMPONENTE** | No tratar el dataset completo como CC BY. Revisar cada familia de fuente y cada jurisdicción; excluir contenido rehidratado o de plataformas si no hay autorización clara para el uso previsto. Solo considerar componentes con derechos verificables de forma independiente. |
| Mozilla Common Voice — Spanish Spontaneous Speech 6.0 | La ficha del conjunto y sus condiciones deben revisarse para la versión exacta. La ficha preliminar indica CC0-1.0 y restricciones de no identificación/no clonación de voz y de redistribución del conjunto. | Pequeño conjunto auxiliar de habla espontánea; orientado principalmente a reconocimiento de voz, no a diálogo largo. | **PENDIENTE / AUXILIAR** | Verificar licencia y términos de la versión, transcripciones validadas, consentimiento y límites sobre audio. No identificar hablantes ni clonar voces. No usar como corpus principal. |
| Tatoeba | La licencia general citada para frases es CC BY 2.0, con atribución por contribuyente/frase y posibles excepciones o condiciones por elemento. No está en la allowlist técnica actual. | Frases breves y traducciones; baja utilidad para diálogo multi-turno. | **BLOQUEADO** | Solo reconsiderar con auditoría por frase, atribución preservable y decisión explícita de ampliar la política y el curador. |
| Wikipedia en español | El contenido suele estar bajo CC BY-SA 4.0 y GFDL, con excepciones y material importado que puede tener condiciones distintas. | Texto factual y formal; útil para conocimiento y vocabulario, no representa conversación espontánea. | **PENDIENTE / COMPLEMENTARIO** | Seleccionar revisiones concretas, conservar atribución e historial según corresponda, comprobar excepciones y definir cómo se cumpliría ShareAlike en el uso y distribución de NOVA. |
| COR92 | La ficha consultada indica CC BY 4.0 y alrededor de 1.200.830 tokens; material oral histórico de 1991–1992. | Español oral histórico, posible complemento de registro. | **PENDIENTE** | Verificar descarga, versión, licencia del contenido exacto, privacidad, formato y utilidad lingüística actual. No asumir que representa Honduras ni el español contemporáneo. |
| esCorpius (dataset web distinto de esCorpiusDialog) | La ficha previamente inventariada indica CC BY-NC-ND 4.0. No debe confundirse con esCorpiusDialog. | Corpus web de gran tamaño. | **DESCARTADO** | No incorporar bajo la política comercial actual. No confundir la licencia de este recurso con la de esCorpiusDialog. |

## Reglas de aprobación

Antes de asignar **APROBADO**, registrar para la versión exacta:

1. URL y fecha de consulta; identificador persistente, versión y hash de los archivos.
2. Titular(es), licencia de cada componente y texto completo de los términos aplicables.
3. Permiso explícito para el uso previsto: entrenamiento, ajuste, evaluación, generación de derivados, distribución y monetización, según corresponda.
4. Procedencia de cada documento, método de adquisición y cadena de derechos.
5. Evidencia de consentimiento/base de publicación y medidas de anonimización; minimizar o excluir atributos demográficos.
6. Política de atribución y obligaciones ShareAlike, si existen.
7. Revisión de privacidad y seguridad; el escáner automático es una ayuda y no sustituye revisión humana.
8. Decisión humana registrada, responsable, fecha y alcance preciso de la aprobación.

## Política de uso de los estados

- PENDIENTE y BLOQUEADO no se descargan ni se incorporan al entrenamiento.
- DESCARTADO se excluye del pipeline.
- APROBADO se limita a la versión, archivos, finalidad y condiciones registradas; cualquier cambio requiere nueva revisión.
- No usar conversaciones privadas, perfiles cerrados ni scraping indiscriminado.
- Mantener evaluación y test reservados fuera del entrenamiento, incluso si sus textos parecen reutilizables.
- El informe del corpus no debe publicar texto fuente ni datos personales.

## Fuentes consultadas

- Ameresco, conversaciones de Tegucigalpa: https://corpusameresco.org/conversaciones?ciudad=Tegucigalpa
- Ameresco, licencia y documentación general: https://esvaratenuacion.es/sites/default/files/corpus_book/
- CORMA, consulta del corpus y condiciones oficiales: https://www.corma.ugent.be/es/consultar-el-corpus/
- CORMA, ficha institucional UGent: https://biblio.ugent.be/publication/01KAJQH543CK957JVB83PCAEWF
- CORMA, registro Zenodo: https://zenodo.org/records/17455998
- DIHANA, registro Zenodo: https://zenodo.org/records/5572470
- DIHANA, ficha institucional UPV/EHU: https://ekoizpen-zientifikoa.ehu.eus/documentos/668fc45bb9e7c03b01bdaf01
- esCorpiusDialog, artículo y alcance de derechos: https://www.nature.com/articles/s41597-026-09099-7
- esCorpiusDialog v1.3: https://zenodo.org/records/23773748
- Zenodo, licencias y registros con derechos mixtos: https://help.zenodo.org/docs/deposit/describe-records/licenses/
- Zenodo, permisos sobre registros: https://support.zenodo.org/help/en-gb/2-content/21-can-i-get-permission-to-use-a-specific-record

**Conclusión:** NOVA todavía no tiene un corpus aprobado para entrenamiento. La prioridad inmediata es buscar fuentes con autorización clara para uso comercial y especialmente español centroamericano; no relajar las condiciones para llenar el corpus rápidamente.

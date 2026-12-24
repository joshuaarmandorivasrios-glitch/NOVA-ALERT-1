# G1 — Investigación ampliada: español hondureño y centroamericano

**Fecha:** 2026-12-24  
**Rama revisada:** `feat/nova-professional-experience`  
**Commit base revisado:** `2837a624cd9a256bbd05b795932617fc1fbfa7bf`  
**Estado:** investigación documental; no se descargó ni incorporó ningún dataset.

## Resumen

La búsqueda confirmó que existe material académico de español hondureño y centroamericano que merece seguimiento, pero **no encontró todavía una fuente abierta con permiso comercial explícito y comprobado para entrenar NOVA**.

El candidato académico de mayor interés es COLEH, por su cobertura nacional hondureña. La publicación consultada describía 165 participantes y 172 horas grabadas a septiembre de 2023, pero también indicaba que el corpus seguía en construcción y que las transcripciones aún no estaban procesadas/disponibles. No se encontró una licencia pública que autorice entrenamiento comercial. Debe contactarse a la coordinación y solicitar permiso escrito antes de cualquier acceso o uso.

## Candidatos y estado operativo

| Recurso | Evidencia y valor | Derechos/acceso conocidos | Estado |
|---|---|---|---|
| **COLEH — Corpus Oral de la Lengua Española en Honduras** | Estudio de 2023 reporta 165 informantes, 172 horas, edades 18–85 y participantes de todos los departamentos salvo Islas de la Bahía. Entrevistas semidirigidas; potencialmente el recurso más valioso para diversidad hondureña nacional. | El estudio lo describía en construcción, sin transcripciones terminadas. Página de proyecto vinculada desde Université de Montréal. No se identificó licencia abierta ni autorización de entrenamiento/comercialización. | **PENDIENTE — contactar coordinación.** No asumir que gratuidad de consulta equivale a licencia de reutilización. |
| **Ameresco-Tegucigalpa** | Página vigente lista 10 conversaciones, 20–23 minutos cada una, transcripciones descargables por intervención y aproximadamente 36 mil palabras según suma de fichas. Muy valioso para conversación coloquial local. | La documentación del proyecto declara CC BY-NC-SA 4.0. No encaja con la política comercial de NOVA. | **BLOQUEADO** salvo autorización escrita que cubra el uso previsto o cambio formal de política. |
| **PRESEEA-Tegucigalpa / Guatemala y otros corpus regionales** | La revisión académica de corpus centroamericanos identifica muestras de Tegucigalpa, Guatemala, Costa Rica y Panamá; entrevistas sociolingüísticas útiles para variación y registro. | La disponibilidad es parcial o desigual; no se verificó licencia comercial por corpus ni por archivo. | **PENDIENTE**; revisar cada proyecto con sus coordinadores. |
| **Corpus del Español Web/Dialectos** | La página de consulta informa un corpus web de aproximadamente dos mil millones de palabras y páginas de múltiples países, con metadatos por país, género y URL. Puede ayudar a investigar distribución dialectal y localizar fuentes. | Que un texto esté indexado en un corpus o disponible en una página web no concede permiso para descargarlo y entrenar un modelo. Derechos y términos dependen de cada sitio y documento. | **NO APROBADO PARA ENTRENAMIENTO**; usar solo como herramienta de investigación lingüística dentro de sus términos. |
| **FutureBeeAI — US Spanish General Conversation Speech Dataset** | La ficha anuncia 50 horas, 70 hablantes, conversaciones espontáneas y transcripciones verificadas; menciona acentos salvadoreños, guatemaltecos y hondureños entre varios acentos de EE. UU. | El proveedor anuncia licencia comercial, pero no publica precio ni el texto contractual completo en la ficha. No es necesariamente representativo de Honduras; son hablantes de español de EE. UU. | **PENDIENTE — opción comercial de pago.** Solicitar muestra, contrato, derechos sobre entrenamiento de modelos, distribución de pesos/productos, retención, garantías y precio. No comprar ni asumir cobertura de dialecto hondureño nativo. |

## Prioridades recomendadas

1. **COLEH:** localizar la página oficial del proyecto y escribir a su coordinación para preguntar por estado actual, transcripciones, protocolo de acceso, licencias y posibilidad de autorización comercial para entrenamiento de modelos generativos. Preguntar también si se puede obtener un subconjunto anonimizado y con metadatos mínimos.
2. **PRESEEA y otros corpus centroamericanos:** solicitar información de licencia y acceso a coordinadores locales; no reutilizar automáticamente por estar disponibles en universidades.
3. **Ameresco-Tegucigalpa:** mantener bloqueado; solo reabrir si sus titulares conceden permiso escrito para el uso comercial previsto y aclaran obligaciones sobre derivados.
4. **FutureBeeAI:** tratarlo como referencia de mercado, no como opción inmediata; el precio y contrato podrían hacerlo inviable. La muestra debe confirmar la proporción real de hablantes hondureños/centroamericanos y su variedad.
5. **Corpus web masivo:** no descargar ni extraer páginas para entrenamiento sin revisar derechos y términos de cada fuente. Puede servir para diseñar búsquedas y análisis dialectales, no como autorización de corpus.

## Preguntas obligatorias al solicitar permiso

- ¿Se permite usar transcripciones y/o audio para preentrenamiento, ajuste fino y evaluación de un modelo generativo?
- ¿Se permite comercializar el modelo, ofrecer acceso público y distribuir versiones o pesos?
- ¿Qué licencia o contrato cubre el corpus y qué atribución debe conservarse?
- ¿Se permiten adaptaciones, segmentación, normalización y creación de ejemplos derivados?
- ¿Qué consentimiento tienen los participantes y qué límites de privacidad o publicación aplican?
- ¿Se pueden conservar identificadores de hablante? Por defecto, NOVA debe excluirlos y minimizar metadatos.
- ¿Se pueden publicar estadísticas agregadas sin publicar transcripciones ni datos personales?
- ¿Qué versión exacta, archivos y huellas digitales (hashes) quedarían cubiertos por el permiso?

## Fuentes consultadas

- Lanza, Danny Fernando (2023), *Los corpus orales del español centroamericano: compilación y mirada valorativa*, Normas 13(1): https://doi.org/10.7203/Normas.v13i1.27658
- Estudio de corpus centroamericanos, sección COLEH y tabla de acceso: https://pdfs.semanticscholar.org/8b51/91aa9d5bb8183c55d8d79ca68723dca647b7.pdf
- Página de proyecto/enlaces de Enrique Pato, Université de Montréal: https://esp-montreal.jimdoweb.com/enlaces/
- COLEH, página enlazada desde el sitio del proyecto: https://portfolio.umontreal.ca/view/view.php?id=269744
- Ameresco-Tegucigalpa, listado de conversaciones y descargas: https://corpusameresco.org/conversaciones?ciudad=Tegucigalpa
- Ameresco, documentación de licencia: https://esvaratenuacion.es/sites/default/files/corpus_book/
- Corpus del Español, ayuda sobre corpus web y dialectos: https://www.corpusdelespanol.org/web-dial/help/texts.asp
- FutureBeeAI, ficha de dataset conversacional español EE. UU.: https://www.futurebeeai.com/dataset/speech-dataset/general-conversation-us-spanish

## Decisión

**No hay todavía una fuente nueva aprobada para G3.** El siguiente paso más valioso es consultar directamente a la coordinación de COLEH. La autorización debe cubrir expresamente entrenamiento generativo y explotación comercial; el acceso gratuito o académico no basta.

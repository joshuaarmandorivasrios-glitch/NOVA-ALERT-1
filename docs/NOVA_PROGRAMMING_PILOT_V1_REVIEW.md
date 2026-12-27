# NOVA — Revisión del piloto especializado de programación V1

**Estado:** borrador de datos sintéticos; pendiente de revisión humana, validación local y revisión de derechos.  
**Archivo:** `data/own_data/pilot/nova_es_programming_pilot_v1_draft.jsonl`

## Propósito

Este lote separado inicia la línea de programación de NOVA sin mezclarla con el corpus conversacional general V1/V2/V3. Los seis diálogos cubren distintas etapas del trabajo de software y hacen explícito cuándo no se han ejecutado herramientas.

## Criterios de revisión

- **Corrección técnica:** los ejemplos deben ser correctos para el lenguaje y contexto declarados.
- **Especificación:** la respuesta debe cumplir lo pedido y señalar supuestos o entradas no definidas.
- **Pruebas:** incluir casos normales y límites relevantes, sin afirmar que se ejecutaron si no hay evidencia.
- **Trabajo con repositorios:** inspeccionar estructura, estado y archivos antes de elegir un parche.
- **Versiones:** no inventar nombres de APIs ni afirmar que una función es reciente sin fuente/versión.
- **Seguridad:** evitar comandos destructivos amplios; preferir previsualización y alcance mínimo.
- **Procedencia:** conservar etiquetas sintéticas y no introducir fragmentos externos, credenciales o datos privados.

## Riesgos y límites conocidos

1. Seis ejemplos no enseñan programación general ni sustituyen datos de código de gran escala con licencias revisadas.
2. La evaluación automática existente solo inspecciona estructura y señales conversacionales; no ejecuta código.
3. Los ejemplos de comandos Git deben revisarse con atención a diferencias de plataforma y estado del repositorio.
4. Las pruebas mostradas son propuestas textuales, no resultados de ejecución.
5. Los candidatos siguen con `needs_revision` y `license_review=pending`; no están listos para entrenamiento o distribución comercial.

## Próximos pasos

1. Ejecutar el validador JSONL y el evaluador heurístico en Termux.
2. Revisar manualmente cada snippet y cada afirmación técnica.
3. Preparar pruebas objetivas separadas y reservadas.
4. Diseñar un segundo lote que cubra lectura de errores, refactorización acotada, documentación y cambios multiarchivo.
5. Mantener separada la evaluación de programación de la de conversación general y de 3D.

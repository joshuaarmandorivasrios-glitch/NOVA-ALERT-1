# Entrenamiento limpio de Alert 1

El archivo `Proyecto_Nova_v3.zip` se conserva intacto. El script `tools/entrenar_limpio.py` crea una copia temporal del entrenador y corrige dos riesgos:

1. No reincorpora el conjunto EXAMEN58 al entrenamiento.
2. Filtra también las frases que la ampliación automática (`augment`) pudiera volver a generar si coinciden con validación o prueba tras normalizarse.

Además calcula macro-F1 para validación, prueba y EXAMEN58. La salida queda en una carpeta aparte y no sustituye `publicado.html`.

## Ejecución

Requiere Python 3 y NumPy:

```bash
python tools/entrenar_limpio.py Proyecto_Nova_v3.zip --epochs 500
```

Para comprobar el flujo sin hacer un entrenamiento completo:

```bash
python tools/entrenar_limpio.py Proyecto_Nova_v3.zip --epochs 2 --out prueba-rapida
```

El resultado de 2 épocas es solo una prueba técnica, no una evaluación válida de calidad. Ejecuta las 500 épocas en un entorno con recursos suficientes y compara siempre contra el baseline. EXAMEN58 deja de ser comparable con los resultados históricos porque ahora se mantiene fuera del entrenamiento.

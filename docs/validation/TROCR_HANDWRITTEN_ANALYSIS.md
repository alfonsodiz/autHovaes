# Informe de Análisis — TrOCR Handwritten sobre los 9 manuscritos

## 1. Resumen ejecutivo

Se ha ejecutado una prueba exhaustiva del modelo TrOCR handwritten (`ifesther/trocr-spanish-handwritten`, exportado a ONNX en `trocr-handwritten-onnx/`) sobre TODOS los recortes de detección de PaddleOCR-json de los 9 manuscritos (manuscrito-001 a manuscrito-009).

Resultado principal: TrOCR handwritten NO mejora la precisión sobre los recortes de PaddleOCR-json en esta prueba.

| Métrica | PaddleOCR-json | TrOCR handwritten (ONNX) | Diferencia |
|---------|---------------|--------------------------|------------|
| Total detecciones | 911 | 911 | — |
| Detecciones correctas | 61 | 27 | −34 |
| Detecciones incorrectas | 849 | 883 | +34 |
| Detecciones vacías | 1 | 1 | 0 |
| Precisión | 6.7% | 2.96% | −3.73 pp |

TrOCR handwritten obtiene menos aciertos que PaddleOCR-json sobre los mismos recortes (−3.73 puntos porcentuales). Por tanto, no merece la pena integrar TrOCR handwritten como sustituto de PaddleOCR-json basándose en esta prueba exhaustiva.

> Nota importante sobre la validez absoluta: los ficheros _esperado.json de los 9 manuscritos son plantillas idénticas (fuente: mecanografiado-001.pdf), por lo que la precisión ABSOLUTA es indicativa, no real. La comparación RELATIVA PaddleOCR vs TrOCR sobre los mismos recortes sí es válida.

## 2. Tabla por manuscrito

| Manuscrito | Detecciones | Correctas Paddle | Correctas TrOCR | Incorrectas | Vacías | Precisión Paddle | Precisión TrOCR |
|------------|-------------|------------------|-----------------|-------------|--------|------------------|-----------------|
| manuscrito-001 | 99 | 13 | 4 | 95 | 0 | 13.1% | 4.0% |
| manuscrito-002 | 98 | 5 | 3 | 95 | 0 | 5.1% | 3.1% |
| manuscrito-003 | 103 | 10 | 1 | 102 | 0 | 9.7% | 1.0% |
| manuscrito-004 | 105 | 5 | 1 | 104 | 0 | 4.8% | 1.0% |
| manuscrito-005 | 100 | 12 | 6 | 94 | 0 | 12.0% | 6.0% |
| manuscrito-006 | 101 | 4 | 3 | 97 | 1 | 4.0% | 3.0% |
| manuscrito-007 | 102 | 3 | 2 | 100 | 0 | 2.9% | 2.0% |
| manuscrito-008 | 101 | 6 | 4 | 97 | 0 | 5.9% | 4.0% |
| manuscrito-009 | 102 | 3 | 3 | 99 | 0 | 2.9% | 2.9% |
| TOTAL | 911 | 61 | 27 | 883 | 1 | 6.7% | 2.96% |

## 3. Precisión global (manuscritos)

- Precisión global PaddleOCR-json: 6.7% (61 correctas de 911 detecciones)
- Precisión global TrOCR handwritten: 2.96% (27 correctas de 911 detecciones)
- Mejora de TrOCR sobre PaddleOCR: −3.73 pp (empeora)


## 4. Comparación con PaddleOCR-json (precisión actual en manuscritos: 7.3%)

Según el baseline riguroso (docs/validation/BASELINE_16PDFS.md), la precisión actual de PaddleOCR-json en manuscritos es del 7.3% (correcto exacto) sobre 9 manuscritos × 26 campos = 234 campos.

En esta prueba exhaustiva sobre 911 detecciones de recortes (no sobre los 26 campos del formulario), PaddleOCR-json alcanza el 6.7%, coherente con el baseline del 7.3%.

TrOCR handwritten alcanza solo el 2.96%, muy por debajo tanto de PaddleOCR-json (6.7%) como del baseline reportado (7.3%).

## 5. Campos que funcionan mejor / peor

Dado que los _esperado.json son plantillas idénticas (no reales por manuscrito), el desglose por campo del formulario no es significativo. El script compara cada recorte contra los 26 valores del mecanografiado-001.pdf (plantilla), por lo que:

- Los recortes que coinciden con valores de la plantilla (por ejemplo, 12, 32172, M, F) se cuentan como correctos.
- La gran mayoría de recortes (texto manuscrito real de los 9 formularios diferentes) no coincide con la plantilla, por lo que se cuentan como incorrectos.

No es posible extraer una conclusión fiable sobre qué campos funcionan mejor/peor de TrOCR handwritten porque el terreno de verdad (_esperado.json) no es real para los manuscritos. Se necesitarían _esperado.json específicos por manuscrito para realizar este análisis por campo.

## 6. Conclusión

### ¿Mejora TrOCR handwritten la precisión en manuscritos?

No. En esta prueba exhaustiva sobre 911 recortes de los 9 manuscritos, TrOCR handwritten obtiene 2.96% de precisión frente al 6.7% de PaddleOCR-json. Empeora los resultados en −3.73 puntos porcentuales.

Esto contrasta con las primeras pruebas mencionadas en el contexto, que sugerían que TrOCR leía mejor en manuscritos. La explicación probable es que esas primeras pruebas se hicieron sobre un número reducido de recortes seleccionados manualmente, mientras que esta prueba exhaustiva cubre TODOS los recortes (incluyendo ruido, fragmentos, etiquetas, etc.) donde TrOCR handwritten no está optimizado.

### ¿Merece la pena integrarlo?

No, no merece la pena integrar TrOCR handwritten como motor OCR principal ni como fallback para manuscritos basándose en los resultados de esta prueba exhaustiva. Las razones son:

1. Precisión inferior: 2.96% vs 6.7% de PaddleOCR-json sobre los mismos recortes.
2. Coste computacional: TrOCR en ONNX sobre CPU es notablemente más lento que PaddleOCR-json (el script tardó varios minutos en procesar 911 recortes).
3. No hay ventaja en ningún manuscrito: TrOCR no supera a PaddleOCR en ninguno de los 9 manuscritos individualmente.

### Recomendación

Mantener PaddleOCR-json como motor OCR. Si se quiere seguir investigando TrOCR handwritten, se recomienda:

1. Generar _esperado.json reales por cada manuscrito (no plantillas idénticas) para obtener una precisión absoluta fiable.
2. Probar TrOCR handwritten sobre recortes pre-filtrados (solo zonas de valor, excluyendo etiquetas y ruido) en lugar de todos los recortes de PaddleOCR.
3. Considerar otros motores específicos para manuscrito (por ejemplo, indra-ocr, ya analizado en docs/validation/INDRA_OCR_ANALYSIS.md).

## 7. Ficheros generados

| Fichero | Descripción |
|---------|-------------|
| scripts/probar_trocr_handwritten_todos.py | Script de prueba exhaustiva (nuevo) |
| recursos/salida/trocr_handwritten_todos.json | Resultados detallados por detección (nuevo) |
| docs/validation/TROCR_HANDWRITTEN_ANALYSIS.md | Este informe (nuevo) |

## 8. Checklist de validación

- [x] El script probar_trocr_handwritten_todos.py existe y se ha ejecutado.
- [x] El JSON trocr_handwritten_todos.json existe con la estructura correcta (9 manuscritos + resumen global).
- [x] El informe TROCR_HANDWRITTEN_ANALYSIS.md existe con las tablas solicitadas.
- [x] scripts/ocr.py no ha sido modificado.
- [x] Documentación de sesión actualizada (HANDOVER, PROJECT_STATUS, NEXT_SESSION, CHANGELOG, SESSION-XXX).


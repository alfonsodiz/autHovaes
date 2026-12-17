# Informe de Validación — Thulium HTR sobre manuscrito-001

## 1. Resumen ejecutivo

Se ha investigado y probado Thulium HTR (thulium-htr v1.2.1) sobre el recorte de PERICO del manuscrito-001 (coordenadas 136,720,670,767).

Resultado principal: Thulium NO puede reconocer texto manuscrito en este estado. La API de alto nivel falla porque HTRPipeline no es callable, y los modelos se inicializan con pesos aleatorios sin checkpoints reales.

| Métrica | Resultado |
|---------|-----------|
| Thulium instalado e importable | Sí (v1.2.1) |
| Idioma español (es) disponible | Sí |
| Exportación a ONNX posible | Sí (vía torch.onnx.export, no nativa) |
| Modelo ONNX exportado | Sí (0.20 MB) |
| Modelo ONNX cargable con onnxruntime | Sí |
| Reconocimiento de PERICO | No (texto obtenido: None) |
| Thulium usable para OCR de manuscritos | No |

Conclusión: Thulium no mejora la precisión en manuscritos y no merece la pena integrarlo en este estado.

## 2. Resultado de la investigación

Véase docs/research/THULIUM_ANALYSIS.md para la investigación detallada.

Puntos clave:

1. Español disponible: El idioma es está registrado en SUPPORTED_LANGUAGES con caracteres especiales (áéíóúüñÁÉÍÓÚÜÑ¿¡).

2. Sin exportación ONNX nativa: Thulium no tiene método integrado para exportar a ONNX. Se debe usar torch.onnx.export externamente, lo que requiere el paquete adicional onnxscript.

3. API no funcional: recognize() falla con TypeError: HTRPipeline object is not callable porque HTRPipeline no implementa __call__. Los métodos internos son placeholders.

4. Pesos aleatorios: Los modelos se inicializan con eval() pero sin cargar checkpoints reales, por lo que no producen resultados significativos.

5. Dependencia pesada: Requiere PyTorch (torch>=2.0.0) como dependencia obligatoria.

## 3. Resultado de la prueba con PERICO

### 3.1 Recorte de prueba

- Imagen fuente: recursos/salida/manuscrito-001_p1.png
- Recorte: recursos/salida/recorte_perico.png (coordenadas 136, 720, 670, 767)
- Tamaño del recorte: 534 × 47 píxeles
- Texto esperado: PERICO

### 3.2 Ejecución de Thulium recognize

```python
from thulium.api import recognize
resultado = recognize(
    str(recorte_perico),
    model="cnn_transformer_ctc_base",
    language="es",
    return_confidence=True,
    device="cpu",
)
```

Resultado: TypeError: HTRPipeline object is not callable

El texto obtenido fue None. No hay coincidencia con PERICO.

### 3.3 Exportación y prueba del modelo ONNX

A pesar de que la API de reconocimiento no funciona, se logró exportar la arquitectura del modelo a ONNX usando torch.onnx.export:

- Modelo guardado en: C:/autHovaes/thulium-onnx/thulium_htr_es.onnx
- Tamaño: 0.20 MB
- Input: pixel_values [batch, 3, 64, width] (width dinámico)
- Output: log_probs [sequence, 1, 98] (98 clases del vocabulario español)
- Carga con onnxruntime: OK
- Ejecución con onnxruntime: OK (shapes de salida correctas)

Limitación: El modelo tiene pesos aleatorios (no hay checkpoints reales cargados por Thulium), por lo que la salida no tiene significado semántico.

## 4. Comparación con PaddleOCR-json y TrOCR handwritten

| Motor | Precisión en manuscritos | Estado |
|-------|-------------------------|--------|
| PaddleOCR-json | 7.3% (baseline 16 PDFs) | Funcional, integrado en pipeline |
| TrOCR handwritten (ONNX) | 2.96% (prueba exhaustiva 911 recortes) | No mejora, no se integra |
| Thulium HTR | No funcional (0% utilizable) | No se puede probar, no se integra |

Thulium no ofrece ninguna ventaja sobre PaddleOCR-json ni sobre TrOCR handwritten. De hecho, no puede usarse en absoluto para OCR de manuscritos en su estado actual.

## 5. Conclusión

### ¿Thulium mejora la precisión en manuscritos?

No. Thulium no puede reconocer texto manuscrito en su versión actual (1.2.1). La API de reconocimiento falla debido a que HTRPipeline no es callable, y los modelos no tienen pesos entrenados cargados.

### ¿Merece la pena integrarlo?

No. Las razones son:

1. No funciona: No se puede realizar reconocimiento de texto con la API actual.
2. Sin exportación nativa: No hay método integrado para ONNX; se requiere torch.onnx.export externo con dependencia adicional (onnxscript).
3. Dependencia pesada: Requiere PyTorch, lo cual es incompatible con las restricciones del proyecto (Python Portable, sin instalación de dependencias pesadas).
4. Sin modelos reales: Los checkpoints no están disponibles/cargados, por lo que incluso si se solucionara el problema de la API, no habría modelos entrenados para usar.

### Recomendación

Mantener PaddleOCR-json como motor OCR principal. No se recomienda integrar Thulium HTR hasta que la librería madure y ofrezca una API funcional con modelos pre-entrenados disponibles.

Si en el futuro se quiere reevaluar Thulium, se debería:

1. Verificar que la API recognize() funciona correctamente (que HTRPipeline sea callable o tenga un método process() usable).
2. Confirmar que existen checkpoints pre-entrenados para español que se puedan descargar y cargar.
3. Evaluar si la exportación a ONNX produce modelos con pesos reales y significativos.
4. Comparar la precisión real contra el baseline de 7.3% de PaddleOCR-json en manuscritos.

## 6. Ficheros generados

| Fichero | Descripción |
|---------|-------------|
| scripts/probar_thulium.py | Script de prueba de Thulium (nuevo) |
| recursos/salida/thulium_prueba.json | Resultados de la prueba (nuevo) |
| C:/autHovaes/thulium-onnx/thulium_htr_es.onnx | Modelo ONNX exportado (arquitectura sin pesos reales) |
| recursos/salida/recorte_perico.png | Recorte de prueba de PERICO |
| docs/research/THULIUM_ANALYSIS.md | Informe de investigación (nuevo) |
| docs/validation/THULIUM_ANALYSIS.md | Este informe de validación (nuevo) |

## 7. Checklist de validación

- [x] El informe THULIUM_ANALYSIS.md existe en docs/research/ con la investigación completa.
- [x] El informe THULIUM_ANALYSIS.md existe en docs/validation/ con resultados y conclusión.
- [x] El script probar_thulium.py existe y se ha ejecutado.
- [x] El modelo ONNX se exportó y se cargó con onnxruntime (aunque con pesos aleatorios).
- [x] scripts/ocr.py no ha sido modificado.
- [x] Documentación de sesión actualizada (HANDOVER, PROJECT_STATUS, NEXT_SESSION, CHANGELOG, SESSION-014).
# Informe de Investigación — Thulium HTR (Multilingüe)

## 1. Resumen ejecutivo

Se ha investigado Thulium HTR (thulium-htr v1.2.1, PyPI), una librería Python para reconocimiento de texto manuscrito (HTR) multilingüe que declara soporte para 56+ idiomas incluido el español (es), y que menciona ONNX export como característica de producción.

Conclusión principal: Thulium no es viable para integrar en el pipeline actual en este estado.

- El modelo para español (es) sí está disponible en el registro de lenguajes.
- No hay exportación ONNX nativa en Thulium; se debe usar torch.onnx.export externamente (requiere onnxscript).
- HTRPipeline no es callable, por lo que la API de alto nivel (recognize()) falla con TypeError: HTRPipeline object is not callable.
- Los modelos se inicializan con pesos aleatorios (no se cargan checkpoints reales), por lo que no producen resultados significativos.
- No se pudo reconocer PERICO en el recorte de prueba.
- Requiere PyTorch como dependencia obligatoria, lo cual es pesado para el despliegue final del proyecto (que busca evitar instalaciones pesadas).

## 2. Investigación: documentación y características

### 2.1 Origen y licencia

- Paquete PyPI: thulium-htr v1.2.1 (publicado 12/12/2025)
- Repositorio declarado: https://github.com/olaflaitinen/Thulium (no accesible durante la investigación — 404)
- Licencia: Apache 2.0

### 2.2 Características declaradas (PyPI)

| Característica | Descripción |
|---------------|-------------|
| Idiomas | 56+ idiomas en 10 escrituras (Latín, Cirílico, Griego, Árabe, Hebreo, Devanagari, Chino, Japonés, Coreano, Georgiano) |
| Arquitecturas | CNN-LSTM-CTC, CNN-Transformer-CTC, ViT-Transformer-Seq2Seq (variantes tiny/small/base/large) |
| Inferencia | Optimized inference with ONNX export and mixed precision |
| Decodificación | CTC beam search con n-gram y neural language models |
| IA explicable | Attention visualization, saliency maps, confidence analysis |

### 2.3 Modelos y benchmarks (dataset IAM, inglés)

| Modelo | CER | WER | Latencia |
|--------|-----|-----|----------|
| thulium-tiny | 5.2% | 14.1% | 12ms |
| thulium-base | 3.8% | 10.2% | 28ms |
| thulium-large | 2.9% | 7.8% | 65ms |

Medido en NVIDIA A100, batch size 1, PyTorch 2.0+

### 2.4 Soporte para español (es)

El idioma español sí está disponible en thulium.data.language_profiles.SUPPORTED_LANGUAGES:

- Código: es
- Nombre: Spanish
- Escritura: Latin
- Región: Western Europe
- Caracteres extra: áéíóúüñÁÉÍÓÚÜÑ¿¡
- Decodificador por defecto: ctc_beam
- Tokenización: char
- Perfil del modelo: htr_latin_multilingual

## 3. Investigación: exportación a ONNX

### 3.1 ¿Existe exportación ONNX nativa?

No. Thulium no tiene ningún método integrado para exportar modelos a ONNX. Se buscó en todo el código fuente del paquete (thulium/) y no hay referencias a onnx, export_onnx, to_onnx, etc.

La característica ONNX export mencionada en PyPI se refiere a que se puede exportar modelos de PyTorch a ONNX usando torch.onnx.export externamente, no que Thulium lo haga nativamente.

### 3.2 Cómo se exportó en esta prueba

Se utilizó torch.onnx.export (PyTorch 2.15) sobre el HTRModel de Thulium:

```python
import torch
from thulium.pipeline.htr_pipeline import HTRPipeline

pipeline = HTRPipeline(device="cpu", language="es")
recognizer = pipeline.recognizer
recognizer.eval()

dummy_input = torch.randn(1, 3, 64, 256)

torch.onnx.export(
    recognizer,
    dummy_input,
    "thulium_htr_es.onnx",
    export_params=True,
    opset_version=13,
    do_constant_folding=True,
    input_names=["pixel_values"],
    output_names=["log_probs"],
    dynamic_axes={
        "pixel_values": {0: "batch", 3: "width"},
        "log_probs": {0: "batch", 1: "sequence"},
    },
)
```

Requisito adicional: torch.onnx.export en PyTorch 2.15 requiere el paquete onnxscript (se instaló por separado).

### 3.3 Resultado de la exportación

| Aspecto | Valor |
|---------|-------|
| Modelo exportado | C:/autHovaes/thulium-onnx/thulium_htr_es.onnx |
| Tamaño | 0.20 MB |
| Input | pixel_values [batch, 3, 64, width] (width dinámico) |
| Output | log_probs [sequence, 1, 98] (98 clases vocabulario español) |
| Carga con onnxruntime | OK |
| Ejecución con onnxruntime | OK |
| Pesos del modelo | Aleatorios (no hay checkpoints reales cargados) |

## 4. Investigación: API de reconocimiento

### 4.1 API de alto nivel (thulium.api.recognize)

```python
from thulium.api import recognize
text = recognize("handwriting.png", language="es", return_confidence=True)
```

Parámetros:

- image: ruta, np.ndarray, o PIL.Image
- model: "cnn_lstm_ctc_{tiny,small,base,large}", "cnn_transformer_ctc_{tiny,small,base,large}", "vit_transformer_seq2seq_{tiny,small,large}"
- language: código ISO 639-1 (incluyendo "es")
- device: "auto", "cpu", "cuda", "cuda:N"

### 4.2 Problema encontrado

La función recognize() llama a model_instance(preprocessed) donde model_instance es un HTRPipeline. Sin embargo, HTRPipeline no implementa __call__, por lo que se produce:

```
TypeError: 'HTRPipeline' object is not callable
```

Esto confirma que el código de Thulium 1.2.1 es un esqueleto/placeholder no funcional para inferencia directa. Los métodos internos (_preprocess, _decode, decode_greedy) también son placeholders que retornan valores dummy.

## 5. Prerrequisitos y dependencias

Thulium requiere las siguientes dependencias (instaladas en C:/autHovaes/libs_thulium/):

| Paquete | Versión | Notas |
|---------|---------|-------|
| torch | 2.15.0 | Obligatorio, pesado (~200MB) |
| torchvision | 0.29.2 | Obligatorio |
| Pillow | 13.0.0 | Procesamiento de imagen |
| numpy | 2.5.5 | Operaciones numéricas |
| opencv-python-headless | 5.1.0.95 | Procesamiento de imagen |
| scikit-learn | 1.10.0 | Utilidades |
| onnxscript | 0.7.2 | Requerido por torch.onnx.export |
| onnxruntime | 1.32.0 | Para ejecutar modelos ONNX |

Impacto en el despliegue: Añadir PyTorch al producto final incrementaría significativamente el tamaño del paquete y requeriría instalación de dependencias nativas, lo cual choca con las restricciones del proyecto (Python Portable exclusivamente, sin privilegios de administrador).
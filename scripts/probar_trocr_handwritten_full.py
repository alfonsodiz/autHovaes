import sys
sys.path.insert(0, 'recursos/libs')
import os
import numpy as np
import onnxruntime
from PIL import Image
from transformers import TrOCRProcessor, VisionEncoderDecoderConfig

# 1. Cargar procesador y configuración
repo_path = "trocr-handwritten-onnx"
processor = TrOCRProcessor.from_pretrained("ifesther/trocr-spanish-handwritten", backend="pil")
config = VisionEncoderDecoderConfig.from_pretrained(repo_path)

# 2. Cargar modelos ONNX
providers = ['CPUExecutionProvider']
encoder = onnxruntime.InferenceSession(os.path.join(repo_path, "encoder_model.onnx"), providers=providers)
decoder = onnxruntime.InferenceSession(os.path.join(repo_path, "decoder_model.onnx"), providers=providers)

# 3. Función de generación
def generate(decoder, encoder_outputs, batch_size, config, max_length=128):
    decoder_input_ids = np.full((batch_size, 1), config.decoder_start_token_id, dtype=np.int64)
    finished = np.zeros(batch_size, dtype=bool)
    for step in range(max_length):
        decoder_outputs = decoder.run(None, {"input_ids": decoder_input_ids, "encoder_hidden_states": encoder_outputs})[0]
        next_token_logits = decoder_outputs[:, -1, :]
        next_tokens = np.argmax(next_token_logits, axis=-1)
        just_finished = (next_tokens == config.eos_token_id)
        finished = finished | just_finished
        next_tokens[finished] = config.pad_token_id
        next_tokens = next_tokens.reshape(-1, 1)
        decoder_input_ids = np.concatenate([decoder_input_ids, next_tokens], axis=1)
        if np.all(finished):
            break
    return decoder_input_ids

# 4. Probar todos los campos manuscritos con coordenadas corregidas (imagen 2482x3509)
imaxe_path = "recursos/salida/manuscrito-001_p1.png"
img = Image.open(imaxe_path).convert("RGB")
ancho, alto = img.size
print(f"Imaxe: {ancho} x {alto} px")

# Coordenadas aproximadas para la imagen de 2482x3509 (escala 300 DPI)
# (x1, y1, x2, y2) - axustar se é necesario
campos = [
    ("nome", 150, 670, 600, 740, "PERICO"),
    ("primeiroApelido", 600, 670, 1100, 740, "DE LOS PALOTES"),
    ("segundoApelido", 1100, 670, 1600, 740, "MENGANO"),
    ("dni", 1600, 670, 2100, 740, "12345678Z"),
    ("tipoVia", 150, 790, 600, 860, "LUGAR"),
    ("nomeVia", 600, 790, 1500, 860, "SITIO ONDE SE VIVE"),
    ("lugar", 1100, 890, 1600, 960, "ALBEIROS"),
    ("cp", 150, 1000, 400, 1060, "32172"),
    ("provincia", 400, 1000, 800, 1060, "OURENSE"),
    ("concello", 800, 1000, 1500, 1060, "AMOEIRO"),
    ("localidade", 1500, 1000, 2100, 1060, "TRASALBA"),
    ("telefono", 150, 1120, 600, 1190, "988123456"),
    ("telefonoMovil", 600, 1120, 1100, 1190, "678910234"),
    ("correo", 1100, 1120, 2000, 1190, "PERICO5671I@GMAIL.COM"),
    ("dataNacemento", 150, 1240, 600, 1310, "21/10/1971"),
    ("tituloEstranxeiro", 150, 2950, 1700, 3030, "EDUCACION MEDIA GENERAL EN CIENCIAS"),
    ("paisTitulo", 1700, 2950, 2200, 3030, "VENEZUELA"),
    ("nomeCentro", 150, 3080, 1300, 3160, "UE COLEGIO VENEZOLANO"),
    ("anoAcademico", 1700, 3080, 2100, 3160, "1987"),
]

print(f"{'Campo':<20} {'TrOCR handwritten':<50} {'Esperado':<50} {'¿OK?'}")
print("-" * 130)

for nombre, x1, y1, x2, y2, esperado in campos:
    crop = img.crop((x1, y1, x2, y2))
    pixel_values = processor(crop, return_tensors="np").pixel_values
    encoder_outputs = encoder.run(None, {"pixel_values": pixel_values})[0]
    generated_ids = generate(decoder, encoder_outputs, pixel_values.shape[0], config)
    text = processor.batch_decode(generated_ids, skip_special_tokens=True, clean_up_tokenization_spaces=False)[0]
    ok = "✓" if text.strip().upper() == esperado.upper() else "✗"
    print(f"{nombre:<20} {text:<50} {esperado:<50} {ok}")
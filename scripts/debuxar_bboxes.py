import sys
sys.path.insert(0, 'recursos/libs')
import os
import json
import subprocess
from PIL import Image, ImageDraw

# 1. Configuración
imagen_path = "recursos/salida/manuscrito-001_p1.png"
paddleocr_path = "recursos/paddleocr-json/PaddleOCR-json.exe"
salida_path = "recursos/salida/manuscrito-001_bboxes.png"

# 2. Ejecutar PaddleOCR-json para obtener las detecciones
resultado = subprocess.run(
    [paddleocr_path, f'-image_path={os.path.abspath(imagen_path)}'],
    capture_output=True,
    text=True,
    encoding="utf-8",
    errors="replace",
    cwd=os.path.dirname(os.path.abspath(paddleocr_path)),
    timeout=300,
)

if resultado.returncode != 0:
    print(f"ERROR: PaddleOCR-json falló: {resultado.stderr}")
    sys.exit(1)

salida = resultado.stdout.strip()
inicio = salida.find("{")
fin = salida.rfind("}")
if inicio == -1 or fin == -1:
    print("ERROR: No se encontró JSON en la salida del OCR")
    sys.exit(1)

datos = json.loads(salida[inicio:fin+1])
detecciones = datos.get("data", [])

print(f"Total de detecciones: {len(detecciones)}")

# 3. Cargar la imagen y dibujar los bboxes
img = Image.open(imagen_path).convert("RGB")
draw = ImageDraw.Draw(img)

for i, det in enumerate(detecciones):
    box = det.get("box", [])
    if len(box) != 4:
        continue
    # Dibujar el polígono (los 4 puntos del bbox)
    puntos = [(p[0], p[1]) for p in box]
    draw.polygon(puntos, outline="red", width=3)
    # Añadir el texto (opcional, puede ser muy pequeño)
    # draw.text((puntos[0][0], puntos[0][1]), det.get("text", ""), fill="blue")

# 4. Guardar la imagen
img.save(salida_path)
print(f"Imagen con bboxes guardada en: {salida_path}")
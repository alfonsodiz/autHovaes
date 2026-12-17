#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Servidor HTTP local para el pipeline OCR (Indra OCR con words=True).

Implementa ADR-001: comunicacion extension Chrome/Edge <-> proceso Python
por HTTP local en 127.0.0.1:<puerto efímero>.

Caracteristicas:
  - Socket solo en 127.0.0.1 (nunca 0.0.0.0).
  - Fichero de estado en %TEMP%\authovaes-ocr.json con {porto, token, pid}.
  - CORS estricto: solo origen chrome-extension://<id> configurado.
  - Token compartido obligatorio (header X-Auth-Token).
  - Timeout de 30 minutos sin peticiones (cierre automatico).
  - Instancia unica: si ya hay un proceso escuchando, rechaza arrancar.
  - Al morir, borra el fichero de estado.

Endpoints:
  - GET  /status : devuelve estado del servidor.
  - POST /ocr    : recibe {pdf_path}, ejecuta el pipeline OCR,
                   devuelve JSON segun DATA_MODEL.md.

Uso:
    python scripts/servidor_ocr.py [--puerto N] [--token TOKEN] [--extension-id ID]
"""

import argparse
import json
import os
import signal
import socket
import sys
import threading
import time
import uuid
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path

_HERE = Path(__file__).resolve().parent


def _get_temp_dir():
    return os.environ.get("TEMP", os.environ.get("TMP", str(Path.home())))


def _status_file_path():
    return Path(_get_temp_dir()) / STATUS_FILE_NAME


def _escribir_estado(porto, token, pid):
    estado = {
        "porto": porto,
        "token": token,
        "pid": pid,
        "inicio": time.time(),
    }
    ruta = _status_file_path()
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(estado, f, ensure_ascii=False, indent=2)
    return ruta


def _borrar_estado():
    ruta = _status_file_path()
    try:
        if ruta.exists():
            ruta.unlink()
    except OSError:
        pass


def _leer_estado():
    ruta = _status_file_path()
    if not ruta.exists():
        return None
    try:
        with open(ruta, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return None


def _puerto_esta_en_uso(porto):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex((HOST, porto)) == 0


def _buscar_puerto_libre():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((HOST, 0))
        return s.getsockname()[1]
_PROJECT = _HERE.parent
if str(_PROJECT / "libs_indra") not in sys.path:
    sys.path.insert(0, str(_PROJECT / "libs_indra"))

sys.path.insert(0, str(_HERE))
import ocr  # noqa: E402

HOST = "127.0.0.1"
STATUS_FILE_NAME = "authovaes-ocr.json"
TIMEOUT_SECONDS = 30 * 60
DEFAULT_PORT = 0

DEFAULT_ALLOWED_ORIGINS = [
    "chrome-extension://authovaes-extension-id-placeholder",
]
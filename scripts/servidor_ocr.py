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
  - POST /ocr    : recibe {pdf_path, dpi?, debug?, output_dir?}, ejecuta el pipeline OCR,
                   devuelve JSON segun DATA_MODEL.md.
                   Si debug=true, incluye p1_png_base64 y bboxes_png_base64 en la respuesta.

Uso:
    python scripts/servidor_ocr.py [--puerto N] [--token TOKEN] [--extension-id ID]
"""

import argparse
import base64
import io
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


def _pid_esta_vivo(pid):
    """Comprueba si un PID está activo en el sistema."""
    if pid is None:
        return False
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False
    except (ValueError, TypeError):
        return False


class RequestHandler(BaseHTTPRequestHandler):
    """Manejador de peticiones HTTP para el servidor OCR."""

    server_version = "AuthovaesOCR/1.0"

    def log_message(self, format, *args):
        try:
            codigo = str(args[1]) if len(args) > 1 else ""
        except Exception:
            codigo = ""
        if codigo.startswith(("4", "5")):
            sys.stderr.write(
                "%s - - [%s] %s\n"
                % (self.client_address[0], self.log_date_time_string(), format % args)
            )

    def _allowed_origin(self):
        origin = self.headers.get("Origin", "")
        allowed = getattr(self.server, "allowed_origins", [])
        if origin in allowed:
            return origin
        return None

    def _send_cors(self, origin):
        if origin:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Access-Control-Allow-Credentials", "true")
            self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Auth-Token")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")

    def _check_token(self):
        token = self.headers.get("X-Auth-Token", "")
        expected = getattr(self.server, "token", "")
        return token == expected and token != ""

    def _send_json(self, code, data, origin=None):
        body = json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self._send_cors(origin)
        self.end_headers()
        self.wfile.write(body)

    def _send_error_json(self, code, message, origin=None):
        self._send_json(code, {"error": message}, origin=origin)

    def do_OPTIONS(self):
        origin = self._allowed_origin()
        if origin is None:
            self._send_error_json(403, {"error": "Origen no permitido por CORS"}, origin=None)
            return
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", origin)
        self.send_header("Access-Control-Allow-Credentials", "true")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Auth-Token")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        origin = self._allowed_origin()
        if self.path == "/status":
            if not self._check_token():
                self._send_error_json(401, {"error": "Token invalido o faltante"}, origin=origin)
                return
            self.server.touch()
            data = {
                "status": "running",
                "host": HOST,
                "port": self.server.server_address[1],
                "pid": os.getpid(),
                "timeout_seconds": TIMEOUT_SECONDS,
            }
            self._send_json(200, data, origin=origin)
        else:
            self._send_error_json(404, {"error": "Endpoint no encontrado"}, origin=origin)

    def do_POST(self):
        origin = self._allowed_origin()
        if self.path == "/ocr":
            if not self._check_token():
                self._send_error_json(401, {"error": "Token invalido o faltante"}, origin=origin)
                return
            try:
                length = int(self.headers.get("Content-Length", 0))
            except ValueError:
                length = 0
            raw = self.rfile.read(length) if length > 0 else b""
            try:
                payload = json.loads(raw.decode("utf-8")) if raw else {}
            except (json.JSONDecodeError, UnicodeDecodeError):
                self._send_error_json(400, {"error": "Cuerpo JSON invalido"}, origin=origin)
                return
            pdf_path = payload.get("pdf_path")
            pdf_base64 = payload.get("pdf_base64")
            if not pdf_path and not pdf_base64:
                self._send_error_json(400, {"error": "Falta pdf_path o pdf_base64 en el cuerpo"}, origin=origin)
                return
            dpi = int(payload.get("dpi", 300))
            debug = bool(payload.get("debug", False))
            output_dir = payload.get("output_dir", None)

            # Si se proporciona pdf_base64, decodificarlo a un fichero temporal
            if pdf_base64 and not pdf_path:
                import tempfile
                try:
                    pdf_bytes = base64.b64decode(pdf_base64)
                    tmp = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False, dir=str(_HERE.parent / "recursos" / "salida"))
                    tmp.write(pdf_bytes)
                    tmp.close()
                    pdf_path = tmp.name
                except Exception as e:
                    self._send_error_json(400, {"error": f"Error decodificando pdf_base64: {e}"}, origin=origin)
                    return
            self.server.touch()
            try:
                resultado = _ejecutar_ocr_pipeline(pdf_path, dpi, debug=debug, output_dir=output_dir)
                if resultado["ok"]:
                    self._send_json(200, resultado["data"], origin=origin)
                else:
                    self._send_json(500, {"error": resultado["error"]}, origin=origin)
            except Exception as e:
                self._send_error_json(500, {"error": f"Error ejecutando OCR: {e}"}, origin=origin)
        else:
            self._send_error_json(404, {"error": "Endpoint no encontrado"}, origin=origin)


def _ejecutar_ocr_pipeline(pdf_path, dpi=300, debug=False, output_dir=None):
    """
    Ejecuta el pipeline OCR (ocr.main) capturando stdout y devolviendo un dict.
    Si debug=True, añade --debug y --output-dir al comando y lee los ficheros
    generados para incluirlos en base64 en la respuesta.
    """
    pdf = Path(pdf_path)
    if not pdf.exists():
        return {"ok": False, "error": f"PDF no encontrado: {pdf_path}"}

    cmd = ["servidor_ocr.py", str(pdf), str(dpi)]
    if debug:
        cmd += ["--debug"]
        if output_dir:
            cmd += ["--output-dir", str(output_dir)]

    old_stdout = sys.stdout
    captured = io.StringIO()
    sys.stdout = captured
    try:
        rc = ocr.main(cmd)
    finally:
        sys.stdout = old_stdout

    output = captured.getvalue().strip()
    if rc != 0:
        return {"ok": False, "error": f"Pipeline OCR devolvio codigo {rc}: {output}"}

    try:
        data = json.loads(output)
    except json.JSONDecodeError:
        return {"ok": False, "error": f"Salida del pipeline no es JSON valido: {output[:500]}"}

    # Si debug, leer los ficheros generados y incluirlos en base64
    if debug:
        try:
            nombre_base = pdf.stem
            pdf_dir = pdf.parent
            if output_dir:
                pdf_dir = Path(output_dir)

            ruta_p1 = pdf_dir / f"{nombre_base}_p1.png"
            ruta_bboxes = pdf_dir / f"{nombre_base}_bboxes.png"
            ruta_json = pdf_dir / f"{nombre_base}_debug.json"

            if ruta_p1.exists():
                with open(ruta_p1, "rb") as f:
                    data["p1_png_base64"] = base64.b64encode(f.read()).decode("utf-8")
            if ruta_bboxes.exists():
                with open(ruta_bboxes, "rb") as f:
                    data["bboxes_png_base64"] = base64.b64encode(f.read()).decode("utf-8")
            if ruta_json.exists():
                with open(ruta_json, "r", encoding="utf-8") as f:
                    data["debug_json_full"] = json.load(f)
        except Exception as e:
            data["debug_error"] = f"Error leyendo ficheros de depuración: {e}"

    return {"ok": True, "data": data}


class ServidorOCR:
    """
    Gestiona el ciclo de vida del servidor HTTP local:
    - Instancia unica (comprueba puerto y fichero de estado).
    - Timeout de inactividad (30 min).
    - Escritura y borrado del fichero de estado en %TEMP%.
    - Cleanup al detenerse.
    """

    def __init__(self, puerto, token, extension_id=None):
        self.host = HOST
        self.puerto = puerto
        self.token = token
        self.extension_id = extension_id
        self.server = None
        self.server_thread = None
        self.timeout_thread = None
        self._stop_event = threading.Event()
        self._last_request_time = time.time()
        self._lock = threading.Lock()

    @property
    def allowed_origins(self):
        if self.extension_id:
            return [f"chrome-extension://{self.extension_id}"]
        return list(DEFAULT_ALLOWED_ORIGINS)

    def touch(self):
        with self._lock:
            self._last_request_time = time.time()

    def _check_instance(self):
        """
        Devuelve (True, mensaje) si ya hay una instancia activa
        (puerto en uso o fichero de estado con PID vivo).
        """
        estado = _leer_estado()
        if estado:
            pid = estado.get("pid")
            porto = estado.get("porto")
            if _pid_esta_vivo(pid):
                return True, (
                    f"Ya hay una instancia activa (PID {pid}, puerto {porto}). "
                    "Solo se permite una instancia del servidor OCR."
                )
            _borrar_estado()
        if self.puerto != 0 and _puerto_esta_en_uso(self.puerto):
            return True, f"El puerto {self.puerto} ya esta en uso."
        return False, None

    def start(self):
        if self.puerto == 0:
            self.puerto = _buscar_puerto_libre()

        en_uso, mensaje = self._check_instance()
        if en_uso:
            print(f"ERROR: {mensaje}", file=sys.stderr)
            return False

        if _puerto_esta_en_uso(self.puerto):
            print(f"ERROR: El puerto {self.puerto} ya esta en uso.", file=sys.stderr)
            return False

        self.server = HTTPServer((self.host, self.puerto), RequestHandler)
        self.server.allowed_origins = self.allowed_origins
        self.server.token = self.token
        self.server.touch = self.touch

        _escribir_estado(self.puerto, self.token, os.getpid())

        self.server_thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.server_thread.start()

        self.timeout_thread = threading.Thread(target=self._timeout_loop, daemon=True)
        self.timeout_thread.start()

        print(f"Servidor OCR escuchando en http://{self.host}:{self.puerto}")
        print(f"Token: {self.token}")
        print(f"Fichero de estado: {_status_file_path()}")
        print("Presiona Ctrl+C para detener.")
        return True

    def _timeout_loop(self):
        while not self._stop_event.is_set():
            self._stop_event.wait(60)
            if self._stop_event.is_set():
                break
            with self._lock:
                inactivo = time.time() - self._last_request_time
            if inactivo > TIMEOUT_SECONDS:
                print(
                    f"\nTimeout de inactividad ({int(inactivo)}s). Cerrando servidor...",
                    file=sys.stderr,
                )
                self.stop()
                break

    def stop(self):
        self._stop_event.set()
        if self.server:
            try:
                self.server.shutdown()
            except OSError:
                pass
            try:
                self.server.server_close()
            except OSError:
                pass
            self.server = None
        _borrar_estado()
        print("Servidor detenido y fichero de estado borrado.")

    def wait(self):
        if self.server_thread:
            self.server_thread.join()


def main():
    parser = argparse.ArgumentParser(description="Servidor HTTP local para el pipeline OCR (ADR-001)")
    parser.add_argument(
        "--puerto", type=int, default=DEFAULT_PORT, help="Puerto de escucha (0 = puerto efímero)"
    )
    parser.add_argument(
        "--token", type=str, default=None, help="Token compartido (se genera aleatoriamente si se omite)"
    )
    parser.add_argument(
        "--extension-id",
        type=str,
        default=None,
        help="ID de la extension Chrome/Edge para CORS estricto",
    )
    args = parser.parse_args()

    token = args.token or str(uuid.uuid4())
    puerto = args.puerto

    servidor = ServidorOCR(puerto=puerto, token=token, extension_id=args.extension_id)

    def manejar_senal(signum, frame):
        print("\nSenal recibida, deteniendo servidor...", file=sys.stderr)
        servidor.stop()
        sys.exit(0)

    signal.signal(signal.SIGINT, manejar_senal)
    signal.signal(signal.SIGTERM, manejar_senal)

    if not servidor.start():
        sys.exit(1)

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        servidor.stop()


if __name__ == "__main__":
    main()
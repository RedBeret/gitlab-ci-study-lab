from __future__ import annotations

import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

import typer
from pydantic import ValidationError

from gitlab_pipeline_study_lab.logging_utils import configure_logging, get_logger
from gitlab_pipeline_study_lab.models import DeploymentRequest, RollbackRequest
from gitlab_pipeline_study_lab.simulator_store import SimulatorStore

LOGGER = get_logger(__name__)
APP = typer.Typer(add_completion=False, help="Synthetic CLI device simulator server.")


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _baseline_path() -> Path:
    return _repo_root() / "data" / "baseline" / "edge-a1.json"


class SimulatorRequestHandler(BaseHTTPRequestHandler):
    store: SimulatorStore

    def _send_json(self, status_code: HTTPStatus, payload: dict) -> None:
        encoded = json.dumps(payload).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def _read_payload(self) -> dict:
        content_length = int(self.headers.get("Content-Length", "0"))
        raw_body = self.rfile.read(content_length) if content_length else b"{}"
        return json.loads(raw_body.decode("utf-8"))

    def log_message(self, format: str, *args: object) -> None:
        LOGGER.info("simulator_http_access", extra={"path": self.path, "detail": format % args})

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path_parts = [part for part in parsed.path.split("/") if part]

        if parsed.path == "/healthz":
            self._send_json(HTTPStatus.OK, self.store.health().model_dump())
            return

        if len(path_parts) == 2 and path_parts[0] == "devices":
            snapshot = self.store.get_device(path_parts[1])
            if snapshot is None:
                self._send_json(HTTPStatus.NOT_FOUND, {"status": "not-found"})
                return
            self._send_json(HTTPStatus.OK, snapshot.model_dump())
            return

        self._send_json(HTTPStatus.NOT_FOUND, {"error": "unsupported path"})

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path_parts = [part for part in parsed.path.split("/") if part]

        if parsed.path == "/reset":
            snapshot = self.store.reset()
            self._send_json(
                HTTPStatus.OK,
                {
                    "status": "reset",
                    "hostname": snapshot.hostname,
                    "config_hash": snapshot.config_hash,
                    "generation": snapshot.generation,
                },
            )
            return

        if len(path_parts) == 3 and path_parts[0] == "devices" and path_parts[2] == "deploy":
            try:
                request_model = DeploymentRequest.model_validate(self._read_payload())
                result = self.store.deploy(path_parts[1], request_model)
            except (json.JSONDecodeError, ValidationError, ValueError) as error:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(error)})
                return
            self._send_json(HTTPStatus.OK, result.model_dump())
            return

        if len(path_parts) == 3 and path_parts[0] == "devices" and path_parts[2] == "rollback":
            try:
                rollback_request = RollbackRequest.model_validate(self._read_payload())
                result = self.store.rollback(path_parts[1], rollback_request.operator)
            except (json.JSONDecodeError, ValidationError, ValueError) as error:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(error)})
                return
            self._send_json(HTTPStatus.OK, result.model_dump())
            return

        self._send_json(HTTPStatus.NOT_FOUND, {"error": "unsupported path"})


@APP.command()
def serve(
    host: str = typer.Option("0.0.0.0", help="Host interface to bind."),
    port: int = typer.Option(8080, help="TCP port to bind."),
    data_dir: Path = typer.Option(Path(".runtime/simulator"), help="Simulator runtime directory."),
) -> None:
    configure_logging()
    store = SimulatorStore(data_dir=data_dir, baseline_path=_baseline_path())
    SimulatorRequestHandler.store = store
    server = ThreadingHTTPServer((host, port), SimulatorRequestHandler)
    LOGGER.info("simulator_started", extra={"host": host, "port": port, "data_dir": str(data_dir)})
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        LOGGER.info("simulator_stopped")
    finally:
        server.server_close()


def main() -> None:
    APP()


if __name__ == "__main__":
    main()

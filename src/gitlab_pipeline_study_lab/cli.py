from __future__ import annotations

from pathlib import Path

import typer

from gitlab_pipeline_study_lab.io_utils import ensure_artifact_directories, load_intent, write_json, write_text, zip_directory
from gitlab_pipeline_study_lab.logging_utils import configure_logging, get_logger
from gitlab_pipeline_study_lab.renderer import config_hash, render_intended_config
from gitlab_pipeline_study_lab.simulator_client import get_device, health_check, reset_simulator

app = typer.Typer(add_completion=False, help="Synthetic GitLab pipeline study lab commands.")
LOGGER = get_logger(__name__)


def _artifacts_root() -> Path:
    return Path("artifacts")


@app.command("validate-intent")
def validate_intent(
    intent: Path = typer.Option(..., exists=True, file_okay=True, dir_okay=False),
    summary: Path = typer.Option(Path("artifacts/deploy-summary/validate-summary.json")),
) -> None:
    configure_logging()
    model = load_intent(intent)
    ensure_artifact_directories(_artifacts_root())
    payload = {
        "status": "validated",
        "hostname": model.device.hostname,
        "mgmt_ip": model.device.mgmt_ip,
        "serial": model.device.serial,
        "interface_count": len(model.interfaces),
    }
    write_json(summary, payload)
    LOGGER.info("intent_validated", extra=payload)


@app.command("render-config")
def render_config(
    intent: Path = typer.Option(..., exists=True, file_okay=True, dir_okay=False),
    output: Path = typer.Option(Path("artifacts/rendered/edge-a1.cfg")),
    summary: Path = typer.Option(Path("artifacts/deploy-summary/render-summary.json")),
) -> None:
    configure_logging()
    ensure_artifact_directories(_artifacts_root())
    model = load_intent(intent)
    rendered_config = render_intended_config(model)
    write_text(output, rendered_config)
    payload = {
        "hostname": model.device.hostname,
        "config_hash": config_hash(rendered_config),
        "rendered_config_path": str(output),
    }
    write_json(summary, payload)
    LOGGER.info("config_rendered", extra=payload)


@app.command("health-check")
def simulator_health_check(
    base_url: str = typer.Option(..., help="Simulator base URL."),
    attempts: int = typer.Option(5, min=1),
    timeout: float = typer.Option(5.0, min=0.1),
    initial_delay: float = typer.Option(0.5, min=0.1),
    summary: Path | None = typer.Option(None),
) -> None:
    configure_logging()
    payload = health_check(
        base_url=base_url,
        attempts=attempts,
        timeout=timeout,
        initial_delay=initial_delay,
    )
    if summary is not None:
        write_json(summary, payload)
    LOGGER.info("simulator_healthy", extra=payload)


@app.command("verify-deployment")
def verify_deployment(
    base_url: str = typer.Option(..., help="Simulator base URL."),
    hostname: str = typer.Option(..., help="Target hostname."),
    rendered_config: Path = typer.Option(..., exists=True, file_okay=True, dir_okay=False),
    summary: Path = typer.Option(Path("artifacts/deploy-summary/verify-summary.json")),
) -> None:
    configure_logging()
    expected = rendered_config.read_text(encoding="utf-8")
    expected_hash = config_hash(expected)
    observed = get_device(base_url=base_url, hostname=hostname)
    payload = {
        "hostname": hostname,
        "expected_hash": expected_hash,
        "observed_hash": observed["config_hash"],
        "generation": observed["generation"],
        "matched": observed["config_hash"] == expected_hash and observed["rendered_config"] == expected,
    }
    write_json(summary, payload)
    LOGGER.info("deployment_verified", extra=payload)
    if not payload["matched"]:
        raise typer.Exit(code=1)


@app.command("package-artifacts")
def package_artifacts(
    source: Path = typer.Option(Path("artifacts"), exists=True, file_okay=False, dir_okay=True),
    output: Path = typer.Option(Path("artifacts/package/gitlab-pipeline-study-lab-artifacts.zip")),
) -> None:
    configure_logging()
    zip_directory(source, output)
    payload = {"source": str(source), "output": str(output)}
    LOGGER.info("artifacts_packaged", extra=payload)


@app.command("reset-simulator")
def reset_lab(
    base_url: str = typer.Option(..., help="Simulator base URL."),
    summary: Path | None = typer.Option(None),
) -> None:
    configure_logging()
    payload = reset_simulator(base_url=base_url)
    if summary is not None:
        write_json(summary, payload)
    LOGGER.info("simulator_reset", extra=payload)


def main() -> None:
    app()


if __name__ == "__main__":
    main()


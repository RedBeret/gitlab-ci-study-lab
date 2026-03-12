from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from socket import socket
from time import sleep
from urllib.error import URLError

import pytest

from gitlab_pipeline_study_lab.io_utils import load_intent, write_text
from gitlab_pipeline_study_lab.renderer import config_hash, render_intended_config
from gitlab_pipeline_study_lab.simulator_client import get_device, health_check, reset_simulator

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INTENT = REPO_ROOT / "data" / "intents" / "edge-a1.yml"


def _open_port() -> int:
    with socket() as listener:
        listener.bind(("127.0.0.1", 0))
        return int(listener.getsockname()[1])


@contextmanager
def _managed_simulator(base_url: str | None, data_dir: Path):
    use_external = os.getenv("USE_EXTERNAL_SIMULATOR") == "1" and base_url
    if use_external:
        yield base_url
        return

    port = _open_port()
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "gitlab_pipeline_study_lab.simulator_server",
            "serve",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
            "--data-dir",
            str(data_dir),
        ],
        cwd=REPO_ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    started_url = f"http://127.0.0.1:{port}"
    for _ in range(20):
        try:
            health_check(started_url, attempts=1, timeout=1.0, initial_delay=0.1)
            break
        except URLError:
            sleep(0.25)
    else:
        stdout, stderr = process.communicate(timeout=5)
        raise AssertionError(f"Simulator failed to start\nSTDOUT:\n{stdout}\nSTDERR:\n{stderr}")

    try:
        yield started_url
    finally:
        process.terminate()
        process.wait(timeout=10)


def _rendered_config_path(tmp_path: Path) -> Path:
    configured_path = os.getenv("RENDERED_CONFIG_PATH")
    if configured_path:
        return Path(configured_path)

    rendered_path = tmp_path / "edge-a1.cfg"
    intent = load_intent(DEFAULT_INTENT)
    write_text(rendered_path, render_intended_config(intent))
    return rendered_path


def test_deploy_playbook_is_idempotent_against_simulator(tmp_path: Path) -> None:
    if shutil.which("ansible-playbook") is None:
        pytest.skip("ansible-playbook is not available in this environment")

    rendered_config_path = _rendered_config_path(tmp_path)
    simulator_base_url = os.getenv("SIMULATOR_BASE_URL")

    with _managed_simulator(simulator_base_url, tmp_path / "runtime") as active_base_url:
        reset_simulator(active_base_url)

        first_summary = tmp_path / "first-deploy-summary.json"
        first_backups = tmp_path / "backups-first"
        first_run = subprocess.run(
            [
                "ansible-playbook",
                "-i",
                "ansible/inventory.yml",
                "ansible/playbooks/deploy.yml",
                "-e",
                f"rendered_config_path={rendered_config_path}",
                "-e",
                f"backup_dir={first_backups}",
                "-e",
                f"deploy_summary_path={first_summary}",
                "-e",
                f"simulator_base_url={active_base_url}",
            ],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        assert first_run.returncode == 0, first_run.stdout + first_run.stderr

        first_payload = json.loads(first_summary.read_text(encoding="utf-8"))
        assert first_payload["changed"] is True

        observed = get_device(active_base_url, "edge-a1")
        expected_hash = config_hash(rendered_config_path.read_text(encoding="utf-8"))
        assert observed["config_hash"] == expected_hash

        second_summary = tmp_path / "second-deploy-summary.json"
        second_backups = tmp_path / "backups-second"
        second_run = subprocess.run(
            [
                "ansible-playbook",
                "-i",
                "ansible/inventory.yml",
                "ansible/playbooks/deploy.yml",
                "-e",
                f"rendered_config_path={rendered_config_path}",
                "-e",
                f"backup_dir={second_backups}",
                "-e",
                f"deploy_summary_path={second_summary}",
                "-e",
                f"simulator_base_url={active_base_url}",
            ],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        assert second_run.returncode == 0, second_run.stdout + second_run.stderr

        second_payload = json.loads(second_summary.read_text(encoding="utf-8"))
        assert second_payload["changed"] is False

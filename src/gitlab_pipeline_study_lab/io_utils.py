from __future__ import annotations

import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import yaml

from gitlab_pipeline_study_lab.models import DeviceIntent

ARTIFACT_DIRECTORIES = (
    "rendered",
    "backups",
    "junit",
    "deploy-summary",
    "package",
)


def ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def ensure_artifact_directories(root: Path) -> None:
    for directory in ARTIFACT_DIRECTORIES:
        (root / directory).mkdir(parents=True, exist_ok=True)


def load_intent(path: Path) -> DeviceIntent:
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    return DeviceIntent.model_validate(payload)


def write_text(path: Path, content: str) -> None:
    ensure_parent(path)
    path.write_text(content, encoding="utf-8")


def write_json(path: Path, payload: dict) -> None:
    ensure_parent(path)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")


def zip_directory(source: Path, output: Path) -> None:
    ensure_parent(output)
    with ZipFile(output, "w", compression=ZIP_DEFLATED) as archive:
        for path in sorted(source.rglob("*")):
            if path.is_dir() or path == output:
                continue
            archive.write(path, arcname=path.relative_to(source))


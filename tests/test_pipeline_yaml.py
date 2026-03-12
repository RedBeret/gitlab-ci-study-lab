from __future__ import annotations

from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_pipeline_contains_expected_stages_and_jobs() -> None:
    pipeline = yaml.safe_load((REPO_ROOT / ".gitlab-ci.yml").read_text(encoding="utf-8"))

    assert pipeline["stages"] == ["validate", "render", "deploy", "verify", "rollback"]

    for job_name in (
        "yaml_lint",
        "python_lint",
        "ansible_syntax_check",
        "render_intended_config",
        "simulator_health_check",
        "deploy_to_simulator",
        "post_deploy_assertions",
        "package_artifacts",
        "rollback_simulator",
    ):
        assert job_name in pipeline


def test_pipeline_has_manual_gate_and_expected_artifacts() -> None:
    pipeline = yaml.safe_load((REPO_ROOT / ".gitlab-ci.yml").read_text(encoding="utf-8"))

    deploy_job = pipeline["deploy_to_simulator"]
    assert deploy_job["stage"] == "deploy"
    assert deploy_job["rules"][0]["when"] == "manual"
    assert deploy_job["rules"][0]["if"] == "$CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH"

    artifact_paths = deploy_job["artifacts"]["paths"]
    assert "artifacts/rendered/" in artifact_paths
    assert "artifacts/backups/" in artifact_paths
    assert "artifacts/deploy-summary/deploy-summary.json" in artifact_paths


from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import UTC, datetime
from pathlib import Path

from gitlab_pipeline_study_lab.models import DeploymentRequest, DeploymentResult, DeviceSnapshot, HealthResponse
from gitlab_pipeline_study_lab.renderer import config_hash


class SimulatorStore:
    def __init__(self, data_dir: Path, baseline_path: Path) -> None:
        self.data_dir = data_dir
        self.db_path = data_dir / "simulator.db"
        self.baseline_path = baseline_path
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self._initialize_database()
        self.ensure_baseline()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize_database(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS device_state (
                    hostname TEXT PRIMARY KEY,
                    rendered_config TEXT NOT NULL,
                    config_hash TEXT NOT NULL,
                    serial TEXT NOT NULL,
                    mgmt_ip TEXT NOT NULL,
                    operator TEXT NOT NULL,
                    generation INTEGER NOT NULL,
                    baseline INTEGER NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS backups (
                    id TEXT PRIMARY KEY,
                    hostname TEXT NOT NULL,
                    rendered_config TEXT NOT NULL,
                    config_hash TEXT NOT NULL,
                    serial TEXT NOT NULL,
                    mgmt_ip TEXT NOT NULL,
                    operator TEXT NOT NULL,
                    generation INTEGER NOT NULL,
                    baseline INTEGER NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )

    def _load_baseline_snapshot(self) -> DeviceSnapshot:
        payload = json.loads(self.baseline_path.read_text(encoding="utf-8"))
        payload["config_hash"] = config_hash(payload["rendered_config"])
        payload["updated_at"] = datetime.now(UTC).isoformat()
        return DeviceSnapshot.model_validate(payload)

    def ensure_baseline(self) -> None:
        baseline = self._load_baseline_snapshot()
        with self._connect() as connection:
            row = connection.execute(
                "SELECT hostname FROM device_state WHERE hostname = ?",
                (baseline.hostname,),
            ).fetchone()
            if row is None:
                connection.execute(
                    """
                    INSERT INTO device_state (
                        hostname, rendered_config, config_hash, serial, mgmt_ip,
                        operator, generation, baseline, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        baseline.hostname,
                        baseline.rendered_config,
                        baseline.config_hash,
                        baseline.serial,
                        baseline.mgmt_ip,
                        baseline.operator,
                        baseline.generation,
                        int(baseline.baseline),
                        baseline.updated_at,
                    ),
                )

    def reset(self) -> DeviceSnapshot:
        baseline = self._load_baseline_snapshot()
        with self._connect() as connection:
            connection.execute("DELETE FROM backups")
            connection.execute("DELETE FROM device_state")
            connection.execute(
                """
                INSERT INTO device_state (
                    hostname, rendered_config, config_hash, serial, mgmt_ip,
                    operator, generation, baseline, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    baseline.hostname,
                    baseline.rendered_config,
                    baseline.config_hash,
                    baseline.serial,
                    baseline.mgmt_ip,
                    baseline.operator,
                    baseline.generation,
                    int(baseline.baseline),
                    baseline.updated_at,
                ),
            )
        return baseline

    def get_device(self, hostname: str) -> DeviceSnapshot | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM device_state WHERE hostname = ?",
                (hostname,),
            ).fetchone()
        if row is None:
            return None
        return DeviceSnapshot.model_validate(dict(row))

    def deploy(self, hostname: str, request: DeploymentRequest) -> DeploymentResult:
        current = self.get_device(hostname)
        if current is None:
            raise ValueError(f"Unknown hostname: {hostname}")

        intended_hash = config_hash(request.rendered_config)
        if current.config_hash == intended_hash:
            return DeploymentResult(
                hostname=hostname,
                changed=False,
                generation=current.generation,
                config_hash=current.config_hash,
                message="Rendered config already matches simulator state",
            )

        backup_id = str(uuid.uuid4())
        now = datetime.now(UTC).isoformat()
        next_generation = current.generation + 1

        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO backups (
                    id, hostname, rendered_config, config_hash, serial, mgmt_ip,
                    operator, generation, baseline, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    backup_id,
                    current.hostname,
                    current.rendered_config,
                    current.config_hash,
                    current.serial,
                    current.mgmt_ip,
                    current.operator,
                    current.generation,
                    int(current.baseline),
                    now,
                ),
            )
            connection.execute(
                """
                UPDATE device_state
                SET rendered_config = ?, config_hash = ?, serial = ?, mgmt_ip = ?,
                    operator = ?, generation = ?, baseline = ?, updated_at = ?
                WHERE hostname = ?
                """,
                (
                    request.rendered_config,
                    intended_hash,
                    request.serial,
                    request.mgmt_ip,
                    request.operator,
                    next_generation,
                    0,
                    now,
                    hostname,
                ),
            )

        return DeploymentResult(
            hostname=hostname,
            changed=True,
            generation=next_generation,
            config_hash=intended_hash,
            backup_id=backup_id,
            message="Rendered config applied to simulator",
        )

    def rollback(self, hostname: str, operator: str) -> DeploymentResult:
        current = self.get_device(hostname)
        if current is None:
            raise ValueError(f"Unknown hostname: {hostname}")

        with self._connect() as connection:
            backup = connection.execute(
                """
                SELECT * FROM backups
                WHERE hostname = ?
                ORDER BY created_at DESC
                LIMIT 1
                """,
                (hostname,),
            ).fetchone()
            if backup is None:
                baseline = self._load_baseline_snapshot()
                if current.config_hash == baseline.config_hash:
                    return DeploymentResult(
                        hostname=hostname,
                        changed=False,
                        generation=current.generation,
                        config_hash=current.config_hash,
                        message="Simulator already matches the baseline state",
                    )
                target = baseline
                backup_id = None
            else:
                target = DeviceSnapshot.model_validate(
                    {
                        "hostname": backup["hostname"],
                        "rendered_config": backup["rendered_config"],
                        "config_hash": backup["config_hash"],
                        "serial": backup["serial"],
                        "mgmt_ip": backup["mgmt_ip"],
                        "operator": backup["operator"],
                        "generation": backup["generation"],
                        "baseline": bool(backup["baseline"]),
                        "updated_at": backup["created_at"],
                    }
                )
                backup_id = str(backup["id"])

            if current.config_hash == target.config_hash:
                return DeploymentResult(
                    hostname=hostname,
                    changed=False,
                    generation=current.generation,
                    config_hash=current.config_hash,
                    backup_id=backup_id,
                    message="Simulator already matches the requested rollback target",
                )

            next_generation = current.generation + 1
            now = datetime.now(UTC).isoformat()
            connection.execute(
                """
                UPDATE device_state
                SET rendered_config = ?, config_hash = ?, serial = ?, mgmt_ip = ?,
                    operator = ?, generation = ?, baseline = ?, updated_at = ?
                WHERE hostname = ?
                """,
                (
                    target.rendered_config,
                    target.config_hash,
                    target.serial,
                    target.mgmt_ip,
                    operator,
                    next_generation,
                    int(target.baseline),
                    now,
                    hostname,
                ),
            )

        return DeploymentResult(
            hostname=hostname,
            changed=True,
            generation=next_generation,
            config_hash=target.config_hash,
            backup_id=backup_id,
            message="Simulator rolled back to the latest backup or baseline",
        )

    def health(self) -> HealthResponse:
        with self._connect() as connection:
            row = connection.execute("SELECT COUNT(*) AS device_count FROM device_state").fetchone()
        return HealthResponse(
            status="ok",
            simulator="cli-device-sim",
            data_dir=str(self.data_dir),
            device_count=int(row["device_count"]),
        )

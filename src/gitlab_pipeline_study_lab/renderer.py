from __future__ import annotations

import hashlib

from gitlab_pipeline_study_lab.models import DeviceIntent


def render_intended_config(intent: DeviceIntent) -> str:
    lines = [
        f"hostname {intent.device.hostname}",
        f"! synthetic serial {intent.device.serial}",
        f"! synthetic management ip {intent.device.mgmt_ip}",
        f"! synthetic owner {intent.device.owner}",
        "banner motd ^",
        intent.services.banner,
        "^",
    ]

    for interface in intent.interfaces:
        lines.extend(
            [
                f"interface {interface.name}",
                f" description {interface.description}",
                f" ip address {interface.ipv4_cidr}",
                " exit",
            ]
        )

    for ntp_server in intent.services.ntp_servers:
        lines.append(f"ntp server {ntp_server}")

    for dns_server in intent.services.dns_servers:
        lines.append(f"ip name-server {dns_server}")

    lines.append("end")
    return "\n".join(lines) + "\n"


def config_hash(rendered_config: str) -> str:
    return hashlib.sha256(rendered_config.encode("utf-8")).hexdigest()


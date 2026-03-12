from __future__ import annotations

from ipaddress import IPv4Address, ip_address, ip_network

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

ALLOWED_NETWORKS = (
    ip_network("192.0.2.0/24"),
    ip_network("198.51.100.0/24"),
    ip_network("203.0.113.0/24"),
)


def _validate_synthetic_ip(value: str) -> str:
    parsed_ip = ip_address(value)
    if not isinstance(parsed_ip, IPv4Address):
        raise ValueError("Only IPv4 addresses are supported in this study lab")
    if not any(parsed_ip in network for network in ALLOWED_NETWORKS):
        raise ValueError("IP address must stay inside RFC5737 example ranges")
    return value


def _validate_synthetic_cidr(value: str) -> str:
    network_text = value.split("/", maxsplit=1)[0]
    _validate_synthetic_ip(network_text)
    return value


class DeviceMetadata(BaseModel):
    hostname: str = Field(pattern=r"^[a-z0-9-]+$")
    mgmt_ip: str
    serial: str = Field(pattern=r"^LABSN[0-9]{4}$")
    platform: str = Field(pattern=r"^[a-z0-9-]+$")
    owner: str = Field(pattern=r"^[a-z0-9]+\.[a-z0-9]+$")

    @field_validator("mgmt_ip")
    @classmethod
    def validate_mgmt_ip(cls, value: str) -> str:
        return _validate_synthetic_ip(value)


class InterfaceIntent(BaseModel):
    name: str = Field(min_length=1)
    description: str = Field(min_length=1)
    ipv4_cidr: str

    @field_validator("ipv4_cidr")
    @classmethod
    def validate_ipv4_cidr(cls, value: str) -> str:
        return _validate_synthetic_cidr(value)


class ServiceIntent(BaseModel):
    banner: str = Field(min_length=1)
    ntp_servers: list[str]
    dns_servers: list[str]

    @field_validator("ntp_servers", "dns_servers")
    @classmethod
    def validate_servers(cls, values: list[str]) -> list[str]:
        for value in values:
            _validate_synthetic_ip(value)
        return values


class DeviceIntent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    device: DeviceMetadata
    interfaces: list[InterfaceIntent]
    services: ServiceIntent

    @model_validator(mode="after")
    def validate_interface_names(self) -> "DeviceIntent":
        interface_names = [interface.name for interface in self.interfaces]
        if len(interface_names) != len(set(interface_names)):
            raise ValueError("Interface names must be unique")
        return self


class DeploymentRequest(BaseModel):
    rendered_config: str = Field(min_length=1)
    serial: str = Field(pattern=r"^LABSN[0-9]{4}$")
    mgmt_ip: str
    operator: str = Field(pattern=r"^[a-z0-9]+\.[a-z0-9]+$")

    @field_validator("mgmt_ip")
    @classmethod
    def validate_mgmt_ip(cls, value: str) -> str:
        return _validate_synthetic_ip(value)


class RollbackRequest(BaseModel):
    operator: str = Field(pattern=r"^[a-z0-9]+\.[a-z0-9]+$")


class DeviceSnapshot(BaseModel):
    hostname: str
    rendered_config: str
    config_hash: str
    serial: str
    mgmt_ip: str
    operator: str
    generation: int
    baseline: bool
    updated_at: str


class DeploymentResult(BaseModel):
    hostname: str
    changed: bool
    generation: int
    config_hash: str
    backup_id: str | None = None
    message: str


class HealthResponse(BaseModel):
    status: str
    simulator: str
    data_dir: str
    device_count: int


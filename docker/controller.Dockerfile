FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/workspace/src

RUN apt-get update \
    && apt-get install -y --no-install-recommends bash curl make \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace

COPY pyproject.toml /tmp/pyproject.toml

RUN python -m pip install --upgrade pip \
    && python -m pip install \
        "ansible-core>=2.17,<3" \
        "pytest>=8.3,<9" \
        "pydantic>=2.10,<3" \
        "PyYAML>=6.0,<7" \
        "ruff>=0.9,<1" \
        "typer>=0.12,<1" \
        "yamllint>=1.35,<2"

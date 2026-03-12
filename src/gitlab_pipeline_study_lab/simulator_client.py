from __future__ import annotations

import json
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from gitlab_pipeline_study_lab.logging_utils import get_logger

LOGGER = get_logger(__name__)


def request_json(
    method: str,
    url: str,
    payload: dict | None = None,
    timeout: float = 5.0,
    attempts: int = 3,
    initial_delay: float = 0.5,
) -> dict:
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json"} if payload is not None else {}

    delay = initial_delay
    last_error: Exception | None = None

    for attempt in range(1, attempts + 1):
        try:
            request = Request(url=url, method=method.upper(), data=body, headers=headers)
            with urlopen(request, timeout=timeout) as response:
                raw_body = response.read().decode("utf-8")
            return json.loads(raw_body) if raw_body else {}
        except HTTPError as error:
            last_error = error
            if error.code < 500 or attempt == attempts:
                raise
            LOGGER.warning("retrying_after_http_error", extra={"attempt": attempt, "url": url})
        except URLError as error:
            last_error = error
            if attempt == attempts:
                raise
            LOGGER.warning("retrying_after_connection_error", extra={"attempt": attempt, "url": url})

        time.sleep(delay)
        delay *= 2

    if last_error is not None:
        raise last_error
    raise RuntimeError("No request was attempted")


def health_check(base_url: str, attempts: int = 5, timeout: float = 5.0, initial_delay: float = 0.5) -> dict:
    return request_json(
        method="GET",
        url=f"{base_url.rstrip('/')}/healthz",
        timeout=timeout,
        attempts=attempts,
        initial_delay=initial_delay,
    )


def get_device(base_url: str, hostname: str, timeout: float = 5.0) -> dict:
    return request_json(
        method="GET",
        url=f"{base_url.rstrip('/')}/devices/{hostname}",
        timeout=timeout,
        attempts=1,
    )


def reset_simulator(base_url: str, timeout: float = 5.0) -> dict:
    return request_json(
        method="POST",
        url=f"{base_url.rstrip('/')}/reset",
        payload={},
        timeout=timeout,
        attempts=3,
        initial_delay=0.5,
    )

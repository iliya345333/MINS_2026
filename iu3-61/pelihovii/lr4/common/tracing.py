from __future__ import annotations

import logging
import uuid
from typing import Iterable, Tuple

TRACE_HEADER = "x-trace-id"


def configure_logging(service_name: str) -> None:
    logging.basicConfig(
        level=logging.INFO,
        format=f"%(asctime)s | {service_name} | %(levelname)s | %(message)s",
    )


def extract_trace_id(metadata: Iterable[Tuple[str, str]] | None) -> str:
    if metadata is None:
        return str(uuid.uuid4())
    for key, value in metadata:
        if key.lower() == TRACE_HEADER:
            return value
    return str(uuid.uuid4())


def metadata_with_trace_id(trace_id: str):
    return ((TRACE_HEADER, trace_id),)

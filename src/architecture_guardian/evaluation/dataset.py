"""Langfuse dataset access isolated behind a small protocol."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from typing import Any, Protocol, cast


class DatasetItemLike(Protocol):
    id: str
    status: object
    input: object
    expected_output: object
    metadata: object


class DatasetLike(Protocol):
    name: str
    items: Sequence[DatasetItemLike]
    updated_at: datetime

    def run_experiment(self, **kwargs: Any) -> Any: ...


class DatasetReader(Protocol):
    def get_dataset(self, name: str) -> DatasetLike: ...


class LangfuseDatasetReader:
    """Read datasets from a Langfuse client without exposing its SDK surface."""

    def __init__(self, client: Any) -> None:
        self._client = client

    def get_dataset(self, name: str) -> DatasetLike:
        return cast(
            DatasetLike,
            self._client.get_dataset(name, fetch_items_page_size=50),
        )


def active_items(dataset: DatasetLike) -> tuple[DatasetItemLike, ...]:
    items: list[DatasetItemLike] = []
    for item in dataset.items:
        status = getattr(item.status, "value", item.status)
        if str(status).upper() == "ACTIVE":
            items.append(item)
    return tuple(items)


def dataset_version(dataset: DatasetLike) -> str:
    updated_at = getattr(dataset, "updated_at", None)
    if isinstance(updated_at, datetime):
        return updated_at.isoformat()
    return ""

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

    def run_experiment(
        self,
        *,
        items: Sequence[DatasetItemLike] | None = None,
        **kwargs: Any,
    ) -> Any: ...


class DatasetReader(Protocol):
    def get_dataset(self, name: str) -> DatasetLike: ...


class LangfuseExperimentDataset:
    """Dataset wrapper that can run all items or an explicit selected subset."""

    def __init__(self, client: Any, dataset: Any) -> None:
        self._client = client
        self._dataset = dataset
        self.name: str = dataset.name
        self.items: Sequence[DatasetItemLike] = list(dataset.items)
        self.updated_at: datetime = dataset.updated_at
        self.version = getattr(dataset, "version", None)

    def run_experiment(
        self,
        *,
        items: Sequence[DatasetItemLike] | None = None,
        **kwargs: Any,
    ) -> Any:
        if items is None:
            return self._dataset.run_experiment(**kwargs)
        return self._client.run_experiment(
            data=list(items),
            _dataset_version=self.version,
            **kwargs,
        )


class LangfuseDatasetReader:
    """Read datasets from a Langfuse client without exposing its SDK surface."""

    def __init__(self, client: Any) -> None:
        self._client = client

    def get_dataset(self, name: str) -> DatasetLike:
        dataset = self._client.get_dataset(name, fetch_items_page_size=50)
        return cast(DatasetLike, LangfuseExperimentDataset(self._client, dataset))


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

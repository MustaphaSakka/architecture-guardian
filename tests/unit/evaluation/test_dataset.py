"""Tests for the Langfuse dataset wrapper and subset execution."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, cast

from architecture_guardian.evaluation.dataset import (
    DatasetItemLike,
    LangfuseDatasetReader,
)


class FakeRawDataset:
    def __init__(self) -> None:
        self.name = "dataset"
        self.items = [object(), object()]
        self.updated_at = datetime(2026, 12, 11, tzinfo=UTC)
        self.version = "v1"
        self.calls: list[dict[str, Any]] = []

    def run_experiment(self, **kwargs: Any) -> str:
        self.calls.append(kwargs)
        return "full"


class FakeClient:
    def __init__(self, dataset: FakeRawDataset) -> None:
        self.dataset = dataset
        self.calls: list[dict[str, Any]] = []

    def get_dataset(self, name: str, *, fetch_items_page_size: int) -> FakeRawDataset:
        assert name == "dataset"
        assert fetch_items_page_size == 50
        return self.dataset

    def run_experiment(self, **kwargs: Any) -> str:
        self.calls.append(kwargs)
        return "subset"


def test_full_run_delegates_to_dataset() -> None:
    raw = FakeRawDataset()
    client = FakeClient(raw)
    dataset = LangfuseDatasetReader(client).get_dataset("dataset")

    assert dataset.run_experiment(name="run") == "full"
    assert raw.calls == [{"name": "run"}]
    assert client.calls == []


def test_subset_run_uses_client_data_with_selected_items() -> None:
    raw = FakeRawDataset()
    client = FakeClient(raw)
    dataset = LangfuseDatasetReader(client).get_dataset("dataset")
    selected = [cast(DatasetItemLike, raw.items[0])]

    assert dataset.run_experiment(name="run", items=selected) == "subset"
    assert client.calls == [{"data": selected, "_dataset_version": "v1", "name": "run"}]
    assert raw.calls == []

import logging
from types import ModuleType
from typing import Any

import pytest


def row(customer: object) -> dict[str, Any]:
    return {"id": customer, "email": "ada@example.org", "password": "hunter2"}


LOGGER = logging.getLogger("contract.importer")


@pytest.fixture
def log(caplog: pytest.LogCaptureFixture) -> pytest.LogCaptureFixture:
    caplog.set_level(logging.DEBUG, LOGGER.name)
    return caplog


def test_failures_are_counted_and_logged(
    subject: ModuleType, log: pytest.LogCaptureFixture
) -> None:
    seen = []

    def save(item: dict[str, Any]) -> None:
        seen.append(item["id"])
        if item["id"] in (17, 19):
            raise subject.SaveError("duplicate")

    found = subject.import_customers(map(row, (11, 17, 18, 19)), save, LOGGER)
    assert found == (2, 2) and seen == [11, 17, 18, 19]
    errors = [record for record in log.records if record.levelno == logging.ERROR]
    assert len(errors) == 2
    for record, number, customer in zip(errors, ("2", "4"), ("17", "19"), strict=True):
        text = record.getMessage()
        assert number in text.replace(customer, "") and customer in text
        assert record.exc_info is not None and record.exc_info[0] is subject.SaveError


def test_the_last_line(subject: ModuleType, log: pytest.LogCaptureFixture) -> None:
    def save(item: dict[str, Any]) -> None:
        if item["id"] < 3:
            raise subject.SaveError

    assert subject.import_customers(map(row, range(10)), save, LOGGER) == (7, 3)
    last = log.records[-1]
    assert last.levelno == logging.INFO
    assert "7" in last.getMessage() and "3" in last.getMessage()


def test_no_secrets(subject: ModuleType, log: pytest.LogCaptureFixture) -> None:
    def save(item: dict[str, Any]) -> None:
        raise subject.SaveError("refused")

    subject.import_customers([row(1), {"password": "hunter2", "email": "x@y"}], save, LOGGER)
    assert log.text and "hunter2" not in log.text and "@" not in log.text


def test_a_bug_comes_through(subject: ModuleType) -> None:
    def save(item: dict[str, Any]) -> None:
        item["adress"]

    with pytest.raises(KeyError, match="adress"):
        subject.import_customers([row(1)], save, LOGGER)


def test_a_row_without_an_id(subject: ModuleType, log: pytest.LogCaptureFixture) -> None:
    saved: list[object] = []
    rows = [{"email": "x@y", "password": "z"}, row(None), row(0)]
    assert subject.import_customers(rows, saved.append, LOGGER) == (1, 2)
    assert saved == [row(0)]
    assert "None" in log.text

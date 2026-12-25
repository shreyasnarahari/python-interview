import copy
import pickle
from types import ModuleType, SimpleNamespace

import pytest


class Account:
    """A target with its own opinion about copying."""

    def __init__(self) -> None:
        self.owner = "ada"
        self.history = [1, 2]

    def __deepcopy__(self, memo: object) -> "Account":
        result = Account()
        result.owner = "copy of ada"
        return result


@pytest.mark.keeps
def test_forwards_and_counts(subject: ModuleType) -> None:
    proxy = subject.Proxy(SimpleNamespace(owner="ada", age=36))
    assert (proxy.owner, proxy.age, proxy.reads) == ("ada", 36, 2)
    # These begin or end with two underscores, but not both, so they are ordinary names.
    proxy = subject.Proxy(SimpleNamespace(**{"__before": 1, "after__": 2}))
    assert (getattr(proxy, "__before"), proxy.after__) == (1, 2)  # noqa: B009


@pytest.mark.keeps
def test_missing_names(subject: ModuleType) -> None:
    proxy = subject.Proxy(SimpleNamespace(owner="ada"))
    assert not hasattr(proxy, "salary")
    with pytest.raises(AttributeError, match="salary"):
        _ = proxy.salary


def test_shallow_copy(subject: ModuleType) -> None:
    proxy = subject.Proxy(SimpleNamespace(history=[1]))
    assert proxy.history == [1]
    copied = copy.copy(proxy)
    assert type(copied) is subject.Proxy and copied is not proxy
    assert copied.target is proxy.target
    assert (copied.reads, proxy.reads) == (1, 1)
    assert copied.history == [1]
    assert (copied.reads, proxy.reads) == (2, 1)


def test_deep_copy_and_pickle(subject: ModuleType) -> None:
    proxy = subject.Proxy(SimpleNamespace(history=[1]))
    assert proxy.history == [1]
    for copied in (copy.deepcopy(proxy), pickle.loads(pickle.dumps(proxy))):
        assert type(copied) is subject.Proxy
        assert copied.reads == 1
        assert copied.target is not proxy.target
        copied.history.append(2)
    assert proxy.history == [1]


def test_the_target_does_not_answer_for_the_proxy(subject: ModuleType) -> None:
    proxy = subject.Proxy(Account())
    copied = copy.deepcopy(proxy)
    assert type(copied) is subject.Proxy
    assert copied.owner == "copy of ada"
    assert not hasattr(proxy, "__deepcopy__")


def test_a_proxy_that_is_not_ready(subject: ModuleType) -> None:
    unfinished = subject.Proxy.__new__(subject.Proxy)
    for name in ("target", "reads", "owner"):
        with pytest.raises(AttributeError):
            getattr(unfinished, name)

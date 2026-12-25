# The classes of a submission are known only at run time, so mypy cannot check their use.
# mypy: disable-error-code="misc, untyped-decorator, valid-type"

import gc
import weakref
from dataclasses import dataclass, field
from types import ModuleType
from typing import Any

import pytest


def make_speaker(subject: Any) -> Any:
    class Speaker:
        volume = subject.Setting(5)
        balance = subject.Setting(0)

    return Speaker


def make_track(subject: Any, *, frozen: bool) -> Any:
    class Track:
        title: str
        computed: list[str] = field(default_factory=list, compare=False)

        @subject.Memo
        def length(self) -> object:
            self.computed.append(self.title)
            return [self.title]

        @subject.Memo
        def nothing(self) -> None:
            self.computed.append("nothing")

    return dataclass(Track, frozen=True) if frozen else dataclass(Track)


@pytest.mark.keeps
def test_setting_in_one_instance(subject: ModuleType) -> None:
    speaker = make_speaker(subject)()
    assert (speaker.volume, speaker.balance) == (5, 0)
    speaker.volume = 7
    assert (speaker.volume, speaker.balance) == (7, 0)


@pytest.mark.keeps
def test_on_the_class(subject: ModuleType) -> None:
    assert isinstance(make_speaker(subject).volume, subject.Setting)
    assert isinstance(make_track(subject, frozen=True).length, subject.Memo)


def test_setting_is_not_shared(subject: ModuleType) -> None:
    speaker_class = make_speaker(subject)
    mine, neighbor = speaker_class(), speaker_class()
    mine.volume = 11
    assert (mine.volume, neighbor.volume, speaker_class().volume) == (11, 5, 5)


@pytest.mark.keeps
def test_memo_computes_once(subject: ModuleType) -> None:
    track = make_track(subject, frozen=True)("intro")
    assert track.length is track.length
    assert track.nothing is None and track.nothing is None
    assert track.computed == ["intro", "nothing"]


def test_memo_is_not_shared_between_equal_instances(subject: ModuleType) -> None:
    track_class = make_track(subject, frozen=True)
    first, second = track_class("intro"), track_class("intro")
    assert first == second
    assert first.length is not second.length
    assert second.computed == ["intro"]


def test_memo_works_without_a_hash(subject: ModuleType) -> None:
    track = make_track(subject, frozen=False)("intro")
    with pytest.raises(TypeError):
        hash(track)
    assert track.length == ["intro"]
    assert track.length is track.length


def test_memo_does_not_keep_instances_alive(subject: ModuleType) -> None:
    track_class = make_track(subject, frozen=True)  # lives longer than its instances
    track = track_class("intro")
    assert track.length
    reference = weakref.ref(track)
    del track
    gc.collect()
    assert reference() is None


@pytest.mark.keeps
def test_memo_does_not_confuse_old_and_new_instances(subject: ModuleType) -> None:
    track_class = make_track(subject, frozen=True)
    # CPython often gives a new object the address of one that has just been freed.
    for number in range(200):
        assert track_class(f"track {number}").length == [f"track {number}"]

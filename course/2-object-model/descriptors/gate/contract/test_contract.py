# The classes of a submission are known only at run time, so mypy cannot check their use.
# mypy: disable-error-code="misc, untyped-decorator, valid-type"

import copy
from types import ModuleType
from typing import Any

import pytest


def make_user(subject: Any) -> Any:
    class User(subject.Model):
        name = subject.Field(str)
        age = subject.Field(int, check=lambda age: age >= 0)
        tags = subject.Field(list)

    return User


def test_fields_work_as_before(subject: ModuleType) -> None:
    user_class = make_user(subject)
    ada, bo = user_class(name="ada", age=36), user_class(name="bo")
    ada.age = 37
    assert (ada.name, ada.age, bo.name) == ("ada", 37, "bo")
    assert user_class.fields() == ["name", "age", "tags"]
    with pytest.raises(TypeError, match=r"User\.age"):
        ada.age = "38"
    with pytest.raises(ValueError, match=r"User\.age"):
        ada.age = -1
    with pytest.raises(TypeError, match="salary"):
        user_class(salary=1)
    assert not hasattr(bo, "age")
    del ada.age
    assert not hasattr(ada, "age")


def test_conditions_work_as_before(subject: ModuleType) -> None:
    user_class = make_user(subject)
    condition = (user_class.age > 30) & ~(user_class.name == "bo")
    assert condition.sql() == ("(age > ? AND (NOT name = ?))", [30, "bo"])
    assert condition.matches(user_class(name="ada", age=31))
    assert not condition.matches(user_class(name="bo", age=31))
    age, ada = user_class.age, user_class(name="ada", age=31)
    for other, found in {
        age < 31: False,
        age <= 31: True,
        age >= 31: True,
        age > 31: False,
        age != 31: False,
        age == 31: True,
    }.items():
        assert other.matches(ada) is found, other.sql()
    assert user_class.age in {user_class.age}
    with pytest.raises(TypeError):
        bool(condition)


def test_a_new_object_has_no_changes(subject: ModuleType) -> None:
    user_class = make_user(subject)
    assert user_class(name="ada", age=36).changes() == {}
    assert user_class().changes() == {}


def test_changes_since_the_last_commit(subject: ModuleType) -> None:
    user = make_user(subject)(name="ada", age=36)
    user.age = 37
    user.name = "ada l."
    user.age = 38
    assert list(user.changes().items()) == [("name", ("ada", "ada l.")), ("age", (36, 38))]
    user.commit()
    assert user.changes() == {}
    user.age = 39
    assert user.changes() == {"age": (38, 39)}


def test_set_for_the_first_time_and_deleted(subject: ModuleType) -> None:
    user = make_user(subject)(name="ada")
    user.age = 36
    del user.name
    assert user.changes() == {"name": ("ada", subject.UNSET), "age": (subject.UNSET, 36)}


def test_what_is_not_a_change(subject: ModuleType) -> None:
    user = make_user(subject)(name="ada", age=36)
    user.age = 37
    user.age = 36
    with pytest.raises(ValueError):
        user.age = -1
    del user.name
    user.name = "ada"
    assert user.changes() == {}


def test_a_change_inside_a_value(subject: ModuleType) -> None:
    given = ["math"]
    user = make_user(subject)(tags=given)
    user.tags.append("poetry")
    assert user.changes() == {"tags": (["math"], ["math", "poetry"])}
    user.commit()
    given.append("from outside")
    assert user.changes() == {"tags": (["math", "poetry"], ["math", "poetry", "from outside"])}


def test_rollback(subject: ModuleType) -> None:
    user = make_user(subject)(name="ada", tags=["math"])
    for _ in range(2):  # the starting point must survive the first rollback
        user.age = 36
        user.tags.append("poetry")
        del user.name
        user.rollback()
        assert (user.name, user.tags) == ("ada", ["math"])
        assert not hasattr(user, "age")
        assert user.changes() == {}


def test_callers_cannot_disturb_the_tracking(subject: ModuleType) -> None:
    user = make_user(subject)(tags=["math"])
    user.tags.append("poetry")
    old, new = user.changes()["tags"]
    old.append("x")
    new.append("y")
    assert user.tags == ["math", "poetry"]
    assert user.changes() == {"tags": (["math"], ["math", "poetry"])}


def test_a_copy_has_its_own_tracking(subject: ModuleType) -> None:
    user = make_user(subject)(name="ada", age=36)
    user.age = 37
    other = copy.copy(user)
    user.commit()
    assert user.changes() == {}
    assert other.changes() == {"age": (36, 37)}
    other.name = "bo"
    assert (user.name, user.changes()) == ("ada", {})
    other.rollback()
    assert (other.name, other.age, user.age) == ("ada", 36, 37)


def test_fields_of_a_subclass_are_tracked(subject: Any) -> None:
    class Admin(make_user(subject)):
        level = subject.Field(int)

    admin = Admin(name="ada", level=1)
    admin.level = 2
    admin.name = "bo"
    assert list(admin.changes()) == ["name", "level"]

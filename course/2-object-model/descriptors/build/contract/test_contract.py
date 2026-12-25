# The classes of a submission are known only at run time, so mypy cannot check their use.
# mypy: disable-error-code="misc, untyped-decorator, valid-type"

import gc
import operator
import weakref
from types import ModuleType
from typing import Any

import pytest

# ---------------------------------------------------------------- part 1: Lazy


def make_report(subject: Any, result: object = None) -> Any:
    class Report:
        def __init__(self) -> None:
            self.calls = 0

        @subject.Lazy
        def rows(self) -> object:
            self.calls += 1
            return [self.calls] if result is None else result

        @subject.Lazy
        def nothing(self) -> None:
            self.calls += 1

    return Report


def test_lazy_computes_once_per_instance(subject: ModuleType) -> None:
    report_class = make_report(subject)
    first, second = report_class(), report_class()
    assert first.calls == 0
    assert first.rows is first.rows
    assert (first.calls, second.calls) == (1, 0)
    assert second.rows is not first.rows
    first.rows.append("mine")
    assert second.rows == [1]


def test_lazy_remembers_none(subject: ModuleType) -> None:
    report = make_report(subject)()
    assert report.nothing is None
    assert report.nothing is None
    assert report.calls == 1


def test_lazy_can_be_deleted_and_set(subject: ModuleType) -> None:
    report = make_report(subject)()
    assert report.rows == [1]
    del report.rows
    assert report.rows == [2]
    report.rows = ["given"]
    assert report.rows == ["given"]
    assert report.calls == 2


def test_lazy_does_not_keep_instances_alive(subject: ModuleType) -> None:
    report_class = make_report(subject)  # like a real class, it lives longer than the instance
    report = report_class()
    assert report.rows
    reference = weakref.ref(report)
    del report
    gc.collect()
    assert reference() is None


def test_lazy_on_the_class(subject: ModuleType) -> None:
    assert isinstance(make_report(subject).rows, subject.Lazy)


def test_lazy_with_two_names_is_refused(subject: ModuleType) -> None:
    shared = subject.Lazy(lambda self: "value")
    with pytest.raises(TypeError):
        type("Confused", (), {"one": shared, "two": shared})


# --------------------------------------------------------------- part 2: Field


def make_user(subject: Any) -> Any:
    class User(subject.Model):
        name = subject.Field(str)
        age = subject.Field(int, check=lambda age: age >= 0)

    return User


def test_field_values_are_separate(subject: ModuleType) -> None:
    user_class = make_user(subject)
    ada, bo = user_class(), user_class()
    ada.name, ada.age, bo.name, bo.age = "ada", 36, "bo", 7
    assert (ada.name, ada.age, bo.name, bo.age) == ("ada", 36, "bo", 7)


@pytest.mark.parametrize(
    ("value", "error"), [("36", TypeError), (True, TypeError), (None, TypeError), (-1, ValueError)]
)
def test_field_rejects_and_keeps_the_old_value(
    subject: ModuleType, value: object, error: type[Exception]
) -> None:
    user = make_user(subject)()
    user.age = 36
    with pytest.raises(error, match=r"User\.age"):
        user.age = value
    assert user.age == 36


def test_field_that_is_not_set(subject: ModuleType) -> None:
    user = make_user(subject)()
    assert not hasattr(user, "age")
    with pytest.raises(AttributeError, match="age"):
        _ = user.age
    with pytest.raises(AttributeError, match="age"):
        del user.age
    user.age = 1
    del user.age
    assert not hasattr(user, "age")


def test_field_on_the_class(subject: ModuleType) -> None:
    user_class = make_user(subject)
    assert isinstance(user_class.age, subject.Field)
    assert {user_class.age: "years"}[user_class.age] == "years"


# --------------------------------------------------- part 3: Model and Condition


def test_model_init(subject: ModuleType) -> None:
    user_class = make_user(subject)
    user = user_class(age=36, name="ada")
    assert (user.name, user.age) == ("ada", 36)
    assert not hasattr(user_class(name="ada"), "age")
    with pytest.raises(TypeError, match="salary"):
        user_class(name="ada", salary=1)
    with pytest.raises(ValueError, match=r"User\.age"):
        user_class(age=-1)


def test_model_lists_its_fields(subject: Any) -> None:
    user_class = make_user(subject)

    class Admin(user_class):
        level = subject.Field(int)
        name = subject.Field(str, check=bool)
        note = "not a field"

    assert user_class.fields() == ["name", "age"]
    assert Admin.fields() == ["name", "age", "level"]
    admin = Admin(name="ada", age=1, level=2)
    assert (admin.name, admin.age, admin.level) == ("ada", 1, 2)


@pytest.mark.parametrize(
    ("symbol", "compare"),
    [
        ("=", operator.eq),
        ("!=", operator.ne),
        ("<", operator.lt),
        ("<=", operator.le),
        (">", operator.gt),
        (">=", operator.ge),
    ],
)
def test_condition_for_each_operator(subject: ModuleType, symbol: str, compare: Any) -> None:
    user_class = make_user(subject)
    condition = compare(user_class.age, 30)
    assert condition.sql() == (f"age {symbol} ?", [30])
    for age in (29, 30, 31):
        assert condition.matches(user_class(age=age)) is compare(age, 30)


def test_condition_with_the_value_on_the_left(subject: ModuleType) -> None:
    user_class = make_user(subject)
    condition = 30 < user_class.age
    assert condition.sql() == ("age > ?", [30])
    assert condition.matches(user_class(age=31))


def test_conditions_combine(subject: ModuleType) -> None:
    user_class = make_user(subject)
    adult, ada = user_class.age >= 18, user_class.name == "ada"
    condition = adult & ~(ada | (user_class.age > 65))
    text = "(age >= ? AND (NOT (name = ? OR age > ?)))"
    assert condition.sql() == (text, [18, "ada", 65])
    people = {("ada", 30): False, ("bo", 30): True, ("bo", 70): False, ("bo", 7): False}
    for (name, age), expected in people.items():
        assert condition.matches(user_class(name=name, age=age)) is expected


def test_condition_keeps_values_out_of_the_text(subject: ModuleType) -> None:
    attack = "'; DROP TABLE users; --"
    text, values = (make_user(subject).name == attack).sql()
    assert text == "name = ?"
    assert values == [attack]


def test_condition_has_no_truth_value(subject: ModuleType) -> None:
    user_class = make_user(subject)
    with pytest.raises(TypeError):
        bool(user_class.age > 30)
    with pytest.raises(TypeError):
        _ = user_class.age > 30 and user_class.name == "ada"


def test_condition_checks_the_type_of_the_value(subject: ModuleType) -> None:
    user_class = make_user(subject)
    with pytest.raises(TypeError, match=r"User\.age"):
        _ = user_class.age > "30"
    with pytest.raises(AttributeError):
        (user_class.age > 30).matches(user_class(name="ada"))

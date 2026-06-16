import copy
import datetime as dt

import pytest

from marshmallow import missing, utils


class Item:
    def __init__(self):
        self.name = "object-name"
        self.child = {"value": 42}


def test_collection_type_helpers_distinguish_strings_mappings_and_generators():
    # Arrange
    generator = (number for number in [1, 2])

    # Act / Assert
    assert utils.is_iterable_but_not_string([1, 2]) is True
    assert utils.is_iterable_but_not_string("abc") is False
    assert utils.is_sequence_but_not_string((1, 2)) is True
    assert utils.is_sequence_but_not_string(b"abc") is False
    assert utils.is_collection(generator) is True
    assert utils.is_collection({"a": 1}) is False


def test_timestamp_helpers_round_trip_naive_datetime_in_utc():
    # Arrange
    value = dt.datetime(2024, 1, 2, 3, 4, 5, 123000)

    # Act
    seconds = utils.timestamp(value)
    milliseconds = utils.timestamp_ms(value)
    restored = utils.from_timestamp(seconds)
    restored_ms = utils.from_timestamp_ms(milliseconds)

    # Assert
    assert restored == value
    assert restored_ms == value


@pytest.mark.parametrize("value", [True, False, -1])
def test_from_timestamp_rejects_bool_and_negative_values(value):
    # Arrange / Act / Assert
    with pytest.raises(ValueError):
        utils.from_timestamp(value)


def test_ensure_text_type_decodes_bytes_and_stringifies_other_values():
    # Arrange / Act / Assert
    assert utils.ensure_text_type(b"caf\xc3\xa9") == "café"
    assert utils.ensure_text_type(123) == "123"


def test_get_value_reads_dicts_objects_indexes_and_dotted_paths():
    # Arrange
    item = Item()

    # Act / Assert
    assert utils.get_value({"name": "mapping-name"}, "name") == "mapping-name"
    assert utils.get_value(item, "name") == "object-name"
    assert utils.get_value(["zero", "one"], 1) == "one"
    assert utils.get_value(item, "child.value") == 42
    assert utils.get_value({}, "missing") is missing


def test_set_value_creates_nested_dictionaries_and_rejects_conflicts():
    # Arrange
    data = {}

    # Act
    utils.set_value(data, "user.email", "user@example.com")

    # Assert
    assert data == {"user": {"email": "user@example.com"}}

    # Act / Assert
    with pytest.raises(ValueError, match="Cannot set user.name"):
        utils.set_value({"user": "not-a-dict"}, "user.name", "Ada")


def test_callable_or_raise_returns_callables_and_rejects_other_objects():
    # Arrange
    def func(value):
        return value

    # Act / Assert
    assert utils.callable_or_raise(func) is func
    with pytest.raises(TypeError, match="not callable"):
        utils.callable_or_raise("not callable")


def test_timedelta_to_microseconds_uses_days_seconds_and_microseconds():
    # Arrange
    value = dt.timedelta(days=1, seconds=2, microseconds=3)

    # Act
    result = utils.timedelta_to_microseconds(value)

    # Assert
    assert result == 86_402_000_003


def test_missing_sentinel_is_falsey_zero_length_copyable_and_reprable():
    # Arrange / Act / Assert
    assert bool(missing) is False
    assert len(missing) == 0
    assert copy.copy(missing) is missing
    assert copy.deepcopy(missing) is missing
    assert repr(missing) == "<marshmallow.missing>"

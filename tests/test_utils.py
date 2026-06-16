"""Unit tests for marshmallow.utils module."""
import datetime as dt

import pytest

from marshmallow import utils
from marshmallow.constants import missing


# ---------------------------------------------------------------------------
# is_generator
# ---------------------------------------------------------------------------


class TestIsGenerator:
    def test_generator_function_returns_true(self):
        def gen():
            yield 1

        assert utils.is_generator(gen) is True

    def test_generator_object_returns_true(self):
        def gen():
            yield 1

        assert utils.is_generator(gen()) is True

    def test_regular_function_returns_false(self):
        def func():
            return 1

        assert utils.is_generator(func) is False

    def test_list_returns_false(self):
        assert utils.is_generator([1, 2, 3]) is False

    def test_none_returns_false(self):
        assert utils.is_generator(None) is False


# ---------------------------------------------------------------------------
# is_iterable_but_not_string
# ---------------------------------------------------------------------------


class TestIsIterableButNotString:
    def test_list_returns_true(self):
        assert utils.is_iterable_but_not_string([1, 2, 3]) is True

    def test_tuple_returns_true(self):
        assert utils.is_iterable_but_not_string((1, 2)) is True

    def test_dict_returns_true(self):
        assert utils.is_iterable_but_not_string({"a": 1}) is True

    def test_set_returns_true(self):
        assert utils.is_iterable_but_not_string({1, 2}) is True

    def test_generator_returns_true(self):
        def gen():
            yield 1

        assert utils.is_iterable_but_not_string(gen()) is True

    def test_string_returns_false(self):
        assert utils.is_iterable_but_not_string("hello") is False

    def test_bytes_returns_false(self):
        assert utils.is_iterable_but_not_string(b"hello") is False

    def test_integer_returns_false(self):
        assert utils.is_iterable_but_not_string(42) is False

    def test_none_returns_false(self):
        assert utils.is_iterable_but_not_string(None) is False


# ---------------------------------------------------------------------------
# is_sequence_but_not_string
# ---------------------------------------------------------------------------


class TestIsSequenceButNotString:
    def test_list_returns_true(self):
        assert utils.is_sequence_but_not_string([1, 2]) is True

    def test_tuple_returns_true(self):
        assert utils.is_sequence_but_not_string((1,)) is True

    def test_string_returns_false(self):
        assert utils.is_sequence_but_not_string("abc") is False

    def test_bytes_returns_false(self):
        assert utils.is_sequence_but_not_string(b"abc") is False

    def test_dict_returns_false(self):
        assert utils.is_sequence_but_not_string({"a": 1}) is False

    def test_integer_returns_false(self):
        assert utils.is_sequence_but_not_string(42) is False


# ---------------------------------------------------------------------------
# is_collection
# ---------------------------------------------------------------------------


class TestIsCollection:
    def test_list_returns_true(self):
        assert utils.is_collection([1, 2]) is True

    def test_tuple_returns_true(self):
        assert utils.is_collection((1, 2)) is True

    def test_set_returns_true(self):
        assert utils.is_collection({1, 2}) is True

    def test_string_returns_false(self):
        assert utils.is_collection("abc") is False

    def test_dict_returns_false(self):
        # Mapping, not a simple collection
        assert utils.is_collection({"a": 1}) is False

    def test_integer_returns_false(self):
        assert utils.is_collection(42) is False


# ---------------------------------------------------------------------------
# is_aware
# ---------------------------------------------------------------------------


class TestIsAware:
    def test_aware_datetime_returns_true(self):
        aware = dt.datetime(2024, 1, 1, tzinfo=dt.timezone.utc)
        assert utils.is_aware(aware) is True

    def test_naive_datetime_returns_false(self):
        naive = dt.datetime(2024, 1, 1)
        assert utils.is_aware(naive) is False


# ---------------------------------------------------------------------------
# from_timestamp
# ---------------------------------------------------------------------------


class TestFromTimestamp:
    def test_valid_posix_timestamp_returns_datetime(self):
        result = utils.from_timestamp(0)
        assert isinstance(result, dt.datetime)
        assert result == dt.datetime(1970, 1, 1, 0, 0, 0)

    def test_result_is_naive_datetime(self):
        result = utils.from_timestamp(1000)
        assert result.tzinfo is None

    def test_true_raises_value_error(self):
        with pytest.raises(ValueError, match="Not a valid POSIX timestamp"):
            utils.from_timestamp(True)

    def test_false_raises_value_error(self):
        with pytest.raises(ValueError, match="Not a valid POSIX timestamp"):
            utils.from_timestamp(False)

    def test_negative_value_raises_value_error(self):
        with pytest.raises(ValueError, match="Not a valid POSIX timestamp"):
            utils.from_timestamp(-1)

    def test_string_numeric_converts_correctly(self):
        result = utils.from_timestamp("0")
        assert result == dt.datetime(1970, 1, 1, 0, 0, 0)

    def test_float_timestamp(self):
        result = utils.from_timestamp(1609459200.0)
        assert isinstance(result, dt.datetime)


# ---------------------------------------------------------------------------
# from_timestamp_ms
# ---------------------------------------------------------------------------


class TestFromTimestampMs:
    def test_zero_ms_returns_epoch(self):
        result = utils.from_timestamp_ms(0)
        assert result == dt.datetime(1970, 1, 1, 0, 0, 0)

    def test_1000_ms_returns_1_second(self):
        result = utils.from_timestamp_ms(1000)
        assert result == dt.datetime(1970, 1, 1, 0, 0, 1)

    def test_true_raises_value_error(self):
        with pytest.raises(ValueError):
            utils.from_timestamp_ms(True)


# ---------------------------------------------------------------------------
# timestamp
# ---------------------------------------------------------------------------


class TestTimestamp:
    def test_aware_datetime_returns_float(self):
        aware = dt.datetime(1970, 1, 1, tzinfo=dt.timezone.utc)
        result = utils.timestamp(aware)
        assert result == 0.0

    def test_naive_datetime_uses_utc(self):
        naive = dt.datetime(1970, 1, 1, 0, 0, 0)
        result = utils.timestamp(naive)
        assert result == 0.0


# ---------------------------------------------------------------------------
# timestamp_ms
# ---------------------------------------------------------------------------


class TestTimestampMs:
    def test_returns_milliseconds(self):
        naive = dt.datetime(1970, 1, 1, 0, 0, 1)
        result = utils.timestamp_ms(naive)
        assert result == 1000.0


# ---------------------------------------------------------------------------
# ensure_text_type
# ---------------------------------------------------------------------------


class TestEnsureTextType:
    def test_string_returns_as_is(self):
        assert utils.ensure_text_type("hello") == "hello"

    def test_bytes_decoded_to_string(self):
        assert utils.ensure_text_type(b"hello") == "hello"

    def test_non_string_converts_to_str(self):
        assert utils.ensure_text_type(42) == "42"


# ---------------------------------------------------------------------------
# pluck
# ---------------------------------------------------------------------------


class TestPluck:
    def test_extracts_values_by_key(self):
        dlist = [{"id": 1, "name": "foo"}, {"id": 2, "name": "bar"}]
        assert utils.pluck(dlist, "id") == [1, 2]

    def test_empty_list_returns_empty(self):
        assert utils.pluck([], "id") == []

    def test_pluck_name_key(self):
        dlist = [{"name": "Alice"}, {"name": "Bob"}]
        assert utils.pluck(dlist, "name") == ["Alice", "Bob"]


# ---------------------------------------------------------------------------
# get_value
# ---------------------------------------------------------------------------


class TestGetValue:
    def test_gets_value_from_dict_by_string_key(self):
        obj = {"name": "Alice", "age": 30}
        assert utils.get_value(obj, "name") == "Alice"

    def test_gets_value_from_object_by_attribute(self):
        class Obj:
            name = "Bob"

        assert utils.get_value(Obj(), "name") == "Bob"

    def test_dot_notation_traverses_nested_dict(self):
        obj = {"address": {"city": "NY"}}
        assert utils.get_value(obj, "address.city") == "NY"

    def test_missing_key_returns_default(self):
        obj = {"name": "Alice"}
        result = utils.get_value(obj, "missing_key", "default")
        assert result == "default"

    def test_missing_key_returns_missing_sentinel(self):
        obj = {"name": "Alice"}
        result = utils.get_value(obj, "missing_key")
        assert result is missing

    def test_integer_key_does_not_use_dot_split(self):
        obj = ["a", "b", "c"]
        assert utils.get_value(obj, 1) == "b"


# ---------------------------------------------------------------------------
# set_value
# ---------------------------------------------------------------------------


class TestSetValue:
    def test_sets_simple_key(self):
        d = {}
        utils.set_value(d, "name", "Alice")
        assert d == {"name": "Alice"}

    def test_sets_nested_key_with_dot_notation(self):
        d = {}
        utils.set_value(d, "address.city", "New York")
        assert d == {"address": {"city": "New York"}}

    def test_sets_deeply_nested_key(self):
        d = {}
        utils.set_value(d, "a.b.c", 42)
        assert d == {"a": {"b": {"c": 42}}}

    def test_raises_value_error_when_intermediate_value_is_not_dict(self):
        d = {"address": "not a dict"}
        with pytest.raises(ValueError, match="Cannot set"):
            utils.set_value(d, "address.city", "NY")

    def test_overwrites_existing_value(self):
        d = {"name": "Old"}
        utils.set_value(d, "name", "New")
        assert d["name"] == "New"


# ---------------------------------------------------------------------------
# callable_or_raise
# ---------------------------------------------------------------------------


class TestCallableOrRaise:
    def test_callable_returns_object(self):
        def func():
            pass

        result = utils.callable_or_raise(func)
        assert result is func

    def test_lambda_returns_object(self):
        fn = lambda x: x
        assert utils.callable_or_raise(fn) is fn

    def test_class_is_callable(self):
        class Cls:
            pass

        assert utils.callable_or_raise(Cls) is Cls

    def test_non_callable_raises_type_error(self):
        with pytest.raises(TypeError, match="is not callable"):
            utils.callable_or_raise(42)

    def test_none_raises_type_error(self):
        with pytest.raises(TypeError):
            utils.callable_or_raise(None)


# ---------------------------------------------------------------------------
# timedelta_to_microseconds
# ---------------------------------------------------------------------------


class TestTimedeltaToMicroseconds:
    def test_zero_timedelta(self):
        assert utils.timedelta_to_microseconds(dt.timedelta(0)) == 0

    def test_one_second(self):
        assert utils.timedelta_to_microseconds(dt.timedelta(seconds=1)) == 1_000_000

    def test_one_day(self):
        assert utils.timedelta_to_microseconds(dt.timedelta(days=1)) == 86_400_000_000

    def test_microseconds(self):
        assert utils.timedelta_to_microseconds(dt.timedelta(microseconds=1)) == 1

    def test_complex_timedelta(self):
        td = dt.timedelta(days=1, seconds=3600, microseconds=500)
        expected = (1 * 86400 + 3600) * 1_000_000 + 500
        assert utils.timedelta_to_microseconds(td) == expected

import datetime as dt
import pytest

from marshmallow import utils
from marshmallow.constants import missing

def test_is_generator():
    def gen():
        yield 1

    assert utils.is_generator(gen)
    assert utils.is_generator(gen())
    assert not utils.is_generator(lambda: 1)
    assert not utils.is_generator([1, 2, 3])

def test_is_iterable_but_not_string():
    assert utils.is_iterable_but_not_string([1, 2, 3])
    assert utils.is_iterable_but_not_string({"a": 1})
    assert utils.is_iterable_but_not_string((1, 2))
    assert not utils.is_iterable_but_not_string("string")
    assert not utils.is_iterable_but_not_string(b"bytes")
    assert not utils.is_iterable_but_not_string(1)

def test_is_sequence_but_not_string():
    assert utils.is_sequence_but_not_string([1, 2, 3])
    assert utils.is_sequence_but_not_string((1, 2))
    assert not utils.is_sequence_but_not_string({"a": 1})
    assert not utils.is_sequence_but_not_string("string")
    assert not utils.is_sequence_but_not_string(b"bytes")

def test_is_collection():
    assert utils.is_collection([1, 2, 3])
    assert utils.is_collection((1, 2))
    assert not utils.is_collection({"a": 1}) # Mapping is not a collection
    assert not utils.is_collection("string")

def test_is_aware():
    naive_dt = dt.datetime(2020, 1, 1)
    aware_dt = dt.datetime(2020, 1, 1, tzinfo=dt.timezone.utc)
    
    assert not utils.is_aware(naive_dt)
    assert utils.is_aware(aware_dt)

def test_from_timestamp():
    with pytest.raises(ValueError, match="Not a valid POSIX timestamp"):
        utils.from_timestamp(True)

    with pytest.raises(ValueError, match="Not a valid POSIX timestamp"):
        utils.from_timestamp(-100)

    # test max size
    with pytest.raises(ValueError, match="Timestamp is too large"):
        utils.from_timestamp(1e20)
        
    dt_val = utils.from_timestamp(0)
    assert dt_val == dt.datetime(1970, 1, 1)

def test_from_timestamp_ms():
    dt_val = utils.from_timestamp_ms(0)
    assert dt_val == dt.datetime(1970, 1, 1)

def test_timestamp():
    naive_dt = dt.datetime(1970, 1, 1)
    assert utils.timestamp(naive_dt) == 0.0

    aware_dt = dt.datetime(1970, 1, 1, tzinfo=dt.timezone.utc)
    assert utils.timestamp(aware_dt) == 0.0

def test_timestamp_ms():
    naive_dt = dt.datetime(1970, 1, 1)
    assert utils.timestamp_ms(naive_dt) == 0.0

def test_ensure_text_type():
    assert utils.ensure_text_type(b"bytes") == "bytes"
    assert utils.ensure_text_type("string") == "string"

def test_pluck():
    dlist = [{'id': 1, 'name': 'foo'}, {'id': 2, 'name': 'bar'}]
    assert utils.pluck(dlist, 'id') == [1, 2]
    assert utils.pluck(dlist, 'name') == ['foo', 'bar']

def test_get_value_dict():
    d = {"a": 1, "b": {"c": 2}}
    assert utils.get_value(d, "a") == 1
    assert utils.get_value(d, "b.c") == 2
    assert utils.get_value(d, "x") is missing
    assert utils.get_value(d, "x", default=None) is None

def test_get_value_object():
    class Obj:
        def __init__(self):
            self.a = 1
            self.b = type("Inner", (), {"c": 2})()
            
    o = Obj()
    assert utils.get_value(o, "a") == 1
    assert utils.get_value(o, "b.c") == 2
    assert utils.get_value(o, "x") is missing

def test_get_value_list():
    l = [10, 20, 30]
    assert utils.get_value(l, 1) == 20
    with pytest.raises(TypeError, match="attribute name must be string"):
        utils.get_value(l, 5)

def test_set_value():
    d = {}
    utils.set_value(d, "a", 1)
    assert d == {"a": 1}

    utils.set_value(d, "b.c", 2)
    assert d == {"a": 1, "b": {"c": 2}}

    with pytest.raises(ValueError, match="Cannot set c.d in c due to existing value: 2"):
        utils.set_value(d, "b.c.d", 3)

def test_callable_or_raise():
    assert utils.callable_or_raise(lambda: 1)
    with pytest.raises(TypeError, match="Object 1 is not callable."):
        utils.callable_or_raise(1)

def test_timedelta_to_microseconds():
    td = dt.timedelta(days=1, seconds=1, microseconds=1)
    # days = 86400 seconds
    # total seconds = 86401
    # total microseconds = 86401 * 1000000 + 1
    assert utils.timedelta_to_microseconds(td) == 86401000001

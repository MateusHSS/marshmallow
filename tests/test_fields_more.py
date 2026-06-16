import pytest
import datetime as dt
import decimal
import ipaddress
from enum import Enum
from marshmallow import fields, Schema, ValidationError, missing

def test_constant_field():
    f = fields.Constant("fixed")
    assert f.deserialize("anything") == "fixed"
    assert f.serialize("val", {"val": "anything"}) == "fixed"

def test_mapping_field():
    f = fields.Dict(keys=fields.String(), values=fields.Integer())
    assert f.deserialize({"a": 1}) == {"a": 1}
    with pytest.raises(ValidationError):
        f.deserialize([1, 2])

def test_number_field():
    f = fields.Float()
    assert f.deserialize("42") == 42.0
    with pytest.raises(ValidationError):
        f.deserialize("invalid")

def test_decimal_field():
    f = fields.Decimal()
    assert f.deserialize("42.5") == decimal.Decimal("42.5")
    with pytest.raises(ValidationError):
        f.deserialize("invalid")
    assert f.serialize("val", {"val": decimal.Decimal("42.5")}) == decimal.Decimal("42.5")

    f_str = fields.Decimal(as_string=True)
    assert f_str.serialize("val", {"val": decimal.Decimal("42.5")}) == "42.5"

def test_time_field():
    f = fields.Time()
    assert f.deserialize("12:30:00") == dt.time(12, 30, 0)
    with pytest.raises(ValidationError):
        f.deserialize("invalid")

def test_timedelta_field():
    f = fields.TimeDelta(precision="seconds")
    assert f.deserialize(60) == dt.timedelta(seconds=60)
    assert f.serialize("val", {"val": dt.timedelta(minutes=1)}) == 60

    with pytest.raises(ValidationError):
        f.deserialize("invalid")

def test_date_field():
    f = fields.Date()
    assert f.deserialize("2020-01-01") == dt.date(2020, 1, 1)
    with pytest.raises(ValidationError):
        f.deserialize("invalid")

def test_aware_datetime_field():
    f = fields.AwareDateTime()
    dt_str = "2020-01-01T12:00:00+00:00"
    res = f.deserialize(dt_str)
    assert res.tzinfo is not None

    with pytest.raises(ValidationError):
        f.deserialize("2020-01-01T12:00:00") # naive is invalid

def test_naive_datetime_field():
    f = fields.NaiveDateTime()
    dt_str = "2020-01-01T12:00:00"
    res = f.deserialize(dt_str)
    assert res.tzinfo is None

    with pytest.raises(ValidationError):
        f.deserialize("2020-01-01T12:00:00+00:00") # aware is invalid

def test_ip_fields():
    f_ip = fields.IP()
    assert f_ip.deserialize("192.168.0.1") == ipaddress.IPv4Address("192.168.0.1")
    with pytest.raises(ValidationError):
        f_ip.deserialize("invalid")

    f_ipv4 = fields.IPv4()
    assert f_ipv4.deserialize("192.168.0.1") == ipaddress.IPv4Address("192.168.0.1")
    
    f_ipv6 = fields.IPv6()
    assert f_ipv6.deserialize("::1") == ipaddress.IPv6Address("::1")

def test_enum_field():
    class Color(Enum):
        RED = 1
        BLUE = 2
        
    f = fields.Enum(Color, by_value=True)
    assert f.deserialize(1) == Color.RED
    assert f.deserialize(2) == Color.BLUE
    with pytest.raises(ValidationError):
        f.deserialize(3)
        
    f_name = fields.Enum(Color, by_value=False)
    assert f_name.deserialize("RED") == Color.RED

def test_pluck_field():
    class ItemSchema(Schema):
        id = fields.Int()
        name = fields.Str()
        
    f = fields.Pluck(ItemSchema, "id")
    assert f.deserialize(1) == {"id": 1}
    assert f.serialize("val", {"val": {"id": 2, "name": "bar"}}) == 2

def test_tuple_field():
    f = fields.Tuple((fields.Int(), fields.Str()))
    assert f.deserialize([1, "two"]) == (1, "two")
    with pytest.raises(ValidationError):
        f.deserialize([1, 2, 3]) # Wrong length
    with pytest.raises(ValidationError):
        f.deserialize([1, 2]) # Wrong type for second element

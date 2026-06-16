import pytest
import datetime as dt
from marshmallow import fields, Schema, ValidationError

def test_string_field():
    f = fields.String()
    assert f.deserialize("test") == "test"
    assert f.deserialize(b"test") == "test"
    with pytest.raises(ValidationError):
        f.deserialize(123)

    assert f.serialize("val", {"val": "test"}) == "test"

def test_integer_field():
    f = fields.Integer()
    assert f.deserialize("42") == 42
    assert f.deserialize(42) == 42
    with pytest.raises(ValidationError):
        f.deserialize("invalid")

def test_float_field():
    f = fields.Float()
    assert f.deserialize("42.5") == 42.5
    with pytest.raises(ValidationError):
        f.deserialize("invalid")

def test_boolean_field():
    f = fields.Boolean()
    assert f.deserialize(True) is True
    assert f.deserialize("true") is True
    assert f.deserialize("1") is True
    assert f.deserialize("False") is False
    assert f.deserialize("0") is False
    with pytest.raises(ValidationError):
        f.deserialize("invalid")

def test_datetime_field():
    f = fields.DateTime()
    dt_str = "2020-01-01T12:00:00"
    res = f.deserialize(dt_str)
    assert res.year == 2020
    assert res.month == 1
    assert res.day == 1

def test_list_field():
    f = fields.List(fields.Integer())
    assert f.deserialize([1, "2", 3]) == [1, 2, 3]
    with pytest.raises(ValidationError) as exc:
        f.deserialize([1, "invalid", 3])
    assert 1 in exc.value.messages # index 1 is invalid

def test_dict_field():
    f = fields.Dict(keys=fields.String(), values=fields.Integer())
    assert f.deserialize({"a": 1, "b": "2"}) == {"a": 1, "b": 2}
    with pytest.raises(ValidationError):
        f.deserialize({"a": "invalid"})

def test_nested_field():
    class InnerSchema(Schema):
        a = fields.Int()
    
    f = fields.Nested(InnerSchema)
    assert f.deserialize({"a": "1"}) == {"a": 1}
    with pytest.raises(ValidationError):
        f.deserialize({"a": "invalid"})
        
    f_many = fields.Nested(InnerSchema, many=True)
    assert f_many.deserialize([{"a": "1"}, {"a": 2}]) == [{"a": 1}, {"a": 2}]

def test_function_field():
    f = fields.Function(serialize=lambda obj: obj.get("val") * 2, deserialize=lambda val: val / 2)
    assert f.serialize("foo", {"val": 10}) == 20
    assert f.deserialize(20) == 10

def test_method_field():
    class MySchema(Schema):
        val = fields.Method("get_val", deserialize="load_val")
        
        def get_val(self, obj):
            return obj.get("val") * 2
            
        def load_val(self, value):
            return value / 2

    s = MySchema()
    assert s.dump({"val": 10}) == {"val": 20}
    assert s.load({"val": 20}) == {"val": 10}

def test_uuid_field():
    import uuid
    f = fields.UUID()
    u = uuid.uuid4()
    assert f.deserialize(str(u)) == u
    with pytest.raises(ValidationError):
        f.deserialize("invalid")

def test_email_field():
    f = fields.Email()
    assert f.deserialize("test@example.com") == "test@example.com"
    with pytest.raises(ValidationError):
        f.deserialize("invalid")

def test_url_field():
    f = fields.Url()
    assert f.deserialize("http://example.com") == "http://example.com"
    with pytest.raises(ValidationError):
        f.deserialize("invalid")

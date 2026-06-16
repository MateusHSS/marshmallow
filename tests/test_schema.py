import datetime as dt
import pytest
from marshmallow import Schema, fields, validate, ValidationError, post_load, pre_load

class UserSchema(Schema):
    name = fields.Str(required=True)
    age = fields.Int()
    email = fields.Email()

def test_schema_dump():
    schema = UserSchema()
    data = {"name": "Alice", "age": 30, "email": "alice@example.com"}
    result = schema.dump(data)
    assert result == {"name": "Alice", "age": 30, "email": "alice@example.com"}

def test_schema_dump_many():
    schema = UserSchema(many=True)
    data = [{"name": "Alice", "age": 30}, {"name": "Bob", "age": 25}]
    result = schema.dump(data)
    assert len(result) == 2
    assert result[0]["name"] == "Alice"
    assert result[1]["name"] == "Bob"

def test_schema_load():
    schema = UserSchema()
    data = {"name": "Alice", "age": 30, "email": "alice@example.com"}
    result = schema.load(data)
    assert result == {"name": "Alice", "age": 30, "email": "alice@example.com"}

def test_schema_load_many():
    schema = UserSchema(many=True)
    data = [{"name": "Alice", "age": 30}, {"name": "Bob", "age": 25}]
    result = schema.load(data)
    assert len(result) == 2
    assert result[0]["name"] == "Alice"
    assert result[1]["name"] == "Bob"

def test_schema_load_missing_required():
    schema = UserSchema()
    with pytest.raises(ValidationError) as exc:
        schema.load({"age": 30})
    assert "name" in exc.value.messages

def test_schema_load_unknown_raise():
    class RaiseSchema(Schema):
        name = fields.Str()
        class Meta:
            unknown = "raise"
            
    schema = RaiseSchema()
    with pytest.raises(ValidationError) as exc:
        schema.load({"name": "Alice", "unknown_field": "val"})
    assert "unknown_field" in exc.value.messages

def test_schema_load_unknown_exclude():
    class ExcludeSchema(Schema):
        name = fields.Str()
        class Meta:
            unknown = "exclude"
            
    schema = ExcludeSchema()
    result = schema.load({"name": "Alice", "unknown_field": "val"})
    assert result == {"name": "Alice"}
    assert "unknown_field" not in result

def test_schema_load_unknown_include():
    class IncludeSchema(Schema):
        name = fields.Str()
        class Meta:
            unknown = "include"
            
    schema = IncludeSchema()
    result = schema.load({"name": "Alice", "unknown_field": "val"})
    assert result == {"name": "Alice", "unknown_field": "val"}

def test_schema_partial():
    schema = UserSchema()
    # partial=True ignores required
    result = schema.load({"age": 30}, partial=True)
    assert result == {"age": 30}
    
    # partial=("name",)
    result = schema.load({"age": 30}, partial=("name",))
    assert result == {"age": 30}

def test_schema_only_exclude():
    schema = UserSchema(only=("name",))
    result = schema.dump({"name": "Alice", "age": 30})
    assert result == {"name": "Alice"}

    schema2 = UserSchema(exclude=("age",))
    result2 = schema2.dump({"name": "Alice", "age": 30})
    assert result2 == {"name": "Alice"}

def test_schema_hooks():
    class HookSchema(Schema):
        name = fields.Str()
        
        @pre_load
        def pre_l(self, data, **kwargs):
            data["name"] = data["name"].strip()
            return data
            
        @post_load
        def post_l(self, data, **kwargs):
            data["name"] = data["name"].upper()
            return data
            
    schema = HookSchema()
    result = schema.load({"name": "  alice  "})
    assert result == {"name": "ALICE"}

def test_schema_from_dict():
    GeneratedSchema = Schema.from_dict({"foo": fields.Str()})
    schema = GeneratedSchema()
    assert schema.load({"foo": "bar"}) == {"foo": "bar"}

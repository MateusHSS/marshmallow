"""Unit tests for marshmallow.decorators module.

Covers the set_hook function and all decorator functions:
validates, validates_schema, pre_load, post_load, pre_dump, post_dump.
"""
import pytest

from marshmallow import Schema, ValidationError, fields
from marshmallow.decorators import (
    POST_DUMP,
    POST_LOAD,
    PRE_DUMP,
    PRE_LOAD,
    VALIDATES,
    VALIDATES_SCHEMA,
    MarshmallowHook,
    post_dump,
    post_load,
    pre_dump,
    pre_load,
    set_hook,
    validates,
    validates_schema,
)


# ---------------------------------------------------------------------------
# set_hook
# ---------------------------------------------------------------------------


class TestSetHook:
    def test_set_hook_without_fn_returns_partial(self):
        # Arrange & Act
        result = set_hook(None, PRE_LOAD)
        # Assert – should be callable (a partial)
        assert callable(result)

    def test_set_hook_with_fn_returns_fn(self):
        def my_func(data, **kwargs):
            return data

        result = set_hook(my_func, PRE_LOAD)
        assert result is my_func

    def test_set_hook_marks_hook_attribute_on_function(self):
        def my_func(data, **kwargs):
            return data

        set_hook(my_func, PRE_LOAD)
        assert hasattr(my_func, "__marshmallow_hook__")
        assert PRE_LOAD in my_func.__marshmallow_hook__

    def test_set_hook_stores_many_and_kwargs(self):
        def my_func(data, **kwargs):
            return data

        set_hook(my_func, PRE_LOAD, many=True, extra="value")
        config = my_func.__marshmallow_hook__[PRE_LOAD]
        assert len(config) == 1
        many, kwargs = config[0]
        assert many is True
        assert kwargs.get("extra") == "value"

    def test_set_hook_multiple_tags_on_same_function(self):
        def my_func(data, **kwargs):
            return data

        set_hook(my_func, PRE_LOAD)
        set_hook(my_func, POST_LOAD)
        assert PRE_LOAD in my_func.__marshmallow_hook__
        assert POST_LOAD in my_func.__marshmallow_hook__


# ---------------------------------------------------------------------------
# validates
# ---------------------------------------------------------------------------


class TestValidates:
    def test_validates_marks_function_as_hook(self):
        @validates("name")
        def validate_name(self, value, **kwargs):
            if not value:
                raise ValidationError("Name is required")

        assert hasattr(validate_name, "__marshmallow_hook__")
        assert VALIDATES in validate_name.__marshmallow_hook__

    def test_validates_marks_field_names_in_kwargs(self):
        @validates("name", "alias")
        def validate_name(self, value, **kwargs):
            pass

        config = validate_name.__marshmallow_hook__[VALIDATES]
        assert len(config) == 1
        _, kwargs = config[0]
        assert "name" in kwargs["field_names"]
        assert "alias" in kwargs["field_names"]

    def test_validates_used_in_schema_prevents_invalid_data(self):
        class MySchema(Schema):
            age = fields.Int()

            @validates("age")
            def validate_age(self, value, **kwargs):
                if value < 0:
                    raise ValidationError("Age cannot be negative")

        schema = MySchema()
        with pytest.raises(ValidationError) as exc_info:
            schema.load({"age": -1})
        assert "age" in exc_info.value.messages

    def test_validates_used_in_schema_passes_valid_data(self):
        class MySchema(Schema):
            age = fields.Int()

            @validates("age")
            def validate_age(self, value, **kwargs):
                if value < 0:
                    raise ValidationError("Age cannot be negative")

        schema = MySchema()
        result = schema.load({"age": 25})
        assert result["age"] == 25


# ---------------------------------------------------------------------------
# validates_schema
# ---------------------------------------------------------------------------


class TestValidatesSchema:
    def test_validates_schema_marks_function(self):
        @validates_schema
        def validate_data(self, data, **kwargs):
            pass

        assert hasattr(validate_data, "__marshmallow_hook__")
        assert VALIDATES_SCHEMA in validate_data.__marshmallow_hook__

    def test_validates_schema_skip_on_field_errors_default_true(self):
        @validates_schema
        def validate_data(self, data, **kwargs):
            pass

        config = validate_data.__marshmallow_hook__[VALIDATES_SCHEMA]
        _, kwargs = config[0]
        assert kwargs.get("skip_on_field_errors") is True

    def test_validates_schema_skip_on_field_errors_false(self):
        @validates_schema(skip_on_field_errors=False)
        def validate_data(self, data, **kwargs):
            pass

        config = validate_data.__marshmallow_hook__[VALIDATES_SCHEMA]
        _, kwargs = config[0]
        assert kwargs.get("skip_on_field_errors") is False

    def test_validates_schema_in_class_raises_for_cross_field_validation(self):
        class MySchema(Schema):
            start = fields.Int()
            end = fields.Int()

            @validates_schema
            def validate_range(self, data, **kwargs):
                if data.get("start", 0) > data.get("end", 0):
                    raise ValidationError("start must be <= end")

        schema = MySchema()
        with pytest.raises(ValidationError):
            schema.load({"start": 10, "end": 5})

    def test_validates_schema_passes_when_valid(self):
        class MySchema(Schema):
            start = fields.Int()
            end = fields.Int()

            @validates_schema
            def validate_range(self, data, **kwargs):
                if data.get("start", 0) > data.get("end", 0):
                    raise ValidationError("start must be <= end")

        schema = MySchema()
        result = schema.load({"start": 1, "end": 10})
        assert result["start"] == 1

    def test_validates_schema_with_pass_original(self):
        called_with = {}

        class MySchema(Schema):
            name = fields.Str()

            @validates_schema(pass_original=True)
            def check_original(self, data, original_data, **kwargs):
                called_with["original"] = original_data

        schema = MySchema()
        raw = {"name": "Alice", "extra": "value"}
        schema.load(raw, unknown="exclude")
        # original_data contains the raw input
        assert called_with["original"] == raw

    def test_validates_schema_skipped_when_field_errors_and_skip_on_field_errors_true(self):
        """When skip_on_field_errors=True (default), schema-level validator
        is not called if field-level validation fails."""
        schema_validator_called = [False]

        class MySchema(Schema):
            value = fields.Int(required=True)

            @validates_schema(skip_on_field_errors=True)
            def check_schema(self, data, **kwargs):
                schema_validator_called[0] = True

        schema = MySchema()
        with pytest.raises(ValidationError):
            schema.load({})  # missing required 'value'

        assert schema_validator_called[0] is False


# ---------------------------------------------------------------------------
# pre_dump
# ---------------------------------------------------------------------------


class TestPreDump:
    def test_pre_dump_marks_function(self):
        @pre_dump
        def process(self, obj, **kwargs):
            return obj

        assert hasattr(process, "__marshmallow_hook__")
        assert PRE_DUMP in process.__marshmallow_hook__

    def test_pre_dump_many_false_by_default(self):
        @pre_dump
        def process(self, obj, **kwargs):
            return obj

        config = process.__marshmallow_hook__[PRE_DUMP]
        many, _ = config[0]
        assert many is False

    def test_pre_dump_pass_collection_true(self):
        @pre_dump(pass_collection=True)
        def process(self, obj, **kwargs):
            return obj

        config = process.__marshmallow_hook__[PRE_DUMP]
        many, _ = config[0]
        assert many is True

    def test_pre_dump_in_schema_modifies_object(self):
        class MySchema(Schema):
            name = fields.Str()

            @pre_dump
            def add_prefix(self, obj, **kwargs):
                return {"name": "PREFIX_" + obj.get("name", "")}

        schema = MySchema()
        result = schema.dump({"name": "Alice"})
        assert result["name"] == "PREFIX_Alice"

    def test_pre_dump_with_pass_collection_receives_list(self):
        collected = []

        class MySchema(Schema):
            name = fields.Str()

            @pre_dump(pass_collection=True)
            def collect(self, objs, many, **kwargs):
                collected.append(many)
                return objs

        schema = MySchema()
        schema.dump([{"name": "A"}, {"name": "B"}], many=True)
        assert True in collected


# ---------------------------------------------------------------------------
# post_dump
# ---------------------------------------------------------------------------


class TestPostDump:
    def test_post_dump_marks_function(self):
        @post_dump
        def process(self, data, **kwargs):
            return data

        assert hasattr(process, "__marshmallow_hook__")
        assert POST_DUMP in process.__marshmallow_hook__

    def test_post_dump_in_schema_modifies_output(self):
        class MySchema(Schema):
            name = fields.Str()
            hidden = fields.Str()

            @post_dump
            def remove_hidden(self, data, **kwargs):
                data.pop("hidden", None)
                return data

        schema = MySchema()
        result = schema.dump({"name": "Alice", "hidden": "secret"})
        assert "hidden" not in result
        assert "name" in result

    def test_post_dump_pass_original_receives_original_object(self):
        original_captured = []

        class MySchema(Schema):
            name = fields.Str()

            @post_dump(pass_original=True)
            def capture(self, data, original_data, **kwargs):
                original_captured.append(original_data)
                return data

        schema = MySchema()
        obj = {"name": "Bob"}
        schema.dump(obj)
        assert original_captured[0] is obj

    def test_post_dump_pass_collection_receives_list(self):
        collected_many = []

        class MySchema(Schema):
            name = fields.Str()

            @post_dump(pass_collection=True)
            def wrap(self, data, many, **kwargs):
                collected_many.append(many)
                return data

        schema = MySchema()
        schema.dump([{"name": "A"}], many=True)
        assert True in collected_many


# ---------------------------------------------------------------------------
# pre_load
# ---------------------------------------------------------------------------


class TestPreLoad:
    def test_pre_load_marks_function(self):
        @pre_load
        def process(self, data, **kwargs):
            return data

        assert hasattr(process, "__marshmallow_hook__")
        assert PRE_LOAD in process.__marshmallow_hook__

    def test_pre_load_in_schema_modifies_input(self):
        class MySchema(Schema):
            name = fields.Str()

            @pre_load
            def strip_name(self, data, **kwargs):
                if "name" in data:
                    data = dict(data)
                    data["name"] = data["name"].strip()
                return data

        schema = MySchema()
        result = schema.load({"name": "  Alice  "})
        assert result["name"] == "Alice"

    def test_pre_load_pass_collection_receives_list(self):
        collected_many = []

        class MySchema(Schema):
            name = fields.Str()

            @pre_load(pass_collection=True)
            def record(self, data, many, **kwargs):
                collected_many.append(many)
                return data

        schema = MySchema()
        schema.load([{"name": "A"}], many=True)
        assert True in collected_many


# ---------------------------------------------------------------------------
# post_load
# ---------------------------------------------------------------------------


class TestPostLoad:
    def test_post_load_marks_function(self):
        @post_load
        def process(self, data, **kwargs):
            return data

        assert hasattr(process, "__marshmallow_hook__")
        assert POST_LOAD in process.__marshmallow_hook__

    def test_post_load_in_schema_transforms_data(self):
        class MySchema(Schema):
            first = fields.Str()
            last = fields.Str()

            @post_load
            def make_full_name(self, data, **kwargs):
                data["full_name"] = f"{data.get('first')} {data.get('last')}"
                return data

        schema = MySchema()
        result = schema.load({"first": "John", "last": "Doe"})
        assert result["full_name"] == "John Doe"

    def test_post_load_pass_original_receives_original_data(self):
        originals = []

        class MySchema(Schema):
            name = fields.Str()

            @post_load(pass_original=True)
            def capture(self, data, original_data, **kwargs):
                originals.append(original_data)
                return data

        schema = MySchema()
        raw = {"name": "Alice"}
        schema.load(raw)
        assert originals[0] == raw

    def test_post_load_can_return_object_instead_of_dict(self):
        class User:
            def __init__(self, name):
                self.name = name

        class MySchema(Schema):
            name = fields.Str()

            @post_load
            def make_user(self, data, **kwargs):
                return User(data["name"])

        schema = MySchema()
        result = schema.load({"name": "Alice"})
        assert isinstance(result, User)
        assert result.name == "Alice"


# ---------------------------------------------------------------------------
# MarshmallowHook class
# ---------------------------------------------------------------------------


class TestMarshmallowHook:
    def test_hook_attribute_is_none_by_default(self):
        # Class-level default is None
        assert MarshmallowHook.__marshmallow_hook__ is None

    def test_set_hook_creates_hook_attribute_on_function(self):
        def my_func():
            pass

        set_hook(my_func, PRE_LOAD)
        func_cast = my_func
        assert func_cast.__marshmallow_hook__ is not None

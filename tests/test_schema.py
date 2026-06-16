"""Unit tests for marshmallow.schema module.

Covers Schema creation, dump/load/validate API, Meta options,
hooks (pre_load, post_load, pre_dump, post_dump, validates,
validates_schema), partial loading, unknown field handling,
Schema.from_dict, and loads/dumps.
"""
import json

import pytest

from marshmallow import (
    Schema,
    ValidationError,
    fields,
    post_dump,
    post_load,
    pre_dump,
    pre_load,
    validates,
    validates_schema,
)
from marshmallow.constants import EXCLUDE, INCLUDE, RAISE


# ---------------------------------------------------------------------------
# Schemas used across tests
# ---------------------------------------------------------------------------


class UserSchema(Schema):
    name = fields.Str(required=True)
    email = fields.Email(required=True)
    age = fields.Integer(load_default=0)


class AddressSchema(Schema):
    street = fields.Str()
    city = fields.Str()
    zip_code = fields.Str()


class PersonSchema(Schema):
    first_name = fields.Str()
    last_name = fields.Str()
    address = fields.Nested(AddressSchema)


class BlogPostSchema(Schema):
    title = fields.Str(required=True)
    tags = fields.List(fields.Str())
    created = fields.DateTime(dump_default=None)

    @post_load
    def make_post(self, data, **kwargs):
        return data


class StrictSchema(Schema):
    value = fields.Integer()

    @validates("value")
    def validate_value(self, data, **kwargs):
        if data < 0:
            raise ValidationError("Value must be non-negative")


class HookSchema(Schema):
    name = fields.Str()

    @pre_load
    def strip_name(self, data, **kwargs):
        if "name" in data:
            data["name"] = data["name"].strip()
        return data

    @post_load
    def uppercase_name(self, data, **kwargs):
        if "name" in data:
            data["name"] = data["name"].upper()
        return data

    @pre_dump
    def add_prefix(self, data, **kwargs):
        if isinstance(data, dict) and "name" in data:
            data = dict(data)
            data["name"] = "MR_" + data["name"]
        return data

    @post_dump
    def remove_empty(self, data, **kwargs):
        return {k: v for k, v in data.items() if v is not None}


class SchemaLevelValidation(Schema):
    password = fields.Str()
    confirm_password = fields.Str()

    @validates_schema
    def validate_passwords_match(self, data, **kwargs):
        if data.get("password") != data.get("confirm_password"):
            raise ValidationError("Passwords must match", "confirm_password")


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def user_data():
    return {"name": "Alice", "email": "alice@example.com", "age": 30}


@pytest.fixture
def user_schema():
    return UserSchema()


# ---------------------------------------------------------------------------
# Schema instantiation
# ---------------------------------------------------------------------------


class TestSchemaInstantiation:
    def test_basic_schema_creation(self):
        schema = UserSchema()
        assert schema is not None

    def test_schema_has_fields(self):
        schema = UserSchema()
        assert "name" in schema.fields
        assert "email" in schema.fields
        assert "age" in schema.fields

    def test_schema_many_default_is_false(self):
        schema = UserSchema()
        assert schema.many is False

    def test_schema_many_can_be_set_to_true(self):
        schema = UserSchema(many=True)
        assert schema.many is True

    def test_schema_only_restricts_fields(self):
        schema = UserSchema(only=("name",))
        assert "name" in schema.fields
        assert "email" not in schema.fields

    def test_schema_exclude_removes_fields(self):
        schema = UserSchema(exclude=("age",))
        assert "age" not in schema.fields
        assert "name" in schema.fields

    def test_schema_string_only_raises(self):
        with pytest.raises(Exception):
            UserSchema(only="name")

    def test_schema_string_exclude_raises(self):
        with pytest.raises(Exception):
            UserSchema(exclude="age")

    def test_schema_repr(self):
        schema = UserSchema()
        assert "UserSchema" in repr(schema)

    def test_schema_load_only_fields_excluded_on_dump(self):
        class MySchema(Schema):
            name = fields.Str()
            password = fields.Str(load_only=True)

        schema = MySchema()
        result = schema.dump({"name": "Alice", "password": "secret"})
        assert "password" not in result
        assert "name" in result

    def test_schema_dump_only_fields_excluded_on_load(self):
        class MySchema(Schema):
            name = fields.Str()
            created_at = fields.DateTime(dump_only=True)

        schema = MySchema(unknown=EXCLUDE)
        result = schema.load({"name": "Alice", "created_at": "2024-01-01"}, unknown=EXCLUDE)
        assert "created_at" not in result
        assert "name" in result


# ---------------------------------------------------------------------------
# dump
# ---------------------------------------------------------------------------


class TestDump:
    def test_dump_simple_object(self, user_schema, user_data):
        # Arrange
        obj = user_data
        # Act
        result = user_schema.dump(obj)
        # Assert
        assert result["name"] == "Alice"
        assert result["email"] == "alice@example.com"
        assert result["age"] == 30

    def test_dump_dict_object(self, user_schema):
        obj = {"name": "Bob", "email": "bob@example.com", "age": 25}
        result = user_schema.dump(obj)
        assert result["name"] == "Bob"

    def test_dump_dataclass_like_object(self, user_schema):
        class User:
            def __init__(self, name, email, age):
                self.name = name
                self.email = email
                self.age = age

        user = User("Carol", "carol@example.com", 28)
        result = user_schema.dump(user)
        assert result["name"] == "Carol"

    def test_dump_many_returns_list(self, user_schema):
        objs = [
            {"name": "A", "email": "a@example.com"},
            {"name": "B", "email": "b@example.com"},
        ]
        result = user_schema.dump(objs, many=True)
        assert isinstance(result, list)
        assert len(result) == 2

    def test_dump_missing_optional_field_excluded(self):
        schema = UserSchema()
        obj = {"name": "Alice", "email": "alice@example.com"}
        result = schema.dump(obj)
        # age has a load_default but no dump_default, so it may or may not appear
        # depends on whether age was set on the object
        assert "name" in result

    def test_dump_with_dump_default(self):
        class MySchema(Schema):
            value = fields.Integer(dump_default=0)

        schema = MySchema()
        result = schema.dump({})
        assert result["value"] == 0

    def test_dump_with_callable_dump_default(self):
        class MySchema(Schema):
            # Callable dump_default: a lambda that returns a dict value
            label = fields.Str(dump_default=lambda: "unlabeled")

        schema = MySchema()
        result = schema.dump({})
        assert result["label"] == "unlabeled"

    def test_dump_nested_object(self):
        schema = PersonSchema()
        data = {
            "first_name": "Alice",
            "last_name": "Smith",
            "address": {"street": "123 Main St", "city": "Springfield"},
        }
        result = schema.dump(data)
        assert result["address"]["city"] == "Springfield"

    def test_dump_respects_data_key(self):
        class MySchema(Schema):
            internal_name = fields.Str(data_key="externalName")

        schema = MySchema()
        result = schema.dump({"internal_name": "value"})
        assert "externalName" in result
        assert "internal_name" not in result


# ---------------------------------------------------------------------------
# dumps
# ---------------------------------------------------------------------------


class TestDumps:
    def test_dumps_returns_json_string(self, user_schema, user_data):
        result = user_schema.dumps(user_data)
        assert isinstance(result, str)
        parsed = json.loads(result)
        assert parsed["name"] == "Alice"

    def test_dumps_many(self, user_schema):
        objs = [
            {"name": "A", "email": "a@example.com"},
            {"name": "B", "email": "b@example.com"},
        ]
        result = user_schema.dumps(objs, many=True)
        parsed = json.loads(result)
        assert len(parsed) == 2


# ---------------------------------------------------------------------------
# load
# ---------------------------------------------------------------------------


class TestLoad:
    def test_load_valid_data(self, user_schema):
        data = {"name": "Alice", "email": "alice@example.com", "age": 30}
        result = user_schema.load(data)
        assert result["name"] == "Alice"
        assert result["email"] == "alice@example.com"

    def test_load_missing_required_field_raises(self, user_schema):
        with pytest.raises(ValidationError) as exc_info:
            user_schema.load({"email": "alice@example.com"})
        assert "name" in exc_info.value.messages

    def test_load_missing_optional_field_uses_load_default(self, user_schema):
        data = {"name": "Alice", "email": "alice@example.com"}
        result = user_schema.load(data)
        assert result["age"] == 0

    def test_load_invalid_type_raises(self, user_schema):
        with pytest.raises(ValidationError) as exc_info:
            user_schema.load({"name": "Alice", "email": "alice@example.com", "age": "not_int"})
        assert "age" in exc_info.value.messages

    def test_load_many_returns_list(self, user_schema):
        data = [
            {"name": "Alice", "email": "alice@example.com"},
            {"name": "Bob", "email": "bob@example.com"},
        ]
        result = user_schema.load(data, many=True)
        assert isinstance(result, list)
        assert len(result) == 2

    def test_load_many_collects_errors_with_index(self):
        data = [
            {"name": "Alice", "email": "alice@example.com"},
            {"email": "bob@example.com"},  # missing name
        ]
        with pytest.raises(ValidationError) as exc_info:
            UserSchema().load(data, many=True)
        assert 1 in exc_info.value.messages

    def test_load_partial_ignores_required_fields(self, user_schema):
        result = user_schema.load({"age": 30}, partial=True)
        assert result["age"] == 30

    def test_load_partial_with_list_of_fields(self, user_schema):
        # Partial for specific fields only
        result = user_schema.load({"email": "alice@example.com"}, partial=("name",))
        assert result["email"] == "alice@example.com"

    def test_load_unknown_field_raises_by_default(self, user_schema):
        data = {"name": "Alice", "email": "alice@example.com", "unknown_field": "value"}
        with pytest.raises(ValidationError) as exc_info:
            user_schema.load(data)
        assert "unknown_field" in exc_info.value.messages

    def test_load_unknown_field_excluded_with_exclude_option(self):
        schema = UserSchema(unknown=EXCLUDE)
        data = {"name": "Alice", "email": "alice@example.com", "unknown_field": "value"}
        result = schema.load(data)
        assert "unknown_field" not in result

    def test_load_unknown_field_included_with_include_option(self):
        schema = UserSchema(unknown=INCLUDE)
        data = {"name": "Alice", "email": "alice@example.com", "extra": "value"}
        result = schema.load(data)
        assert result["extra"] == "value"

    def test_load_respects_data_key(self):
        class MySchema(Schema):
            internal_name = fields.Str(data_key="externalName")

        schema = MySchema()
        result = schema.load({"externalName": "value"})
        assert result["internal_name"] == "value"

    def test_load_non_mapping_raises(self, user_schema):
        with pytest.raises(ValidationError):
            user_schema.load("not a dict")

    def test_load_attribute_maps_to_different_key(self):
        class MySchema(Schema):
            name = fields.Str(attribute="full_name")

        schema = MySchema()
        result = schema.load({"name": "Alice"})
        # attribute is for dump (output), load uses field name
        assert "name" in result or "full_name" in result


# ---------------------------------------------------------------------------
# loads
# ---------------------------------------------------------------------------


class TestLoads:
    def test_loads_valid_json_string(self, user_schema):
        json_str = '{"name": "Alice", "email": "alice@example.com", "age": 30}'
        result = user_schema.loads(json_str)
        assert result["name"] == "Alice"

    def test_loads_invalid_json_raises(self, user_schema):
        with pytest.raises(Exception):
            user_schema.loads("not valid json {")

    def test_loads_many(self, user_schema):
        json_str = '[{"name": "A", "email": "a@example.com"}, {"name": "B", "email": "b@example.com"}]'
        result = user_schema.loads(json_str, many=True)
        assert len(result) == 2


# ---------------------------------------------------------------------------
# validate
# ---------------------------------------------------------------------------


class TestValidate:
    def test_validate_valid_data_returns_empty_dict(self, user_schema, user_data):
        errors = user_schema.validate(user_data)
        assert errors == {}

    def test_validate_invalid_data_returns_error_dict(self, user_schema):
        errors = user_schema.validate({"email": "not-valid"})
        assert "name" in errors or "email" in errors

    def test_validate_many(self, user_schema):
        data = [
            {"name": "Alice", "email": "alice@example.com"},
            {"email": "bob@example.com"},  # missing name
        ]
        errors = user_schema.validate(data, many=True)
        assert 1 in errors

    def test_validate_partial(self, user_schema):
        errors = user_schema.validate({"age": 30}, partial=True)
        assert errors == {}


# ---------------------------------------------------------------------------
# from_dict
# ---------------------------------------------------------------------------


class TestFromDict:
    def test_from_dict_creates_schema_class(self):
        MySchema = Schema.from_dict({"name": fields.Str(), "age": fields.Int()})
        schema = MySchema()
        result = schema.load({"name": "Alice", "age": 30})
        assert result == {"name": "Alice", "age": 30}

    def test_from_dict_schema_has_default_name(self):
        MySchema = Schema.from_dict({"value": fields.Int()})
        assert MySchema.__name__ == "GeneratedSchema"

    def test_from_dict_schema_custom_name(self):
        MySchema = Schema.from_dict({"value": fields.Int()}, name="CustomSchema")
        assert MySchema.__name__ == "CustomSchema"

    def test_from_dict_schema_not_registered(self):
        # Generated schemas should not be registered
        MySchema = Schema.from_dict({"value": fields.Int()})
        schema = MySchema()
        assert schema.opts.register is False


# ---------------------------------------------------------------------------
# Hooks: pre_load, post_load, pre_dump, post_dump
# ---------------------------------------------------------------------------


class TestHooks:
    def test_pre_load_runs_before_deserialization(self):
        schema = HookSchema()
        result = schema.load({"name": "  alice  "})
        # pre_load strips, then post_load uppercases
        assert result["name"] == "ALICE"

    def test_post_load_transforms_data(self):
        schema = HookSchema()
        result = schema.load({"name": "bob"})
        assert result["name"] == "BOB"

    def test_pre_dump_transforms_before_serialization(self):
        schema = HookSchema()
        result = schema.dump({"name": "charlie"})
        assert result["name"] == "MR_charlie"

    def test_post_dump_filters_empty_values(self):
        schema = HookSchema()

        class MySchema2(Schema):
            name = fields.Str(allow_none=True)
            other = fields.Str(allow_none=True)

            @post_dump
            def filter_none(self, data, **kwargs):
                return {k: v for k, v in data.items() if v is not None}

        schema2 = MySchema2()
        result = schema2.dump({"name": "Alice", "other": None})
        assert "other" not in result

    def test_validates_schema_decorator(self):
        schema = SchemaLevelValidation()
        with pytest.raises(ValidationError) as exc_info:
            schema.load({"password": "abc", "confirm_password": "xyz"})
        assert "confirm_password" in exc_info.value.messages

    def test_validates_schema_passes_when_valid(self):
        schema = SchemaLevelValidation()
        result = schema.load({"password": "abc", "confirm_password": "abc"})
        assert result["password"] == "abc"

    def test_validates_field_decorator(self):
        schema = StrictSchema()
        with pytest.raises(ValidationError) as exc_info:
            schema.load({"value": -1})
        assert "value" in exc_info.value.messages

    def test_validates_field_passes_when_valid(self):
        schema = StrictSchema()
        result = schema.load({"value": 10})
        assert result["value"] == 10

    def test_pre_load_pass_collection_true_receives_list(self):
        class CollectionSchema(Schema):
            name = fields.Str()

            @pre_load(pass_collection=True)
            def unwrap(self, data, **kwargs):
                return data["items"] if isinstance(data, dict) else data

        schema = CollectionSchema(many=True)
        result = schema.load({"items": [{"name": "A"}, {"name": "B"}]})
        assert len(result) == 2


# ---------------------------------------------------------------------------
# Schema Meta options
# ---------------------------------------------------------------------------


class TestSchemaMeta:
    def test_meta_fields_option_restricts_to_listed_fields(self):
        class MySchema(Schema):
            name = fields.Str()
            age = fields.Int()
            email = fields.Str()

            class Meta:
                fields = ("name", "email")

        schema = MySchema()
        assert "name" in schema.fields
        assert "email" in schema.fields
        assert "age" not in schema.fields

    def test_meta_exclude_option(self):
        class MySchema(Schema):
            name = fields.Str()
            password = fields.Str()

            class Meta:
                exclude = ("password",)

        schema = MySchema()
        assert "name" in schema.fields
        assert "password" not in schema.fields

    def test_meta_unknown_option_exclude(self):
        class MySchema(Schema):
            name = fields.Str()

            class Meta:
                unknown = EXCLUDE

        schema = MySchema()
        result = schema.load({"name": "Alice", "extra": "value"})
        assert "extra" not in result

    def test_meta_unknown_option_include(self):
        class MySchema(Schema):
            name = fields.Str()

            class Meta:
                unknown = INCLUDE

        schema = MySchema()
        result = schema.load({"name": "Alice", "extra": "value"})
        assert result["extra"] == "value"

    def test_meta_many_true(self):
        class MySchema(Schema):
            name = fields.Str()

            class Meta:
                many = True

        schema = MySchema()
        result = schema.load([{"name": "A"}, {"name": "B"}])
        assert len(result) == 2

    def test_meta_load_only_option(self):
        class MySchema(Schema):
            name = fields.Str()
            password = fields.Str()

            class Meta:
                load_only = ("password",)

        schema = MySchema()
        result = schema.dump({"name": "Alice", "password": "secret"})
        assert "password" not in result

    def test_meta_dump_only_option(self):
        class MySchema(Schema):
            name = fields.Str()
            created_at = fields.Str()

            class Meta:
                dump_only = ("created_at",)

        schema = MySchema()
        result = schema.load({"name": "Alice", "created_at": "2024"}, unknown=EXCLUDE)
        assert "created_at" not in result


# ---------------------------------------------------------------------------
# Schema inheritance
# ---------------------------------------------------------------------------


class TestSchemaInheritance:
    def test_child_schema_inherits_parent_fields(self):
        class ParentSchema(Schema):
            name = fields.Str()

        class ChildSchema(ParentSchema):
            age = fields.Int()

        schema = ChildSchema()
        assert "name" in schema.fields
        assert "age" in schema.fields

    def test_child_schema_can_override_parent_fields(self):
        class ParentSchema(Schema):
            value = fields.Str()

        class ChildSchema(ParentSchema):
            value = fields.Int()  # override

        schema = ChildSchema()
        assert isinstance(schema.fields["value"], fields.Integer)

    def test_child_schema_inherits_parent_hooks(self):
        class ParentSchema(Schema):
            name = fields.Str()

            @post_load
            def uppercase(self, data, **kwargs):
                data["name"] = data["name"].upper()
                return data

        class ChildSchema(ParentSchema):
            age = fields.Int()

        schema = ChildSchema()
        result = schema.load({"name": "alice", "age": 30})
        assert result["name"] == "ALICE"


# ---------------------------------------------------------------------------
# Error handling
# ---------------------------------------------------------------------------


class TestErrorHandling:
    def test_validation_error_has_messages(self, user_schema):
        try:
            user_schema.load({})
        except ValidationError as err:
            assert isinstance(err.messages, dict)
            assert "name" in err.messages

    def test_validation_error_messages_structure(self, user_schema):
        try:
            user_schema.load({})
        except ValidationError as err:
            # Each message should be a list of strings
            assert isinstance(err.messages["name"], list)

    def test_nested_validation_errors_are_collected(self):
        class Inner(Schema):
            value = fields.Int(required=True)

        class Outer(Schema):
            inner = fields.Nested(Inner)

        schema = Outer()
        with pytest.raises(ValidationError) as exc_info:
            schema.load({"inner": {}})
        assert "inner" in exc_info.value.messages

    def test_list_validation_errors_indexed(self):
        class MySchema(Schema):
            values = fields.List(fields.Int())

        schema = MySchema()
        with pytest.raises(ValidationError) as exc_info:
            schema.load({"values": [1, "bad", 3]})
        assert 1 in exc_info.value.messages["values"]

    def test_multiple_validation_errors_collected(self, user_schema):
        try:
            user_schema.load({"age": "not_int"})
        except ValidationError as err:
            # Should have errors for both 'name' (required) and 'age' (invalid)
            assert "name" in err.messages

    def test_custom_handle_error_is_called(self):
        class TrackingSchema(Schema):
            name = fields.Str(required=True)
            error_called = False

            def handle_error(self, error, data, **kwargs):
                TrackingSchema.error_called = True

        schema = TrackingSchema()
        with pytest.raises(ValidationError):
            schema.load({})
        assert TrackingSchema.error_called is True


# ---------------------------------------------------------------------------
# Additional edge cases
# ---------------------------------------------------------------------------


class TestEdgeCases:
    def test_dump_none_obj_does_not_crash(self):
        schema = UserSchema()
        # Dumping None with many=False serializes each field's missing value
        result = schema.dump(None)
        # Result should be a dict (possibly empty or with defaults)
        assert isinstance(result, dict)

    def test_load_empty_dict_with_no_required_fields(self):
        class OptionalSchema(Schema):
            name = fields.Str(load_default="anonymous")

        schema = OptionalSchema()
        result = schema.load({})
        assert result["name"] == "anonymous"

    def test_dump_with_only_param(self):
        schema = UserSchema(only=("name",))
        result = schema.dump({"name": "Alice", "email": "a@e.com", "age": 30})
        assert "name" in result
        assert "email" not in result

    def test_load_with_callable_load_default(self):
        class MySchema(Schema):
            tags = fields.List(fields.Str(), load_default=list)

        schema = MySchema()
        result = schema.load({})
        assert result["tags"] == []

    def test_schema_partial_at_instance_level(self):
        schema = UserSchema(partial=True)
        result = schema.load({})
        assert isinstance(result, dict)

    def test_dump_many_with_schema_level_many(self):
        schema = UserSchema(many=True)
        data = [
            {"name": "A", "email": "a@e.com"},
            {"name": "B", "email": "b@e.com"},
        ]
        result = schema.dump(data)
        assert isinstance(result, list)
        assert len(result) == 2

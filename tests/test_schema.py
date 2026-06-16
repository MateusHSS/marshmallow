import json

import pytest

from marshmallow import (
    EXCLUDE,
    INCLUDE,
    RAISE,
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
from marshmallow.exceptions import StringNotCollectionError


class UserSchema(Schema):
    id = fields.Int(required=True)
    name = fields.Str(required=True)
    email = fields.Email(data_key="emailAddress")
    password = fields.Str(load_only=True)
    created_at = fields.Str(dump_only=True)


def test_schema_load_and_dump_respect_data_key_load_only_dump_only_and_unknown_modes():
    # Arrange
    schema = UserSchema(unknown=INCLUDE)
    payload = {
        "id": "1",
        "name": "Ada",
        "emailAddress": "ada@example.com",
        "password": "secret",
        "created_at": "client-value",
        "extra": "kept",
    }

    # Act
    loaded = schema.load(payload)
    dumped = schema.dump(
        {
            **loaded,
            "created_at": "2024-01-01",
            "password": "secret",
        }
    )

    # Assert
    assert loaded == {
        "id": 1,
        "name": "Ada",
        "email": "ada@example.com",
        "password": "secret",
        "created_at": "client-value",
        "extra": "kept",
    }
    assert dumped == {
        "id": 1,
        "name": "Ada",
        "emailAddress": "ada@example.com",
        "created_at": "2024-01-01",
    }


@pytest.mark.parametrize(
    ("unknown", "expected"),
    [
        (EXCLUDE, {"id": 1, "name": "Ada"}),
        (INCLUDE, {"id": 1, "name": "Ada", "extra": "kept"}),
    ],
)
def test_schema_load_unknown_exclude_and_include_modes(unknown, expected):
    # Arrange
    schema = UserSchema(unknown=unknown)

    # Act
    result = schema.load({"id": 1, "name": "Ada", "extra": "kept"})

    # Assert
    assert result == expected


def test_schema_load_unknown_raise_reports_unknown_field():
    # Arrange
    schema = UserSchema(unknown=RAISE)

    # Act / Assert
    with pytest.raises(ValidationError) as exc_info:
        schema.load({"id": 1, "name": "Ada", "extra": "rejected"})
    assert exc_info.value.messages == {"extra": ["Unknown field."]}


def test_schema_load_many_reports_indexed_errors_and_valid_data():
    # Arrange
    schema = UserSchema()

    # Act
    with pytest.raises(ValidationError) as exc_info:
        schema.load(
            [
                {"id": 1, "name": "Ada"},
                {"id": "bad"},
                {"id": 3, "name": "Grace"},
            ],
            many=True,
        )

    # Assert
    assert exc_info.value.messages == {
        1: {"id": ["Not a valid integer."], "name": ["Missing data for required field."]}
    }
    assert exc_info.value.valid_data == [
        {"id": 1, "name": "Ada"},
        {},
        {"id": 3, "name": "Grace"},
    ]


def test_schema_partial_supports_top_level_and_nested_required_fields():
    # Arrange
    class AddressSchema(Schema):
        street = fields.Str(required=True)
        city = fields.Str(required=True)

    class ProfileSchema(Schema):
        name = fields.Str(required=True)
        address = fields.Nested(AddressSchema, required=True)

    schema = ProfileSchema()

    # Act
    top_level = schema.load({"address": {"street": "Main"}}, partial=("name", "address.city"))
    full_partial = schema.load({}, partial=True)

    # Assert
    assert top_level == {"address": {"street": "Main"}}
    assert full_partial == {}


def test_schema_hooks_run_for_load_dump_and_collection_wrapping():
    # Arrange
    class EnvelopeSchema(Schema):
        name = fields.Str(required=True)

        @pre_load(pass_collection=True)
        def unwrap(self, data, many, **kwargs):
            return data["items"] if many else data["item"]

        @post_load
        def normalize(self, item, many, **kwargs):
            item["name"] = item["name"].strip().title()
            return item

        @pre_dump
        def add_marker(self, item, many, **kwargs):
            return {**item, "name": item["name"].strip()}

        @post_dump(pass_collection=True, pass_original=True)
        def wrap(self, data, original, many, **kwargs):
            key = "items" if many else "item"
            return {key: data, "count": len(original) if many else 1}

    schema = EnvelopeSchema()

    # Act
    loaded = schema.load({"items": [{"name": " ada "}]}, many=True)
    dumped = schema.dump(loaded, many=True)

    # Assert
    assert loaded == [{"name": "Ada"}]
    assert dumped == {"items": [{"name": "Ada"}], "count": 1}


def test_field_and_schema_validators_attach_errors_to_data_keys():
    # Arrange
    class RegistrationSchema(Schema):
        email = fields.Email(required=True, data_key="emailAddress")
        age = fields.Int(required=True)
        confirm_age = fields.Int(required=True)

        @validates("age")
        def validate_age(self, value, data_key, **kwargs):
            if value < 18:
                raise ValidationError(f"{data_key} must be adult")

        @validates_schema
        def validate_matching_ages(self, data, **kwargs):
            if data["age"] != data["confirm_age"]:
                raise ValidationError("Ages must match.", field_name="confirm_age")

    schema = RegistrationSchema()

    # Act / Assert
    with pytest.raises(ValidationError) as exc_info:
        schema.load({"emailAddress": "ada@example.com", "age": 17, "confirm_age": 18})
    assert exc_info.value.messages == {"age": ["age must be adult"]}

    with pytest.raises(ValidationError) as match_exc:
        schema.load({"emailAddress": "ada@example.com", "age": 18, "confirm_age": 19})
    assert match_exc.value.messages == {"confirm_age": ["Ages must match."]}


def test_schema_level_validator_can_receive_original_collection_and_unknown_option():
    # Arrange
    class BatchSchema(Schema):
        id = fields.Int(required=True)

        @validates_schema(pass_collection=True, pass_original=True)
        def reject_empty_batches(self, data, original_data, many, unknown, **kwargs):
            if many and not original_data:
                raise ValidationError(
                    f"empty batch with unknown={unknown}", field_name="_schema"
                )

    schema = BatchSchema()

    # Act / Assert
    with pytest.raises(ValidationError) as exc_info:
        schema.load([], many=True, unknown=EXCLUDE)
    assert exc_info.value.messages == {"_schema": ["empty batch with unknown=exclude"]}


def test_schema_level_validator_runs_per_item_for_many_payloads():
    # Arrange
    class BatchSchema(Schema):
        id = fields.Int(required=True)

        @validates_schema(pass_original=True)
        def reject_even_ids(self, data, original_data, **kwargs):
            if data["id"] % 2 == 0:
                raise ValidationError(
                    f"even id from {original_data['id']}", field_name="id"
                )

    schema = BatchSchema()

    # Act / Assert
    with pytest.raises(ValidationError) as exc_info:
        schema.load([{"id": 1}, {"id": 2}], many=True)
    assert exc_info.value.messages == {1: {"id": ["even id from 2"]}}


def test_validates_schema_can_run_even_when_field_errors_exist():
    # Arrange
    class StrictSchema(Schema):
        age = fields.Int(required=True)

        @validates_schema(skip_on_field_errors=False)
        def always_add_schema_error(self, data, **kwargs):
            raise ValidationError("schema failed")

    schema = StrictSchema()

    # Act / Assert
    with pytest.raises(ValidationError) as exc_info:
        schema.load({"age": "bad"})
    assert exc_info.value.messages == {
        "age": ["Not a valid integer."],
        "_schema": ["schema failed"],
    }


def test_pre_load_and_post_load_validation_errors_are_normalized():
    # Arrange
    class ProcessorErrorSchema(Schema):
        name = fields.Str()

        @pre_load
        def reject_preload(self, data, **kwargs):
            if data.get("name") == "pre":
                raise ValidationError("pre failed", field_name="name")
            return data

        @post_load
        def reject_postload(self, data, **kwargs):
            if data.get("name") == "post":
                raise ValidationError({"name": ["post failed"]})
            return data

    schema = ProcessorErrorSchema()

    # Act / Assert
    with pytest.raises(ValidationError) as pre_exc:
        schema.load({"name": "pre"})
    assert pre_exc.value.messages == {"name": ["pre failed"]}

    with pytest.raises(ValidationError) as post_exc:
        schema.load({"name": "post"})
    assert post_exc.value.messages == {"name": ["post failed"]}


def test_schema_validate_returns_errors_without_raising():
    # Arrange
    schema = UserSchema()

    # Act
    result = schema.validate({"id": "bad"})

    # Assert
    assert result == {
        "id": ["Not a valid integer."],
        "name": ["Missing data for required field."],
    }


def test_schema_dumps_and_loads_use_meta_render_module():
    # Arrange
    class JsonSchema(Schema):
        id = fields.Int()

        class Meta:
            render_module = json

    schema = JsonSchema()

    # Act
    dumped = schema.dumps({"id": 1}, sort_keys=True)
    loaded = schema.loads(dumped)

    # Assert
    assert dumped == '{"id": 1}'
    assert loaded == {"id": 1}


def test_schema_from_dict_creates_unregistered_schema_class():
    # Arrange
    GeneratedSchema = Schema.from_dict({"name": fields.Str(required=True)}, name="Person")

    # Act
    schema = GeneratedSchema()
    result = schema.load({"name": "Ada"})

    # Assert
    assert schema.__class__.__name__ == "Person"
    assert schema.opts.register is False
    assert result == {"name": "Ada"}


def test_schema_rejects_field_classes_strings_for_options_and_invalid_fields():
    # Arrange / Act / Assert
    with pytest.raises(TypeError, match="Field instance"):

        class BadSchema(Schema):
            name = fields.Str

    with pytest.raises(StringNotCollectionError):
        UserSchema(only="name")

    with pytest.raises(StringNotCollectionError):
        UserSchema(exclude="name")

    with pytest.raises(ValueError, match="Invalid fields"):
        UserSchema(only=("missing",))


def test_schema_rejects_duplicate_data_keys_and_attributes():
    # Arrange / Act / Assert
    class DuplicateDataKeySchema(Schema):
        first = fields.Str(data_key="same")
        second = fields.Str(data_key="same")

    with pytest.raises(ValueError, match="data_key"):
        DuplicateDataKeySchema()

    class DuplicateAttributeSchema(Schema):
        first = fields.Str(attribute="same")
        second = fields.Str(attribute="same")

    with pytest.raises(ValueError, match="attribute"):
        DuplicateAttributeSchema()


def test_schema_meta_fields_and_exclude_limit_dumped_fields():
    # Arrange
    class LimitedSchema(Schema):
        id = fields.Int()
        name = fields.Str()
        hidden = fields.Str()

        class Meta:
            fields = ("id", "name", "hidden")
            exclude = ("hidden",)

    schema = LimitedSchema()

    # Act
    result = schema.dump({"id": 1, "name": "Ada", "hidden": "secret"})

    # Assert
    assert result == {"id": 1, "name": "Ada"}


def test_schema_meta_options_validate_fields_and_exclude_types():
    # Arrange / Act / Assert
    with pytest.raises(ValueError, match="fields"):

        class BadFieldsMetaSchema(Schema):
            class Meta:
                fields = "name"

    with pytest.raises(ValueError, match="exclude"):

        class BadExcludeMetaSchema(Schema):
            class Meta:
                exclude = "name"


def test_custom_handle_error_is_called_before_validation_error_is_raised():
    # Arrange
    class RecordingSchema(UserSchema):
        def __init__(self):
            super().__init__()
            self.recorded = None

        def handle_error(self, error, data, *, many, **kwargs):
            self.recorded = (error.messages, data, many, kwargs["partial"])

    schema = RecordingSchema()

    # Act / Assert
    with pytest.raises(ValidationError):
        schema.load({"id": "bad"}, partial=False)
    assert schema.recorded == (
        {
            "id": ["Not a valid integer."],
            "name": ["Missing data for required field."],
        },
        {"id": "bad"},
        False,
        False,
    )


def test_schema_on_bind_field_hook_can_customize_bound_field():
    # Arrange
    class TitleSchema(Schema):
        title = fields.Str()

        def on_bind_field(self, field_name, field_obj):
            field_obj.data_key = field_name.upper()

    schema = TitleSchema()

    # Act
    result = schema.dump({"title": "Hello"})

    # Assert
    assert result == {"TITLE": "Hello"}


def test_validates_decorator_rejects_missing_field_names_at_runtime():
    # Arrange
    class BadValidatorSchema(Schema):
        name = fields.Str()

        @validates("missing")
        def validate_missing(self, value, **kwargs):
            return None

    schema = BadValidatorSchema()

    # Act / Assert
    with pytest.raises(ValueError, match='"missing" field does not exist'):
        schema.load({"name": "Ada"})

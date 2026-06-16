import datetime as dt
import decimal
import enum
import ipaddress
import math
import uuid

import pytest

from marshmallow import Schema, ValidationError, fields, missing, validate


class UserSchema(Schema):
    id = fields.Int(required=True)
    name = fields.Str(required=True)
    email = fields.Email()


def test_field_deserialize_applies_defaults_processors_and_validators_in_order():
    # Arrange
    field = fields.Int(
        pre_load=lambda value: value.strip(),
        validate=validate.Range(min=10),
        post_load=lambda value: value + 1,
    )

    # Act
    result = field.deserialize(" 10 ")

    # Assert
    assert result == 11


def test_field_required_default_and_null_handling():
    # Arrange / Act / Assert
    with pytest.raises(ValueError, match="load_default"):
        fields.Raw(required=True, load_default="x")

    with pytest.raises(ValidationError) as required_exc:
        fields.Raw(required=True).deserialize(missing)
    assert required_exc.value.messages == ["Missing data for required field."]

    with pytest.raises(ValidationError) as null_exc:
        fields.Raw().deserialize(None)
    assert null_exc.value.messages == ["Field may not be null."]

    assert fields.Raw(load_default=None).deserialize(missing) is None


def test_field_rejects_invalid_processor_configuration_and_unknown_error_key():
    # Arrange
    field = fields.Raw()

    # Act / Assert
    with pytest.raises(ValueError, match="pre_load"):
        fields.Raw(pre_load="strip")

    with pytest.raises(AssertionError, match="error key"):
        field.make_error("unknown")


def test_string_field_serializes_bytes_and_rejects_non_string_values():
    # Arrange
    field = fields.String()

    # Act / Assert
    assert field.deserialize(b"hello") == "hello"
    assert field.serialize("name", {"name": 123}) == "123"
    with pytest.raises(ValidationError):
        field.deserialize(123)


def test_uuid_field_accepts_uuid_objects_strings_and_16_byte_values():
    # Arrange
    value = uuid.uuid4()
    field = fields.UUID()

    # Act / Assert
    assert field.deserialize(value) == value
    assert field.deserialize(str(value)) == value
    assert field.deserialize(value.bytes) == value
    assert field.serialize("id", {"id": value}) == str(value)
    with pytest.raises(ValidationError):
        field.deserialize("not-a-uuid")


def test_numeric_fields_cover_strict_special_and_quantized_values():
    # Arrange
    int_field = fields.Int(strict=True)
    float_field = fields.Float()
    decimal_field = fields.Decimal(places=2, rounding=decimal.ROUND_HALF_UP)

    # Act / Assert
    assert fields.Int().deserialize("42") == 42
    assert fields.Int(as_string=True).serialize("age", {"age": 42}) == "42"
    with pytest.raises(ValidationError):
        int_field.deserialize("42")
    with pytest.raises(ValidationError):
        fields.Int().deserialize(True)

    assert float_field.deserialize("1.5") == 1.5
    with pytest.raises(ValidationError):
        float_field.deserialize("nan")
    assert math.isnan(fields.Float(allow_nan=True).deserialize("nan"))

    assert decimal_field.deserialize("1.235") == decimal.Decimal("1.24")
    assert fields.Decimal(places=1, as_string=True).serialize(
        "price", {"price": "1.24"}
    ) == "1.2"
    with pytest.raises(ValidationError):
        fields.Decimal().deserialize("NaN")


def test_boolean_field_deserializes_truthy_falsy_and_custom_empty_truthy_values():
    # Arrange
    default_field = fields.Boolean()
    permissive_field = fields.Boolean(truthy=())

    # Act / Assert
    assert default_field.deserialize("yes") is True
    assert default_field.deserialize("OFF") is False
    assert permissive_field.deserialize("anything") is True
    assert permissive_field.deserialize("") is False
    with pytest.raises(ValidationError):
        default_field.deserialize([])


def test_temporal_fields_support_formats_and_timezone_awareness_rules():
    # Arrange
    aware_value = "2024-01-02T03:04:05+00:00"
    naive_value = "2024-01-02T03:04:05"

    # Act / Assert
    assert fields.DateTime().deserialize(naive_value) == dt.datetime(2024, 1, 2, 3, 4, 5)
    assert fields.DateTime(format="timestamp").serialize(
        "created_at", {"created_at": dt.datetime(1970, 1, 1, 0, 0, 1)}
    ) == 1
    assert fields.NaiveDateTime(timezone=dt.timezone.utc).deserialize(
        aware_value
    ) == dt.datetime(2024, 1, 2, 3, 4, 5)
    assert fields.AwareDateTime(default_timezone=dt.timezone.utc).deserialize(
        naive_value
    ) == dt.datetime(2024, 1, 2, 3, 4, 5, tzinfo=dt.timezone.utc)
    assert fields.Date().deserialize("2024-01-02") == dt.date(2024, 1, 2)
    assert fields.Time().deserialize("03:04:05") == dt.time(3, 4, 5)

    with pytest.raises(ValidationError):
        fields.NaiveDateTime().deserialize(aware_value)
    with pytest.raises(ValidationError):
        fields.AwareDateTime().deserialize(naive_value)
    with pytest.raises(ValidationError):
        fields.Date(format="%d/%m/%Y").deserialize("2024-01-02")


def test_timedelta_field_serializes_and_deserializes_precision_values():
    # Arrange
    field = fields.TimeDelta(precision="seconds")
    value = dt.timedelta(days=1, seconds=2)

    # Act / Assert
    assert field.serialize("duration", {"duration": value}) == 86_402
    assert field.deserialize("3") == dt.timedelta(seconds=3)
    with pytest.raises(ValueError):
        fields.TimeDelta(precision="fortnights")
    with pytest.raises(ValidationError):
        field.deserialize("not-a-number")


def test_list_tuple_and_dict_fields_collect_indexed_errors_and_valid_data():
    # Arrange
    list_field = fields.List(fields.Int())
    tuple_field = fields.Tuple((fields.String(), fields.Int()))
    dict_field = fields.Dict(keys=fields.Int(), values=fields.Int())

    # Act / Assert
    assert list_field.deserialize(["1", "2"]) == [1, 2]
    with pytest.raises(ValidationError) as list_exc:
        list_field.deserialize(["1", "bad", "3"])
    assert list_exc.value.messages == {1: ["Not a valid integer."]}
    assert list_exc.value.valid_data == [1, 3]

    assert tuple_field.deserialize(("row", "7")) == ("row", 7)
    with pytest.raises(ValidationError) as tuple_exc:
        tuple_field.deserialize(("row", "bad"))
    assert tuple_exc.value.messages == {1: ["Not a valid integer."]}

    assert dict_field.deserialize({"1": "2"}) == {1: 2}
    with pytest.raises(ValidationError) as dict_exc:
        dict_field.deserialize({"bad": "2", "3": "bad"})
    assert dict_exc.value.messages == {
        "bad": {"key": ["Not a valid integer."]},
        "3": {"value": ["Not a valid integer."]},
    }


def test_list_tuple_and_mapping_constructors_reject_non_field_configuration():
    # Arrange / Act / Assert
    with pytest.raises(ValueError, match="list elements"):
        fields.List(object)
    with pytest.raises(ValueError, match="tuple_fields"):
        fields.Tuple(fields.Int())
    with pytest.raises(ValueError, match="keys"):
        fields.Dict(keys=object)
    with pytest.raises(ValueError, match="values"):
        fields.Dict(values=object)


def test_nested_and_pluck_fields_dump_load_many_and_unknown_values():
    # Arrange
    class GroupSchema(Schema):
        users = fields.Nested(UserSchema, many=True, only=("id", "name"))
        user_ids = fields.Pluck(UserSchema, "id", many=True)

    schema = GroupSchema()
    data = {
        "users": [{"id": "1", "name": "Ada"}, {"id": "2", "name": "Grace"}],
        "user_ids": ["3", "4"],
    }

    # Act
    loaded = schema.load(data)
    dumped = schema.dump(loaded)

    # Assert
    assert loaded == {
        "users": [{"id": 1, "name": "Ada"}, {"id": 2, "name": "Grace"}],
        "user_ids": [{"id": 3}, {"id": 4}],
    }
    assert dumped == {
        "users": [{"id": 1, "name": "Ada"}, {"id": 2, "name": "Grace"}],
        "user_ids": [3, 4],
    }

    with pytest.raises(ValidationError):
        fields.Nested(UserSchema, many=True).deserialize({"id": 1})


def test_nested_field_respects_schema_instance_options_and_registered_name_lookup():
    # Arrange
    class ParentSchema(Schema):
        user = fields.Nested(
            UserSchema(only=("id", "name")),
            only=("id", "email"),
            exclude=("email",),
            unknown="exclude",
        )
        named = fields.Nested(f"{UserSchema.__module__}.UserSchema", dump_only=True)
        user_name = fields.Pluck(UserSchema, "name")

    schema = ParentSchema()

    # Act
    loaded = schema.load({"user": {"id": "1", "name": "Ada", "email": "a@example.com"}})
    dumped = schema.dump(
        {
            "user": {"id": 1, "name": "Ada", "email": "a@example.com"},
            "named": {"id": 2, "name": "Grace", "email": "g@example.com"},
            "user_name": {"name": "Linus"},
        }
    )

    # Assert
    assert loaded == {"user": {"id": 1}}
    assert dumped == {
        "user": {"id": 1},
        "named": {"id": 2, "name": "Grace", "email": "g@example.com"},
        "user_name": "Linus",
    }


def test_nested_and_pluck_fields_return_none_when_serializing_none_values():
    # Arrange
    nested = fields.Nested(UserSchema)
    pluck = fields.Pluck(UserSchema, "id")

    # Act / Assert
    assert nested._serialize(None, "user", {}) is None
    assert pluck._serialize(None, "user", {}) is None


def test_nested_field_accepts_schema_dict_and_rejects_invalid_nested_objects():
    # Arrange
    field = fields.Nested({"name": fields.Str(required=True)})

    # Act
    result = field.deserialize({"name": "Ada"})

    # Assert
    assert result == {"name": "Ada"}

    # Act / Assert
    with pytest.raises(ValueError, match="Nested"):
        _ = fields.Nested(object()).schema


def test_url_email_and_ip_fields_validate_during_deserialization():
    # Arrange / Act / Assert
    assert fields.Url().deserialize("https://example.com") == "https://example.com"
    assert fields.Email().deserialize("user@example.com") == "user@example.com"
    assert fields.IP().deserialize("127.0.0.1") == ipaddress.ip_address("127.0.0.1")
    assert fields.IPv4().deserialize("127.0.0.1") == ipaddress.IPv4Address("127.0.0.1")
    assert fields.IPv6().deserialize("::1") == ipaddress.IPv6Address("::1")
    assert fields.IPInterface().deserialize("192.168.0.1/24") == ipaddress.ip_interface(
        "192.168.0.1/24"
    )
    assert fields.IPv4Interface().deserialize(
        "192.168.0.1/24"
    ) == ipaddress.IPv4Interface("192.168.0.1/24")

    with pytest.raises(ValidationError):
        fields.Url().deserialize("not-a-url")
    with pytest.raises(ValidationError):
        fields.Email().deserialize("not-an-email")
    with pytest.raises(ValidationError):
        fields.IPv4().deserialize("::1")


def test_url_and_email_fields_require_string_invalid_error_messages():
    # Arrange / Act / Assert
    with pytest.raises(ValueError, match="invalid"):
        fields.Url(error_messages={"invalid": ["bad"]})
    with pytest.raises(ValueError, match="invalid"):
        fields.Email(error_messages={"invalid": ["bad"]})


def test_ip_fields_serialize_none_compressed_and_exploded_values():
    # Arrange
    ipv6 = ipaddress.IPv6Address("2001:db8::1")
    interface = ipaddress.IPv6Interface("2001:db8::1/64")

    # Act / Assert
    assert fields.IP()._serialize(None, None, None) is None
    assert fields.IP()._serialize(ipv6, None, None) == "2001:db8::1"
    assert fields.IP(exploded=True)._serialize(
        ipv6, None, None
    ) == "2001:0db8:0000:0000:0000:0000:0000:0001"
    assert fields.IPInterface()._serialize(None, None, None) is None
    assert fields.IPInterface()._serialize(interface, None, None) == "2001:db8::1/64"
    assert fields.IPInterface(exploded=True)._serialize(
        interface, None, None
    ) == "2001:0db8:0000:0000:0000:0000:0000:0001/64"
    assert fields.IPv6Interface().deserialize("2001:db8::1/64") == interface

    with pytest.raises(ValidationError):
        fields.IPInterface().deserialize("not-an-interface")
    with pytest.raises(ValidationError):
        fields.IPv6Interface().deserialize("192.168.0.1/24")


def test_enum_field_serializes_by_name_or_value_and_rejects_unknown_values():
    # Arrange
    class Status(enum.Enum):
        DRAFT = "draft"
        PUBLISHED = "published"

    by_name = fields.Enum(Status)
    by_value = fields.Enum(Status, by_value=fields.Str())
    by_raw_value = fields.Enum(Status, by_value=True)

    # Act / Assert
    assert by_name._serialize(None, None, None) is None
    assert by_name.deserialize(Status.DRAFT) is Status.DRAFT
    assert by_name.serialize("status", {"status": Status.DRAFT}) == "DRAFT"
    assert by_name.deserialize("PUBLISHED") is Status.PUBLISHED
    assert by_value.serialize("status", {"status": Status.DRAFT}) == "draft"
    assert by_value.deserialize("published") is Status.PUBLISHED
    assert by_raw_value.deserialize("draft") is Status.DRAFT

    with pytest.raises(ValidationError):
        by_name.deserialize("ARCHIVED")
    with pytest.raises(ValueError, match="by_value"):
        fields.Enum(Status, by_value=object)


def test_method_function_and_constant_fields_handle_derived_values():
    # Arrange
    class ReportSchema(Schema):
        name = fields.Str()
        greeting = fields.Method("get_greeting", deserialize="load_greeting")
        upper = fields.Function(lambda obj: obj["name"].upper(), lambda value: value.lower())
        kind = fields.Constant("report")

        def get_greeting(self, obj):
            return f"hello {obj['name']}"

        def load_greeting(self, value):
            return value.removeprefix("hello ")

    schema = ReportSchema()

    # Act
    dumped = schema.dump({"name": "Ada"})
    loaded = schema.load({"greeting": "hello Grace", "upper": "LOUD", "kind": "ignored"})

    # Assert
    assert dumped == {
        "name": "Ada",
        "greeting": "hello Ada",
        "upper": "ADA",
        "kind": "report",
    }
    assert loaded == {"greeting": "Grace", "upper": "loud", "kind": "report"}


def test_method_and_function_fields_passthrough_when_deserializer_is_missing():
    # Arrange
    method = fields.Method()
    function = fields.Function(lambda obj: obj["value"])

    # Act / Assert
    assert method._serialize(None, None, {}) is missing
    assert method._deserialize("raw", None, {}) == "raw"
    assert function._deserialize("raw", None, {}) == "raw"
    with pytest.raises(TypeError):
        fields.Function(serialize="not callable")


def test_constant_allows_none_when_constant_is_none():
    # Arrange
    field = fields.Constant(None)

    # Act / Assert
    assert field.deserialize(None) is None
    assert field.serialize("anything", {}) is None


def test_constant_rejects_none_when_allow_none_is_false():
    # Arrange
    field = fields.Constant(None, allow_none=False)

    # Act / Assert
    with pytest.raises(ValidationError):
        field.deserialize(None)


def test_collection_fields_serialize_none_and_reject_invalid_input_shapes():
    # Arrange
    list_field = fields.List(fields.Int())
    tuple_field = fields.Tuple((fields.Str(), fields.Int()))
    dict_field = fields.Dict()

    # Act / Assert
    assert list_field._serialize(None, None, None) is None
    assert tuple_field._serialize(None, None, None) is None
    assert dict_field._serialize(None, None, None) is None
    assert dict_field.serialize("settings", {"settings": {"debug": True}}) == {
        "debug": True
    }
    assert dict_field.deserialize({"debug": True}) == {"debug": True}

    with pytest.raises(ValidationError):
        list_field.deserialize("not-a-list")
    with pytest.raises(ValidationError):
        tuple_field.deserialize("not-a-tuple")
    with pytest.raises(ValidationError):
        tuple_field.deserialize(("too", "many", "items"))
    with pytest.raises(ValidationError):
        dict_field.deserialize(["not", "a", "dict"])


def test_temporal_fields_accept_custom_formats_and_schema_meta_formats():
    # Arrange
    class FormattedSchema(Schema):
        created = fields.DateTime()
        day = fields.Date()
        at = fields.Time()

        class Meta:
            datetimeformat = "%d/%m/%Y %H:%M"
            dateformat = "%d/%m/%Y"
            timeformat = "%H:%M"

    schema = FormattedSchema()

    # Act
    loaded = schema.load({"created": "02/01/2024 03:04", "day": "02/01/2024", "at": "03:04"})
    dumped = schema.dump(loaded)

    # Assert
    assert loaded == {
        "created": dt.datetime(2024, 1, 2, 3, 4),
        "day": dt.date(2024, 1, 2),
        "at": dt.time(3, 4),
    }
    assert dumped == {"created": "02/01/2024 03:04", "day": "02/01/2024", "at": "03:04"}

"""Unit tests for marshmallow.fields module.

Covers the core field types:
  Field, Raw, String, UUID, Integer, Float, Decimal, Boolean,
  DateTime, NaiveDateTime, AwareDateTime, Date, Time, TimeDelta,
  List, Tuple, Dict, Nested, Email, URL, IP/IPv4/IPv6, Enum,
  Method, Function, Constant.
"""
import datetime as dt
import decimal
import ipaddress
import uuid
from enum import Enum

import pytest

from marshmallow import Schema, fields
from marshmallow.constants import missing
from marshmallow.exceptions import ValidationError


# ---------------------------------------------------------------------------
# Helpers / Shared Schemas
# ---------------------------------------------------------------------------


class SimpleSchema(Schema):
    name = fields.Str()
    age = fields.Int()


class AddressSchema(Schema):
    city = fields.Str()
    zip_code = fields.Str()


# ---------------------------------------------------------------------------
# Field (base)
# ---------------------------------------------------------------------------


class TestField:
    def test_default_dump_default_is_missing(self):
        f = fields.Raw()
        assert f.dump_default is missing

    def test_default_load_default_is_missing(self):
        f = fields.Raw()
        assert f.load_default is missing

    def test_allow_none_defaults_to_false(self):
        f = fields.Raw()
        assert f.allow_none is False

    def test_allow_none_true_when_load_default_is_none(self):
        f = fields.Raw(load_default=None)
        assert f.allow_none is True

    def test_explicit_allow_none_true_overrides(self):
        f = fields.Raw(allow_none=True)
        assert f.allow_none is True

    def test_required_true_raises_if_load_default_set(self):
        with pytest.raises(ValueError, match="load_default"):
            fields.Raw(required=True, load_default="default")

    def test_required_false_by_default(self):
        f = fields.Raw()
        assert f.required is False

    def test_load_only_false_by_default(self):
        f = fields.Raw()
        assert f.load_only is False

    def test_dump_only_false_by_default(self):
        f = fields.Raw()
        assert f.dump_only is False

    def test_metadata_stored(self):
        f = fields.Raw(metadata={"description": "A raw field"})
        assert f.metadata["description"] == "A raw field"

    def test_metadata_defaults_to_empty_dict(self):
        f = fields.Raw()
        assert f.metadata == {}

    def test_data_key_stored(self):
        f = fields.Raw(data_key="myKey")
        assert f.data_key == "myKey"

    def test_attribute_stored(self):
        f = fields.Raw(attribute="internal_attr")
        assert f.attribute == "internal_attr"

    def test_repr_contains_class_name(self):
        f = fields.Str()
        assert "String" in repr(f)

    def test_make_error_returns_validation_error(self):
        f = fields.Raw()
        f.error_messages = {"required": "Missing data for required field."}
        err = f.make_error("required")
        assert isinstance(err, ValidationError)

    def test_make_error_raises_assertion_error_for_unknown_key(self):
        f = fields.Raw()
        with pytest.raises(AssertionError, match="does not exist"):
            f.make_error("nonexistent_key")

    def test_deserialize_returns_load_default_when_value_is_missing(self):
        f = fields.Raw(load_default="default_val")
        result = f.deserialize(missing)
        assert result == "default_val"

    def test_deserialize_raises_when_required_and_missing(self):
        f = fields.Raw(required=True)
        with pytest.raises(ValidationError, match="Missing data"):
            f.deserialize(missing)

    def test_deserialize_raises_when_none_and_not_allow_none(self):
        f = fields.Raw()
        with pytest.raises(ValidationError, match="null"):
            f.deserialize(None)

    def test_deserialize_returns_none_when_allow_none(self):
        f = fields.Raw(allow_none=True)
        result = f.deserialize(None)
        assert result is None

    def test_validate_with_validator_that_passes(self):
        from marshmallow.validate import Range
        f = fields.Integer(validate=Range(min=0, max=100))
        result = f.deserialize(50)
        assert result == 50

    def test_validate_with_validator_that_fails(self):
        from marshmallow.validate import Range
        f = fields.Integer(validate=Range(min=0, max=10))
        with pytest.raises(ValidationError):
            f.deserialize(100)

    def test_callable_dump_default_is_called(self):
        f = fields.Raw(dump_default=lambda: "computed")
        obj = {}
        result = f.serialize("missing_attr", obj)
        assert result == "computed"

    def test_pre_load_transformer_applied(self):
        f = fields.Str(pre_load=str.strip)
        result = f.deserialize("  hello  ")
        assert result == "hello"

    def test_post_load_transformer_applied(self):
        f = fields.Str(post_load=str.upper)
        result = f.deserialize("hello")
        assert result == "HELLO"

    def test_validate_list_of_validators(self):
        from marshmallow.validate import Length, Regexp
        f = fields.Str(validate=[Length(min=2), Regexp(r"^\w+$")])
        assert f.deserialize("hello") == "hello"

    def test_validate_list_of_validators_fails(self):
        from marshmallow.validate import Length
        f = fields.Str(validate=[Length(min=5)])
        with pytest.raises(ValidationError):
            f.deserialize("ab")


# ---------------------------------------------------------------------------
# String / Str
# ---------------------------------------------------------------------------


class TestString:
    def test_serialize_string_returns_same(self):
        f = fields.Str()
        result = f._serialize("hello", None, None)
        assert result == "hello"

    def test_serialize_none_returns_none(self):
        f = fields.Str()
        assert f._serialize(None, None, None) is None

    def test_serialize_converts_to_string(self):
        f = fields.Str()
        assert f._serialize(42, None, None) == "42"

    def test_serialize_bytes_decoded(self):
        f = fields.Str()
        assert f._serialize(b"hello", None, None) == "hello"

    def test_deserialize_string_returns_same(self):
        f = fields.Str()
        assert f.deserialize("hello") == "hello"

    def test_deserialize_bytes_returns_decoded_string(self):
        f = fields.Str()
        assert f.deserialize(b"hello") == "hello"

    def test_deserialize_non_string_raises(self):
        f = fields.Str()
        with pytest.raises(ValidationError, match="Not a valid string"):
            f.deserialize(123)

    def test_str_alias_works(self):
        assert fields.Str is fields.String


# ---------------------------------------------------------------------------
# UUID
# ---------------------------------------------------------------------------


class TestUUID:
    @pytest.fixture
    def valid_uuid(self):
        return uuid.UUID("550e8400-e29b-41d4-a716-446655440000")

    def test_serialize_uuid_returns_string(self, valid_uuid):
        f = fields.UUID()
        result = f._serialize(valid_uuid, None, None)
        assert result == "550e8400-e29b-41d4-a716-446655440000"

    def test_serialize_none_returns_none(self):
        f = fields.UUID()
        assert f._serialize(None, None, None) is None

    def test_deserialize_uuid_string_returns_uuid_object(self):
        f = fields.UUID()
        result = f.deserialize("550e8400-e29b-41d4-a716-446655440000")
        assert isinstance(result, uuid.UUID)

    def test_deserialize_uuid_object_returns_same(self, valid_uuid):
        f = fields.UUID()
        result = f.deserialize(valid_uuid)
        assert result == valid_uuid

    def test_deserialize_16_byte_bytes_returns_uuid(self):
        f = fields.UUID()
        uuid_bytes = uuid.UUID("550e8400-e29b-41d4-a716-446655440000").bytes
        result = f.deserialize(uuid_bytes)
        assert isinstance(result, uuid.UUID)

    def test_deserialize_invalid_string_raises(self):
        f = fields.UUID()
        with pytest.raises(ValidationError, match="Not a valid UUID"):
            f.deserialize("not-a-uuid")

    def test_deserialize_integer_raises(self):
        f = fields.UUID()
        with pytest.raises(ValidationError, match="Not a valid UUID"):
            f.deserialize(12345)


# ---------------------------------------------------------------------------
# Integer
# ---------------------------------------------------------------------------


class TestInteger:
    def test_deserialize_int_string_to_int(self):
        f = fields.Integer()
        assert f.deserialize("42") == 42

    def test_deserialize_int_value(self):
        f = fields.Integer()
        assert f.deserialize(42) == 42

    def test_deserialize_float_to_int(self):
        f = fields.Integer()
        assert f.deserialize(3.9) == 3

    def test_deserialize_bool_raises(self):
        f = fields.Integer()
        with pytest.raises(ValidationError, match="Not a valid integer"):
            f.deserialize(True)

    def test_deserialize_string_non_numeric_raises(self):
        f = fields.Integer()
        with pytest.raises(ValidationError, match="Not a valid integer"):
            f.deserialize("abc")

    def test_strict_mode_accepts_int(self):
        f = fields.Integer(strict=True)
        assert f.deserialize(42) == 42

    def test_strict_mode_rejects_float(self):
        f = fields.Integer(strict=True)
        with pytest.raises(ValidationError):
            f.deserialize(3.14)

    def test_strict_mode_rejects_string(self):
        f = fields.Integer(strict=True)
        with pytest.raises(ValidationError):
            f.deserialize("42")

    def test_as_string_serializes_to_string(self):
        f = fields.Integer(as_string=True)
        result = f._serialize(42, None, None)
        assert result == "42"

    def test_serialize_none_returns_none(self):
        f = fields.Integer()
        assert f._serialize(None, None, None) is None

    def test_int_alias_works(self):
        assert fields.Int is fields.Integer


# ---------------------------------------------------------------------------
# Float
# ---------------------------------------------------------------------------


class TestFloat:
    def test_deserialize_float_value(self):
        f = fields.Float()
        assert f.deserialize(3.14) == 3.14

    def test_deserialize_integer_to_float(self):
        f = fields.Float()
        assert f.deserialize(5) == 5.0

    def test_deserialize_string_float(self):
        f = fields.Float()
        assert f.deserialize("2.5") == 2.5

    def test_deserialize_bool_raises(self):
        f = fields.Float()
        with pytest.raises(ValidationError):
            f.deserialize(True)

    def test_nan_raises_by_default(self):
        f = fields.Float()
        with pytest.raises(ValidationError, match="Special numeric"):
            f.deserialize(float("nan"))

    def test_nan_allowed_when_allow_nan_true(self):
        import math
        f = fields.Float(allow_nan=True)
        result = f.deserialize(float("nan"))
        assert math.isnan(result)

    def test_infinity_raises_by_default(self):
        f = fields.Float()
        with pytest.raises(ValidationError, match="Special numeric"):
            f.deserialize(float("inf"))

    def test_negative_infinity_raises_by_default(self):
        f = fields.Float()
        with pytest.raises(ValidationError):
            f.deserialize(float("-inf"))

    def test_serialize_none_returns_none(self):
        f = fields.Float()
        assert f._serialize(None, None, None) is None

    def test_as_string_serializes_to_string(self):
        f = fields.Float(as_string=True)
        assert f._serialize(3.14, None, None) == "3.14"


# ---------------------------------------------------------------------------
# Decimal
# ---------------------------------------------------------------------------


class TestDecimal:
    def test_deserialize_string_to_decimal(self):
        f = fields.Decimal()
        result = f.deserialize("3.14")
        assert result == decimal.Decimal("3.14")

    def test_deserialize_integer_to_decimal(self):
        f = fields.Decimal()
        result = f.deserialize(5)
        assert result == decimal.Decimal("5")

    def test_deserialize_bool_raises(self):
        f = fields.Decimal()
        with pytest.raises(ValidationError):
            f.deserialize(True)

    def test_places_quantizes_value(self):
        f = fields.Decimal(places=2)
        result = f.deserialize("3.14159")
        assert result == decimal.Decimal("3.14")

    def test_nan_raises_by_default(self):
        f = fields.Decimal()
        with pytest.raises(ValidationError, match="Special"):
            f.deserialize("NaN")

    def test_nan_allowed_when_allow_nan_true(self):
        f = fields.Decimal(allow_nan=True)
        result = f.deserialize("NaN")
        assert result.is_nan()

    def test_as_string_serializes_to_string(self):
        f = fields.Decimal(as_string=True)
        result = f._serialize(decimal.Decimal("3.14"), None, None)
        assert result == "3.14"

    def test_serialize_none_returns_none(self):
        f = fields.Decimal()
        assert f._serialize(None, None, None) is None


# ---------------------------------------------------------------------------
# Boolean
# ---------------------------------------------------------------------------


class TestBoolean:
    def test_deserialize_true_string(self):
        f = fields.Boolean()
        assert f.deserialize("true") is True

    def test_deserialize_false_string(self):
        f = fields.Boolean()
        assert f.deserialize("false") is False

    def test_deserialize_1_string(self):
        f = fields.Boolean()
        assert f.deserialize("1") is True

    def test_deserialize_0_string(self):
        f = fields.Boolean()
        assert f.deserialize("0") is False

    def test_deserialize_yes_string(self):
        f = fields.Boolean()
        assert f.deserialize("yes") is True

    def test_deserialize_no_string(self):
        f = fields.Boolean()
        assert f.deserialize("no") is False

    def test_deserialize_invalid_raises(self):
        f = fields.Boolean()
        with pytest.raises(ValidationError, match="Not a valid boolean"):
            f.deserialize("maybe")

    def test_deserialize_true_boolean(self):
        f = fields.Boolean()
        assert f.deserialize(True) is True

    def test_custom_truthy_and_falsy(self):
        f = fields.Boolean(truthy={1}, falsy={0})
        assert f.deserialize(1) is True
        assert f.deserialize(0) is False

    def test_empty_truthy_uses_bool(self):
        f = fields.Boolean(truthy=set())
        assert f.deserialize("any_truthy_string") is True

    def test_bool_alias_works(self):
        assert fields.Bool is fields.Boolean


# ---------------------------------------------------------------------------
# DateTime
# ---------------------------------------------------------------------------


class TestDateTime:
    def test_deserialize_iso_string_returns_datetime(self):
        f = fields.DateTime()
        result = f.deserialize("2024-01-15T10:30:00")
        assert isinstance(result, dt.datetime)
        assert result.year == 2024

    def test_deserialize_datetime_object_returns_same(self):
        f = fields.DateTime()
        d = dt.datetime(2024, 1, 15, 10, 30)
        assert f.deserialize(d) == d

    def test_serialize_datetime_to_iso_string(self):
        f = fields.DateTime()
        d = dt.datetime(2024, 1, 15, 10, 30)
        result = f._serialize(d, None, None)
        assert "2024-01-15" in result

    def test_serialize_none_returns_none(self):
        f = fields.DateTime()
        assert f._serialize(None, None, None) is None

    def test_deserialize_invalid_string_raises(self):
        f = fields.DateTime()
        with pytest.raises(ValidationError):
            f.deserialize("not-a-date")

    def test_rfc_format(self):
        f = fields.DateTime(format="rfc")
        d = dt.datetime(2024, 1, 15, 10, 30, tzinfo=dt.timezone.utc)
        serialized = f._serialize(d, None, None)
        assert "Mon, 15 Jan 2024" in serialized

    def test_timestamp_format_serialization(self):
        f = fields.DateTime(format="timestamp")
        d = dt.datetime(1970, 1, 1, 0, 0, 0)
        result = f._serialize(d, None, None)
        assert isinstance(result, float)

    def test_timestamp_format_deserialization(self):
        f = fields.DateTime(format="timestamp")
        result = f.deserialize(0)
        assert isinstance(result, dt.datetime)

    def test_timestamp_ms_format(self):
        f = fields.DateTime(format="timestamp_ms")
        d = dt.datetime(1970, 1, 1, 0, 0, 1)
        result = f._serialize(d, None, None)
        assert result == 1000.0

    def test_custom_strftime_format(self):
        f = fields.DateTime(format="%Y/%m/%d")
        result = f.deserialize("2024/01/15")
        assert result.year == 2024
        assert result.month == 1


# ---------------------------------------------------------------------------
# NaiveDateTime
# ---------------------------------------------------------------------------


class TestNaiveDateTime:
    def test_deserialize_naive_datetime_returns_naive(self):
        f = fields.NaiveDateTime()
        result = f.deserialize("2024-01-15T10:30:00")
        assert result.tzinfo is None

    def test_deserialize_aware_datetime_raises_when_no_timezone(self):
        f = fields.NaiveDateTime()
        with pytest.raises(ValidationError, match="naive"):
            f.deserialize("2024-01-15T10:30:00+00:00")

    def test_deserialize_aware_datetime_converts_when_timezone_provided(self):
        f = fields.NaiveDateTime(timezone=dt.timezone.utc)
        result = f.deserialize("2024-01-15T10:30:00+00:00")
        assert result.tzinfo is None


# ---------------------------------------------------------------------------
# AwareDateTime
# ---------------------------------------------------------------------------


class TestAwareDateTime:
    def test_deserialize_aware_datetime_returns_aware(self):
        f = fields.AwareDateTime()
        result = f.deserialize("2024-01-15T10:30:00+00:00")
        assert result.tzinfo is not None

    def test_deserialize_naive_datetime_raises_when_no_default_timezone(self):
        f = fields.AwareDateTime()
        with pytest.raises(ValidationError, match="aware"):
            f.deserialize("2024-01-15T10:30:00")

    def test_deserialize_naive_datetime_uses_default_timezone(self):
        f = fields.AwareDateTime(default_timezone=dt.timezone.utc)
        result = f.deserialize("2024-01-15T10:30:00")
        assert result.tzinfo == dt.timezone.utc


# ---------------------------------------------------------------------------
# Date
# ---------------------------------------------------------------------------


class TestDate:
    def test_deserialize_iso_date_string(self):
        f = fields.Date()
        result = f.deserialize("2024-01-15")
        assert isinstance(result, dt.date)
        assert result.year == 2024

    def test_deserialize_date_object_returns_same(self):
        f = fields.Date()
        d = dt.date(2024, 1, 15)
        assert f.deserialize(d) == d

    def test_serialize_date_to_iso_string(self):
        f = fields.Date()
        d = dt.date(2024, 1, 15)
        result = f._serialize(d, None, None)
        assert result == "2024-01-15"

    def test_serialize_none_returns_none(self):
        f = fields.Date()
        assert f._serialize(None, None, None) is None

    def test_deserialize_invalid_string_raises(self):
        f = fields.Date()
        with pytest.raises(ValidationError):
            f.deserialize("not-a-date")


# ---------------------------------------------------------------------------
# Time
# ---------------------------------------------------------------------------


class TestTime:
    def test_deserialize_iso_time_string(self):
        f = fields.Time()
        result = f.deserialize("10:30:00")
        assert isinstance(result, dt.time)

    def test_deserialize_time_object_returns_same(self):
        f = fields.Time()
        t = dt.time(10, 30, 0)
        assert f.deserialize(t) == t

    def test_serialize_time_to_iso_string(self):
        f = fields.Time()
        t = dt.time(10, 30, 0)
        result = f._serialize(t, None, None)
        assert result == "10:30:00"

    def test_serialize_none_returns_none(self):
        f = fields.Time()
        assert f._serialize(None, None, None) is None

    def test_deserialize_invalid_string_raises(self):
        f = fields.Time()
        with pytest.raises(ValidationError):
            f.deserialize("invalid-time")


# ---------------------------------------------------------------------------
# TimeDelta
# ---------------------------------------------------------------------------


class TestTimeDelta:
    def test_serialize_timedelta_in_seconds(self):
        f = fields.TimeDelta()
        td = dt.timedelta(seconds=90)
        assert f._serialize(td, None, None) == 90.0

    def test_serialize_timedelta_in_days(self):
        f = fields.TimeDelta(precision="days")
        td = dt.timedelta(days=2)
        assert f._serialize(td, None, None) == 2.0

    def test_serialize_none_returns_none(self):
        f = fields.TimeDelta()
        assert f._serialize(None, None, None) is None

    def test_deserialize_number_to_timedelta(self):
        f = fields.TimeDelta()
        result = f.deserialize(90)
        assert result == dt.timedelta(seconds=90)

    def test_deserialize_timedelta_object(self):
        f = fields.TimeDelta()
        td = dt.timedelta(seconds=60)
        assert f.deserialize(td) == td

    def test_deserialize_invalid_raises(self):
        f = fields.TimeDelta()
        with pytest.raises(ValidationError):
            f.deserialize("not-a-number")

    def test_invalid_precision_raises_value_error(self):
        with pytest.raises(ValueError, match="precision"):
            fields.TimeDelta(precision="invalid_unit")

    def test_precision_weeks(self):
        f = fields.TimeDelta(precision="weeks")
        td = dt.timedelta(weeks=1)
        assert f._serialize(td, None, None) == 1.0

    def test_precision_minutes(self):
        f = fields.TimeDelta(precision="minutes")
        result = f.deserialize(60)
        assert result == dt.timedelta(minutes=60)


# ---------------------------------------------------------------------------
# List
# ---------------------------------------------------------------------------


class TestList:
    def test_serialize_list_of_strings(self):
        f = fields.List(fields.Str())
        result = f._serialize(["a", "b", "c"], None, None)
        assert result == ["a", "b", "c"]

    def test_serialize_none_returns_none(self):
        f = fields.List(fields.Str())
        assert f._serialize(None, None, None) is None

    def test_deserialize_list_of_ints(self):
        f = fields.List(fields.Integer())
        result = f.deserialize([1, 2, 3])
        assert result == [1, 2, 3]

    def test_deserialize_non_list_raises(self):
        f = fields.List(fields.Integer())
        with pytest.raises(ValidationError, match="Not a valid list"):
            f.deserialize("not a list")

    def test_deserialize_collects_individual_errors(self):
        f = fields.List(fields.Integer())
        with pytest.raises(ValidationError) as exc_info:
            f.deserialize([1, "bad", 3, "also_bad"])
        errors = exc_info.value.messages
        assert 1 in errors
        assert 3 in errors

    def test_invalid_inner_type_raises_value_error(self):
        with pytest.raises(ValueError, match="marshmallow.fields.Field"):
            fields.List(str)  # type: ignore

    def test_list_accepts_field_class_instead_of_instance(self):
        f = fields.List(fields.Integer)
        result = f.deserialize([1, 2])
        assert result == [1, 2]


# ---------------------------------------------------------------------------
# Tuple
# ---------------------------------------------------------------------------


class TestTuple:
    def test_deserialize_matching_tuple(self):
        f = fields.Tuple((fields.Str(), fields.Integer()))
        result = f.deserialize(["hello", 42])
        assert result == ("hello", 42)

    def test_deserialize_wrong_length_raises(self):
        f = fields.Tuple((fields.Str(), fields.Integer()))
        with pytest.raises(ValidationError):
            f.deserialize(["hello"])

    def test_deserialize_non_sequence_raises(self):
        f = fields.Tuple((fields.Str(),))
        with pytest.raises(ValidationError, match="Not a valid tuple"):
            f.deserialize("not a tuple")

    def test_serialize_tuple(self):
        f = fields.Tuple((fields.Str(), fields.Integer()))
        result = f._serialize(("hello", 42), None, None)
        assert result == ("hello", 42)

    def test_serialize_none_returns_none(self):
        f = fields.Tuple((fields.Str(),))
        assert f._serialize(None, None, None) is None

    def test_invalid_tuple_fields_type_raises_value_error(self):
        with pytest.raises(ValueError, match="iterable"):
            fields.Tuple("not_iterable")


# ---------------------------------------------------------------------------
# Dict / Mapping
# ---------------------------------------------------------------------------


class TestDict:
    def test_serialize_plain_dict(self):
        f = fields.Dict()
        data = {"a": 1, "b": 2}
        result = f._serialize(data, None, None)
        assert result == {"a": 1, "b": 2}

    def test_serialize_none_returns_none(self):
        f = fields.Dict()
        assert f._serialize(None, None, None) is None

    def test_deserialize_plain_dict(self):
        f = fields.Dict()
        result = f.deserialize({"key": "value"})
        assert result == {"key": "value"}

    def test_deserialize_with_typed_values(self):
        f = fields.Dict(values=fields.Integer())
        result = f.deserialize({"a": "1", "b": "2"})
        assert result == {"a": 1, "b": 2}

    def test_deserialize_with_typed_keys(self):
        # Dict keys are serialized/deserialized by the keys field.
        # Str field accepts only str/bytes; integer key fails validation.
        # Correct usage: pass string keys when keys=Str()
        f = fields.Dict(keys=fields.Str(), values=fields.Integer())
        result = f.deserialize({"one": "10"})
        assert result == {"one": 10}

    def test_deserialize_non_mapping_raises(self):
        f = fields.Dict()
        with pytest.raises(ValidationError, match="Not a valid mapping"):
            f.deserialize([1, 2, 3])

    def test_deserialize_collects_errors_per_key(self):
        f = fields.Dict(values=fields.Integer())
        with pytest.raises(ValidationError) as exc_info:
            f.deserialize({"a": "not_int"})
        assert "a" in exc_info.value.messages


# ---------------------------------------------------------------------------
# Email field
# ---------------------------------------------------------------------------


class TestEmailField:
    def test_valid_email_deserializes(self):
        f = fields.Email()
        assert f.deserialize("user@example.com") == "user@example.com"

    def test_invalid_email_raises(self):
        f = fields.Email()
        with pytest.raises(ValidationError):
            f.deserialize("not-an-email")

    def test_serialize_returns_email(self):
        f = fields.Email()
        assert f._serialize("user@example.com", None, None) == "user@example.com"


# ---------------------------------------------------------------------------
# URL field
# ---------------------------------------------------------------------------


class TestURLField:
    def test_valid_url_deserializes(self):
        f = fields.URL()
        assert f.deserialize("https://example.com") == "https://example.com"

    def test_invalid_url_raises(self):
        f = fields.URL()
        with pytest.raises(ValidationError):
            f.deserialize("not a url")

    def test_serialize_returns_url(self):
        f = fields.URL()
        assert f._serialize("https://example.com", None, None) == "https://example.com"


# ---------------------------------------------------------------------------
# IP fields
# ---------------------------------------------------------------------------


class TestIPField:
    def test_ipv4_deserializes(self):
        f = fields.IPv4()
        result = f.deserialize("192.168.1.1")
        assert isinstance(result, ipaddress.IPv4Address)

    def test_ipv6_deserializes(self):
        f = fields.IPv6()
        result = f.deserialize("::1")
        assert isinstance(result, ipaddress.IPv6Address)

    def test_invalid_ipv4_raises(self):
        f = fields.IPv4()
        with pytest.raises(ValidationError):
            f.deserialize("999.999.999.999")

    def test_ip_field_accepts_both_v4_and_v6(self):
        f = fields.IP()
        r4 = f.deserialize("192.168.1.1")
        r6 = f.deserialize("::1")
        assert isinstance(r4, (ipaddress.IPv4Address, ipaddress.IPv6Address))
        assert isinstance(r6, (ipaddress.IPv4Address, ipaddress.IPv6Address))

    def test_ipv4_interface_deserializes(self):
        f = fields.IPv4Interface()
        result = f.deserialize("192.168.1.0/24")
        assert isinstance(result, ipaddress.IPv4Interface)

    def test_ipv6_interface_deserializes(self):
        f = fields.IPv6Interface()
        result = f.deserialize("::1/128")
        assert isinstance(result, ipaddress.IPv6Interface)


# ---------------------------------------------------------------------------
# Enum field
# ---------------------------------------------------------------------------


class TestEnumField:
    class Color(Enum):
        RED = "red"
        GREEN = "green"
        BLUE = "blue"

    def test_deserialize_by_value_returns_enum(self):
        f = fields.Enum(self.Color, by_value=True)
        result = f.deserialize("red")
        assert result == self.Color.RED

    def test_deserialize_by_name_returns_enum(self):
        f = fields.Enum(self.Color)
        result = f.deserialize("RED")
        assert result == self.Color.RED

    def test_serialize_enum_by_value(self):
        f = fields.Enum(self.Color, by_value=True)
        result = f._serialize(self.Color.GREEN, None, None)
        assert result == "green"

    def test_serialize_enum_by_name(self):
        f = fields.Enum(self.Color)
        result = f._serialize(self.Color.BLUE, None, None)
        assert result == "BLUE"

    def test_serialize_none_returns_none(self):
        f = fields.Enum(self.Color)
        assert f._serialize(None, None, None) is None

    def test_invalid_value_raises(self):
        f = fields.Enum(self.Color, by_value=True)
        with pytest.raises(ValidationError):
            f.deserialize("purple")

    def test_invalid_name_raises(self):
        f = fields.Enum(self.Color)
        with pytest.raises(ValidationError):
            f.deserialize("PURPLE")


# ---------------------------------------------------------------------------
# Nested
# ---------------------------------------------------------------------------


class TestNested:
    def test_serialize_nested_object(self):
        class Inner(Schema):
            name = fields.Str()

        class Outer(Schema):
            child = fields.Nested(Inner)

        schema = Outer()
        data = schema.dump({"child": {"name": "Alice"}})
        assert data == {"child": {"name": "Alice"}}

    def test_deserialize_nested_dict(self):
        class Inner(Schema):
            name = fields.Str()

        class Outer(Schema):
            child = fields.Nested(Inner)

        schema = Outer()
        data = schema.load({"child": {"name": "Bob"}})
        assert data == {"child": {"name": "Bob"}}

    def test_nested_none_serializes_to_none(self):
        class Inner(Schema):
            name = fields.Str()

        f = fields.Nested(Inner)
        result = f._serialize(None, None, None)
        assert result is None

    def test_many_nested_serialization(self):
        class Inner(Schema):
            id = fields.Integer()

        class Outer(Schema):
            items = fields.List(fields.Nested(Inner))

        schema = Outer()
        data = schema.dump({"items": [{"id": 1}, {"id": 2}]})
        assert data == {"items": [{"id": 1}, {"id": 2}]}

    def test_nested_from_dict(self):
        f = fields.Nested({"name": fields.Str()})
        result = f.schema.dump({"name": "test"})
        assert result == {"name": "test"}

    def test_string_passed_as_only_raises_error(self):
        with pytest.raises(Exception):
            fields.Nested(SimpleSchema, only="name")

    def test_string_passed_as_exclude_raises_error(self):
        with pytest.raises(Exception):
            fields.Nested(SimpleSchema, exclude="name")

    def test_nested_with_only(self):
        class Inner(Schema):
            name = fields.Str()
            age = fields.Int()

        f = fields.Nested(Inner, only=("name",))
        result = f.schema.dump({"name": "Alice", "age": 30})
        assert "name" in result
        assert "age" not in result

    def test_nested_with_exclude(self):
        class Inner(Schema):
            name = fields.Str()
            age = fields.Int()

        f = fields.Nested(Inner, exclude=("age",))
        result = f.schema.dump({"name": "Alice", "age": 30})
        assert "name" in result
        assert "age" not in result


# ---------------------------------------------------------------------------
# Pluck
# ---------------------------------------------------------------------------


class TestPluck:
    def test_pluck_serializes_single_field(self):
        class ArtistSchema(Schema):
            id = fields.Int()
            name = fields.Str()

        class AlbumSchema(Schema):
            artist = fields.Pluck(ArtistSchema, "id")

        schema = AlbumSchema()
        data = schema.dump({"artist": {"id": 42, "name": "Artist"}})
        assert data == {"artist": 42}

    def test_pluck_deserializes_to_nested_dict(self):
        class ArtistSchema(Schema):
            id = fields.Int()
            name = fields.Str()

        class AlbumSchema(Schema):
            artist = fields.Pluck(ArtistSchema, "id")

        schema = AlbumSchema()
        data = schema.load({"artist": 42})
        assert data == {"artist": {"id": 42}}


# ---------------------------------------------------------------------------
# Method field
# ---------------------------------------------------------------------------


class TestMethod:
    def test_serialize_calls_method(self):
        class PersonSchema(Schema):
            full_name = fields.Method("get_full_name")

            def get_full_name(self, obj):
                return f"{obj['first']} {obj['last']}"

        schema = PersonSchema()
        result = schema.dump({"first": "John", "last": "Doe"})
        assert result["full_name"] == "John Doe"

    def test_deserialize_calls_method(self):
        class PersonSchema(Schema):
            age = fields.Method(deserialize="parse_age")

            def parse_age(self, value):
                return int(value)

        schema = PersonSchema()
        result = schema.load({"age": "30"})
        assert result["age"] == 30


# ---------------------------------------------------------------------------
# Function field
# ---------------------------------------------------------------------------


class TestFunction:
    def test_serialize_applies_function(self):
        class PersonSchema(Schema):
            name_upper = fields.Function(lambda obj: obj["name"].upper())

        schema = PersonSchema()
        result = schema.dump({"name": "alice"})
        assert result["name_upper"] == "ALICE"

    def test_deserialize_applies_function(self):
        class MySchema(Schema):
            value = fields.Function(
                serialize=None,
                deserialize=lambda v: v * 2,
            )

        schema = MySchema()
        result = schema.load({"value": 5})
        assert result["value"] == 10


# ---------------------------------------------------------------------------
# Constant
# ---------------------------------------------------------------------------


class TestConstant:
    def test_serialize_always_returns_constant(self):
        class MySchema(Schema):
            kind = fields.Constant("user")

        schema = MySchema()
        result = schema.dump({})
        assert result["kind"] == "user"

    def test_deserialize_returns_constant(self):
        class MySchema(Schema):
            kind = fields.Constant("user")

        schema = MySchema()
        result = schema.load({"kind": "anything"})
        assert result["kind"] == "user"

"""Unit tests for marshmallow.exceptions module."""
import pytest

from marshmallow.exceptions import (
    MarshmallowError,
    RegistryError,
    StringNotCollectionError,
    ValidationError,
    _FieldInstanceResolutionError,
)


# ---------------------------------------------------------------------------
# ValidationError
# ---------------------------------------------------------------------------


class TestValidationError:
    """Tests for ValidationError."""

    # --- Construction ---

    def test_message_string_is_wrapped_in_list(self):
        # Arrange & Act
        err = ValidationError("Something went wrong")
        # Assert
        assert err.messages == ["Something went wrong"]

    def test_message_bytes_is_wrapped_in_list(self):
        # Arrange & Act
        err = ValidationError(b"byte error")
        # Assert
        assert err.messages == [b"byte error"]

    def test_message_list_is_stored_directly(self):
        # Arrange
        msgs = ["error one", "error two"]
        # Act
        err = ValidationError(msgs)
        # Assert
        assert err.messages == msgs

    def test_message_dict_is_stored_directly(self):
        # Arrange
        msgs = {"field": ["invalid"]}
        # Act
        err = ValidationError(msgs)
        # Assert
        assert err.messages == msgs

    def test_default_field_name_is_schema(self):
        # Arrange & Act
        err = ValidationError("error")
        # Assert
        from marshmallow.exceptions import SCHEMA
        assert err.field_name == SCHEMA

    def test_custom_field_name(self):
        # Arrange & Act
        err = ValidationError("error", field_name="username")
        # Assert
        assert err.field_name == "username"

    def test_data_attribute_default_is_none(self):
        # Arrange & Act
        err = ValidationError("error")
        # Assert
        assert err.data is None

    def test_data_attribute_can_be_set(self):
        # Arrange
        raw = {"name": "Alice"}
        # Act
        err = ValidationError("error", data=raw)
        # Assert
        assert err.data == raw

    def test_valid_data_attribute_default_is_none(self):
        # Arrange & Act
        err = ValidationError("error")
        # Assert
        assert err.valid_data is None

    def test_valid_data_attribute_can_be_set(self):
        # Arrange
        valid = {"name": "Alice"}
        # Act
        err = ValidationError("error", valid_data=valid)
        # Assert
        assert err.valid_data == valid

    def test_kwargs_are_stored(self):
        # Arrange & Act
        err = ValidationError("error", custom_key="custom_value")
        # Assert
        assert err.kwargs == {"custom_key": "custom_value"}

    def test_is_exception(self):
        # Assert
        with pytest.raises(ValidationError):
            raise ValidationError("test")

    def test_inherits_from_marshmallow_error(self):
        # Assert
        err = ValidationError("test")
        assert isinstance(err, MarshmallowError)

    # --- normalized_messages ---

    def test_normalized_messages_returns_dict_if_messages_is_dict_and_field_is_schema(self):
        # Arrange
        from marshmallow.exceptions import SCHEMA
        msgs = {"name": ["required"]}
        err = ValidationError(msgs, field_name=SCHEMA)
        # Act
        result = err.normalized_messages()
        # Assert
        assert result == msgs

    def test_normalized_messages_wraps_list_in_field_name_dict(self):
        # Arrange
        err = ValidationError(["error"], field_name="email")
        # Act
        result = err.normalized_messages()
        # Assert
        assert result == {"email": ["error"]}

    def test_normalized_messages_wraps_string_message_in_field_name_dict(self):
        # Arrange
        err = ValidationError("bad value", field_name="age")
        # Act
        result = err.normalized_messages()
        # Assert
        assert result == {"age": ["bad value"]}

    def test_normalized_messages_dict_with_non_schema_field_wraps_under_field_name(self):
        # Arrange
        msgs = {"nested": ["error"]}
        err = ValidationError(msgs, field_name="address")
        # Act
        result = err.normalized_messages()
        # Assert
        assert result == {"address": msgs}

    # --- messages_dict property ---

    def test_messages_dict_returns_dict_when_messages_is_dict(self):
        # Arrange
        msgs = {"name": ["required"]}
        err = ValidationError(msgs)
        # Act
        result = err.messages_dict
        # Assert
        assert result == msgs

    def test_messages_dict_raises_type_error_when_messages_is_list(self):
        # Arrange
        err = ValidationError(["error one", "error two"])
        # Act & Assert
        with pytest.raises(TypeError, match="cannot access 'messages_dict'"):
            _ = err.messages_dict

    def test_messages_dict_raises_type_error_when_messages_is_wrapped_string(self):
        # Arrange
        err = ValidationError("error")
        # Act & Assert
        with pytest.raises(TypeError):
            _ = err.messages_dict


# ---------------------------------------------------------------------------
# Other exception classes
# ---------------------------------------------------------------------------


class TestRegistryError:
    def test_is_name_error(self):
        err = RegistryError("schema not found")
        assert isinstance(err, NameError)

    def test_can_be_raised(self):
        with pytest.raises(RegistryError):
            raise RegistryError("unknown schema")


class TestStringNotCollectionError:
    def test_is_marshmallow_error_and_type_error(self):
        err = StringNotCollectionError("not a list")
        assert isinstance(err, MarshmallowError)
        assert isinstance(err, TypeError)

    def test_can_be_raised(self):
        with pytest.raises(StringNotCollectionError):
            raise StringNotCollectionError("msg")


class TestFieldInstanceResolutionError:
    def test_is_marshmallow_error_and_type_error(self):
        err = _FieldInstanceResolutionError("bad field")
        assert isinstance(err, MarshmallowError)
        assert isinstance(err, TypeError)

    def test_can_be_raised(self):
        with pytest.raises(_FieldInstanceResolutionError):
            raise _FieldInstanceResolutionError()


class TestMarshmallowError:
    def test_is_base_exception(self):
        err = MarshmallowError("base error")
        assert isinstance(err, Exception)

    def test_message_accessible(self):
        err = MarshmallowError("something failed")
        assert str(err) == "something failed"

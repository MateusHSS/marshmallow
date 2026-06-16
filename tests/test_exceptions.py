import pytest

from marshmallow import ValidationError
from marshmallow.exceptions import SCHEMA


def test_validation_error_normalizes_string_messages_under_schema_key():
    # Arrange
    error = ValidationError("Invalid payload.")

    # Act
    result = error.normalized_messages()

    # Assert
    assert error.messages == ["Invalid payload."]
    assert result == {SCHEMA: ["Invalid payload."]}


def test_validation_error_normalizes_field_specific_dict_messages_without_wrapping():
    # Arrange
    error = ValidationError({"email": ["Invalid."]})

    # Act
    result = error.normalized_messages()

    # Assert
    assert result == {"email": ["Invalid."]}
    assert error.messages_dict == {"email": ["Invalid."]}


def test_messages_dict_raises_type_error_for_non_dict_messages():
    # Arrange
    error = ValidationError(["Invalid."])

    # Act / Assert
    with pytest.raises(TypeError, match="messages_dict"):
        _ = error.messages_dict

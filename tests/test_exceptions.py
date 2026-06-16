import pytest

from marshmallow.exceptions import (
    MarshmallowError,
    ValidationError,
    RegistryError,
    StringNotCollectionError,
    _FieldInstanceResolutionError,
    SCHEMA,
)

def test_validation_error_init_string():
    err = ValidationError("Something went wrong", field_name="my_field")
    assert err.messages == ["Something went wrong"]
    assert err.field_name == "my_field"
    assert err.data is None
    assert err.valid_data is None
    assert err.kwargs == {}

def test_validation_error_init_bytes():
    err = ValidationError(b"Byte error")
    assert err.messages == [b"Byte error"]
    assert err.field_name == SCHEMA

def test_validation_error_init_list():
    err = ValidationError(["Error 1", "Error 2"])
    assert err.messages == ["Error 1", "Error 2"]

def test_validation_error_init_dict():
    err = ValidationError({"field": ["error"]})
    assert err.messages == {"field": ["error"]}

def test_validation_error_normalized_messages_schema_dict():
    err = ValidationError({"subfield": ["error"]})
    assert err.normalized_messages() == {"subfield": ["error"]}

def test_validation_error_normalized_messages_field():
    err = ValidationError(["error"], field_name="my_field")
    assert err.normalized_messages() == {"my_field": ["error"]}

def test_validation_error_messages_dict_success():
    err = ValidationError({"field": ["error"]})
    assert err.messages_dict == {"field": ["error"]}

def test_validation_error_messages_dict_fail():
    err = ValidationError("error")
    with pytest.raises(TypeError) as excinfo:
        _ = err.messages_dict
    assert "cannot access 'messages_dict' when 'messages' is of type list" in str(excinfo.value)

def test_registry_error():
    err = RegistryError("Registry issue")
    assert isinstance(err, NameError)

def test_string_not_collection_error():
    err = StringNotCollectionError("String not collection")
    assert isinstance(err, MarshmallowError)
    assert isinstance(err, TypeError)

def test_field_instance_resolution_error():
    err = _FieldInstanceResolutionError("Cannot resolve field")
    assert isinstance(err, MarshmallowError)
    assert isinstance(err, TypeError)

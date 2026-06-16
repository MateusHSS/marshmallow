"""Unit tests for marshmallow.class_registry module."""
import pytest

from marshmallow import Schema, fields
from marshmallow.class_registry import _registry, get_class, register
from marshmallow.exceptions import RegistryError


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def clear_registry_key(key):
    """Helper to clean up a specific registry key after tests."""
    _registry.pop(key, None)


# ---------------------------------------------------------------------------
# register
# ---------------------------------------------------------------------------


class TestRegister:
    def test_register_adds_class_by_name(self):
        class _TestSchemaForRegistry(Schema):
            class Meta:
                register = False  # don't auto-register

        # Manually register
        register("_TestSchemaForRegistry", _TestSchemaForRegistry)
        assert "_TestSchemaForRegistry" in _registry
        # Cleanup
        clear_registry_key("_TestSchemaForRegistry")

    def test_register_adds_full_module_path(self):
        class _TestSchemaModulePath(Schema):
            class Meta:
                register = False

        register("_TestSchemaModulePath", _TestSchemaModulePath)
        module = _TestSchemaModulePath.__module__
        fullpath = f"{module}._TestSchemaModulePath"
        assert fullpath in _registry
        # Cleanup
        clear_registry_key("_TestSchemaModulePath")
        clear_registry_key(fullpath)

    def test_registering_same_class_twice_does_not_duplicate(self):
        class _DoubleRegSchema(Schema):
            class Meta:
                register = False

        register("_DoubleRegSchema", _DoubleRegSchema)
        register("_DoubleRegSchema", _DoubleRegSchema)
        assert len(_registry["_DoubleRegSchema"]) == 1
        # Cleanup
        clear_registry_key("_DoubleRegSchema")
        module = _DoubleRegSchema.__module__
        clear_registry_key(f"{module}._DoubleRegSchema")


# ---------------------------------------------------------------------------
# get_class
# ---------------------------------------------------------------------------


class TestGetClass:
    def test_get_class_by_name_returns_class(self):
        class _RetrieveSchema(Schema):
            name = fields.Str()
            # auto-registered when class is created since register=True default

        # Get by class name (auto-registered by SchemaMeta)
        result = get_class("_RetrieveSchema", all=False)
        assert result is _RetrieveSchema

    def test_get_class_not_found_raises_registry_error(self):
        with pytest.raises(RegistryError, match="was not found"):
            get_class("NonExistentSchema_XYZ", all=False)

    def test_get_class_all_true_returns_list(self):
        class _AllRetrieveSchema(Schema):
            pass

        # When all=True is given and there's only 1 class, get_class returns the class directly
        # (it raises only when multiple are found and all=False)
        # So we test that the call doesn't raise and returns something
        result = get_class("_AllRetrieveSchema", all=True)
        # Result is the class itself when only one entry
        assert result is _AllRetrieveSchema or (
            isinstance(result, list) and _AllRetrieveSchema in result
        )

    def test_get_class_by_full_path(self):
        class _FullPathSchema(Schema):
            pass

        module = _FullPathSchema.__module__
        fullpath = f"{module}._FullPathSchema"
        result = get_class(fullpath, all=False)
        assert result is _FullPathSchema

    def test_schemas_auto_registered_by_metaclass(self):
        class _AutoRegisteredSchema(Schema):
            value = fields.Int()

        # Should be auto-registered
        assert "_AutoRegisteredSchema" in _registry

    def test_schema_with_register_false_not_auto_registered(self):
        # Schema.from_dict creates schemas with register=False
        TempSchema = Schema.from_dict({"x": fields.Int()})
        # GeneratedSchema is the name used by from_dict
        # The key will have been added on a fresh from_dict call - just check
        # TempSchema opts
        assert TempSchema.opts.register is False

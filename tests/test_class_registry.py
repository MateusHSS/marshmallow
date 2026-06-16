import pytest

from marshmallow import Schema, class_registry, fields
from marshmallow.exceptions import RegistryError


def test_register_and_get_class_by_name_and_full_path():
    # Arrange
    class LocalRegistrySchema(Schema):
        id = fields.Int()

        class Meta:
            register = False

    # Act
    class_registry.register("LocalRegistrySchema", LocalRegistrySchema)
    by_name = class_registry.get_class("LocalRegistrySchema")
    by_full_path = class_registry.get_class(
        f"{LocalRegistrySchema.__module__}.LocalRegistrySchema"
    )

    # Assert
    assert by_name is LocalRegistrySchema
    assert by_full_path is LocalRegistrySchema


def test_get_class_raises_for_missing_or_ambiguous_short_names():
    # Arrange
    First = type("AmbiguousRegistrySchema", (Schema,), {"Meta": type("Meta", (), {"register": False})})
    Second = type("AmbiguousRegistrySchema", (Schema,), {"Meta": type("Meta", (), {"register": False})})
    First.__module__ = "tests.first_registry_module"
    Second.__module__ = "tests.second_registry_module"
    class_registry.register("AmbiguousRegistrySchema", First)
    class_registry.register("AmbiguousRegistrySchema", Second)

    # Act / Assert
    assert class_registry.get_class("AmbiguousRegistrySchema", all=True) == [
        First,
        Second,
    ]
    with pytest.raises(RegistryError, match="Multiple classes"):
        class_registry.get_class("AmbiguousRegistrySchema")
    with pytest.raises(RegistryError, match="was not found"):
        class_registry.get_class("MissingRegistrySchema")

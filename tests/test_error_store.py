from marshmallow.error_store import ErrorStore, copy_containers, merge_errors
from marshmallow.exceptions import SCHEMA


def test_copy_containers_deep_copies_lists_and_dicts():
    # Arrange
    original = {"field": ["first", {"nested": ["second"]}]}

    # Act
    copied = copy_containers(original)
    copied["field"][1]["nested"].append("third")

    # Assert
    assert original == {"field": ["first", {"nested": ["second"]}]}
    assert copied == {"field": ["first", {"nested": ["second", "third"]}]}


def test_merge_errors_combines_field_schema_and_scalar_messages():
    # Arrange
    first = {"name": ["Missing data."]}
    second = {"name": ["Not a valid string."], "age": ["Too low."]}

    # Act
    result = merge_errors(first, second)

    # Assert
    assert result == {
        "name": ["Missing data.", "Not a valid string."],
        "age": ["Too low."],
    }
    assert merge_errors(["schema"], {"field": ["bad"]}) == {
        "field": ["bad"],
        SCHEMA: ["schema"],
    }
    assert merge_errors("first", "second") == ["first", "second"]


def test_error_store_wraps_field_and_index_errors():
    # Arrange
    store = ErrorStore()

    # Act
    store.store_error(["Missing data."], field_name="name", index=2)
    store.store_error({"age": ["Too low."]})

    # Assert
    assert store.errors == {
        2: {"name": ["Missing data."]},
        "age": ["Too low."],
    }

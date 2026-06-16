import re
from types import SimpleNamespace

import pytest

from marshmallow import ValidationError, validate


def test_and_validator_returns_value_when_all_validators_pass():
    # Arrange
    validator = validate.And(validate.Range(min=1), validate.OneOf([1, 2, 3]))

    # Act
    result = validator(2)

    # Assert
    assert result == 2


def test_and_validator_combines_messages_from_all_failing_validators():
    # Arrange
    validator = validate.And(validate.Range(min=1), validate.OneOf([1, 2, 3]))

    # Act
    with pytest.raises(ValidationError) as exc_info:
        validator(0)

    # Assert
    assert exc_info.value.messages == [
        "Must be greater than or equal to 1.",
        "Must be one of: 1, 2, 3.",
    ]


@pytest.mark.parametrize(
    ("validator", "value"),
    [
        (validate.URL(), "https://example.com/docs?q=1"),
        (validate.URL(relative=True, absolute=False), "/docs/index.html"),
        (validate.URL(schemes={"file"}), "file:///tmp/data.json"),
        (validate.Email(), "user.name+tag@example.com"),
        (validate.Email(), "root@localhost"),
    ],
)
def test_network_validators_accept_valid_values(validator, value):
    # Arrange / Act
    result = validator(value)

    # Assert
    assert result == value


@pytest.mark.parametrize(
    ("validator", "value"),
    [
        (validate.URL(), "mailto:user@example.com"),
        (validate.URL(relative=False, absolute=True), "/relative/path"),
        (validate.Email(error="bad {input}"), "not-an-email"),
        (validate.Email(), "bad@invalid_domain"),
    ],
)
def test_network_validators_raise_validation_error_for_invalid_values(
    validator, value
):
    # Arrange / Act
    with pytest.raises(ValidationError) as exc_info:
        validator(value)

    # Assert
    assert exc_info.value.messages


def test_url_validator_rejects_conflicting_relative_and_absolute_options():
    # Arrange / Act / Assert
    with pytest.raises(ValueError, match="both relative and absolute"):
        validate.URL(relative=False, absolute=False)


@pytest.mark.parametrize(
    ("validator", "valid_value", "invalid_value"),
    [
        (validate.Range(min=1, max=3), 2, 4),
        (validate.Range(min=1, min_inclusive=False), 2, 1),
        (validate.Range(max=3, max_inclusive=False), 2, 3),
        (validate.Length(min=2, max=4), "abc", "a"),
        (validate.Length(equal=3), "abc", "abcd"),
        (validate.Equal("ready"), "ready", "done"),
        (validate.Regexp(r"^[A-Z]{3}$"), "ABC", "abc"),
        (validate.Predicate("islower"), "prefix", "UPPER"),
        (validate.NoneOf(["root", "admin"]), "user", "root"),
        (validate.OneOf(["draft", "published"]), "draft", "deleted"),
        (validate.ContainsOnly(["red", "blue"]), ["red", "blue"], ["red", "green"]),
        (validate.ContainsNoneOf(["blocked"]), ["open"], ["open", "blocked"]),
    ],
)
def test_common_validators_accept_valid_values_and_reject_invalid_values(
    validator, valid_value, invalid_value
):
    # Arrange / Act
    result = validator(valid_value)

    # Assert
    assert result == valid_value

    # Act
    with pytest.raises(ValidationError):
        validator(invalid_value)


def test_length_rejects_equal_combined_with_min_or_max():
    # Arrange / Act / Assert
    with pytest.raises(ValueError, match="equal"):
        validate.Length(min=1, equal=2)


def test_one_of_options_pairs_values_with_labels_and_pads_missing_labels():
    # Arrange
    validator = validate.OneOf(
        choices=[SimpleNamespace(id=1), SimpleNamespace(id=2), SimpleNamespace(id=3)],
        labels=["one", "two"],
    )

    # Act
    result = list(validator.options("id"))

    # Assert
    assert result == [(1, "one"), (2, "two"), (3, "")]


def test_regexp_accepts_compiled_patterns_and_bytes_values():
    # Arrange
    validator = validate.Regexp(re.compile(rb"^\d+$"))

    # Act
    result = validator(b"123")

    # Assert
    assert result == b"123"


def test_validator_repr_includes_configured_arguments_and_error():
    # Arrange
    validator = validate.Range(min=1, max=5, error="bad")

    # Act
    result = repr(validator)

    # Assert
    assert "Range" in result
    assert "min=1" in result
    assert "max=5" in result
    assert "error='bad'" in result

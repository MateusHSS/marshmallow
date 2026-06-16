"""Unit tests for marshmallow.validate module.

Covers all validator classes: Validator, And, URL, Email, Range, Length,
Equal, Regexp, Predicate, NoneOf, OneOf, ContainsOnly, ContainsNoneOf.
"""
import re

import pytest

from marshmallow.exceptions import ValidationError
from marshmallow.validate import (
    And,
    ContainsNoneOf,
    ContainsOnly,
    Email,
    Equal,
    Length,
    NoneOf,
    OneOf,
    Predicate,
    Range,
    Regexp,
    URL,
    Validator,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def range_0_to_10():
    return Range(min=0, max=10)


@pytest.fixture
def length_2_to_5():
    return Length(min=2, max=5)


@pytest.fixture
def one_of_abc():
    return OneOf(["a", "b", "c"])


# ---------------------------------------------------------------------------
# Validator (abstract base)
# ---------------------------------------------------------------------------


class TestValidatorBase:
    def test_repr_with_error_set(self):
        # Arrange: use a concrete subclass for repr test
        v = Equal(5, error="custom error")
        # Act
        result = repr(v)
        # Assert – must contain class name and error
        assert "Equal" in result
        assert "custom error" in result

    def test_repr_with_no_error(self):
        v = Equal(5)
        result = repr(v)
        # error defaults to the class default message, not None
        assert "error=" in result


# ---------------------------------------------------------------------------
# And
# ---------------------------------------------------------------------------


class TestAnd:
    def test_passes_when_all_validators_pass(self):
        # Arrange
        def must_be_even(v):
            if v % 2 != 0:
                raise ValidationError("Not even")

        v = And(Range(min=0, max=100), must_be_even)
        # Act & Assert – no exception raised
        assert v(4) == 4

    def test_collects_errors_from_all_failing_validators(self):
        # Arrange
        def always_fail(v):
            raise ValidationError("validator1 failed")

        def also_fail(v):
            raise ValidationError("validator2 failed")

        v = And(always_fail, also_fail)
        # Act
        with pytest.raises(ValidationError) as exc_info:
            v(1)
        # Assert
        assert "validator1 failed" in exc_info.value.messages
        assert "validator2 failed" in exc_info.value.messages

    def test_raises_validation_error_if_single_validator_fails(self):
        v = And(Range(min=5))
        with pytest.raises(ValidationError):
            v(3)

    def test_returns_value_when_all_pass(self):
        v = And(Range(min=0), Range(max=100))
        assert v(50) == 50

    def test_repr_contains_validators(self):
        v = And(Range(min=0))
        result = repr(v)
        assert "validators=" in result

    def test_combines_dict_errors(self):
        # Arrange
        def dict_error(v):
            raise ValidationError({"nested": ["bad"]})

        v = And(dict_error)
        with pytest.raises(ValidationError) as exc_info:
            v(1)
        assert {"nested": ["bad"]} in exc_info.value.messages


# ---------------------------------------------------------------------------
# URL
# ---------------------------------------------------------------------------


class TestURL:
    # --- Happy path ---

    def test_valid_http_url(self):
        v = URL()
        result = v("http://www.example.com")
        assert result == "http://www.example.com"

    def test_valid_https_url(self):
        v = URL()
        assert v("https://example.com/path?q=1") == "https://example.com/path?q=1"

    def test_valid_ftp_url(self):
        v = URL()
        assert v("ftp://files.example.com") == "ftp://files.example.com"

    def test_valid_ftps_url(self):
        v = URL()
        assert v("ftps://secure.ftp.example.com") == "ftps://secure.ftp.example.com"

    def test_url_with_port(self):
        v = URL()
        assert v("http://example.com:8080/path") == "http://example.com:8080/path"

    def test_url_with_ipv4(self):
        v = URL()
        assert v("http://192.168.1.1/path") == "http://192.168.1.1/path"

    def test_url_with_localhost(self):
        v = URL(require_tld=False)
        assert v("http://localhost/api") == "http://localhost/api"

    # --- Edge cases ---

    def test_empty_string_raises_validation_error(self):
        v = URL()
        with pytest.raises(ValidationError):
            v("")

    def test_invalid_scheme_raises_validation_error(self):
        v = URL()
        with pytest.raises(ValidationError):
            v("javascript://evil.com")

    def test_no_tld_raises_validation_error_when_tld_required(self):
        v = URL()
        with pytest.raises(ValidationError):
            v("http://localserver/path")

    def test_no_tld_passes_when_tld_not_required(self):
        v = URL(require_tld=False)
        result = v("http://localserver/path")
        assert result == "http://localserver/path"

    def test_relative_url_rejected_by_default(self):
        v = URL()
        with pytest.raises(ValidationError):
            v("/relative/path")

    def test_relative_url_passes_when_relative_allowed(self):
        v = URL(relative=True)
        assert v("/relative/path") == "/relative/path"

    def test_custom_schemes(self):
        v = URL(schemes={"ws", "wss"})
        assert v("ws://example.com") == "ws://example.com"

    def test_invalid_with_custom_schemes_disallows_http(self):
        v = URL(schemes={"ws"})
        with pytest.raises(ValidationError):
            v("http://example.com")

    def test_both_relative_and_absolute_false_raises_value_error(self):
        with pytest.raises(ValueError):
            URL(relative=False, absolute=False)

    def test_repr_contains_relative_and_absolute(self):
        v = URL()
        assert "relative=" in repr(v)
        assert "absolute=" in repr(v)

    def test_custom_error_message(self):
        v = URL(error="Bad URL: {input}")
        with pytest.raises(ValidationError) as exc_info:
            v("")
        assert "Bad URL:" in exc_info.value.messages[0]

    def test_url_with_userinfo(self):
        v = URL()
        assert v("ftp://user:pass@ftp.example.com") is not None

    def test_file_url_without_host(self):
        v = URL(schemes={"file"})
        # file:///path/to/file – no hostname, should be accepted
        assert v("file:///path/to/file") == "file:///path/to/file"


# ---------------------------------------------------------------------------
# Email
# ---------------------------------------------------------------------------


class TestEmail:
    # --- Happy path ---

    def test_valid_email(self):
        v = Email()
        assert v("user@example.com") == "user@example.com"

    def test_valid_email_with_dots_in_user(self):
        v = Email()
        assert v("first.last@example.com") == "first.last@example.com"

    def test_valid_email_with_plus(self):
        v = Email()
        assert v("user+tag@example.com") == "user+tag@example.com"

    def test_valid_email_localhost_domain(self):
        v = Email()
        assert v("user@localhost") == "user@localhost"

    def test_valid_email_with_subdomain(self):
        v = Email()
        assert v("user@mail.example.org") == "user@mail.example.org"

    def test_valid_email_with_ip_domain(self):
        v = Email()
        assert v("user@[127.0.0.1]") == "user@[127.0.0.1]"

    # --- Edge cases ---

    def test_empty_string_raises_validation_error(self):
        v = Email()
        with pytest.raises(ValidationError):
            v("")

    def test_missing_at_sign_raises_validation_error(self):
        v = Email()
        with pytest.raises(ValidationError):
            v("invalidemail.com")

    def test_missing_domain_raises_validation_error(self):
        v = Email()
        with pytest.raises(ValidationError):
            v("user@")

    def test_invalid_domain_raises_validation_error(self):
        v = Email()
        with pytest.raises(ValidationError):
            v("user@invalid_domain")

    def test_custom_error_message(self):
        v = Email(error="Not valid: {input}")
        with pytest.raises(ValidationError) as exc_info:
            v("bademail")
        assert "Not valid:" in exc_info.value.messages[0]


# ---------------------------------------------------------------------------
# Range
# ---------------------------------------------------------------------------


class TestRange:
    # --- Happy path ---

    def test_value_within_range_passes(self, range_0_to_10):
        assert range_0_to_10(5) == 5

    def test_value_at_min_passes(self, range_0_to_10):
        assert range_0_to_10(0) == 0

    def test_value_at_max_passes(self, range_0_to_10):
        assert range_0_to_10(10) == 10

    # --- Edge cases ---

    def test_value_below_min_raises(self, range_0_to_10):
        with pytest.raises(ValidationError):
            range_0_to_10(-1)

    def test_value_above_max_raises(self, range_0_to_10):
        with pytest.raises(ValidationError):
            range_0_to_10(11)

    def test_no_min_no_max_always_passes(self):
        v = Range()
        assert v(9999) == 9999

    def test_only_min_boundary(self):
        v = Range(min=5)
        assert v(5) == 5

    def test_below_only_min_raises(self):
        v = Range(min=5)
        with pytest.raises(ValidationError):
            v(4)

    def test_only_max_boundary(self):
        v = Range(max=10)
        assert v(10) == 10

    def test_above_only_max_raises(self):
        v = Range(max=10)
        with pytest.raises(ValidationError):
            v(11)

    def test_exclusive_min_at_boundary_raises(self):
        v = Range(min=5, min_inclusive=False)
        with pytest.raises(ValidationError):
            v(5)

    def test_exclusive_min_above_boundary_passes(self):
        v = Range(min=5, min_inclusive=False)
        assert v(6) == 6

    def test_exclusive_max_at_boundary_raises(self):
        v = Range(max=10, max_inclusive=False)
        with pytest.raises(ValidationError):
            v(10)

    def test_exclusive_max_below_boundary_passes(self):
        v = Range(max=10, max_inclusive=False)
        assert v(9) == 9

    def test_custom_error_message(self):
        v = Range(min=0, max=10, error="Out of range: {input}")
        with pytest.raises(ValidationError) as exc_info:
            v(-1)
        assert "Out of range:" in exc_info.value.messages[0]

    def test_repr_contains_min_max(self):
        v = Range(min=0, max=10)
        r = repr(v)
        assert "min=0" in r
        assert "max=10" in r

    def test_error_message_uses_message_min_when_only_min_set(self):
        v = Range(min=5)
        with pytest.raises(ValidationError) as exc_info:
            v(1)
        assert "greater than or equal to 5" in exc_info.value.messages[0]

    def test_error_message_uses_message_max_when_only_max_set(self):
        v = Range(max=10)
        with pytest.raises(ValidationError) as exc_info:
            v(100)
        assert "less than or equal to 10" in exc_info.value.messages[0]

    def test_error_message_uses_message_all_when_both_set(self):
        v = Range(min=0, max=10)
        with pytest.raises(ValidationError) as exc_info:
            v(-1)
        msg = exc_info.value.messages[0]
        assert "0" in msg and "10" in msg

    def test_works_with_floats(self):
        v = Range(min=0.0, max=1.0)
        assert v(0.5) == 0.5

    def test_works_with_dates(self):
        import datetime as dt
        v = Range(min=dt.date(2020, 1, 1), max=dt.date(2025, 12, 31))
        assert v(dt.date(2023, 6, 15)) == dt.date(2023, 6, 15)


# ---------------------------------------------------------------------------
# Length
# ---------------------------------------------------------------------------


class TestLength:
    # --- Happy path ---

    def test_string_within_range_passes(self, length_2_to_5):
        assert length_2_to_5("abc") == "abc"

    def test_string_at_min_passes(self, length_2_to_5):
        assert length_2_to_5("ab") == "ab"

    def test_string_at_max_passes(self, length_2_to_5):
        assert length_2_to_5("abcde") == "abcde"

    def test_list_within_range_passes(self, length_2_to_5):
        assert length_2_to_5([1, 2, 3]) == [1, 2, 3]

    # --- Edge cases ---

    def test_string_too_short_raises(self, length_2_to_5):
        # When both min and max are set, the 'all' message is used
        with pytest.raises(ValidationError, match="Length must be between"):
            length_2_to_5("a")

    def test_string_too_long_raises(self, length_2_to_5):
        # When both min and max are set, the 'all' message is used
        with pytest.raises(ValidationError, match="Length must be between"):
            length_2_to_5("abcdef")

    def test_equal_length_passes(self):
        v = Length(equal=3)
        assert v("abc") == "abc"

    def test_equal_length_fails_when_different(self):
        v = Length(equal=3)
        with pytest.raises(ValidationError, match="Length must be 3"):
            v("ab")

    def test_equal_with_min_raises_value_error(self):
        with pytest.raises(ValueError):
            Length(equal=3, min=1)

    def test_equal_with_max_raises_value_error(self):
        with pytest.raises(ValueError):
            Length(equal=3, max=5)

    def test_only_min_short_string_raises(self):
        v = Length(min=3)
        with pytest.raises(ValidationError):
            v("ab")

    def test_only_max_long_string_raises(self):
        v = Length(max=3)
        with pytest.raises(ValidationError):
            v("abcd")

    def test_no_min_no_max_always_passes(self):
        v = Length()
        assert v("any length string") == "any length string"

    def test_custom_error_message(self):
        v = Length(min=3, error="Too short: {input}")
        with pytest.raises(ValidationError) as exc_info:
            v("ab")
        assert "Too short:" in exc_info.value.messages[0]

    def test_repr_contains_min_max_equal(self):
        v = Length(min=2, max=5, equal=None)
        r = repr(v)
        assert "min=2" in r
        assert "max=5" in r

    def test_both_min_and_max_error_message(self):
        v = Length(min=2, max=5)
        with pytest.raises(ValidationError, match="Length must be between"):
            v("a")


# ---------------------------------------------------------------------------
# Equal
# ---------------------------------------------------------------------------


class TestEqual:
    def test_equal_value_passes(self):
        v = Equal(42)
        assert v(42) == 42

    def test_equal_string_passes(self):
        v = Equal("hello")
        assert v("hello") == "hello"

    def test_unequal_value_raises(self):
        v = Equal(42)
        with pytest.raises(ValidationError, match="Must be equal to 42"):
            v(43)

    def test_none_comparable(self):
        v = Equal(None)
        assert v(None) is None

    def test_custom_error_message(self):
        v = Equal(5, error="Must be {other}, got {input}")
        with pytest.raises(ValidationError) as exc_info:
            v(7)
        assert "Must be 5, got 7" in exc_info.value.messages[0]

    def test_repr_contains_comparable(self):
        v = Equal(42)
        assert "comparable=42" in repr(v)


# ---------------------------------------------------------------------------
# Regexp
# ---------------------------------------------------------------------------


class TestRegexp:
    def test_matching_string_passes(self):
        v = Regexp(r"^\d{3}-\d{4}$")
        assert v("123-4567") == "123-4567"

    def test_non_matching_string_raises(self):
        v = Regexp(r"^\d+$")
        with pytest.raises(ValidationError, match="String does not match"):
            v("abc")

    def test_accepts_precompiled_pattern(self):
        pattern = re.compile(r"^[a-z]+$")
        v = Regexp(pattern)
        assert v("hello") == "hello"

    def test_accepts_flags(self):
        v = Regexp(r"^[a-z]+$", flags=re.IGNORECASE)
        assert v("HELLO") == "HELLO"

    def test_bytes_pattern(self):
        v = Regexp(rb"^\d+$")
        assert v(b"123") == b"123"

    def test_custom_error_message(self):
        v = Regexp(r"^\d+$", error="Must be digits, got {input}")
        with pytest.raises(ValidationError) as exc_info:
            v("abc")
        assert "Must be digits, got abc" in exc_info.value.messages[0]

    def test_repr_contains_regex(self):
        v = Regexp(r"^\d+$")
        assert "regex=" in repr(v)


# ---------------------------------------------------------------------------
# Predicate
# ---------------------------------------------------------------------------


class TestPredicate:
    def test_truthy_method_passes(self):
        v = Predicate("isnumeric")
        assert v("123") == "123"

    def test_falsy_method_raises(self):
        v = Predicate("isnumeric")
        with pytest.raises(ValidationError, match="Invalid input"):
            v("abc")

    def test_method_with_kwargs(self):
        # Use a custom class whose method accepts keyword arguments
        class Obj:
            def check(self, *, expected=None):
                return self.value == expected

            def __init__(self, value):
                self.value = value

        v = Predicate("check", expected=42)
        obj = Obj(42)
        assert v(obj) is obj

    def test_method_with_kwargs_fails(self):
        class Obj:
            def check(self, *, expected=None):
                return self.value == expected

            def __init__(self, value):
                self.value = value

        v = Predicate("check", expected=99)
        obj = Obj(42)
        with pytest.raises(ValidationError):
            v(obj)

    def test_custom_error_message(self):
        v = Predicate("isnumeric", error="Value {input} must be numeric")
        with pytest.raises(ValidationError) as exc_info:
            v("abc")
        assert "must be numeric" in exc_info.value.messages[0]

    def test_repr_contains_method(self):
        v = Predicate("isnumeric")
        assert "method=" in repr(v)


# ---------------------------------------------------------------------------
# NoneOf
# ---------------------------------------------------------------------------


class TestNoneOf:
    def test_value_not_in_iterable_passes(self):
        v = NoneOf([1, 2, 3])
        assert v(4) == 4

    def test_value_in_iterable_raises(self):
        v = NoneOf([1, 2, 3])
        with pytest.raises(ValidationError, match="Invalid input"):
            v(1)

    def test_empty_iterable_always_passes(self):
        v = NoneOf([])
        assert v("anything") == "anything"

    def test_custom_error_message(self):
        v = NoneOf([1, 2], error="Value {input} is banned. Banned: {values}")
        with pytest.raises(ValidationError) as exc_info:
            v(1)
        assert "is banned" in exc_info.value.messages[0]

    def test_unhashable_type_in_iterable_is_handled(self):
        # TypeError from 'in' check should be silently caught
        v = NoneOf([[1, 2]])
        # list is not hashable, but 'in' for a list of lists should work
        assert v([3, 4]) == [3, 4]

    def test_repr_contains_iterable(self):
        v = NoneOf([1, 2])
        assert "iterable=" in repr(v)


# ---------------------------------------------------------------------------
# OneOf
# ---------------------------------------------------------------------------


class TestOneOf:
    # --- Happy path ---

    def test_value_in_choices_passes(self, one_of_abc):
        assert one_of_abc("a") == "a"

    def test_last_choice_passes(self, one_of_abc):
        assert one_of_abc("c") == "c"

    # --- Edge cases ---

    def test_value_not_in_choices_raises(self, one_of_abc):
        with pytest.raises(ValidationError, match="Must be one of"):
            one_of_abc("d")

    def test_custom_error_message(self):
        v = OneOf(["x", "y"], error="Choose from {choices}")
        with pytest.raises(ValidationError) as exc_info:
            v("z")
        assert "Choose from" in exc_info.value.messages[0]

    def test_labels_are_stored(self):
        v = OneOf(["a", "b"], labels=["Label A", "Label B"])
        assert v.labels_text == "Label A, Label B"

    def test_options_returns_iterable_of_value_label_pairs(self):
        v = OneOf(["a", "b"], labels=["Label A", "Label B"])
        pairs = list(v.options())
        assert ("a", "Label A") in pairs
        assert ("b", "Label B") in pairs

    def test_options_pads_labels_if_fewer_than_choices(self):
        v = OneOf(["a", "b", "c"], labels=["Label A"])
        pairs = list(v.options())
        assert len(pairs) == 3
        # last two should have empty label
        assert pairs[1][1] == ""
        assert pairs[2][1] == ""

    def test_options_with_attrgetter_string(self):
        class Item:
            def __init__(self, val):
                self.val = val

        v = OneOf([Item("a"), Item("b")], labels=["A", "B"])
        pairs = list(v.options(valuegetter="val"))
        assert pairs[0][0] == "a"

    def test_unhashable_raises_validation_error(self):
        v = OneOf(["a", "b"])
        with pytest.raises(ValidationError):
            v(["unhashable list"])

    def test_repr_contains_choices_and_labels(self):
        v = OneOf(["a", "b"], labels=["A", "B"])
        r = repr(v)
        assert "choices=" in r
        assert "labels=" in r


# ---------------------------------------------------------------------------
# ContainsOnly
# ---------------------------------------------------------------------------


class TestContainsOnly:
    def test_all_elements_in_choices_passes(self):
        v = ContainsOnly(["a", "b", "c"])
        assert v(["a", "b"]) == ["a", "b"]

    def test_empty_sequence_passes(self):
        v = ContainsOnly(["a", "b"])
        assert v([]) == []

    def test_duplicate_elements_valid(self):
        v = ContainsOnly(["a", "b"])
        assert v(["a", "a", "b"]) == ["a", "a", "b"]

    def test_element_not_in_choices_raises(self):
        v = ContainsOnly(["a", "b"])
        with pytest.raises(ValidationError, match="not in"):
            v(["a", "c"])

    def test_custom_error_message(self):
        v = ContainsOnly(["a"], error="Bad choices: {input}")
        with pytest.raises(ValidationError) as exc_info:
            v(["b"])
        assert "Bad choices:" in exc_info.value.messages[0]


# ---------------------------------------------------------------------------
# ContainsNoneOf
# ---------------------------------------------------------------------------


class TestContainsNoneOf:
    def test_no_forbidden_element_passes(self):
        v = ContainsNoneOf([1, 2, 3])
        assert v([4, 5]) == [4, 5]

    def test_empty_sequence_passes(self):
        v = ContainsNoneOf([1, 2])
        assert v([]) == []

    def test_forbidden_element_raises(self):
        v = ContainsNoneOf([1, 2, 3])
        with pytest.raises(ValidationError, match="was in"):
            v([1, 4])

    def test_custom_error_message(self):
        v = ContainsNoneOf([1], error="Forbidden: {input}")
        with pytest.raises(ValidationError) as exc_info:
            v([1])
        assert "Forbidden:" in exc_info.value.messages[0]

    def test_all_elements_forbidden_raises_on_first(self):
        v = ContainsNoneOf([1, 2, 3])
        with pytest.raises(ValidationError):
            v([1, 2, 3])

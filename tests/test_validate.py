import re
import pytest

from marshmallow import validate
from marshmallow.exceptions import ValidationError

def test_validator_repr():
    class MyValidator(validate.Validator):
        def _repr_args(self):
            return "foo='bar'"
        def __call__(self, value):
            pass

    v = MyValidator()
    assert repr(v) == "<MyValidator(foo='bar', error=None)>"
    v.error = "my error"
    assert repr(v) == "<MyValidator(foo='bar', error='my error')>"

def test_and():
    def is_even(value):
        if value % 2 != 0:
            raise ValidationError("Not even.")

    v = validate.And(validate.Range(min=0), is_even)
    assert v(2) == 2
    
    with pytest.raises(ValidationError) as excinfo:
        v(-1)
    
    assert "Must be greater than or equal to 0." in excinfo.value.messages
    assert "Not even." in excinfo.value.messages

def test_url():
    v_abs = validate.URL(absolute=True, relative=False)
    assert v_abs("http://example.com") == "http://example.com"
    with pytest.raises(ValidationError):
        v_abs("invalid")

    v_rel = validate.URL(absolute=False, relative=True)
    assert v_rel("/foo/bar") == "/foo/bar"
    with pytest.raises(ValidationError):
        v_rel("http://example.com")

    v_both = validate.URL(absolute=True, relative=True)
    assert v_both("/foo/bar") == "/foo/bar"
    assert v_both("http://example.com/foo/bar") == "http://example.com/foo/bar"

    v_file = validate.URL(schemes={"file"}, require_tld=False)
    assert v_file("file:///path/to/file") == "file:///path/to/file"

    with pytest.raises(ValueError):
        validate.URL(absolute=False, relative=False)

def test_email():
    v = validate.Email()
    assert v("foo@bar.com") == "foo@bar.com"
    assert v("foo+bar@example.co.uk") == "foo+bar@example.co.uk"
    assert v("test@localhost") == "test@localhost"

    with pytest.raises(ValidationError):
        v("invalid")
    with pytest.raises(ValidationError):
        v("foo@")
    with pytest.raises(ValidationError):
        v("@bar.com")

def test_range():
    v = validate.Range(min=1, max=10)
    assert v(5) == 5
    assert v(1) == 1
    assert v(10) == 10

    with pytest.raises(ValidationError, match="Must be greater than or equal to 1 and less than or equal to 10."):
        v(0)

    with pytest.raises(ValidationError, match="Must be greater than or equal to 1 and less than or equal to 10."):
        v(11)

    v_exc = validate.Range(min=1, max=10, min_inclusive=False, max_inclusive=False)
    with pytest.raises(ValidationError, match="Must be greater than 1"):
        v_exc(1)
    with pytest.raises(ValidationError, match="Must be greater than 1 and less than 10."):
        v_exc(10)

def test_length():
    v = validate.Length(min=2, max=5)
    assert v("abc") == "abc"
    assert v([1, 2]) == [1, 2]

    with pytest.raises(ValidationError, match="Length must be between 2 and 5."):
        v("a")
    with pytest.raises(ValidationError, match="Length must be between 2 and 5."):
        v("abcdef")

    v_eq = validate.Length(equal=3)
    assert v_eq("abc") == "abc"
    with pytest.raises(ValidationError, match="Length must be 3"):
        v_eq("ab")

    with pytest.raises(ValueError):
        validate.Length(min=1, equal=1)

def test_equal():
    v = validate.Equal(42)
    assert v(42) == 42
    with pytest.raises(ValidationError, match="Must be equal to 42"):
        v(43)

def test_regexp():
    v = validate.Regexp(r"^[a-z]+$")
    assert v("abc") == "abc"
    with pytest.raises(ValidationError):
        v("123")

    v2 = validate.Regexp(re.compile(b"^[a-z]+$"))
    assert v2(b"abc") == b"abc"

def test_predicate():
    class Dummy:
        def is_valid(self, arg):
            return arg == "ok"
    
    v = validate.Predicate("is_valid", arg="ok")
    assert v(Dummy())

    with pytest.raises(ValidationError):
        validate.Predicate("is_valid", arg="bad")(Dummy())

def test_none_of():
    v = validate.NoneOf([1, 2, 3])
    assert v(4) == 4
    with pytest.raises(ValidationError):
        v(1)

def test_one_of():
    v = validate.OneOf([1, 2, 3], labels=["one", "two", "three"])
    assert v(1) == 1
    with pytest.raises(ValidationError):
        v(4)

    opts = list(v.options())
    assert opts == [('1', 'one'), ('2', 'two'), ('3', 'three')]

def test_contains_only():
    v = validate.ContainsOnly([1, 2, 3])
    assert v([1, 2]) == [1, 2]
    assert v([]) == []
    with pytest.raises(ValidationError):
        v([1, 4])

def test_contains_none_of():
    v = validate.ContainsNoneOf([1, 2, 3])
    assert v([4, 5]) == [4, 5]
    with pytest.raises(ValidationError):
        v([1, 5])

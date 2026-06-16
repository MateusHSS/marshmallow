import copy
from marshmallow.constants import EXCLUDE, INCLUDE, RAISE, missing

def test_constants_values():
    assert EXCLUDE == "exclude"
    assert INCLUDE == "include"
    assert RAISE == "raise"

def test_missing_falsy():
    assert not missing
    assert bool(missing) is False

def test_missing_copy():
    assert copy.copy(missing) is missing

def test_missing_deepcopy():
    assert copy.deepcopy(missing) is missing

def test_missing_repr():
    assert repr(missing) == "<marshmallow.missing>"

def test_missing_len():
    assert len(missing) == 0

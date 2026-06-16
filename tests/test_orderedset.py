import pytest
from marshmallow.orderedset import OrderedSet

def test_orderedset_init_empty():
    s = OrderedSet()
    assert len(s) == 0
    assert not s

def test_orderedset_init_iterable():
    s = OrderedSet([1, 2, 2, 3])
    assert len(s) == 3
    assert list(s) == [1, 2, 3]

def test_orderedset_add():
    s = OrderedSet()
    s.add(1)
    s.add(2)
    s.add(1)
    assert list(s) == [1, 2]
    assert 1 in s
    assert 3 not in s

def test_orderedset_discard():
    s = OrderedSet([1, 2, 3])
    s.discard(2)
    assert list(s) == [1, 3]
    s.discard(4)  # discarding non-existent element should do nothing
    assert list(s) == [1, 3]

def test_orderedset_iter():
    s = OrderedSet([3, 1, 2])
    assert list(iter(s)) == [3, 1, 2]

def test_orderedset_reversed():
    s = OrderedSet([3, 1, 2])
    assert list(reversed(s)) == [2, 1, 3]

def test_orderedset_pop():
    s = OrderedSet([1, 2, 3])
    
    # pop last
    val = s.pop()
    assert val == 3
    assert list(s) == [1, 2]
    
    # pop first
    val2 = s.pop(last=False)
    assert val2 == 1
    assert list(s) == [2]

def test_orderedset_pop_empty():
    s = OrderedSet()
    with pytest.raises(KeyError, match="set is empty"):
        s.pop()

def test_orderedset_repr():
    s = OrderedSet()
    assert repr(s) == "OrderedSet()"
    s = OrderedSet([1, 2])
    assert repr(s) == "OrderedSet([1, 2])"

def test_orderedset_eq():
    s1 = OrderedSet([1, 2, 3])
    s2 = OrderedSet([1, 2, 3])
    s3 = OrderedSet([3, 2, 1])
    
    # against another OrderedSet
    assert s1 == s2
    assert s1 != s3
    
    # against standard set
    assert s1 == {1, 2, 3}
    assert s3 == {1, 2, 3}

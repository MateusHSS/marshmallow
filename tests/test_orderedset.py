import pytest

from marshmallow.orderedset import OrderedSet


def test_ordered_set_preserves_insertion_order_and_ignores_duplicates():
    # Arrange
    ordered = OrderedSet("abracadabra")

    # Act
    ordered.add("z")
    ordered.discard("b")

    # Assert
    assert list(ordered) == ["a", "r", "c", "d", "z"]
    assert list(reversed(ordered)) == ["z", "d", "c", "r", "a"]
    assert "b" not in ordered


def test_ordered_set_pop_supports_first_and_last_items():
    # Arrange
    ordered = OrderedSet(["first", "middle", "last"])

    # Act
    last = ordered.pop()
    first = ordered.pop(last=False)

    # Assert
    assert last == "last"
    assert first == "first"
    assert list(ordered) == ["middle"]


def test_ordered_set_pop_empty_raises_key_error():
    # Arrange
    ordered = OrderedSet()

    # Act / Assert
    with pytest.raises(KeyError, match="set is empty"):
        ordered.pop()


def test_ordered_set_repr_and_equality_match_ordered_and_plain_sets():
    # Arrange
    ordered = OrderedSet(["a", "b"])

    # Act / Assert
    assert repr(ordered) == "OrderedSet(['a', 'b'])"
    assert repr(OrderedSet()) == "OrderedSet()"
    assert ordered == OrderedSet(["a", "b"])
    assert ordered != OrderedSet(["b", "a"])
    assert ordered == {"a", "b"}

"""Unit tests for marshmallow.error_store, marshmallow.orderedset,
and marshmallow.constants modules.
"""
import copy

import pytest

from marshmallow.constants import EXCLUDE, INCLUDE, RAISE, missing, _Missing
from marshmallow.error_store import ErrorStore, copy_containers, merge_errors
from marshmallow.exceptions import SCHEMA
from marshmallow.orderedset import OrderedSet


# ===========================================================================
# constants
# ===========================================================================


class TestMissingConstant:
    def test_missing_is_falsy(self):
        assert not missing

    def test_missing_len_is_zero(self):
        assert len(missing) == 0

    def test_missing_repr(self):
        assert repr(missing) == "<marshmallow.missing>"

    def test_missing_copy_returns_same_object(self):
        assert copy.copy(missing) is missing

    def test_missing_deepcopy_returns_same_object(self):
        assert copy.deepcopy(missing) is missing

    def test_missing_is_singleton(self):
        from marshmallow.constants import missing as missing2
        assert missing is missing2

    def test_exclude_constant(self):
        assert EXCLUDE == "exclude"

    def test_include_constant(self):
        assert INCLUDE == "include"

    def test_raise_constant(self):
        assert RAISE == "raise"


# ===========================================================================
# error_store
# ===========================================================================


class TestErrorStore:
    def test_initial_errors_is_empty_dict(self):
        store = ErrorStore()
        assert store.errors == {}

    def test_store_error_field_level(self):
        store = ErrorStore()
        store.store_error(["required"], "name")
        assert "name" in store.errors
        assert "required" in store.errors["name"]

    def test_store_error_schema_level_string(self):
        store = ErrorStore()
        store.store_error(["invalid data"])
        assert SCHEMA in store.errors

    def test_store_error_schema_level_dict_merges_at_top_level(self):
        store = ErrorStore()
        store.store_error({"name": ["required"]})
        assert "name" in store.errors

    def test_store_error_with_index(self):
        store = ErrorStore()
        store.store_error(["required"], "name", index=2)
        assert 2 in store.errors
        assert "name" in store.errors[2]

    def test_store_error_merges_multiple_errors_for_same_field(self):
        store = ErrorStore()
        store.store_error(["error1"], "name")
        store.store_error(["error2"], "name")
        assert len(store.errors["name"]) == 2

    def test_store_error_merges_multiple_fields(self):
        store = ErrorStore()
        store.store_error(["err1"], "name")
        store.store_error(["err2"], "email")
        assert "name" in store.errors
        assert "email" in store.errors


class TestCopyContainers:
    def test_copy_list_creates_new_list(self):
        original = ["a", "b"]
        result = copy_containers(original)
        assert result == original
        assert result is not original

    def test_copy_dict_creates_new_dict(self):
        original = {"key": "value"}
        result = copy_containers(original)
        assert result == original
        assert result is not original

    def test_copy_primitive_returns_same(self):
        assert copy_containers("error") == "error"
        assert copy_containers(42) == 42

    def test_copy_nested_structures(self):
        original = {"field": ["err1", "err2"]}
        result = copy_containers(original)
        assert result == original
        assert result is not original
        assert result["field"] is not original["field"]


class TestMergeErrors:
    def test_empty_errors1_returns_errors2(self):
        result = merge_errors({}, {"name": ["error"]})
        assert result == {"name": ["error"]}

    def test_empty_errors2_returns_errors1(self):
        result = merge_errors({"name": ["error"]}, {})
        assert result == {"name": ["error"]}

    def test_two_lists_merged(self):
        result = merge_errors(["err1"], ["err2"])
        assert "err1" in result
        assert "err2" in result

    def test_two_dicts_merged(self):
        result = merge_errors({"name": ["err1"]}, {"email": ["err2"]})
        assert "name" in result
        assert "email" in result

    def test_two_dicts_same_key_merged(self):
        result = merge_errors({"name": ["err1"]}, {"name": ["err2"]})
        assert "err1" in result["name"]
        assert "err2" in result["name"]

    def test_list_and_dict_merged(self):
        result = merge_errors(["schema_err"], {"name": ["field_err"]})
        assert "name" in result
        assert SCHEMA in result

    def test_dict_and_list_merged(self):
        result = merge_errors({"name": ["field_err"]}, ["schema_err"])
        assert "name" in result

    def test_scalar_and_scalar_returns_list(self):
        result = merge_errors("err1", "err2")
        assert "err1" in result
        assert "err2" in result

    def test_scalar_and_list_returns_list(self):
        result = merge_errors("err1", ["err2"])
        assert "err1" in result
        assert "err2" in result

    def test_list_and_scalar_appends(self):
        result = merge_errors(["err1"], "err2")
        assert "err1" in result
        assert "err2" in result

    def test_scalar_and_dict_merged(self):
        result = merge_errors("schema_err", {"name": ["field_err"]})
        assert "name" in result


# ===========================================================================
# orderedset
# ===========================================================================


class TestOrderedSet:
    def test_empty_set_has_length_zero(self):
        s = OrderedSet()
        assert len(s) == 0

    def test_init_with_iterable(self):
        s = OrderedSet([1, 2, 3])
        assert len(s) == 3

    def test_contains_element(self):
        s = OrderedSet([1, 2, 3])
        assert 1 in s
        assert 4 not in s

    def test_add_element(self):
        s = OrderedSet()
        s.add(1)
        assert 1 in s
        assert len(s) == 1

    def test_add_duplicate_does_not_increase_size(self):
        s = OrderedSet([1, 2])
        s.add(1)
        assert len(s) == 2

    def test_discard_element(self):
        s = OrderedSet([1, 2, 3])
        s.discard(2)
        assert 2 not in s
        assert len(s) == 2

    def test_discard_nonexistent_element_no_error(self):
        s = OrderedSet([1, 2])
        s.discard(99)  # should not raise
        assert len(s) == 2

    def test_iter_preserves_insertion_order(self):
        s = OrderedSet([3, 1, 2])
        assert list(s) == [3, 1, 2]

    def test_reversed_iteration(self):
        s = OrderedSet([1, 2, 3])
        assert list(reversed(s)) == [3, 2, 1]

    def test_pop_last_element(self):
        s = OrderedSet([1, 2, 3])
        val = s.pop()
        assert val == 3
        assert 3 not in s

    def test_pop_first_element(self):
        s = OrderedSet([1, 2, 3])
        val = s.pop(last=False)
        assert val == 1
        assert 1 not in s

    def test_pop_empty_set_raises_key_error(self):
        s = OrderedSet()
        with pytest.raises(KeyError, match="set is empty"):
            s.pop()

    def test_repr_empty(self):
        s = OrderedSet()
        assert repr(s) == "OrderedSet()"

    def test_repr_non_empty(self):
        s = OrderedSet([1, 2])
        assert "OrderedSet" in repr(s)
        assert "1" in repr(s)

    def test_equality_with_ordered_set(self):
        s1 = OrderedSet([1, 2, 3])
        s2 = OrderedSet([1, 2, 3])
        assert s1 == s2

    def test_inequality_with_different_ordered_set(self):
        s1 = OrderedSet([1, 2])
        s2 = OrderedSet([1, 3])
        assert s1 != s2

    def test_equality_with_plain_set(self):
        s = OrderedSet([1, 2, 3])
        assert s == {1, 2, 3}

    def test_set_operations_union(self):
        s1 = OrderedSet([1, 2])
        s2 = OrderedSet([2, 3])
        result = s1 | s2
        assert 1 in result
        assert 2 in result
        assert 3 in result

    def test_set_operations_intersection(self):
        s1 = OrderedSet([1, 2, 3])
        s2 = OrderedSet([2, 3, 4])
        result = s1 & s2
        assert 2 in result
        assert 3 in result
        assert 1 not in result

    def test_set_operations_difference(self):
        s1 = OrderedSet([1, 2, 3])
        s2 = OrderedSet([2])
        result = s1 - s2
        assert 1 in result
        assert 3 in result
        assert 2 not in result

    def test_deduplication_on_init(self):
        s = OrderedSet([1, 1, 2, 2, 3])
        assert len(s) == 3
        assert list(s) == [1, 2, 3]

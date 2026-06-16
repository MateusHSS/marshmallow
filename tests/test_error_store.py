from marshmallow.error_store import ErrorStore, merge_errors, copy_containers
from marshmallow.exceptions import SCHEMA

def test_copy_containers():
    data = {"a": [1, 2], "b": {"c": 3}}
    copied = copy_containers(data)
    assert copied == data
    assert copied is not data
    assert copied["a"] is not data["a"]
    assert copied["b"] is not data["b"]

    assert copy_containers("string") == "string"
    assert copy_containers(42) == 42

def test_merge_errors_none():
    assert merge_errors({}, {"a": "err"}) == {"a": "err"}
    assert merge_errors({"a": "err"}, {}) == {"a": "err"}

def test_merge_errors_list_list():
    assert merge_errors(["e1"], ["e2"]) == ["e1", "e2"]

def test_merge_errors_list_dict():
    res = merge_errors(["e1"], {"field": "e2"})
    assert res == {"field": "e2", SCHEMA: ["e1"]}

def test_merge_errors_list_string():
    res = merge_errors(["e1"], "e2")
    assert res == ["e1", "e2"]

def test_merge_errors_dict_dict():
    err1 = {"f1": "e1", "f2": "e2"}
    err2 = {"f2": "e3", "f3": "e4"}
    res = merge_errors(err1, err2)
    assert res == {"f1": "e1", "f2": ["e2", "e3"], "f3": "e4"}

def test_merge_errors_dict_list():
    res = merge_errors({"f1": "e1"}, ["e2"])
    assert res == {"f1": "e1", SCHEMA: ["e2"]}

def test_merge_errors_dict_string():
    res = merge_errors({"f1": "e1"}, "e2")
    assert res == {"f1": "e1", SCHEMA: "e2"}

def test_merge_errors_string_list():
    res = merge_errors("e1", ["e2"])
    assert res == ["e1", "e2"]

def test_merge_errors_string_dict():
    res = merge_errors("e1", {"f1": "e2"})
    assert res == {"f1": "e2", SCHEMA: "e1"}

def test_merge_errors_string_string():
    res = merge_errors("e1", "e2")
    assert res == ["e1", "e2"]

def test_error_store():
    store = ErrorStore()
    assert store.errors == {}

    # Store schema error
    store.store_error("schema error")
    assert store.errors == {SCHEMA: "schema error"}

    # Store field error
    store.store_error("field error", field_name="field1")
    assert store.errors == {SCHEMA: "schema error", "field1": "field error"}

    # Store indexed error
    store.store_error("index error", index=0)
    assert store.errors == {
        SCHEMA: "schema error",
        "field1": "field error",
        0: {SCHEMA: "index error"}
    }

    # Store dict schema error
    store.store_error({"field2": "nested error"})
    assert store.errors == {
        SCHEMA: "schema error",
        "field1": "field error",
        0: {SCHEMA: "index error"},
        "field2": "nested error"
    }

    # Store indexed dict error with specific field
    store.store_error({"deep": "error"}, field_name="field3", index=1)
    assert store.errors == {
        SCHEMA: "schema error",
        "field1": "field error",
        0: {SCHEMA: "index error"},
        "field2": "nested error",
        1: {"field3": {"deep": "error"}}
    }

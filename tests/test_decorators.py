import pytest

from marshmallow import decorators
from marshmallow.decorators import (
    validates,
    validates_schema,
    pre_dump,
    post_dump,
    pre_load,
    post_load,
    set_hook,
)

class DummySchema:
    @validates("field1")
    def validate_field1(self, value, **kwargs):
        pass

    @validates("field2", "field3")
    def validate_multiple(self, value, **kwargs):
        pass

    @validates_schema
    def validate_sch(self, data, **kwargs):
        pass

    @validates_schema(pass_collection=True, pass_original=True, skip_on_field_errors=False)
    def validate_sch_args(self, data, original_data, **kwargs):
        pass

    @pre_dump
    def pre_d(self, data, **kwargs):
        pass

    @post_dump(pass_collection=True, pass_original=True)
    def post_d(self, data, original_data, **kwargs):
        pass

    @pre_load(pass_collection=True)
    def pre_l(self, data, **kwargs):
        pass

    @post_load(pass_collection=True, pass_original=True)
    def post_l(self, data, original_data, **kwargs):
        pass

def test_validates():
    hook_config = DummySchema.validate_field1.__marshmallow_hook__
    assert "validates" in hook_config
    assert hook_config["validates"] == [(False, {"field_names": ("field1",)})]

    hook_config_multi = DummySchema.validate_multiple.__marshmallow_hook__
    assert hook_config_multi["validates"] == [(False, {"field_names": ("field2", "field3")})]

def test_validates_schema():
    hook_config = DummySchema.validate_sch.__marshmallow_hook__
    assert "validates_schema" in hook_config
    assert hook_config["validates_schema"] == [(False, {"pass_original": False, "skip_on_field_errors": True})]

    hook_config_args = DummySchema.validate_sch_args.__marshmallow_hook__
    assert hook_config_args["validates_schema"] == [(True, {"pass_original": True, "skip_on_field_errors": False})]

def test_pre_dump():
    hook_config = DummySchema.pre_d.__marshmallow_hook__
    assert "pre_dump" in hook_config
    assert hook_config["pre_dump"] == [(False, {})]

def test_post_dump():
    hook_config = DummySchema.post_d.__marshmallow_hook__
    assert "post_dump" in hook_config
    assert hook_config["post_dump"] == [(True, {"pass_original": True})]

def test_pre_load():
    hook_config = DummySchema.pre_l.__marshmallow_hook__
    assert "pre_load" in hook_config
    assert hook_config["pre_load"] == [(True, {})]

def test_post_load():
    hook_config = DummySchema.post_l.__marshmallow_hook__
    assert "post_load" in hook_config
    assert hook_config["post_load"] == [(True, {"pass_original": True})]

def test_set_hook_directly():
    def my_func():
        pass
    
    decorated = set_hook(my_func, "my_tag", many=True, some_arg="value")
    assert decorated is my_func
    assert "my_tag" in decorated.__marshmallow_hook__
    assert decorated.__marshmallow_hook__["my_tag"] == [(True, {"some_arg": "value"})]

    # test decorator factory mode
    decorator = set_hook(None, "my_tag", many=False, other="test")
    decorated2 = decorator(my_func)
    assert "my_tag" in decorated2.__marshmallow_hook__
    assert (False, {"other": "test"}) in decorated2.__marshmallow_hook__["my_tag"]

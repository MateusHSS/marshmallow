import pytest
from marshmallow import class_registry
from marshmallow.exceptions import RegistryError

class DummySchema1:
    pass

class DummySchema2:
    pass

@pytest.fixture(autouse=True)
def clear_registry():
    # Setup and Teardown for registry
    old_registry = class_registry._registry.copy()
    class_registry._registry.clear()
    yield
    class_registry._registry.clear()
    class_registry._registry.update(old_registry)

def test_register_single_class():
    DummySchema1.__module__ = "module1"
    class_registry.register("DummySchema", DummySchema1)
    
    assert "DummySchema" in class_registry._registry
    assert class_registry._registry["DummySchema"] == [DummySchema1]
    
    assert "module1.DummySchema" in class_registry._registry
    assert class_registry._registry["module1.DummySchema"] == [DummySchema1]

def test_register_multiple_classes_same_name():
    DummySchema1.__module__ = "module1"
    DummySchema2.__module__ = "module2"
    
    class_registry.register("Dummy", DummySchema1)
    class_registry.register("Dummy", DummySchema2)
    
    assert class_registry._registry["Dummy"] == [DummySchema1, DummySchema2]
    assert class_registry._registry["module1.Dummy"] == [DummySchema1]
    assert class_registry._registry["module2.Dummy"] == [DummySchema2]

def test_register_duplicate_same_module():
    # Testing that it won't add multiple times if in the same module
    DummySchema1.__module__ = "module1"
    class_registry.register("Dummy", DummySchema1)
    class_registry.register("Dummy", DummySchema1)  # Register again
    
    # Should only have one entry in the short name list
    assert class_registry._registry["Dummy"] == [DummySchema1]
    # Fullpath should have been replaced, leaving one
    assert class_registry._registry["module1.Dummy"] == [DummySchema1]

def test_get_class_success():
    DummySchema1.__module__ = "module1"
    class_registry.register("Dummy", DummySchema1)
    
    cls = class_registry.get_class("Dummy")
    assert cls is DummySchema1

def test_get_class_not_found():
    with pytest.raises(RegistryError, match="was not found"):
        class_registry.get_class("NotFoundSchema")

def test_get_class_multiple_found_raises():
    DummySchema1.__module__ = "module1"
    DummySchema2.__module__ = "module2"
    class_registry.register("Dummy", DummySchema1)
    class_registry.register("Dummy", DummySchema2)
    
    with pytest.raises(RegistryError, match="Multiple classes with name"):
        class_registry.get_class("Dummy")

def test_get_class_multiple_all_true():
    DummySchema1.__module__ = "module1"
    DummySchema2.__module__ = "module2"
    class_registry.register("Dummy", DummySchema1)
    class_registry.register("Dummy", DummySchema2)
    
    classes = class_registry.get_class("Dummy", all=True)
    assert classes == [DummySchema1, DummySchema2]

def test_get_class_by_full_path():
    DummySchema1.__module__ = "module1"
    DummySchema2.__module__ = "module2"
    class_registry.register("Dummy", DummySchema1)
    class_registry.register("Dummy", DummySchema2)
    
    cls1 = class_registry.get_class("module1.Dummy")
    assert cls1 is DummySchema1
    
    cls2 = class_registry.get_class("module2.Dummy")
    assert cls2 is DummySchema2

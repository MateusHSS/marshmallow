import pytest
from marshmallow.experimental.context import Context

def test_context_manager():
    MyContext = Context[dict]
    
    with pytest.raises(LookupError):
        MyContext.get()
        
    assert MyContext.get("default") == "default"
    
    with MyContext({"foo": "bar"}):
        assert MyContext.get() == {"foo": "bar"}
        assert MyContext.get("default") == {"foo": "bar"}
        
    with pytest.raises(LookupError):
        MyContext.get()

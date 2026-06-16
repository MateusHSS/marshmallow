import pytest

from marshmallow.experimental.context import Context


def test_context_returns_default_when_no_context_is_set():
    # Arrange
    UserContext = Context[dict[str, str]]

    # Act
    result = UserContext.get({"suffix": "default"})

    # Assert
    assert result == {"suffix": "default"}


def test_context_manager_sets_and_resets_current_context():
    # Arrange
    UserContext = Context[dict[str, str]]

    # Act
    with UserContext({"suffix": "active"}) as manager:
        active = UserContext.get()

    # Assert
    assert manager.context == {"suffix": "active"}
    assert active == {"suffix": "active"}
    with pytest.raises(LookupError):
        UserContext.get()

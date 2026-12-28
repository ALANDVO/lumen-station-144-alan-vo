"""Tests for MCP Platform Router."""

import pytest

from app.router import route_request, register_platform, add_routing_hook, _PLATFORM_REGISTRY, _routing_hooks


def test_route_request_unknown_platform():
    """Route request to unknown platform raises ValueError."""
    with pytest.raises(ValueError, match="Unknown platform"):
        route_request("nonexistent", {"key": "value"})


def test_route_request_disabled_platform():
    """Route request to disabled platform raises ValueError."""
    register_platform("disabled_plat", priority=1, metadata={"handler": "handler"}, enabled=False)
    with pytest.raises(ValueError, match="Platform disabled"):
        route_request("disabled_plat", {"key": "value"})


def test_route_request_with_hook():
    """Route request executes routing hooks and returns modified request."""
    register_platform("test_plat", priority=1, metadata={"handler": "test_handler"})
    add_routing_hook("test_plat", lambda r: {**r, "validated": True})

    result = route_request("test_plat", {"key": "value"})
    assert result["platform"] == "test_plat"
    assert result["handler"] == "test_handler"
    assert result["routed_request"] == {"key": "value", "validated": True}
    assert result["status"] == "routed"


def test_route_request_without_hook():
    """Route request works even without routing hooks registered."""
    register_platform("bare_plat", priority=1, metadata={"handler": "bare_handler"})

    result = route_request("bare_plat", {"key": "value"})
    assert result["platform"] == "bare_plat"
    assert result["handler"] == "bare_handler"
    assert result["routed_request"] == {"key": "value"}
    assert result["status"] == "routed"


def test_route_request_default_handler():
    """Route request uses default handler when metadata has no handler key."""
    register_platform("no_handler_plat", priority=1, metadata={})

    result = route_request("no_handler_plat", {"key": "value"})
    assert result["platform"] == "no_handler_plat"
    assert result["handler"] == "default_handler"
    assert result["status"] == "routed"


def test_registry_persistence():
    """Registered platforms persist in the module-level registry."""
    register_platform("persistent_plat", priority=5, metadata={"handler": "hp"})

    assert "persistent_plat" in _PLATFORM_REGISTRY
    assert _PLATFORM_REGISTRY["persistent_plat"]["metadata"] == {"handler": "hp"}


def test_hook_execution_order():
    """Hooks are executed in registration order."""
    register_platform("order_plat", priority=1, metadata={"handler": "handler"})
    add_routing_hook("order_plat", lambda r: {**r, "step": "first"})
    add_routing_hook("order_plat", lambda r: {**r, "step": "second"})

    result = route_request("order_plat", {"key": "value"})
    hooked = result["routed_request"]
    assert hooked["step"] == "second"  # Last hook wins/overwrites

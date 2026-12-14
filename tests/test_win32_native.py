"""Tests for pure-Python Windows native helpers replacing the C# bridge."""

import sys

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows-only native tests")


def test_screen_and_cursor():
    from modules import ui_control

    w, h = ui_control.get_screen_size() or (0, 0)
    assert w > 0 and h > 0

    pos = ui_control.get_mouse_position()
    assert pos is not None and len(pos) == 2


def test_windows_and_monitors():
    from modules import ui_control

    monitors = ui_control.get_monitors()
    assert isinstance(monitors, list)
    assert len(monitors) >= 1

    windows = ui_control.enum_windows()
    assert isinstance(windows, list)


def test_system_state_and_dpi():
    from modules import ui_control

    state = ui_control.get_user_state()
    assert "idle_ms" in state
    assert "power" in state

    dpi = ui_control.monitor_get_dpi()
    assert dpi is not None
    assert dpi.get("dpi_x", 0) > 0


def test_recycle_bin_and_services_query():
    from modules import recycle_bin, services

    rb = recycle_bin.recycle_bin_get()
    assert rb.startswith("Recycle bin:")

    svc = services.service_list()
    assert isinstance(svc, str) and len(svc) > 0

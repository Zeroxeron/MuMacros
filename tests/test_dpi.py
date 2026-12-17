from __future__ import annotations

from mumacros.platform.dpi import enable_per_monitor_dpi_awareness


def test_dpi_awareness_setup_is_a_noop_off_windows(monkeypatch):
    monkeypatch.setattr("mumacros.platform.dpi.os.name", "posix")
    assert enable_per_monitor_dpi_awareness() is False

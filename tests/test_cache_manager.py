"""Regression tests for cache expiry and namespace-version accounting."""

from orchestrator.cache_manager import CacheManager


def test_zero_ttl_expires_immediately():
    cache = CacheManager()
    cache.set("tools", "instant", "value", ttl_seconds=0)

    assert cache.get("tools", "instant") is None
    assert cache.size("tools") == 0


def test_size_excludes_expired_entries(monkeypatch):
    now = [100.0]
    monkeypatch.setattr("orchestrator.cache_manager.time.time", lambda: now[0])
    cache = CacheManager()
    cache.set("tools", "short-lived", "value", ttl_seconds=5)
    cache.set("routing", "persistent", "value")

    now[0] = 106.0

    assert cache.size("tools") == 0
    assert cache.size() == 1
    assert cache.size("routing") == 1


def test_size_excludes_entries_from_old_namespace_versions():
    cache = CacheManager()
    cache.set_version("tools", 1)
    cache.set("tools", "schema", "old")
    cache.set_version("tools", 2)

    assert cache.size("tools") == 0
    assert cache.size() == 0


def test_size_counts_only_valid_entries_in_requested_namespace():
    cache = CacheManager()
    cache.set("tools", "one", 1)
    cache.set("routing", "two", 2)

    assert cache.size("tools") == 1
    assert cache.size("routing") == 1
    assert cache.size() == 2

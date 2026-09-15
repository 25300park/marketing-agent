# -*- coding: utf-8 -*-
"""Fail-closed mode-aware publisher adapter registry."""

from publisher_adapter import PublisherAdapter
from src.foundations.publishing_contracts import EXECUTION_MODE_NO_NETWORK, EXECUTION_MODE_LIVE, normalize_channel


class PublisherAdapterRegistry:
    def __init__(self):
        self._adapters = {}

    def register(self, adapter):
        if not isinstance(adapter, PublisherAdapter):
            raise ValueError("REQUEST_INVALID")
        channel = normalize_channel(adapter.channel)
        adapter_id = str(adapter.adapter_id or "").strip()
        if not adapter_id:
            raise ValueError("REQUEST_INVALID")
        mode = str(adapter.execution_mode or "").strip().upper()
        if mode not in {EXECUTION_MODE_NO_NETWORK, EXECUTION_MODE_LIVE}:
            raise ValueError("NETWORK_MODE_FORBIDDEN")
        if channel == "GENERIC" and mode == EXECUTION_MODE_LIVE:
            raise ValueError("LIVE_GENERIC_FORBIDDEN")
        capabilities = adapter.capabilities()
        if not isinstance(capabilities, dict):
            raise ValueError("REQUEST_INVALID")
        if str(capabilities.get("execution_mode", "")).strip().upper() != mode:
            raise ValueError("NETWORK_MODE_FORBIDDEN")
        key = (channel, mode)
        if key in self._adapters:
            raise ValueError("ADAPTER_DUPLICATE")
        self._adapters[key] = adapter
        return adapter

    def resolve(self, channel, execution_mode=EXECUTION_MODE_NO_NETWORK):
        channel = normalize_channel(channel)
        mode = str(execution_mode or "").strip().upper()
        adapter = self._adapters.get((channel, mode))
        if adapter is None:
            raise ValueError("ADAPTER_NOT_FOUND")
        return adapter

    def list_capabilities(self):
        result = {}
        for (channel, mode), adapter in sorted(self._adapters.items()):
            key = channel if mode == EXECUTION_MODE_NO_NETWORK else f"{channel}:{mode}"
            result[key] = dict(adapter.capabilities())
        return result

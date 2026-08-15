# -*- coding: utf-8 -*-
"""Fail-closed adapter registry for Phase 3-A."""

from __future__ import annotations

from publisher_adapter import PublisherAdapter
from publishing_contracts import (
    EXECUTION_MODE_NO_NETWORK,
    normalize_channel,
)


class PublisherAdapterRegistry:
    def __init__(self):
        self._adapters = {}

    def register(self, adapter):
        if not isinstance(
            adapter,
            PublisherAdapter,
        ):
            raise ValueError(
                "REQUEST_INVALID"
            )

        channel = normalize_channel(
            adapter.channel
        )
        adapter_id = str(
            adapter.adapter_id or ""
        ).strip()
        if not adapter_id:
            raise ValueError(
                "REQUEST_INVALID"
            )

        if (
            str(adapter.execution_mode)
            != EXECUTION_MODE_NO_NETWORK
        ):
            raise ValueError(
                "NETWORK_MODE_FORBIDDEN"
            )

        if channel in self._adapters:
            raise ValueError(
                "ADAPTER_DUPLICATE"
            )

        capabilities = adapter.capabilities()
        if not isinstance(
            capabilities,
            dict,
        ):
            raise ValueError(
                "REQUEST_INVALID"
            )
        if (
            str(
                capabilities.get(
                    "execution_mode",
                    "",
                )
            )
            != EXECUTION_MODE_NO_NETWORK
        ):
            raise ValueError(
                "NETWORK_MODE_FORBIDDEN"
            )

        self._adapters[channel] = adapter
        return adapter

    def resolve(self, channel):
        channel = normalize_channel(channel)
        adapter = self._adapters.get(
            channel
        )
        if adapter is None:
            raise ValueError(
                "ADAPTER_NOT_FOUND"
            )
        return adapter

    def list_capabilities(self):
        return {
            channel: dict(
                adapter.capabilities()
            )
            for channel, adapter
            in sorted(
                self._adapters.items()
            )
        }

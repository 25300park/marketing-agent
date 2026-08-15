# -*- coding: utf-8 -*-
"""Abstract Phase 3-C asset-hosting provider contract."""

from abc import ABC, abstractmethod


class AssetHostingProvider(ABC):
    provider_id = ""
    execution_mode = ""

    @abstractmethod
    def capabilities(self):
        raise NotImplementedError

    @abstractmethod
    def host(self, request):
        raise NotImplementedError

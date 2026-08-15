# -*- coding: utf-8 -*-
"""Base publisher adapter contract for Phase 3-A."""

from __future__ import annotations

from abc import ABC, abstractmethod


class PublisherAdapter(ABC):
    adapter_id = ""
    channel = ""
    execution_mode = ""

    @abstractmethod
    def capabilities(self):
        raise NotImplementedError

    @abstractmethod
    def execute(self, request):
        raise NotImplementedError

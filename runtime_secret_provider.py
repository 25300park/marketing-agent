# -*- coding: utf-8 -*-
"""Pluggable runtime secret provider boundary."""
from abc import ABC, abstractmethod
import os

class SecretProvider(ABC):
    @abstractmethod
    def resolve(self, secret_name): raise NotImplementedError

class EnvSecretProvider(SecretProvider):
    def __init__(self, environ=None): self.environ = os.environ if environ is None else environ
    def resolve(self, secret_name):
        value = str(self.environ.get(str(secret_name), ""))
        if not value:
            raise ValueError("RUNTIME_SECRET_NOT_FOUND")
        return value

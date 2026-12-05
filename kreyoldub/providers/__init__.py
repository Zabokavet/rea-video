"""Pluggable AI providers. Each module wraps one capability so a vendor can be swapped without touching the pipeline."""
from .base import NotConfigured, ProviderError

__all__ = ["NotConfigured", "ProviderError"]

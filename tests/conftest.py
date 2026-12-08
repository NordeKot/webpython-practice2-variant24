"""Настроить профиль Hypothesis для воспроизводимой демонстрации."""

from hypothesis import settings

settings.register_profile("practice", derandomize=True, database=None)
settings.load_profile("practice")


"""Заменяемый вычислительный модуль. Тема курсовой пока неизвестна."""

TOPIC = "Временный пример: сводка целых чисел"
MAX_ITEMS = 100
MIN_VALUE = -1_000_000
MAX_VALUE = 1_000_000


def calculate(data):
    """Вернуть количество, сумму, минимум и максимум целых чисел."""
    if not isinstance(data, list) or not data or len(data) > MAX_ITEMS:
        raise ValueError(f"Ожидается список из 1–{MAX_ITEMS} чисел")
    if any(type(n) is not int or not MIN_VALUE <= n <= MAX_VALUE for n in data):
        raise ValueError("Элементы должны быть целыми числами в пределах ±1000000")
    return dict(count=len(data), total=sum(data), min=min(data), max=max(data))


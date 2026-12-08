"""Поля из рисунка 24 и типы протокола."""

INTEGER_MIN = -(2 ** 63)
INTEGER_MAX = 2 ** 63 - 1
WINDOW_SECONDS = 5 * 60
FIELDS = {
    "entity": dict(identifier=int, created=int, ip=str, locale=str,
                   platform=str),
    "assignment": dict(identifier=int, created=int, parameter=str,
                       entity=int, tags=str, stage=str, triggered=int),
    "feedback": dict(identifier=int, created=int, output=str, stage=str,
                     exception=str, assignment=int, cache_hit=int,
                     duration=int),
}
REPORT = dict(parameter=str, cache_hit=int, output=str)
PARENTS = {"assignment": ("entity", "entity"),
           "feedback": ("assignment", "assignment")}
CREATE_FIELDS = {
    "entity": ("created", "ip", "locale", "platform"),
    "assignment": ("entity", "parameter", "created", "tags"),
}


def integer(value):
    """Проверить диапазон целых чисел, поддерживаемый SQLite."""
    number = int(value)
    if not INTEGER_MIN <= number <= INTEGER_MAX:
        raise ValueError("Целое число вне диапазона SQLite")
    return number


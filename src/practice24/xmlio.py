"""Узкий XML-формат запросов и ответов."""

from xml.etree import ElementTree as ET

from defusedxml.ElementTree import fromstring
from defusedxml.common import DefusedXmlException

from .schema import integer


def parse(body):
    """Прочитать XML с отключёнными DTD и сущностями."""
    try:
        return fromstring(body, forbid_dtd=True)
    except (ET.ParseError, DefusedXmlException, LookupError) as error:
        raise ValueError("Некорректный XML") from error


def fields(root, name, types):
    """Прочитать плоский набор полей заданных типов."""
    if root.tag != name or root.attrib or (root.text or "").strip():
        raise ValueError(f"Ожидается элемент {name} с полями")
    result = {}
    for child in root:
        if (child.tag not in types or child.tag in result or child.attrib
                or len(child) or (child.tail or "").strip()):
            raise ValueError(f"Недопустимое поле {child.tag}")
        value = child.text or ""
        result[child.tag] = integer(value) if types[child.tag] is int else value
    return result


def element(name, row):
    """Представить словарь одним XML-элементом."""
    root = ET.Element(name)
    for key, value in row.items():
        child = ET.SubElement(root, key)
        if value is None:
            child.set("null", "true")
        else:
            child.text = str(value)
    return root


def collection(name, rows):
    """Представить строки как список records."""
    root = ET.Element("records")
    root.extend(element(name, row) for row in rows)
    return root


def serialize(root):
    """Кодировать XML в UTF-8."""
    data = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    return data.replace(b"\r", b"&#13;")


def decode(root, types):
    """Восстановить типы результата из XML."""
    return {
        child.tag: None if child.get("null") == "true"
        else types[child.tag](child.text or "")
        for child in root
    }


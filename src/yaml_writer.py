"""Запись результата трансляции в формате YAML (библиотека PyYAML).

Число - целое число YAML, массив - список, словарь - отображение
с ключами в порядке записи. Несколько значений верхнего уровня -
несколько документов YAML, разделённых строкой ---.
"""

from typing import List

import yaml

INDENT = 2


def to_yaml(values: List[object]) -> str:
    """Текст YAML для всех значений верхнего уровня."""
    options = {
        "allow_unicode": True,
        "default_flow_style": False,
        "indent": INDENT,
        "sort_keys": False,
    }
    if not values:
        return ""
    if len(values) == 1:
        return yaml.safe_dump(values[0], **options)
    return yaml.safe_dump_all(values, explicit_start=True, **options)

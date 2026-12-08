"""Тесты записи результата в YAML."""

import unittest

import yaml

from src.syntax import parse
from src.yaml_writer import to_yaml


def text_of(source: str) -> str:
    """Текст YAML для исходного текста."""
    return to_yaml(parse(source))


class YamlTest(unittest.TestCase):
    """Проверяет YAML, читая его обратно библиотекой PyYAML."""

    def test_round_trip(self) -> None:
        """YAML читается обратно в те же данные."""
        source = "#( 0o1 #( 0o2 #( ) ) 0o3 )"
        self.assertEqual(yaml.safe_load(text_of(source)), [1, [2, []], 3])

    def test_layout(self) -> None:
        """Список - строки с дефисом, вложенный список - со сдвигом."""
        self.assertEqual(text_of("#( 0o1 #( 0o2 ) )"), "- 1\n- - 2\n")

    def test_documents(self) -> None:
        """Несколько значений - несколько документов; пусто - пустой файл."""
        documents = list(yaml.safe_load_all(text_of("0o1 #( 0o2 )")))
        self.assertEqual(documents, [1, [2]])
        self.assertEqual(text_of("; only comment"), "")

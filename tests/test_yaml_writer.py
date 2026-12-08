"""Тесты записи результата в YAML."""

import unittest

import yaml

from src.evaluator import evaluate
from src.syntax import parse
from src.yaml_writer import to_yaml


def text_of(source: str) -> str:
    """Текст YAML для исходного текста."""
    return to_yaml(evaluate(parse(source)).values)


class YamlTest(unittest.TestCase):
    """Проверяет YAML, читая его обратно библиотекой PyYAML."""

    def test_round_trip(self) -> None:
        """YAML читается обратно в те же данные."""
        source = "[ a => 0o1, list => #( 0o2 #( ) [ ] ), d => [ e => 0o3 ] ]"
        self.assertEqual(
            yaml.safe_load(text_of(source)),
            {"a": 1, "list": [2, [], {}], "d": {"e": 3}},
        )

    def test_layout(self) -> None:
        """Ключи в порядке записи, вложенный словарь с отступом."""
        self.assertEqual(text_of("[ z => 0o1, a => [ b => 0o2 ] ]"),
                         "z: 1\na:\n  b: 2\n")

    def test_special_keys_quoted(self) -> None:
        """Ключи вроде on, yes, null берутся в кавычки и остаются строками."""
        source = "[ on => 0o1, yes => 0o2, null => 0o3 ]"
        result = yaml.safe_load(text_of(source))
        self.assertEqual(list(result), ["on", "yes", "null"])

    def test_documents(self) -> None:
        """Несколько значений - несколько документов; пусто - пустой файл."""
        documents = list(yaml.safe_load_all(text_of("0o1 #( 0o2 )")))
        self.assertEqual(documents, [1, [2]])
        self.assertEqual(text_of("global a = 0o1"), "")

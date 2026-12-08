"""Тесты синтаксического разбора."""

import unittest

from src.errors import TranslationError
from src.syntax import parse


class ValueTest(unittest.TestCase):
    """Проверяет числа, массивы, словари и комментарии."""

    def test_octal_numbers(self) -> None:
        """Числа восьмеричные, буква o большая или маленькая."""
        self.assertEqual(parse("0o0 0o17 0O777 0o0010"), [0, 15, 511, 8])

    def test_comments_and_spaces(self) -> None:
        """Комментарии до конца строки и пробелы пропускаются."""
        self.assertEqual(parse("; header\n  0o5 ; tail\n\n; last"), [5])
        self.assertEqual(parse(""), [])

    def test_arrays(self) -> None:
        """Массивы: пустые, вложенные, без пробелов у скобок."""
        self.assertEqual(parse("#( )"), [[]])
        self.assertEqual(parse("#(0o1 #( 0o2 #() ) 0o3)"),
                         [[1, [2, []], 3]])

    def test_dicts(self) -> None:
        """Словари: пустые, с запятой в конце, многострочные."""
        self.assertEqual(parse("[ ]"), [{}])
        self.assertEqual(parse("[ a => 0o1, b_c => 0o2, ]"),
                         [{"a": 1, "b_c": 2}])
        text = "[\n    host => 0o1,\n    _port => 0o2\n]"
        self.assertEqual(parse(text), [{"host": 1, "_port": 2}])

    def test_nesting(self) -> None:
        """Массив в словаре в массиве и наоборот."""
        text = "#( [ list => #( [ deep => #( 0o7 ) ] ) ] )"
        self.assertEqual(parse(text), [[{"list": [{"deep": [7]}]}]])

    def test_keys_keep_order(self) -> None:
        """Ключи словаря идут в порядке записи."""
        keys = list(parse("[ z => 0o1, a => 0o2, m => 0o3 ]")[0])
        self.assertEqual(keys, ["z", "a", "m"])


class SyntaxErrorTest(unittest.TestCase):
    """Проверяет сообщения о синтаксических ошибках."""

    def assert_error(self, text: str, message: str) -> None:
        """Проверяет, что текст отклонён с данным сообщением."""
        with self.assertRaises(TranslationError) as caught:
            parse(text)
        self.assertIn(message, str(caught.exception))

    def test_numbers(self) -> None:
        """Десятичные и неверные восьмеричные числа."""
        self.assert_error("#( 17 )", "decimal number '17' is not")
        self.assert_error("#( 0o78 )", "invalid octal number '0o78'")
        self.assert_error("0o", "invalid octal number '0o'")

    def test_names(self) -> None:
        """Имя только из букв и _."""
        self.assert_error("[ a1 => 0o1 ]", "invalid name 'a1'")

    def test_structure(self) -> None:
        """Скобки, запятые, стрелки, знаки."""
        self.assert_error("#( 0o1", "line 1, column 7: unexpected end")
        self.assert_error("[ a => 0o1 b => 0o2 ]",
                          "unexpected 'b', expected ',', ']'")
        self.assert_error("[ a 0o1 ]", "expected '=>'")
        self.assert_error("[ => 0o1 ]", "expected ']', name")
        self.assert_error("0o1\n$", "line 2, column 1: unexpected char")
        self.assert_error("#( 0o1 / 0o2 )", "unexpected character '/'")
        self.assert_error("[ a => 0o1,, ]", "unexpected ','")

    def test_context(self) -> None:
        """Сообщение показывает строку и стрелку под местом ошибки."""
        with self.assertRaises(TranslationError) as caught:
            parse("0o1\n#( x )")
        message = str(caught.exception)
        self.assertIn("line 2, column 4", message)
        self.assertIn("#( x )\n   ^", message)

    def test_repeated_key(self) -> None:
        """Повторный ключ в словаре."""
        self.assert_error("[ a => 0o1, a => 0o2 ]",
                          "line 1, column 13: key 'a' is repeated")

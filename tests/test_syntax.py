"""Тесты синтаксического разбора."""

import unittest

from src.errors import TranslationError
from src.syntax import parse


class ValueTest(unittest.TestCase):
    """Проверяет числа, массивы и комментарии."""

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

    def test_deep_nesting(self) -> None:
        """Массив в массиве на любую глубину."""
        self.assertEqual(parse("#( #( #( #( 0o7 ) ) ) )"), [[[[[7]]]]])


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

    def test_structure(self) -> None:
        """Скобки и недопустимые знаки."""
        self.assert_error("#( 0o1", "line 1, column 7: unexpected end")
        self.assert_error("#( 0o1 ) )", "unexpected ')'")
        self.assert_error("[ ]", "unexpected character '['")
        self.assert_error("0o1\n$", "line 2, column 1: unexpected char")
        self.assert_error("#( 0o1 / 0o2 )", "unexpected character '/'")

    def test_context(self) -> None:
        """Сообщение показывает строку и стрелку под местом ошибки."""
        with self.assertRaises(TranslationError) as caught:
            parse("0o1\n#( x )")
        message = str(caught.exception)
        self.assertIn("line 2, column 4", message)
        self.assertIn("#( x )\n   ^", message)

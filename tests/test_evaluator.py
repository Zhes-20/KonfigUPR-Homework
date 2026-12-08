"""Тесты вычислений: константы и выражения."""

import unittest

from src.errors import TranslationError
from src.evaluator import evaluate
from src.syntax import parse


def values(text: str) -> list:
    """Значения верхнего уровня после вычисления."""
    return evaluate(parse(text)).values


def single(expression: str, prefix: str = "") -> object:
    """Значение одного выражения."""
    return values(f"{prefix} {expression}")[-1]


class ConstantTest(unittest.TestCase):
    """Проверяет объявления."""

    def test_constants_not_in_output(self) -> None:
        """Константы существуют только на этапе трансляции."""
        self.assertEqual(values("global a = 0o1 #( $a$ )"), [[1]])
        self.assertEqual(values("global a = 0o1"), [])

    def test_constant_of_any_value(self) -> None:
        """Константа - число, массив или словарь, со вложенностью."""
        text = ("global a = [ x => #( 0o1 [ y => 0o2 ] ) ] "
                "global b = $a$ #( $b$ $a$ )")
        expected = {"x": [1, {"y": 2}]}
        self.assertEqual(values(text), [[expected, expected]])

    def test_errors(self) -> None:
        """Повтор, зарезервированное и необъявленное имя."""
        cases = {
            "global a = 0o1 global a = 0o2": "constant 'a' is already",
            "global len = 0o1": "'len' is a reserved word",
            "global global = 0o1": "'global' is a reserved word",
            "$b$": "line 1, column 2: constant 'b' is not declared",
            "global x = $y$ global y = 0o1": "'y' is not declared",
        }
        for text, message in cases.items():
            with self.assertRaises(TranslationError) as caught:
                evaluate(parse(text))
            self.assertIn(message, str(caught.exception))


class ExpressionTest(unittest.TestCase):
    """Проверяет операции, приоритет, len() и вложенность."""

    def test_operations(self) -> None:
        """Сложение, вычитание, умножение; десятичные числа в выражении."""
        self.assertEqual(single("$0o10 + 1$"), 9)
        self.assertEqual(single("$0o10 - 0o12$"), -2)
        self.assertEqual(single("$0o3 * 0o4$"), 12)
        self.assertEqual(single("$a + 1$", "global a = 0o7"), 8)

    def test_precedence(self) -> None:
        """Сначала умножение, скобки меняют порядок, слева направо."""
        self.assertEqual(single("$2 + 3 * 4$"), 14)
        self.assertEqual(single("$(2 + 3) * 4$"), 20)
        self.assertEqual(single("$10 - 3 - 2$"), 5)
        self.assertEqual(single("$((2))$"), 2)

    def test_len(self) -> None:
        """len() массива, словаря, константы и литерала."""
        self.assertEqual(single("$len(#( 0o1 0o2 #( ) ))$"), 3)
        self.assertEqual(single("$len([ a => 0o1, b => 0o2 ])$"), 2)
        self.assertEqual(single("$len(#( ))$"), 0)
        prefix = "global l = #( 0o1 0o2 0o3 )"
        self.assertEqual(single("$len(l) * 2 + len(l)$", prefix), 9)

    def test_nested(self) -> None:
        """Выражения в массиве в словаре и массивы внутри выражения."""
        text = ("global n = 0o2 "
                "[ a => #( $n$ [ b => $n * n$ ] ), "
                "c => $len(#( $n$ $n + 1$ ))$ ]")
        self.assertEqual(values(text), [{"a": [2, {"b": 4}], "c": 2}])

    def assert_fails(self, text: str, message: str) -> None:
        """Проверяет ошибку вычисления."""
        with self.assertRaises(TranslationError) as caught:
            values(text)
        self.assertIn(message, str(caught.exception))

    def test_errors(self) -> None:
        """Ошибки типов называют место в тексте."""
        self.assert_fails("$len(0o5)$", "len() needs an array")
        self.assert_fails("global l = #( 0o1 ) $l * 2$",
                          "'*' needs numbers, got an array")
        self.assert_fails("global d = [ a => 0o1 ] $d + 1$",
                          "'+' needs numbers, got a dictionary")
        self.assert_fails("$1 - #( )$", "line 1, column 2: '-' needs")

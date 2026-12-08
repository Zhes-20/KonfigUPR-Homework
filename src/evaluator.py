"""Вычисления на этапе трансляции: константы и выражения $...$.

Выражение записано в инфиксной форме: $port + 1$, $(a - b) * len(c)$.
Lark уже учёл приоритет: умножение выполняется раньше сложения и
вычитания, скобки меняют порядок. Здесь дерево выражения обходится
рекурсивно: сначала вычисляются операнды, потом операция.
"""

from dataclasses import dataclass, field
from typing import Callable, Dict, List

from lark import Token, Tree

from src.errors import TranslationError
from src.syntax import Declaration, Expression, position, where

RESERVED = ("global", "len")
OPERATIONS: Dict[str, Callable[[int, int], int]] = {
    "add": lambda left, right: left + right,
    "sub": lambda left, right: left - right,
    "mul": lambda left, right: left * right,
}
SIGNS = {"add": "+", "sub": "-", "mul": "*"}


@dataclass
class Result:
    """Итог трансляции: значения верхнего уровня по порядку."""

    values: List[object] = field(default_factory=list)


def place(node: object) -> str:
    """Место узла выражения в тексте для сообщения об ошибке."""
    line, column = position(node)
    return f"line {line}, column {column}"


class Evaluator:
    """Хранит таблицу констант и вычисляет значения."""

    def __init__(self) -> None:
        """Создаёт пустую таблицу констант."""
        self.constants: Dict[str, object] = {}

    def value(self, item: object) -> object:
        """Вычисляет значение: число, массив, словарь или выражение."""
        if isinstance(item, Expression):
            return self.node(item.tree)
        if isinstance(item, list):
            return [self.value(element) for element in item]
        if isinstance(item, dict):
            return {key: self.value(element) for key, element in item.items()}
        return item

    def node(self, item: object) -> object:
        """Вычисляет узел дерева выражения."""
        if not isinstance(item, Tree):
            return self.value(item)
        if item.data == "ref":
            return self.constant(item.children[0])
        if item.data == "length":
            return self.length(item)
        return self.operation(item)

    def constant(self, token: Token) -> object:
        """Значение константы по имени."""
        name = str(token)
        if name not in self.constants:
            raise TranslationError(
                f"{where(token)}: constant '{name}' is not declared"
            )
        return self.constants[name]

    def length(self, item: Tree) -> int:
        """len(): число элементов массива или словаря."""
        argument = self.node(item.children[1])
        if not isinstance(argument, (list, dict)):
            raise TranslationError(
                f"{place(item)}: len() needs an array or a dictionary, "
                "got a number"
            )
        return len(argument)

    def number(self, item: Tree, operand: object) -> int:
        """Проверяет, что операнд операции - число."""
        if not isinstance(operand, int):
            kind = "an array" if isinstance(operand, list) else "a dictionary"
            raise TranslationError(
                f"{place(item)}: '{SIGNS[item.data]}' needs numbers, "
                f"got {kind}"
            )
        return operand

    def operation(self, item: Tree) -> int:
        """Сложение, вычитание или умножение двух чисел."""
        left = self.number(item, self.node(item.children[0]))
        right = self.number(item, self.node(item.children[1]))
        return OPERATIONS[item.data](left, right)

    def declare(self, declaration: Declaration) -> None:
        """Объявляет константу; повторное объявление - ошибка."""
        name = str(declaration.name)
        if name in RESERVED:
            raise TranslationError(
                f"{where(declaration.name)}: '{name}' is a reserved word"
            )
        if name in self.constants:
            raise TranslationError(
                f"{where(declaration.name)}: constant '{name}' "
                "is already declared"
            )
        self.constants[name] = self.value(declaration.value)


def evaluate(statements: List[object]) -> Result:
    """Объявляет константы и вычисляет значения по порядку."""
    evaluator = Evaluator()
    result = Result()
    for statement in statements:
        if isinstance(statement, Declaration):
            evaluator.declare(statement)
        else:
            result.values.append(evaluator.value(statement))
    return result

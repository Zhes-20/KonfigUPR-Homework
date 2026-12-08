"""Синтаксический разбор текста с помощью библиотеки Lark.

Грамматика лежит в файле config.lark. Lark строит дерево разбора,
класс ToSyntax превращает его в объекты Python: число - int,
массив - list, словарь - dict.
"""

import os
import re
from typing import Dict, List, Tuple

from lark import Lark, Token, Transformer
from lark.exceptions import (
    UnexpectedCharacters,
    UnexpectedEOF,
    UnexpectedInput,
    UnexpectedToken,
    VisitError,
)

from src.errors import TranslationError

GRAMMAR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "config.lark")
OCTAL = 8
WORD = re.compile(r"[0-9A-Za-z_]+")
BAD_OCTAL = re.compile(r"0[oO][0-9A-Za-z_]*")
GOOD_OCTAL = re.compile(r"0[oO][0-7]+")
BAD_NAME = re.compile(r"[_a-zA-Z]+[0-9][0-9A-Za-z_]*")
DECIMAL = re.compile(r"[0-9]+")
READABLE = {
    "NUMBER": "number",
    "NAME": "name",
    "$END": "end of input",
}


def where(token: Token) -> str:
    """Место в тексте: строка и столбец."""
    return f"line {token.line}, column {token.column}"


class ToSyntax(Transformer):
    """Превращает дерево Lark в объекты Python."""

    def start(self, children: list) -> List[object]:
        """Весь текст: значения."""
        return list(children)

    def number(self, children: list) -> int:
        """Восьмеричное число 0o17."""
        return int(children[0][2:], OCTAL)

    def array(self, children: list) -> list:
        """Массив #( ... )."""
        return list(children)

    def pair(self, children: list) -> Tuple[Token, object]:
        """Пара имя => значение."""
        return children[0], children[1]

    def dict(self, children: list) -> Dict[str, object]:
        """Словарь [ имя => значение, ... ]; имена не повторяются."""
        result: Dict[str, object] = {}
        for name, value in (child for child in children if child):
            if str(name) in result:
                raise TranslationError(
                    f"{where(name)}: key '{name}' is repeated in dictionary"
                )
            result[str(name)] = value
        return result


def make_parser() -> Lark:
    """Создаёт LALR-парсер по грамматике из файла."""
    with open(GRAMMAR, encoding="utf-8") as source:
        return Lark(source.read(), parser="lalr", propagate_positions=True)


PARSER = make_parser()


def token_text(name: str) -> str:
    """Понятное название токена: число, имя или сам знак."""
    if name in READABLE:
        return READABLE[name]
    try:
        return f"'{PARSER.get_terminal(name).pattern.value}'"
    except KeyError:
        return name


def readable(names: set) -> str:
    """Список ожидаемых токенов понятными словами."""
    return ", ".join(sorted(token_text(name) for name in names))


def expected(error: UnexpectedInput) -> set:
    """Токены, которые могли стоять на месте ошибки."""
    interactive = getattr(error, "interactive_parser", None)
    if interactive is not None:
        return set(interactive.accepts())
    return set(error.expected)


def word_at(text: str, position: int) -> str:
    """Слово из букв, цифр и _, в котором стоит позиция."""
    start = position
    while start > 0 and WORD.match(text[start - 1]):
        start -= 1
    found = WORD.match(text, start)
    return found.group() if found else ""


def bad_word(error: UnexpectedInput, text: str) -> str:
    """Сообщение о неверном числе или имени в месте ошибки."""
    position = getattr(error, "pos_in_stream", None)
    if at_end(error) or position is None or position >= len(text):
        return ""
    word = word_at(text, position)
    if BAD_OCTAL.fullmatch(word) and not GOOD_OCTAL.fullmatch(word):
        return f"invalid octal number '{word}', digits must be 0-7"
    if BAD_NAME.fullmatch(word):
        return f"invalid name '{word}', names contain only letters and _"
    if DECIMAL.fullmatch(word):
        return (f"decimal number '{word}' is not allowed, "
                "numbers are octal like 0o17")
    return ""


def describe(error: UnexpectedInput, text: str) -> str:
    """Суть синтаксической ошибки."""
    problem = bad_word(error, text)
    if problem:
        return problem
    if isinstance(error, UnexpectedCharacters):
        return f"unexpected character '{error.char}'"
    if isinstance(error, UnexpectedEOF):
        return "unexpected end of input, expected " + readable(expected(error))
    token = error.token
    found = READABLE["$END"] if token.type == "$END" else f"'{token}'"
    return f"unexpected {found}, expected {readable(expected(error))}"


def at_end(error: UnexpectedInput) -> bool:
    """Ошибка случилась в конце текста."""
    if isinstance(error, UnexpectedEOF):
        return True
    return isinstance(error, UnexpectedToken) and error.token.type == "$END"


def end_context(text: str) -> tuple:
    """Строка, столбец и фрагмент для ошибки в конце текста."""
    lines = text.rstrip("\n").split("\n")
    last = lines[-1]
    return len(lines), len(last) + 1, f"{last}\n{' ' * len(last)}^"


def syntax_error(error: UnexpectedInput, text: str) -> TranslationError:
    """Сообщение с номером строки, столбцом и фрагментом текста."""
    if at_end(error):
        line, column, context = end_context(text)
    else:
        line, column = error.line, error.column
        context = error.get_context(text).rstrip("\n")
    where_text = f"syntax error at line {line}, column {column}"
    return TranslationError(
        f"{where_text}: {describe(error, text)}\n{context}"
    )


def parse(text: str) -> List[object]:
    """Разбирает текст и возвращает список значений."""
    try:
        tree = PARSER.parse(text)
    except UnexpectedInput as error:
        raise syntax_error(error, text) from None
    try:
        return ToSyntax().transform(tree)
    except VisitError as error:
        raise error.orig_exc from None

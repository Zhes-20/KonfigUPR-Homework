"""Точка входа: python -m src.main -i вход.conf -o выход.yaml.

Текст на учебном конфигурационном языке читается из файла, путь
к которому задан ключом -i. Результат в формате YAML записывается
в файл, путь к которому задан ключом -o.
"""

import argparse
import os
import sys
from typing import List

from src.errors import TranslationError
from src.evaluator import evaluate
from src.syntax import parse
from src.yaml_writer import to_yaml

FAILURE = 1


def make_parser() -> argparse.ArgumentParser:
    """Описание ключей командной строки."""
    parser = argparse.ArgumentParser(
        prog="confyaml",
        description="Translate the training configuration language "
                    "to YAML.",
    )
    parser.add_argument(
        "-i", "--input", required=True, metavar="FILE",
        help="path to the input file in the configuration language",
    )
    parser.add_argument(
        "-o", "--output", required=True, metavar="FILE",
        help="path to the output YAML file",
    )
    return parser


def read_input(path: str) -> str:
    """Читает входной файл в UTF-8."""
    try:
        with open(path, encoding="utf-8-sig") as source:
            return source.read()
    except (OSError, UnicodeDecodeError) as error:
        raise TranslationError(f"cannot read {path}: {error}") from None


def translate(text: str) -> str:
    """Переводит текст конфигурации в YAML."""
    return to_yaml(evaluate(parse(text)).values)


def write_output(path: str, document: str) -> None:
    """Записывает YAML в файл, создавая папки."""
    folder = os.path.dirname(path)
    try:
        if folder:
            os.makedirs(folder, exist_ok=True)
        with open(path, "w", encoding="utf-8") as target:
            target.write(document)
    except OSError as error:
        raise TranslationError(f"cannot write {path}: {error}") from None


def run(arguments: List[str]) -> int:
    """Транслирует входной файл в YAML; возвращает код завершения."""
    options = make_parser().parse_args(arguments)
    try:
        document = translate(read_input(options.input))
        write_output(options.output, document)
    except TranslationError as error:
        print(f"error: {error}", file=sys.stderr)
        return FAILURE
    print(f"saved: {options.output}")
    return 0


def main() -> None:
    """Запуск из командной строки."""
    sys.exit(run(sys.argv[1:]))


if __name__ == "__main__":
    main()

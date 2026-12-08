"""Тесты запуска: файлы, сообщения об ошибках, примеры."""

import io
import os
import shutil
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

import yaml

from src.main import run

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXAMPLES = os.path.join(ROOT, "examples")


class MainTest(unittest.TestCase):
    """Проверяет программу целиком."""

    def folder(self) -> str:
        """Временная папка, удаляемая после теста."""
        path = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, path, ignore_errors=True)
        return path

    def write(self, text: str) -> str:
        """Входной файл с текстом."""
        path = os.path.join(self.folder(), "input.conf")
        with open(path, "w", encoding="utf-8") as target:
            target.write(text)
        return path

    def launch(self, source: str, target: str) -> tuple:
        """Запускает трансляцию; возвращает код, вывод и ошибки."""
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = run(["-i", source, "-o", target])
        return code, out.getvalue(), err.getvalue()

    def test_writes_file(self) -> None:
        """YAML записывается в файл, папки создаются."""
        target = os.path.join(self.folder(), "out", "result.yaml")
        code, out, _ = self.launch(self.write("[ a => 0o12 ]"), target)
        self.assertEqual(code, 0)
        self.assertIn("saved:", out)
        with open(target, encoding="utf-8") as source:
            self.assertEqual(source.read(), "a: 10\n")

    def test_errors(self) -> None:
        """Ошибка: код 1, сообщение, файла нет; нет входного файла."""
        target = os.path.join(self.folder(), "result.yaml")
        code, _, err = self.launch(self.write("$b$"), target)
        self.assertEqual(code, 1)
        self.assertIn("error: line 1", err)
        self.assertFalse(os.path.exists(target))
        missing = os.path.join(self.folder(), "missing.conf")
        self.assertIn("cannot read", self.launch(missing, target)[2])

    def test_examples(self) -> None:
        """Все примеры переводятся в правильный YAML."""
        names = [name for name in os.listdir(EXAMPLES)
                 if name.endswith(".conf")]
        self.assertGreaterEqual(len(names), 3)
        for name in names:
            target = os.path.join(self.folder(), name + ".yaml")
            code, _, err = self.launch(os.path.join(EXAMPLES, name), target)
            self.assertEqual(code, 0, err)
            with open(target, encoding="utf-8") as source:
                self.assertIsInstance(yaml.safe_load(source), dict)

    def translated(self, name: str) -> dict:
        """Результат трансляции примера из examples."""
        target = os.path.join(self.folder(), name + ".yaml")
        self.launch(os.path.join(EXAMPLES, name + ".conf"), target)
        with open(target, encoding="utf-8") as source:
            return yaml.safe_load(source)

    def test_domain_values(self) -> None:
        """Три примера из разных областей дают ожидаемые числа."""
        server = self.translated("web_service")["server"]
        self.assertEqual((server["port"], server["admin_port"]), (8000, 8080))
        self.assertEqual(server["max_connections"], 16384)
        home = self.translated("smart_home")
        self.assertEqual(home["heating"]["night"], 18)
        self.assertEqual((home["room_count"], home["sensor_slots"]), (3, 12))
        pipeline = self.translated("ci_pipeline")["pipeline"]
        self.assertEqual(pipeline["total_limit"], 10800)
        self.assertEqual(pipeline["stage_count"], 3)

    def test_error_examples(self) -> None:
        """Каждый пример из examples/errors даёт ошибку."""
        folder = os.path.join(EXAMPLES, "errors")
        names = sorted(os.listdir(folder))
        self.assertTrue(names)
        for name in names:
            target = os.path.join(self.folder(), "e.yaml")
            code, _, err = self.launch(os.path.join(folder, name), target)
            self.assertEqual(code, 1, name)
            self.assertIn("error:", err)

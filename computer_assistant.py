"""A small, safety-first desktop assistant controlled from the terminal.

The program deliberately accepts a compact set of Russian commands rather than
executing arbitrary shell text.  Use ``--dry-run`` first to inspect the plan.
"""

from __future__ import annotations

import argparse
import importlib
import re
import time
import webbrowser
from dataclasses import dataclass
from typing import Callable, Sequence


@dataclass(frozen=True)
class Action:
    """One explicit desktop operation the assistant may perform."""

    name: str
    arguments: tuple[object, ...] = ()

    def description(self) -> str:
        values = ", ".join(map(str, self.arguments))
        return f"{self.name}({values})" if values else self.name


class CommandParser:
    """Translate a few predictable Russian requests to safe actions."""

    def parse(self, request: str) -> list[Action]:
        text = request.strip()
        lowered = text.lower()

        if match := re.fullmatch(r"(?:открой|открыть)\s+(https?://\S+)", text, re.I):
            return [Action("open_url", (match.group(1),))]
        if match := re.fullmatch(r"(?:напиши|введи)\s+(.+)", text, re.I):
            return [Action("write", (match.group(1),))]
        if match := re.fullmatch(r"(?:клик|нажми)\s+(\d+)\s*[,: ]\s*(\d+)", lowered):
            return [Action("click", (int(match.group(1)), int(match.group(2))))]
        if match := re.fullmatch(r"(?:прокрути|скролл)\s+(-?\d+)", lowered):
            return [Action("scroll", (int(match.group(1)),))]
        if match := re.fullmatch(r"(?:горячая клавиша|клавиши)\s+([a-z0-9+]+)", lowered):
            keys = tuple(part for part in match.group(1).split("+") if part)
            return [Action("hotkey", keys)]
        if lowered in {"скриншот", "сделай скриншот"}:
            return [Action("screenshot", ("screenshot.png",))]
        if match := re.fullmatch(r"(?:подожди|жди)\s+(\d+(?:\.\d+)?)", lowered):
            return [Action("wait", (float(match.group(1)),))]
        raise ValueError(
            "Не понял команду. Примеры: «открой https://example.com», «напиши привет», "
            "«клик 200 300», «горячая клавиша ctrl+l», «скриншот»."
        )


class DesktopExecutor:
    """Execute an approved action using pyautogui only when needed."""

    def __init__(self, gui_module: object | None = None) -> None:
        self._gui_module = gui_module

    def _gui(self) -> object:
        if self._gui_module is None:
            try:
                self._gui_module = importlib.import_module("pyautogui")
            except ModuleNotFoundError as error:
                raise RuntimeError("Установите зависимость: pip install -r requirements.txt") from error
        return self._gui_module

    def execute(self, action: Action) -> None:
        if action.name == "open_url":
            webbrowser.open(str(action.arguments[0]), new=2)
        elif action.name == "write":
            self._gui().write(str(action.arguments[0]), interval=0.03)
        elif action.name == "click":
            self._gui().click(*action.arguments)
        elif action.name == "scroll":
            self._gui().scroll(*action.arguments)
        elif action.name == "hotkey":
            self._gui().hotkey(*action.arguments)
        elif action.name == "screenshot":
            self._gui().screenshot(str(action.arguments[0]))
        elif action.name == "wait":
            time.sleep(float(action.arguments[0]))
        else:  # Defensive guard if a new parser action is introduced.
            raise ValueError(f"Неподдерживаемое действие: {action.name}")


def run_request(
    request: str,
    *,
    dry_run: bool = False,
    confirm: Callable[[str], str] = input,
    executor: DesktopExecutor | None = None,
) -> list[Action]:
    """Show the plan, obtain confirmation, and execute it when approved."""
    actions = CommandParser().parse(request)
    print("План:")
    for action in actions:
        print(f"  - {action.description()}")
    if dry_run:
        print("Режим проверки: ничего не выполнено.")
        return actions
    answer = confirm("Выполнить этот план? [y/N]: ").strip().lower()
    if answer not in {"y", "yes", "д", "да"}:
        print("Отменено.")
        return actions
    worker = executor or DesktopExecutor()
    for action in actions:
        worker.execute(action)
    print("Готово.")
    return actions


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Безопасный помощник управления компьютером")
    parser.add_argument("request", help="Команда на русском языке")
    parser.add_argument("--dry-run", action="store_true", help="Показать план без выполнения")
    args = parser.parse_args(argv)
    try:
        run_request(args.request, dry_run=args.dry_run)
    except (RuntimeError, ValueError) as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

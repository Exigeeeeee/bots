import unittest

from computer_assistant import Action, CommandParser, run_request


class RecordingExecutor:
    def __init__(self):
        self.actions = []

    def execute(self, action):
        self.actions.append(action)


class CommandParserTests(unittest.TestCase):
    def test_parses_supported_commands(self):
        parser = CommandParser()
        self.assertEqual(parser.parse("открой https://example.com"), [Action("open_url", ("https://example.com",))])
        self.assertEqual(parser.parse("клик 12, 34"), [Action("click", (12, 34))])
        self.assertEqual(parser.parse("горячая клавиша ctrl+l"), [Action("hotkey", ("ctrl", "l"))])

    def test_rejects_unknown_command(self):
        with self.assertRaises(ValueError):
            CommandParser().parse("удали все файлы")

    def test_dry_run_never_executes(self):
        executor = RecordingExecutor()
        run_request("напиши привет", dry_run=True, executor=executor)
        self.assertEqual(executor.actions, [])

    def test_confirmation_is_required(self):
        executor = RecordingExecutor()
        run_request("напиши привет", confirm=lambda _: "нет", executor=executor)
        self.assertEqual(executor.actions, [])
        run_request("напиши привет", confirm=lambda _: "да", executor=executor)
        self.assertEqual(executor.actions, [Action("write", ("привет",))])


if __name__ == "__main__":
    unittest.main()

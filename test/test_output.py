import sys
from pathlib import Path
from unittest.mock import Mock, patch

import pytest


@pytest.fixture
def command(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]))
    with patch.dict(sys.modules, sublime=Mock(), better_settings=Mock()):
        from lib.command import Command

        cmd = Command(Mock(), {})
        cmd._target_view = Mock()
        cmd._tool = Mock(shell=False)
        cmd._tool.input.mode = "none"
        cmd._tool.output.codec = "latin-1"
        cmd._working_directory = None
        yield cmd


@pytest.mark.parametrize("mode", ["tmpfile-path", "tmpfile-pipe"])
def test_file_output_appends_text(command, mode):
    data = b"caf\xe9\r\nsecond line"
    args = [sys.executable, "-c"]
    if mode == "tmpfile-path":
        args.append(
            "import sys; from pathlib import Path; Path(sys.argv[1]).write_bytes(%r)"
            % data
        )
        args.append("$[toolrunner_output_file]")
    else:
        args.append("import sys; sys.stdout.buffer.write(%r)" % data)
    command._tool.get_command_array.return_value = args
    command._tool.output.mode = mode
    command._create_command_line()
    try:
        command._run_process()
        with command._stdout:
            assert command._process.wait(timeout=10) == 0
        command._write_output()
        command._target_view.run_command.assert_called_once_with(
            "append", {"characters": "café\nsecond line"}
        )
    finally:
        command._clean()


def test_empty_output_file(command, tmp_path):
    output = tmp_path / "empty"
    output.touch()
    command._output_file = str(output)
    command._write_output()
    command._target_view.run_command.assert_called_once_with(
        "append", {"characters": ""}
    )


def test_pipe_output_does_not_append_twice(command):
    command._tool.output.mode = "pipe"
    command._write_output()
    command._target_view.run_command.assert_not_called()

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, patch

import pytest

from app.sandbox import ValidationRunner


def test_sandbox_requires_python_manifest(tmp_path):
    runner = ValidationRunner(str(tmp_path))
    with pytest.raises(ValueError, match="pyproject.toml or requirements.txt"):
        asyncio.run(runner.validate())


def test_sandbox_handles_missing_docker(tmp_path):
    (tmp_path / "requirements.txt").write_text("pytest>=8\n", encoding="utf-8")
    runner = ValidationRunner(str(tmp_path))
    with patch("asyncio.create_subprocess_exec", side_effect=FileNotFoundError):
        with pytest.raises(RuntimeError, match="Docker is required"):
            asyncio.run(runner.validate())


def test_sandbox_uses_hardened_readonly_docker_command(tmp_path):
    (tmp_path / "pyproject.toml").write_text("[tool.pytest.ini_options]\n", encoding="utf-8")
    runner = ValidationRunner(str(tmp_path))

    fake_proc = AsyncMock()
    fake_proc.communicate = AsyncMock(return_value=(b"1 passed\n", None))
    fake_proc.returncode = 0

    captured_args: list[str] = []

    async def fake_exec(*args, **_kwargs):
        captured_args.extend(args)
        return fake_proc

    with patch("asyncio.create_subprocess_exec", side_effect=fake_exec):
        result = asyncio.run(runner.validate())

    assert result.passed is True
    assert "--network=none" in captured_args
    assert "--read-only" in captured_args
    assert "--cap-drop=ALL" in captured_args
    assert "--security-opt=no-new-privileges" in captured_args
    assert captured_args[-4:] == ["python", "-m", "pytest", "-q"]

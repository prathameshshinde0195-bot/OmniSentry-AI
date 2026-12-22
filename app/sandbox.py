from __future__ import annotations

import asyncio
import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ValidationResult:
    passed: bool
    return_code: int
    output: str


class ValidationRunner:
    """Runs a fixed test command in a read-only Docker container; never executes AI patches."""

    def __init__(self, repository: str = ".", timeout_seconds: int = 90) -> None:
        self.repository = Path(repository).resolve()
        self.timeout_seconds = timeout_seconds

    async def validate(self) -> ValidationResult:
        if not (self.repository / "pyproject.toml").exists() and not (self.repository / "requirements.txt").exists():
            raise ValueError("Repository must contain pyproject.toml or requirements.txt")
        args = ["docker", "run", "--rm", "--network=none", "--read-only", "--cap-drop=ALL", "--security-opt=no-new-privileges", "--pids-limit=128", "--memory=512m", "--cpus=1", "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m", "-v", f"{self.repository}:/workspace:ro", "-w", "/workspace", "python:3.11-slim", "python", "-m", "pytest", "-q"]
        try:
            process = await asyncio.create_subprocess_exec(*args, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
            output, _ = await asyncio.wait_for(process.communicate(), timeout=self.timeout_seconds)
        except FileNotFoundError as exc:
            raise RuntimeError("Docker is required for isolated validation") from exc
        except TimeoutError:
            process.kill()
            await process.wait()
            return ValidationResult(False, 124, "Validation timed out")
        text = output.decode("utf-8", errors="replace")[-12000:]
        return ValidationResult(process.returncode == 0, process.returncode or 0, text)

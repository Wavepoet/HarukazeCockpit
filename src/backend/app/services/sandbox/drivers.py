"""Language execution drivers for Agent Multi-Language Execution Sandbox."""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.services.sandbox.schemas import LanguageType, SandboxExecutionError


class BaseLanguageDriver(ABC):
    """Abstract base driver for sandbox language execution."""

    language: LanguageType
    script_filename: str

    @abstractmethod
    def build_command(self, script_path: str | None = None) -> list[str]:
        """Assemble command array for executing a script file."""
        ...

    @abstractmethod
    def build_inline_command(self, code: str) -> list[str]:
        """Assemble command array for executing inline code string."""
        ...

    @abstractmethod
    def get_default_env(self) -> dict[str, str]:
        """Return language-specific default environment variables."""
        ...


class PythonDriver(BaseLanguageDriver):
    """Execution driver for Python 3.12 scripts."""

    language = LanguageType.PYTHON
    script_filename = "script.py"

    def build_command(self, script_path: str | None = None) -> list[str]:
        target = script_path or f"/workspace/{self.script_filename}"
        return ["python3", "-u", target]

    def build_inline_command(self, code: str) -> list[str]:
        return ["python3", "-u", "-c", code]

    def get_default_env(self) -> dict[str, str]:
        return {
            "PYTHONUNBUFFERED": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
        }


class BashDriver(BaseLanguageDriver):
    """Execution driver for Bash batch scripts.

    Enforces non-interactive execution, ignoring user/system profiles (--noprofile --norc),
    and strictly aborts on any intermediate pipe errors (-e -o pipefail).
    """

    language = LanguageType.BASH
    script_filename = "script.sh"

    def build_command(self, script_path: str | None = None) -> list[str]:
        target = script_path or f"/workspace/{self.script_filename}"
        return ["bash", "--noprofile", "--norc", "-e", "-o", "pipefail", target]

    def build_inline_command(self, code: str) -> list[str]:
        return ["bash", "--noprofile", "--norc", "-e", "-o", "pipefail", "-c", code]

    def get_default_env(self) -> dict[str, str]:
        return {}


_DRIVERS: dict[LanguageType, BaseLanguageDriver] = {
    LanguageType.PYTHON: PythonDriver(),
    LanguageType.BASH: BashDriver(),
}


def get_driver(language: LanguageType | str) -> BaseLanguageDriver:
    """Retrieve the corresponding language driver instance.

    Args:
        language: LanguageType enum or string representation ('python', 'bash').

    Returns:
        BaseLanguageDriver instance.

    Raises:
        SandboxExecutionError: If language is not supported.
    """
    if isinstance(language, str):
        try:
            language = LanguageType(language.lower())
        except ValueError:
            raise SandboxExecutionError(
                f"Unsupported sandbox execution language: '{language}'. "
                f"Supported: {[l.value for l in LanguageType]}"
            )

    driver = _DRIVERS.get(language)
    if not driver:
        raise SandboxExecutionError(f"No driver registered for language: '{language}'")
    return driver

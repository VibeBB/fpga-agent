from __future__ import annotations

import importlib.util
import io
import json
import subprocess
from pathlib import Path
from types import ModuleType
from typing import cast
from unittest.mock import Mock

import pytest

LAUNCHER = Path(__file__).resolve().parents[1] / "plugins" / "fpga" / "scripts" / "fpga_launcher.py"


def _docker_which(_command: str) -> str:
    return "docker"


def _launcher_module() -> ModuleType:
    spec = importlib.util.spec_from_file_location("fpga_launcher", LAUNCHER)
    if spec is None or spec.loader is None:
        raise AssertionError("could not load fpga_launcher")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_launcher_inspect_timeout_does_not_pull(monkeypatch: pytest.MonkeyPatch) -> None:
    launcher = _launcher_module()
    run = Mock(side_effect=subprocess.TimeoutExpired("docker image inspect", timeout=30))
    monkeypatch.setattr(launcher.shutil, "which", _docker_which)
    monkeypatch.setattr(launcher.subprocess, "run", run)

    with pytest.raises(RuntimeError, match="docker image inspect timed out after 30s"):
        launcher._ensure_image("fpga-tools:ci", pull=True)

    assert run.call_count == 1
    assert run.call_args.kwargs["timeout"] == 30


def test_launcher_pull_timeout_is_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    launcher = _launcher_module()
    run = Mock(
        side_effect=[
            subprocess.CompletedProcess(["docker", "image", "inspect"], returncode=1),
            subprocess.TimeoutExpired("docker pull", timeout=900),
        ]
    )
    monkeypatch.setattr(launcher.shutil, "which", _docker_which)
    monkeypatch.setattr(launcher.subprocess, "run", run)

    with pytest.raises(RuntimeError, match="docker pull timed out after 900s"):
        launcher._ensure_image("fpga-tools:ci", pull=True)

    assert run.call_count == 2
    assert run.call_args_list[0].kwargs["timeout"] == 30
    assert run.call_args_list[1].kwargs["timeout"] == 900


def _main_module(
    monkeypatch: pytest.MonkeyPatch,
    argv: list[str],
    *,
    inside_image: bool = False,
    pin: str | None = None,
) -> tuple[ModuleType, list[list[str]]]:
    launcher = _launcher_module()
    monkeypatch.setattr(launcher.sys, "argv", ["fpga_launcher.py", *argv])

    def fake_pin(_root: Path, *, require_cache: bool = False) -> object:
        if pin is None:
            return None
        return {"ref": pin, "image": None, "digest": None, "attestation": None}

    monkeypatch.setattr(launcher, "image_pin", fake_pin)

    def fake_source(_root: Path, *, prefer_checkout: bool = False) -> Path:
        return Path("/src")

    monkeypatch.setattr(launcher, "resolve_source", fake_source)
    monkeypatch.setattr(launcher, "running_inside_tools_image", lambda: inside_image)
    exec_calls: list[list[str]] = []

    def record_exec(*args: object) -> None:
        command = args[1]
        assert isinstance(command, (list, tuple))
        exec_calls.append([str(x) for x in cast(list[object], command)])

    monkeypatch.setattr(launcher.os, "execvpe", record_exec, raising=True)
    monkeypatch.setattr(launcher.os, "execvp", record_exec, raising=True)
    return launcher, exec_calls


def test_launcher_fails_closed_without_image(monkeypatch: pytest.MonkeyPatch) -> None:
    for argv in (["gates", "x.fpga.json"], ["doctor"]):
        launcher, exec_calls = _main_module(monkeypatch, argv)
        monkeypatch.setattr(launcher.shutil, "which", _docker_which)
        assert launcher.main() == 1
        assert exec_calls == []


def test_mcp_listing_fails_closed_without_image(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    launcher, exec_calls = _main_module(monkeypatch, ["mcp_server"])
    monkeypatch.setattr(launcher.shutil, "which", _docker_which)
    request = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
    monkeypatch.setattr(launcher.sys, "stdin", io.StringIO(json.dumps(request) + "\n"))
    run = Mock()
    monkeypatch.setattr(launcher.workspace_broker, "run_worker", run)
    assert launcher.main() == 0
    assert json.loads(capsys.readouterr().out)["error"]["message"] == "no tools image is pinned"
    assert exec_calls == []
    run.assert_not_called()


def test_launcher_fail_closed_warn_exits_zero(monkeypatch: pytest.MonkeyPatch) -> None:
    launcher, exec_calls = _main_module(monkeypatch, ["doctor", "--warn"])
    monkeypatch.setattr(launcher.shutil, "which", _docker_which)
    assert launcher.main() == 0
    assert exec_calls == []


def test_launcher_reports_local_runtime_before_resolving_pin(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    launcher, exec_calls = _main_module(monkeypatch, ["prewarm", "--warn"])

    def no_docker(_command: str) -> None:
        return None

    def no_pin_lookup(_root: Path) -> None:
        pytest.fail("resolved pin before checking for Docker")

    monkeypatch.setattr(launcher.shutil, "which", no_docker)
    monkeypatch.setattr(launcher, "_inside_conversation_container", lambda: True)
    monkeypatch.setattr(launcher, "image_pin", no_pin_lookup)
    assert launcher.main() == 0
    assert "set the conversation runtime to local" in capsys.readouterr().err
    assert exec_calls == []


def test_launcher_prewarm_without_pin_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    launcher, _ = _main_module(monkeypatch, ["prewarm"])
    monkeypatch.setattr(launcher.shutil, "which", _docker_which)
    assert launcher.main() == 1


def test_launcher_runs_in_process_inside_tools_image(monkeypatch: pytest.MonkeyPatch) -> None:
    launcher, exec_calls = _main_module(monkeypatch, ["gates", "x.fpga.json"], inside_image=True)
    assert launcher.main() == 0
    assert len(exec_calls) == 1
    assert exec_calls[0][1:] == ["-m", "fpga.cli", "gates", "x.fpga.json"]


def test_launcher_program_stays_on_host(monkeypatch: pytest.MonkeyPatch) -> None:
    launcher, exec_calls = _main_module(
        monkeypatch, ["program", "x.fpga.json"], pin="fpga-tools:ci"
    )
    assert launcher.main() == 0
    assert len(exec_calls) == 1
    assert exec_calls[0][0] != "docker"
    assert exec_calls[0][1:] == ["-m", "fpga.cli", "program", "x.fpga.json"]


def test_container_user_rootless(monkeypatch: pytest.MonkeyPatch) -> None:
    """Rootless daemons get 0:0 — the host uid maps to an unusable subuid."""
    import os

    module = _launcher_module()
    monkeypatch.setattr(
        module,
        "_docker_info_security_options",
        lambda: '["name=seccomp,profile=builtin","name=rootless","name=cgroupns"]',
    )
    assert module._container_user() == "0:0"
    argv = module.docker_argv(image="img", source=None, inner_argv=["doctor"])
    assert argv[argv.index("--user") + 1] == "0:0"
    monkeypatch.setattr(module, "_docker_info_security_options", lambda: None)
    assert module._container_user() == f"{os.getuid()}:{os.getgid()}"

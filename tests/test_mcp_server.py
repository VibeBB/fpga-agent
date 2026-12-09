from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

import mcp.types
import pytest

from fpga import cli, mcp_server, service


def _call_result(name: str, arguments: dict[str, object]) -> mcp.types.CallToolResult:
    async def invoke() -> mcp.types.CallToolResult:
        result = await mcp_server.call_tool(
            None, mcp.types.CallToolRequestParams(name=name, arguments=arguments)
        )
        assert isinstance(result, mcp.types.CallToolResult)
        return result

    return asyncio.run(invoke())


def _payload(result: mcp.types.CallToolResult) -> dict[str, Any]:
    assert result.content
    assert isinstance(result.content[0], mcp.types.TextContent)
    return json.loads(result.content[0].text)


def test_profile_summary_and_full_profile(capsys: pytest.CaptureFixture[str]) -> None:
    arguments: dict[str, object] = {"profile": "ice40-up5k-sg48"}
    summary = _payload(_call_result("fpga_profile", arguments))
    full = _payload(_call_result("fpga_profile", {**arguments, "full": True}))
    assert summary["verdict"] == full["verdict"] == "pass"
    assert "pins" not in summary
    assert summary["pin_count"] == len(full["pins"])
    assert cli.main(["profile", "ice40-up5k-sg48", "--summary"]) == 0
    assert json.loads(capsys.readouterr().out) == summary
    assert cli.main(["profile", "ice40-up5k-sg48"]) == 0
    assert json.loads(capsys.readouterr().out) == full


def test_unknown_tool_returns_transport_error() -> None:
    result = _call_result("fpga_missing", {})
    assert result.is_error is True
    assert _payload(result) == {
        "verdict": "fail",
        "detail": "unknown tool fpga_missing",
        "error_type": "unknown_tool",
    }


def test_handler_exception_returns_transport_error(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail_doctor() -> service.Json:
        raise RuntimeError("handler failed")

    monkeypatch.setattr(service, "doctor_payload", fail_doctor)
    result = _call_result("fpga_doctor", {})
    assert result.is_error is True
    assert _payload(result) == {
        "verdict": "fail",
        "detail": "fpga_doctor error: handler failed",
        "error_type": "RuntimeError",
    }


@pytest.mark.parametrize("verdict", ["fail", "unknown"])
def test_gate_verdicts_are_not_transport_errors(
    verdict: str, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("OPENHANDS_PROJECT_DIR", str(tmp_path))

    def gate_result(_contract_path: Path) -> service.Json:
        return {"verdict": verdict}

    monkeypatch.setattr(service, "validate_payload", gate_result)
    result = _call_result("fpga_validate", {"contract_path": "design.fpga.json"})
    assert result.is_error is False
    assert _payload(result)["verdict"] == verdict


def test_mcp_contains_relative_paths(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("OPENHANDS_PROJECT_DIR", str(tmp_path))
    selected = tmp_path / "selected"
    selected.mkdir()
    captured: dict[str, Path | None] = {}

    def capture_gates(
        contract_path: Path, out_dir: Path | None, *, full: bool, root: Path | None = None
    ) -> service.Json:
        captured["contract_path"] = contract_path
        captured["out_dir"] = out_dir
        assert root == selected
        assert full is False
        return {"verdict": "unknown"}

    monkeypatch.setattr(service, "gates_payload", capture_gates)
    result = _call_result(
        "fpga_check",
        {
            "workspace": str(selected),
            "contract_path": "contracts/device.fpga.json",
            "out_dir": "reports",
        },
    )
    assert result.is_error is False
    assert captured == {
        "contract_path": selected / "contracts" / "device.fpga.json",
        "out_dir": selected / "reports",
    }


def test_mcp_accepts_absolute_contract_inside_workspace(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("OPENHANDS_PROJECT_DIR", str(tmp_path))
    captured: dict[str, Path] = {}

    def capture_validate(contract_path: Path) -> service.Json:
        captured["contract_path"] = contract_path
        return {"verdict": "pass"}

    monkeypatch.setattr(service, "validate_payload", capture_validate)
    contract_path = tmp_path / "contracts" / "device.fpga.json"
    result = _call_result("fpga_validate", {"contract_path": str(contract_path)})
    assert result.is_error is False
    assert captured == {"contract_path": contract_path}


@pytest.mark.parametrize("contract_path", ["../outside.fpga.json", "/tmp/outside.fpga.json"])
def test_mcp_rejects_contract_outside_workspace(
    contract_path: str, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("OPENHANDS_PROJECT_DIR", str(tmp_path))
    result = _call_result("fpga_validate", {"contract_path": contract_path})
    assert result.is_error is True
    assert _payload(result)["error_type"] == "ValueError"
    assert "path is outside the workspace" in _payload(result)["detail"]


def test_mcp_rejects_out_dir_outside_workspace(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("OPENHANDS_PROJECT_DIR", str(tmp_path))
    result = _call_result(
        "fpga_check",
        {
            "workspace": str(tmp_path),
            "contract_path": "design.fpga.json",
            "out_dir": str(tmp_path.parent / "outside-reports"),
        },
    )
    assert result.is_error is True
    assert _payload(result)["error_type"] == "ValueError"
    assert "path is outside the workspace" in _payload(result)["detail"]


def test_report_writer_requires_workspace(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENHANDS_PROJECT_DIR", str(tmp_path))
    result = _call_result("fpga_check", {"contract_path": "design.json"})
    assert result.is_error is True
    assert any(
        "'workspace' is a required property" in block.text
        for block in result.content
        if isinstance(block, mcp.types.TextContent)
    )

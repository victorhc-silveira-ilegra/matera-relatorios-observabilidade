"""Exercita o orquestrador, os gates e a entrada de compatibilidade."""

import importlib
import json
import runpy
import shutil
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from types import ModuleType
from unittest.mock import Mock

import pytest
from scripts.operations import clean_workspace as gate


@pytest.mark.parametrize("stage", ["lint", "security", "validate", "test", "build", "unsupported"])
def test_python_gate_dispatch(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, stage: str) -> None:
    original = gate.ROOT
    monkeypatch.setattr(gate, "ROOT", tmp_path)
    validate = Mock()
    monkeypatch.setattr(gate, "validate_structure", validate)
    calls: list[str] = []

    def execute(name: str, command: list[str], *, cwd: Path = original) -> None:
        calls.append(name)
        if name == "Pytest":
            report = Path(next(arg.split("json:", 1)[1] for arg in command if arg.startswith("--cov-report=json:")))
            report.write_text(
                json.dumps(
                    {
                        "meta": {"branch_coverage": True},
                        "totals": {
                            "num_statements": 10,
                            "missing_lines": 0,
                            "missing_branches": 0,
                        },
                    }
                )
            )
        if name == "Build":
            (Path(command[-1]) / "fixture.whl").touch()
        if name == "Smoke do wheel instalado":
            assert cwd / "fixture.whl" == Path(command[-1]).parent / "fixture.whl"

    monkeypatch.setattr(gate, "run_step", execute)
    gate.run_python(stage)
    assert bool(calls) == (stage not in {"validate", "unsupported"})
    assert validate.called == (stage == "validate")
    if stage == "test":
        assert calls == ["Pytest", "Cobertura do diff", "Mutmut"]
    if stage == "build":
        assert (tmp_path / "dist/fixture.whl").is_file()


@pytest.mark.parametrize(
    ("branch", "total", "lines", "arcs"), [(False, 1, 0, 0), (True, 0, 0, 0), (True, 1, 1, 0), (True, 1, 0, 1)]
)
def test_python_gate_blocks_incomplete_application_coverage(
    monkeypatch: pytest.MonkeyPatch, branch: bool, total: int, lines: int, arcs: int
) -> None:
    run = Mock()

    def report(name: str, command: list[str]) -> None:
        run(name)
        output = Path(next(arg.split("json:", 1)[1] for arg in command if arg.startswith("--cov-report=json:")))
        output.write_text(
            json.dumps(
                {
                    "meta": {"branch_coverage": branch},
                    "totals": {
                        "num_statements": total,
                        "missing_lines": lines,
                        "missing_branches": arcs,
                    },
                }
            )
        )

    monkeypatch.setattr(gate, "run_step", report)
    with pytest.raises(RuntimeError, match="deve ser 100%"):
        gate.run_python("test")
    run.assert_called_once_with("Pytest")


def test_structure_rejects_missing_and_oversized_files(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    gate.validate_structure()
    monkeypatch.setattr(gate, "ROOT", tmp_path)
    with pytest.raises(SystemExit, match="arquivo obrigatorio ausente"):
        gate.validate_structure()
    app = tmp_path / "app"
    app.mkdir()
    (app / "large.py").write_text("x\n" * (gate.MAX_LINES_PER_FILE + 1))
    monkeypatch.setattr(Path, "exists", lambda _path: True)
    with pytest.raises(SystemExit, match="excede"):
        gate.validate_structure()


@pytest.mark.parametrize("stage", ["lint", "validate", "security", "build"])
def test_github_gates(monkeypatch: pytest.MonkeyPatch, stage: str) -> None:
    command = Mock()
    monkeypatch.setattr(gate, "run_step", command)
    monkeypatch.setattr(shutil, "which", lambda name: "/tools/" + name)
    gate.run_github(stage)
    assert command.called == (stage != "build")


def test_github_gates_reject_incomplete_workflow_and_template(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(gate, "ROOT", tmp_path)
    with pytest.raises(RuntimeError, match="Nenhum workflow"):
        gate.run_github("lint")
    (tmp_path / ".github").mkdir()
    (tmp_path / ".github/pull_request_template.md").touch()
    with pytest.raises(RuntimeError, match="Seção ausente"):
        gate.run_github("validate")
    monkeypatch.setattr(shutil, "which", lambda _name: None)
    with pytest.raises(RuntimeError, match="ausente"):
        gate.require_binary("missing")


@pytest.mark.parametrize("stage", ["lint", "validate", "test", "build"])
def test_scripts_run_operational_gate_first(monkeypatch: pytest.MonkeyPatch, stage: str) -> None:
    command = Mock()
    monkeypatch.setattr(gate, "run_step", command)
    monkeypatch.setattr(gate, "require_binary", lambda name: name)
    gate.run_scripts(stage)
    if stage == "test":
        assert [call.args[0] for call in command.call_args_list] == [
            "Cobertura Python operacional",
            "Alvos do Makefile",
        ]
    elif stage == "lint":
        assert command.called
    else:
        command.assert_not_called()


def test_scripts_reject_missing_makefile(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(gate, "ROOT", tmp_path)
    with pytest.raises(RuntimeError, match="Makefile"):
        gate.run_scripts("validate")


@pytest.mark.parametrize("status", [0, 7])
def test_step_propagates_command_status(monkeypatch: pytest.MonkeyPatch, status: int) -> None:
    launch = Mock(return_value=subprocess.CompletedProcess(["fixture"], status))
    monkeypatch.setattr(subprocess, "run", launch)
    if status:
        with pytest.raises(SystemExit) as exc:
            gate.run_step("fixture", ["fixture"])
        assert exc.value.code == status
    else:
        gate.run_step("fixture", ["fixture"])
    launch.assert_called_once_with(["fixture"], cwd=gate.ROOT)


def test_cli_selects_only_supported_stages(monkeypatch: pytest.MonkeyPatch) -> None:
    stub: Callable[[str], None] = Mock()
    monkeypatch.setattr(gate, "GATES", {"fixture": (stub, ("lint",))})
    monkeypatch.setattr(sys, "argv", ["gate", "--stage", "pipeline"])
    assert gate.main() == 0
    assert isinstance(stub, Mock)
    stub.assert_called_once_with("lint")
    monkeypatch.setattr(sys, "argv", ["gate", "--area", "fixture", "--stage", "test"])
    with pytest.raises(SystemExit) as exc:
        gate.main()
    assert exc.value.code == 2
    monkeypatch.setattr(sys, "argv", ["gate", "--area", "fixture", "--stage", "lint"])
    stub.side_effect = RuntimeError("falha")
    assert gate.main() == 1


def test_gate_entrypoints(monkeypatch: pytest.MonkeyPatch) -> None:
    root = gate.ROOT
    monkeypatch.setattr(sys, "argv", ["gate", "--area", "scripts", "--stage", "validate"])
    with pytest.raises(SystemExit) as exc:
        runpy.run_path(str(root / "scripts/operations/clean_workspace.py"), run_name="__main__")
    assert exc.value.code == 0
    monkeypatch.syspath_prepend(str(root / "scripts"))
    module: ModuleType = importlib.import_module("operations.clean_workspace")
    monkeypatch.setattr(module, "main", Mock(return_value=9))
    path = str(root / "scripts/quality_gate.py")
    runpy.run_path(path, run_name="compatibility_import")
    with pytest.raises(SystemExit) as exc:
        runpy.run_path(path, run_name="__main__")
    assert exc.value.code == 9

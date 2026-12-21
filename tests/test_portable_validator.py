"""Path and process-contract checks only; these fixtures do not validate Dafny certificates."""
import json
import os
from pathlib import Path
import subprocess
import sys

LAUNCHER = Path(__file__).resolve().parents[1] / "scripts/recheck_certificates.py"


def fixture(tmp_path):
    workspace = tmp_path / "artifact with spaces"
    tools = tmp_path / "toolchain with spaces"
    script = workspace / "scripts/validate_spec_certificate.py"
    script.parent.mkdir(parents=True)
    script.write_text("import json,os,sys; print(json.dumps({'prefix':sys.prefix,'cwd':os.getcwd(),'argv':sys.argv[1:],'path':os.environ['PATH'],'dotnet':os.environ['DOTNET_ROOT'],'inherited':os.environ.get('UNRELATED_TEST_VALUE')}))")
    for name in ("dafny-4.11.0/dafny/dafny", "dafny-4.11.0/z3path/z3", "dotnet-sdk-8.0.425/sdk/dotnet"):
        path = tools / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("#!/bin/sh\nexit 0\n")
        path.chmod(0o755)
    return workspace, tools


def command(workspace, tools):
    return [sys.executable, str(LAUNCHER), "--workspace", workspace.name, "--tools", tools.name, "--python", sys.executable]


def test_check_resolves_relative_paths_before_chdir(tmp_path):
    workspace, tools = fixture(tmp_path)
    result = subprocess.run(command(workspace, tools) + ["--check"], cwd=tmp_path, capture_output=True, text=True, check=True)
    data = json.loads(result.stdout)
    assert data["paths_checked_only"] is True
    assert data["workspace"] == str(workspace)
    assert data["dotnet_root"] == str(tools / "dotnet-sdk-8.0.425/sdk")


def test_execution_keeps_paths_arguments_and_clean_environment(tmp_path):
    workspace, tools = fixture(tmp_path)
    result = subprocess.run(command(workspace, tools) + ["--", "dataset/two words", "--concurrency", "1"], cwd=tmp_path,
                            env=dict(os.environ, UNRELATED_TEST_VALUE="must not reach child"), capture_output=True, text=True, check=True)
    data = json.loads(result.stdout)
    assert data["cwd"] == str(workspace)
    assert data["prefix"] == sys.prefix
    assert data["argv"] == ["dataset/two words", "--concurrency", "1"]
    assert data["inherited"] is None
    assert data["path"].split(os.pathsep)[:3] == [str(tools / "dafny-4.11.0/dafny"), str(tools / "dafny-4.11.0/z3path"), str(tools / "dotnet-sdk-8.0.425/sdk")]


def test_missing_workspace_fails_before_execution(tmp_path):
    workspace, tools = fixture(tmp_path)
    (workspace / "scripts/validate_spec_certificate.py").unlink()
    result = subprocess.run(command(workspace, tools) + ["--check"], cwd=tmp_path, capture_output=True, text=True)
    assert result.returncode == 2
    assert "Missing validator inputs" in result.stderr


def test_nonexecutable_tool_fails_before_execution(tmp_path):
    workspace, tools = fixture(tmp_path)
    (tools / "dafny-4.11.0/z3path/z3").chmod(0o644)
    result = subprocess.run(command(workspace, tools) + ["--check"], cwd=tmp_path, capture_output=True, text=True)
    assert result.returncode == 2
    assert "z3path/z3" in result.stderr


def test_check_preserves_virtual_environment_interpreter_path(tmp_path):
    workspace, tools = fixture(tmp_path)
    interpreter = tmp_path / "venv/bin/python"
    interpreter.parent.mkdir(parents=True)
    interpreter.symlink_to(sys.executable)
    cmd = command(workspace, tools)
    cmd[-1] = str(interpreter.relative_to(tmp_path))
    result = subprocess.run(cmd + ["--check"], cwd=tmp_path, capture_output=True, text=True, check=True)
    assert json.loads(result.stdout)["python"] == str(interpreter)

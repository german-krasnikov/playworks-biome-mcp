"""Batch arguments must reach the tools with their declared types.

`batch` once passed text to every tool that is wrapped by the composition stack, and the text
"false" is true: `jake_build execute=false` started a build.
"""
import inspect
import subprocess
from unittest.mock import MagicMock

import pytest

from luna_mcp import server
from luna_mcp.tools import luna_config_tools
from luna_mcp.tools.batch import _TOOL_REGISTRY, coerce_args, derive_params, execute_batch


@pytest.fixture
def run(monkeypatch):
    """Stand-in for subprocess.run, so that no test can start a build."""
    fake = MagicMock(return_value=MagicMock(returncode=0, stdout="built", stderr=""))
    monkeypatch.setattr(subprocess, "run", fake)
    return fake


def test_no_tool_loses_a_declared_type():
    """Reads the annotations as written, so that a hint that cannot be resolved is found too."""
    plain = {"int": int, "float": float, "bool": bool}
    lost, checked = set(), 0
    for name, (fn, _) in server._all_tools.items():
        for arg, param in inspect.signature(fn).parameters.items():
            written = getattr(param.annotation, "__name__", str(param.annotation))
            declared = plain.get(written.removesuffix(" | None"))
            if declared:
                checked += 1
                if _TOOL_REGISTRY[name][1].get(arg) is not declared:
                    lost.add(f"{name} {arg}=")
    assert lost == set()
    assert checked >= 90  # the check itself must not go blind


@pytest.mark.parametrize("value", ["false", "False", "0", "no", "off"])
async def test_jake_build_execute_false_only_previews(run, tmp_path, value):
    out = await execute_batch(f"jake_build project_path={tmp_path} execute={value}")
    assert "DRY_RUN: ./jake build" in out
    run.assert_not_called()


@pytest.mark.parametrize("value", ["", "flase", "none", "2"])
async def test_jake_build_unclear_execute_is_an_error(run, tmp_path, value):
    out = await execute_batch(f"jake_build project_path={tmp_path} execute={value}")
    assert "error: execute must be true or false" in out
    run.assert_not_called()


async def test_jake_build_execute_true_builds(run, tmp_path):
    out = await execute_batch(f"jake_build project_path={tmp_path} execute=true")
    assert "executed: ./jake build" in out
    run.assert_called_once()


@pytest.mark.parametrize("value", ["false", "true", 1, None])
async def test_jake_build_needs_a_real_true(run, tmp_path, value):
    """The tool itself does not trust its caller either."""
    out = await luna_config_tools.jake_build(str(tmp_path), execute=value)
    assert out.startswith("DRY_RUN")
    run.assert_not_called()


@pytest.mark.parametrize(("command", "arg"), [
    ("apply_jakefile_patch", "dry_run"),
    ("apply_pc_replacement", "dry_run"),
    ("apply_asset_optimization", "dry_run"),
    ("template_save", "overwrite"),
])
def test_flags_that_guard_a_write_are_strict(command, arg):
    params = _TOOL_REGISTRY[command][1]
    assert coerce_args({arg: "false"}, params) == {arg: False}
    assert coerce_args({arg: "true"}, params) == {arg: True}
    with pytest.raises(ValueError, match=f"{arg} must be true or false"):
        coerce_args({arg: ""}, params)


def test_optional_bool_is_a_bool():
    def toggle(enable: bool | None = None): ...
    def many(ids: list[int], either: int | str = 0): ...
    assert derive_params(toggle) == {"enable": bool}
    assert derive_params(many) == {"ids": str, "either": str}

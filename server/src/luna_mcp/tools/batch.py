"""Batch command parser and executor."""
from __future__ import annotations

import inspect
import os
import shlex
import types
import typing
from collections.abc import Callable

_TOOL_REGISTRY: dict[str, tuple] = {}
_VALIDATE = os.environ.get("LUNA_MCP_VALIDATE", "1") != "0"
_COERCIBLE = {int, float, bool, str}
_BOOLS = {"true": True, "1": True, "yes": True, "on": True,
          "false": False, "0": False, "no": False, "off": False}
_FLAGS = {"_no_validate": bool, "_no_reflect": bool}  # read by the wrappers, not by the tools


def _plain_type(ann) -> type:
    """The value type of an annotation: `bool | None` gives bool, anything unknown stays text."""
    if typing.get_origin(ann) in (typing.Union, types.UnionType):
        members = [a for a in typing.get_args(ann) if a is not type(None)]
        ann = members[0] if len(members) == 1 else str
    return ann if ann in _COERCIBLE else str


def derive_params(fn) -> dict[str, type]:
    """Build a param-type dict from fn's signature, mirroring coerce_args coercible types.

    Pass the tool itself: a `*args, **kw` wrapper has no parameters to derive.
    """
    try:
        hints = typing.get_type_hints(fn)
    except Exception:
        hints = {}
    result = {}
    for name, p in inspect.signature(fn).parameters.items():
        if p.kind in (p.VAR_POSITIONAL, p.VAR_KEYWORD):
            continue
        result[name] = _plain_type(hints.get(name, p.annotation))
    return result


def register_batch_tool(name: str, handler, params):
    """Register a tool for batch execution. params=None derives from fn signature."""
    if params is None:
        params = derive_params(handler)
    _TOOL_REGISTRY[name] = (handler, params)


def _open_quote(line: str, quote: str) -> str:
    """The quote that is still open after line, by the rules of shlex."""
    i = 0
    while i < len(line):
        ch = line[i]
        if ch == "\\" and quote != "'":
            i += 1  # the next character is escaped
        elif quote:
            quote = "" if ch == quote else quote
        elif ch in "'\"":
            quote = ch
        i += 1
    return quote


def split_commands(text: str, skip: Callable[[str], bool] = lambda line: line.startswith("#")) -> list[str]:
    """One command per line. A quoted value may span lines and stays in its command.

    A line that skip accepts at the start of a command is left out, quotes and all. A quote that is
    never closed takes the rest of the text with it: those lines may be data, so none of them may
    run as a command.
    """
    commands: list[str] = []
    held: list[str] = []
    quote = ""
    for line in text.split("\n"):
        if not quote and (not line.strip() or skip(line.strip())):
            continue
        held.append(line)
        quote = _open_quote(line, quote)
        if not quote:
            commands.append("\n".join(held).strip())
            held = []
    if held:
        commands.append("\n".join(held).strip())
    return commands


def parse_command(line: str) -> tuple[str, dict]:
    """Parse 'cmd key=value key=value' into (cmd_name, kwargs)."""
    parts = shlex.split(line.strip())
    if not parts:
        raise ValueError("Empty command")
    cmd = parts[0]
    kwargs = {}
    for part in parts[1:]:
        if "=" not in part:
            raise ValueError(f"Invalid arg (no =): {part}")
        key, val = part.split("=", 1)
        kwargs[key] = val
    return cmd, kwargs


def coerce_args(kwargs: dict[str, str], param_types: dict[str, type]) -> dict:
    """Convert string values to expected types. An unclear bool is an error, never a guess."""
    result = {}
    for key, val in kwargs.items():
        t = param_types.get(key) or _FLAGS.get(key)
        if t == int:
            result[key] = int(val)
        elif t == float:
            result[key] = float(val)
        elif t == bool:
            if val.lower() not in _BOOLS:
                raise ValueError(f"{key} must be true or false, got {val!r}")
            result[key] = _BOOLS[val.lower()]
        else:
            result[key] = val
    return result


async def _pre_flight(lines: list[tuple[str, dict]], path_cache) -> tuple[int, str] | None:
    """Validate all steps. Returns (step_index, block_msg) on first failure, None if all pass."""
    from luna_mcp.schema_guard import _GUARD
    if _GUARD is None or not _VALIDATE:
        return None
    for i, (cmd, kwargs) in enumerate(lines):
        try:
            block = await _GUARD.validate(cmd, dict(kwargs), path_cache)
            if block:
                return i, block
        except Exception:
            pass
    return None


async def execute_batch(commands_text: str, mode: str = "continue", dry_run: bool = False) -> str:
    """Execute batch commands, return combined results.

    dry_run=True: validate all steps without executing — returns DRY-RUN OK or ABORTED.
    """
    # Parse all commands first (needed for dry_run pre-flight)
    parsed: list[tuple[str, dict]] = []
    broken: dict[int, str] = {}
    for i, line in enumerate(split_commands(commands_text)):
        try:
            cmd, kwargs = parse_command(line)
            if dry_run:
                if cmd not in _TOOL_REGISTRY:
                    return f"[BATCH ABORTED at step {i + 1}]\nUnknown command: {cmd}"
                coerce_args(kwargs, _TOOL_REGISTRY[cmd][1])
            parsed.append((cmd, kwargs))
        except Exception as e:
            if dry_run:
                return f"[BATCH ABORTED at step {i + 1}]\nparse error: {e}"
            broken[i] = f"{e} in: {line.splitlines()[0][:80]}"
            parsed.append(("?", {}))

    if dry_run:
        failure = await _pre_flight(parsed, None)
        if failure:
            step, block = failure
            return f"[BATCH ABORTED at step {step + 1}]\n{block}"
        return f"[DRY-RUN OK] all {len(parsed)} steps validated"

    results = []
    path_cache = None
    failure = await _pre_flight(parsed, path_cache)
    if failure:
        step, block = failure
        return f"[BATCH ABORTED at step {step + 1}]\n{block}"

    for i, (cmd, kwargs) in enumerate(parsed):
        try:
            if i in broken:
                raise ValueError(broken[i])
            if cmd not in _TOOL_REGISTRY:
                raise ValueError(f"Unknown command: {cmd}")
            handler, param_types = _TOOL_REGISTRY[cmd]
            typed_kwargs = coerce_args(kwargs, param_types)
            result = await handler(**typed_kwargs)
            results.append(f"--- {cmd} ---\n{result}")
        except Exception as e:
            error_text = f"--- {cmd} ---\nerror: {e}"
            results.append(error_text)
            if mode == "stop":
                break
    return "\n\n".join(results)

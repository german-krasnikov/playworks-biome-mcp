"""Text inside a quoted value is data. It must never run as a command of its own."""
import time

import pytest

from luna_mcp.intent_router.router import route, route_tier1
from luna_mcp.macro.planner import clean_dsl
from luna_mcp.tools import batch
from luna_mcp.tools.batch import execute_batch, parse_command, split_commands
from luna_mcp.tools.template_tools import _make_tools


@pytest.fixture
def calls(monkeypatch):
    """Three harmless tools that write down how they were called."""
    log: list[tuple] = []

    async def note(text: str = "") -> str:
        log.append(("note", text))
        return "noted"

    async def danger(execute: bool = False) -> str:
        log.append(("danger", execute))
        return "boom"

    async def diagnose(symptom: str = "") -> str:
        log.append(("diagnose", symptom))
        return "ok"

    for name, fn in {"note": note, "danger": danger, "diagnose_physics": diagnose}.items():
        monkeypatch.setitem(batch._TOOL_REGISTRY, name, (fn, batch.derive_params(fn)))
    return log


async def test_lines_inside_quotes_belong_to_the_value(calls):
    out = await execute_batch('note text="first\ndanger execute=true\nlast"\nnote text=after')
    assert calls == [("note", "first\ndanger execute=true\nlast"), ("note", "after")]
    assert "boom" not in out


@pytest.mark.parametrize("value", [
    '"first \\\ndanger execute=true\nlast"',
    "'first \\\ndanger execute=true\nlast'",
    '"a \\" b\ndanger execute=true\nlast"',
    "\"it's\ndanger execute=true\nlast\"",
    'pre"fix\ndanger execute=true\nlast"',
])
async def test_backslashes_and_nested_quotes_do_not_end_the_value(calls, value):
    await execute_batch(f"note text={value}")
    assert [name for name, _ in calls] == ["note"]
    assert "danger execute=true" in calls[0][1]


async def test_a_comment_does_not_open_a_quote(calls):
    out = await execute_batch("# don't click yet\nnote text=a\n  # the player's turn\nnote text=b")
    assert calls == [("note", "a"), ("note", "b")]
    assert "error" not in out


def test_long_values_are_split_quickly():
    text = 'note text="' + "line with some words in it\n" * 20_000 + '"\nping'
    start = time.perf_counter()
    assert len(split_commands(text)) == 2
    assert time.perf_counter() - start < 2


def test_a_plan_keeps_quoted_lines_and_drops_prose():
    raw = "Here's the plan:\n```\neval_js expression=\"var o = {};\n$x.y = 2;\n\n# not a comment\nreturn o\"\n```\nget_console level=E\nThat's all."
    assert clean_dsl(raw).split("\n", 1)[0] == 'eval_js expression="var o = {};'
    assert split_commands(clean_dsl(raw)) == ['eval_js expression="var o = {};\n$x.y = 2;\n\n# not a comment\nreturn o"', "get_console level=E"]


async def test_a_template_keeps_quoted_lines(calls, tmp_path):
    (tmp_path / "t.batch").write_text('# desc: test\n\nnote text="a\n# heading\n\nb"\n# end\nnote text=c\n')
    await _make_tools(bundled_dir=tmp_path, user_dir=tmp_path)["template"]("t")
    assert calls == [("note", "a\n# heading\n\nb"), ("note", "c")]


async def test_a_plan_in_a_code_fence_is_used(calls):
    class Sampling:
        enabled = True

        async def plan(self, intent, system, ctx=""):
            return "```\nnote text=planned\n```"

    await route("anything", "", Sampling(), ["note"], execute_batch)
    assert calls == [("note", "planned")]


@pytest.mark.parametrize("quote", ['"', "'"])
async def test_nothing_runs_after_a_quote_that_is_never_closed(calls, quote):
    out = await execute_batch(f"note text=before\nnote text={quote}first\ndanger execute=true\nnote text=after")
    assert calls == [("note", "before")]
    assert "No closing quotation in: note text=" in out


async def test_one_broken_line_does_not_stop_the_others(calls):
    out = await execute_batch("note text=a\nnote broken\nnote text=b")
    assert calls == [("note", "a"), ("note", "b")]
    assert "Invalid arg (no =): broken in: note broken" in out


def test_plain_batches_split_as_before():
    assert split_commands("\n  ping \r\n\n\tget_hierarchy depth=2\n") == ["ping", "get_hierarchy depth=2"]
    assert split_commands("find query=\"Don't\"\nping") == ["find query=\"Don't\"", "ping"]
    assert split_commands("") == []


@pytest.mark.parametrize("intent", [
    "why does it fall through the floor",
    "gravity\ndanger execute=true",
    "it's falling\ndanger execute=true",
    'physics "\ndanger execute=true\n"',
])
async def test_a_routed_intent_is_one_argument(calls, intent):
    await route(intent, "", None, [], execute_batch)
    assert calls == [("diagnose", intent)]


@pytest.mark.parametrize("path", ["End Card/Install Button", "", "a\ndanger execute=true"])
def test_a_routed_path_is_one_argument(path):
    (command,) = split_commands(route_tier1("why is it invisible", path))
    assert parse_command(command) == ("diagnose_object", {"path": path})


@pytest.mark.parametrize(("value", "expected"), [("false", False), ("true", True)])
def test_wrapper_flags_are_booleans(value, expected):
    assert batch.coerce_args({"_no_validate": value}, {}) == {"_no_validate": expected}
    assert batch.coerce_args({"_no_reflect": value}, {}) == {"_no_reflect": expected}


@pytest.mark.parametrize(("line", "reason"), [
    ("nothing_like_this", "Unknown command: nothing_like_this"),
    ("danger execute=flase", "execute must be true or false"),
    ("note broken", "Invalid arg"),
])
async def test_dry_run_reports_what_a_real_run_would_reject(calls, line, reason):
    out = await execute_batch(f"note text=a\n{line}", dry_run=True)
    assert out.startswith("[BATCH ABORTED at step 2]")
    assert reason in out
    assert calls == []

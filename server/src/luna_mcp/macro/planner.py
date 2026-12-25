"""Batch DSL planner — converts intent to executable batch commands via Haiku."""
import re
from typing import Optional

from luna_mcp.tools.batch import split_commands

_FENCE_RE = re.compile(r'^```\w*\s*$|^```\s*$', re.MULTILINE)


class PlanError(Exception):
    pass


def clean_dsl(raw: Optional[str], max_lines: int = 12) -> str:
    """Strip markdown fences, prose, blank lines. Return command-shaped lines only, quoted values whole."""
    # Note: snake_case tool names expected. camelCase passes filter but fails dry_run validation.
    text = _FENCE_RE.sub("", raw or "").strip()
    def prose(line: str) -> bool:
        return not line.split()[0].replace("_", "").isalnum()

    return "\n".join(split_commands(text, skip=prose)[:max_lines])


async def plan_batch(
    intent: str,
    kind: str,
    sampling,
    tool_registry: dict,
    ctx: str = "",
) -> str:
    """Returns batch DSL string or '' if disabled. May raise PlanError on failure."""
    if sampling is None or not sampling.enabled:
        return ""
    from .prompts import build_prompt
    from .whitelist import snapshot
    whitelist = snapshot(tool_registry)
    system = build_prompt(kind, whitelist)
    raw = await sampling.plan(intent, system, ctx)
    if not raw:
        return ""
    return clean_dsl(raw)

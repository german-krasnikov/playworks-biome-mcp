# Architecture

Defect numbers (D1…) refer to [the defect list](README.md#known-defects). Line numbers are for commit `8f26057`. Short module names are in `server/src/luna_mcp/`.

## Processes and transports

```text
MCP client ──stdio──▶ server (Python, FastMCP "PlayworksBiomeMCP")
                        │ HTTP GET localhost:9222/json, then one WebSocket (CDP)
                        ▼
                      Chrome tab (top page)
                        └─ first <iframe>: the playable, plus window.__luna_mcp
```

The server is started by the client through the `playworks-biome-mcp` script or `python -m luna_mcp.server`. Child processes, only when a tool asks for them: `claude` (`sampling.py`), `./jake build` (`luna_config/jake_driver.py`), `jake -T` (`luna_config/jake_tasks.py`), `git` for Jakefile patch backups (`build_intel/shadow_git.py`), headless Chrome (`cli/ci.py`).

## Startup

1. `server/src/luna_mcp/server.py:13` migrates the data folder: it renames `~/.luna_mcp` to it when the target does not exist yet. It must stay above the other package imports, which create folders there.
2. Importing `server.py` registers every tool: `register_all_tools` (`server/src/luna_mcp/wiring.py:155`), called at `server/src/luna_mcp/server.py:271`.
3. `apply_composition` builds the wrapped functions for batch (`server/src/luna_mcp/server.py:295`) and registers them (`server/src/luna_mcp/server.py:317`).
4. `lifespan` (`server/src/luna_mcp/server.py:150`) creates the bridge, runtime, debugger, guard, budget and lesson store, wires module singletons (`lifespan.py`, `wire_features`), sets the reconnect hooks and tries to connect. A failed connection only logs a warning.

## One request

`diagnose_object path=EndCard/CTA/InstallButton`:

1. **Direct MCP call.** FastMCP runs the function that `maybe_expose` registered (`server/src/luna_mcp/tools/__init__.py:8`): here `diagnose_object` in `tools/visual_tools.py`. No wrapper runs.
2. **Or inside `batch`** (`server/src/luna_mcp/server.py:336`). `execute_batch` (`server/src/luna_mcp/tools/batch.py:82`) splits lines with `shlex` into `name key=value` (quote values with spaces), runs the guard on all lines, then runs them in order through the wrappers and joins the replies under `--- name ---` headers. Templates, macros, playtests and `route_intent` use the same executor.
3. The tool calls `_call` (`server/src/luna_mcp/server.py:104`), which connects if needed (`server/src/luna_mcp/server.py:81`). The bridge takes the first `page` target that is not `devtools://` or `chrome://`, filtered by `LUNA_PAGE_FILTER` (`server/src/luna_mcp/cdp_bridge.py:52`), and enables the Console, Runtime, Network and Log domains.
4. `LunaRuntime.call` (`server/src/luna_mcp/luna_runtime.py:85`) builds an expression with JSON-encoded arguments. If the iframe has no helpers it returns a marker; the runtime then adds `js/luna_helpers.js` to the iframe as a Blob `<script>` and retries once.
5. `Runtime.evaluate` with `returnByValue` and `awaitPromise`, 30 s timeout (`cdp_bridge.py`, `eval`).
6. In the iframe, `diagnoseObject` (`js/luna_helpers.js:791`) finds the scene (`js/luna_helpers.js:10`), walks the path (`js/luna_helpers.js:72`) and returns text.
7. Python appends console errors that mention the object's name, from the buffer of CDP events (`server/src/luna_mcp/tools/visual_tools.py:38`).

On a small scene built from the factories in `tests/js/mocks/`, with `CTA` switched off, the reply contains `[!!] INACTIVE: parent "CTA" is inactive`. That scene is not in the repository.

Nothing verifies a write on the direct path. Read the value again.

## Composition of batch calls

Outermost first (`server/src/luna_mcp/composition.py:128`):

| Layer | Module | Applies to |
|---|---|---|
| record | `record/` | all but the record tools, `mcp_stats`, `set_budget`, `get_budget_status` |
| hint and lesson | `hinter.py`, `hinter_rules.py`, `lessons/`, `server_helpers.py` | all but `analyze_visual`, `set_budget`, `get_budget_status`, `mcp_stats` |
| offline refusal | `degradation.py` | same, and it lets a few offline tools through (`_offline_safe`) |
| budget gate and metrics | `budget/` | same as hint and lesson |
| read-back | `reflect/` | `set_property`, `set_transform`, `eval_js` |
| schema guard | `schema_guard.py`, `schema_cache.py` | `set_property`, `set_transform`, `get_component` |

`ping` is added to batch without any wrapper. The name sets are at `server/src/luna_mcp/server.py:286`. `execute_batch` also runs the guard on every line before the first one (`tools/batch.py`, `_pre_flight`).

## Module map

| Area | Modules |
|---|---|
| Entry and lifecycle | `server.py`, `wiring.py`, `lifespan.py`, `config.py`, `__main__.py` |
| Chrome transport | `cdp_bridge.py`, `cdp_domains.py`, `event_bus.py`, `debugger.py` |
| Page side | `luna_runtime.py`, `source_mapper.py`, `typemap_resolver.py` |
| Tool functions | `tools/` (see [tools.md](tools.md)), `regression/tools.py` |
| Batch and planning | `tools/batch.py`, `templates/`, `macro/`, `intent_router/` |
| Batch wrappers | `composition.py` and the table above, `watchdog/` |
| Pictures | `som/`, `state/marker_map.py`, `sampling.py`, `timeline.py`, `tmp_cleanup.py`, `regression/` |
| Build and project files | `build_diff/`, `build_intel/`, `luna_config/`, `asset_optimizer/`, `pc_replacer/`, `optimize_macro/`, `flag_explorer/`, `compliance/`, `cs_linter/` |
| Analysis | `physics_detective/`, `error_triage/`, `hierarchy_distiller/`, `code_explainer/`, `playtest/`, `coverage_map.py`, `heap_summary.py`, `trace_summary.py` |
| Command line | `cli/` (D5, D6) |

Not used by a running server: `middleware.py`, `js_field_caps.py` (a Python copy of the page script's field limits, used by tests), `sampling_postproc.py`, `optimize_macro/compress_util.py`, `asset_optimizer/probe.py` (the recommender is built without a probe), `init_budget` in `budget/__init__.py`, `get_build_hash` in `build_id.py` (visual baselines use the one in `regression/store.py`), and `_project_namespace` and `LessonStore.find` in `lessons/store.py`.

## Invariants

- A scene path is object names joined by `/`, with no leading slash (`js/luna_helpers.js:72`).
- Tool names are unique across groups (`merge_tool_groups`, `server/src/luna_mcp/wiring.py:73`).
- Every name in `EXPOSED_TOOLS` must be registered, or startup raises (`server/src/luna_mcp/wiring.py:331`).
- The intent router is registered last: it receives the names registered before it.
- A tool's function name must equal its registry key. FastMCP uses the function name (D13).
- Replies are plain text. The page script reports failures as strings starting with `error:`; CDP and JavaScript exceptions become `ToolError` (`server/src/luna_mcp/server.py:93`).
- The page script installs once (`js/luna_helpers.js:4`). After editing it, reload the page or call `connect`, which clears the copy in the iframe.
- Every `__luna_mcp` method that Python calls must exist in the script (`server/tests/test_js_contract.py`). The field limits in `js_field_caps.py` must match the script (`server/tests/test_c3_field_caps.py`).
- `_send` and `bridge.eval` run in the top page. Code that needs the playable goes through `_call`, or addresses the iframe itself (D16).
- The server speaks MCP on standard output. Log, do not print.

## Failure behaviour

| Condition | What the caller gets |
|---|---|
| Chrome not listening | direct tools that go through `_call`, `_send` or `ensure_connected`: `Chrome not connected: … Start Chrome with --remote-debugging-port=9222`; batch: `[DEGRADED:chrome:offline …]` (D11) |
| Never connected, tool that uses the bridge itself (`tools/perf_tools.py`, `tools/heap_tools.py`, `tools/trace_tools.py`, `tools/emulation_tools.py`, `tools/coverage_tools.py`) | `[DEGRADED] Not connected`, with no attempt to connect |
| Chrome not listening, `audit_pc_modules` | no error: every module is reported `unused` |
| No usable tab, or filter matches nothing | `No debuggable page found` |
| No iframe in the tab | `luna helpers unavailable after inject attempt` |
| Cross-origin iframe, or blob scripts blocked | injection fails (from the code, not tested) |
| Socket closed | pending calls fail. The next tool that calls `_ensure_connected` opens a new socket once, with `LUNA_PAGE_FILTER`, not the filter given to `connect` (`server/src/luna_mcp/server.py:81`) |
| Cache reset | only `CDPBridge.reconnect` (socket lost during `eval` or `screenshot`; up to three attempts, waiting 1 s and 3 s, `server/src/luna_mcp/cdp_bridge.py:74`) resets the debugger, source, schema and build caches (`server/src/luna_mcp/server.py:189`). A socket opened by `_ensure_connected` or `connect` resets none of them: restart the server before using source or breakpoint tools |
| Page reload or navigation | screenshot markers stay (D12) |
| Scene tree over 3000 characters | a `[DISTILLED]` summary; ask for a subtree with `root` (`server/src/luna_mcp/tools/scene_tools.py:5`) |
| Guard rejects one batch line | the whole batch is aborted before the first line |
| Batch with `mode=stop` | stops at the first exception; a returned `error:` string does not stop it |
| `LUNA_VISUAL_LLM` unset | LLM tools and macros answer with a `DEGRADED` message; `route_intent`, triage and similar tools skip their LLM step |

## Extension points

**A scene tool**

1. Add a method to `window.__luna_mcp` in `js/luna_helpers.js`. Return a string.
2. Add an async wrapper in `tools/<area>_tools.py`, inside its `register_…` function. The docstring is what the client reads.
3. Call `maybe_expose(mcp, fn, exposed, read_only=…)`. Pass `read_only=False` if it changes anything.
4. Return `{name: (fn, None)}`. `batch` reads the argument types from the annotations: `int`, `float`, `bool`, or one of them with `| None`. Anything else arrives as text. A bool accepts true/false, 1/0, yes/no and on/off; other text is an error.
5. For a client to see it, add the name to `EXPOSED_TOOLS` and update the count in `server/tests/test_consolidation.py`.
6. Add a cost in `budget/registry.py` or `budget/costs.py`. An MCP tool needs one (`server/tests/test_budget_registry.py`); a batch-only tool without one gets 150 in, 800 out, tier `mid`.
7. If it writes, review the name sets at `server/src/luna_mcp/server.py:286`.
8. Run the gates and regenerate the lists in [tools.md](tools.md#regenerate-the-lists).

**A CDP or file tool** (no page method): follow the steps above, skipping the first. A CDP tool must `await ensure_connected()` before it uses the bridge, or it never connects by itself; pass `ensure_connected` into its `register_…` function, as `tools/netcond_tools.py` does.

**A tool group:** add the `register_…_tools` call with `merge_tool_groups` in `register_all_tools`, above the intent router.

**A batch template:** `templates/builtin/<name>.batch` with `# params:` and `# desc:` headers and `{{var}}` or `{{var|default}}` placeholders. A file of the same name in the data folder's `templates/` wins.

**A read-back rule** needs `@register_rule` in a module imported at the bottom of `reflect/__init__.py`, and the command in `_REFLECT_CMDS` (`server/src/luna_mcp/server.py:286`). It runs for batch calls only.

**Lesson seeds:** replies use `physics_detective/seeds.py` (`diagnose_physics`) and `lessons/typemap_seeds.py`. The typemap ones are attached to batch `set_property` and `get_component`, which fail (D1), so today they show only above an error. `lessons/seeds.py` and `lessons/luna_issue_seeds.py` are stored and never read.

**Other tables:** flag seeds in `flag_explorer/seeds.py`; PlayCanvas modules in `pc_replacer/data/pc_modules.json`.

**Tests:** fake the bridge or `call_fn`; no browser is needed. Settings are in `server/pyproject.toml`: async mode is automatic, unknown markers fail, each test has 30 s, and resource and encoding warnings are errors. For the page script, add mock factories under `tests/js/mocks/` or `tests/js/fixtures/`; `tests/js/helpers/inject.js` loads them all.

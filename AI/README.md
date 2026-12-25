# Playworks Biome MCP: maintainer notes

This repository is an MCP server that lets an AI client inspect and debug a Unity Playworks (formerly Luna) playable ad running in Chrome, over the Chrome DevTools Protocol. It is a Python server plus one JavaScript file that it injects into the page; some tools only read files from a build or project folder. It is an unofficial beta, not affiliated with, endorsed by or sponsored by Unity or Luna Labs.

## Read this first

- A fresh install without a pin does not start: `mcp` 2.x removed `mcp.server.fastmcp` (D15).
- A direct MCP call and the same command inside `batch` take [different code paths](architecture.md#one-request).
- The tests use fakes and a mock scene. The repository holds no recorded run on a real Playworks build.
- `AI/` is listed in `.gitignore`. Add new files here with `git add -f`.

## Files here

| File | Owns |
|---|---|
| [README.md](README.md) | layout, setup, gates, settings, limits, defects |
| [architecture.md](architecture.md) | processes, request path, modules, invariants, failures, extension points |
| [tools.md](tools.md) | every tool: where it lives, who can call it, what it needs and changes |

## Where things live

| Path | Content |
|---|---|
| `server/src/luna_mcp/` | the server package |
| `js/luna_helpers.js` | the page side: `window.__luna_mcp` |
| `server/tests/` | pytest suite, no browser needed |
| `tests/js/` | Playwright tests of the page script against mock scenes |
| `.github/assets/film.svg`, `.github/assets/how-it-works.svg` | README images: drawings that nothing in this repository generates |
| `scripts/update_readme.py` | rewrites counts in the README and images |
| `.github/workflows/test.yml` | lint, Python tests, JavaScript tests |
| `.github/workflows/release.yml` | GitHub release from a `v*` tag |
| `.github/workflows/update-readme.yml` | runs the updater and pushes to `main` |

## Who owns which fact

| Fact | Owner | Also depends on it |
|---|---|---|
| Package version | `server/pyproject.toml` | `server/src/luna_mcp/__init__.py` reads the installed metadata |
| Page script version (1.6.1) | `js/luna_helpers.js` | asserted in `server/tests/test_js_contract.py` and `server/tests/test_sprint2_animator_counters.py` |
| MCP tool set | `EXPOSED_TOOLS` in `server/src/luna_mcp/wiring.py` | `server/tests/test_consolidation.py` asserts its size (112) |
| Dependencies | `server/pyproject.toml` | `server/uv.lock` (records version 0.2.0, the project is 0.2.2) |
| Release notes | `CHANGELOG.md` | `release.yml` copies the section headed `## [vX.Y.Z]` |
| Scene replies | `getHierarchy` and `diagnoseObject` in `js/luna_helpers.js`, `diagnose_object` in `server/src/luna_mcp/tools/visual_tools.py` | quoted in `README.md` and `.github/assets/film.svg`; `tests/js/specs/diagnose.test.js` asserts only some of the lines |
| Error and status messages | `cdp_bridge.py`, `luna_runtime.py`, `degradation.py`, `server.py`, `tools/scene_tools.py` | quoted in `README.md`; tests assert only some of them, none `No debuggable page found` |

## Generated or patched files

`server/uv.lock` comes from uv. On a push to `main` that touches `server/src/`, `server/tests/`, `js/` or `CHANGELOG.md`, `update-readme.yml` runs `scripts/update_readme.py` and commits `README.md`, `.github/assets/*.svg` and `docs/`. The script changes only text that matches these patterns:

| File | Pattern | Written value |
|---|---|---|
| `README.md` | `(badge/tests-)[\w%.]+(-)` | number of collected tests |
| `README.md` | `(badge/tools-)[\w%.]+(-)` | tool count from a regex over the source |
| `README.md` | `(badge/[Ss]tatus-)[Bb]eta%20v[\d.]+` | first `## [X.Y.Z]` heading in `CHANGELOG.md` |
| every `.github/assets/*.svg` | the literals `149 tools`, `1936 tests`, `1,936 tests` | the same counts |
| `hero.svg`, `subtitle.svg`, `changelog.svg` in `.github/assets/` | their count markup | counts and lines of code; skipped when the file is absent |
| `docs/changelog/index.html` | older count literals | counts and lines of code |

A README without those three badge URLs stays unchanged. Keep the three literals out of new images. The script needs `README.md` and the text `EXPOSED_TOOLS: set[str] = {` in `wiring.py`. The values it writes are unreliable (D17).

`docs/changelog/index.html` is not served: GitHub Pages is off for this repository (checked 2026-12-25).

## Setup and gates

Use `--frozen`: a plain `uv sync` rewrites `server/uv.lock`. Pin Python: the locked dependencies did not build on 3.15 when tried.

```sh
cd server
uv sync --frozen --python 3.12 --extra dev
export LUNA_MCP_DATA_DIR=$(mktemp -d)
uv run --frozen ruff check src/ tests/
uv run --frozen pytest tests/ -m "not live" -q
uv run --frozen pytest tests/ -m "not live" -q --cov --timeout=120

cd ../tests/js
npm ci
npx playwright install chromium
npx playwright test
```

Results at commit `8f26057` (macOS, Python 3.12):

| Gate | Result |
|---|---|
| ruff | passed |
| pytest | 1942 collected, 1940 passed, 2 skipped, 148 test files |
| coverage | 90% (CI sets no minimum; `codecov.yml` compares against the base) |
| Playwright | 40 passed, 10 spec files |

- With coverage on, the two `test_downscale_2048_photo_*` tests in `server/tests/test_asset_recommender.py` take about 10 s each on an idle machine and have hit the 30 s test timeout on a loaded one. Hence `--timeout=120` above.
- CI (`test.yml`) runs `uvx ruff` (unpinned) and `uv sync` without `--frozen`, on Python 3.10 to 3.13.
- CI runs only for changes under `server/`, `js/`, `tests/js/` or the workflow file. A documentation-only pull request runs nothing.
- No test is marked `live`. Nothing needs Chrome.
- Tests write to the data folder. Without the `export` line they write to `~/.playworks-biome-mcp`.
- There is no documentation build.

A clone set up with `uv sync` already has `server/.venv/bin/playworks-biome-mcp`. Without uv, in a clone that has no `.venv`, install the way a user does (the editable install is required, D9):

```sh
cd server
python3 -m venv .venv
.venv/bin/pip install -e . "mcp<2"
```

The client command is the absolute path of `server/.venv/bin/playworks-biome-mcp`.

Starting the server connects to port 9222 at once. For a manual run that must not touch a browser or your data, set `LUNA_CDP_PORT=1` and `LUNA_MCP_DATA_DIR=$(mktemp -d)`. The folder must already exist: otherwise startup moves `~/.luna_mcp` into it.

## Environment variables

Paths in this table are in `server/src/luna_mcp/`.

| Variable | Default | Effect | Read in |
|---|---|---|---|
| `LUNA_CDP_PORT` | 9222 | Chrome port on localhost | `server.py`, `cdp_bridge.py` |
| `LUNA_PAGE_FILTER` | none | picks the tab whose title or URL contains it | `server.py` |
| `LUNA_MCP_DATA_DIR` | `~/.playworks-biome-mcp` | state folder | `config.py` |
| `LUNA_PLUGIN_PATH` | none | Luna plugin folder: typemaps, `config.json`, C# rules | `typemap_resolver.py`, `luna_config/locator.py`, `cs_linter/rules.py` |
| `LUNA_JAKEFILE_PATH` | searches upward from the working folder | the `Jakefile.js` to use | `build_intel/locator.py` |
| `LUNA_SCREENSHOT_FORMAT` | `jpeg` | screenshot format | `config.py` |
| `LUNA_SCREENSHOT_QUALITY` | 60 | JPEG quality | `config.py` |
| `LUNA_SCREENSHOT_MAX_WIDTH` | 0 (off) | downscale width | `config.py` |
| `LUNA_VISUAL_LLM` | off | `1` enables the `claude` CLI calls | `sampling.py` |
| `LUNA_CLAUDE_CMD` | `claude` | that command | `sampling.py` |
| `LUNA_VISUAL_CONCURRENCY` | 4 | parallel calls | `sampling.py` |
| `LUNA_RECORD` | 0 | `1` is needed for `record_start` to log anything (batch only) | `composition.py` |
| `LUNA_BUDGET_MODE` | `work` | `warmup` 5k, `work` 30k, `deep_debug` 100k, `auto` from history (batch only) | `server.py`, `budget/tracker.py` |
| `LUNA_BUDGET_DISABLED` | off | `1` turns the budget gate off | `composition.py` |
| `LUNA_BUDGET_CAP` | 30000 | no effect: startup overwrites the cap | `server.py` |
| `LUNA_DEGRADATION` | 1 | `0` turns the offline refusal off | `composition.py` |
| `LUNA_HINTER` | 1 | `0` turns usage hints off | `composition.py` |
| `LUNA_REFLECT` | 1 | `0` turns read-back checks off | `reflect/__init__.py` |
| `LUNA_MCP_VALIDATE` | 1 | `0` turns the batch guard off. Not a safe way around D1: with D2, `set_transform` then writes text into the vector | `tools/batch.py`, `schema_guard.py` |
| `LUNA_MCP_LESSONS` | 1 | `0` skips the lesson database | `server.py` |
| `LUNA_MCP_METRICS` | off | `1` appends to `metrics.jsonl` | `server.py` |
| `LUNA_MCP_WATCHDOG` | off | `1` scans console errors after a batch write | `server.py` |
| `LUNA_PROJECT` | hash of the working folder | key for budget history | `budget/history.py` |
| `LUNA_PROJECT_ID` | `default` | no effect: the function that reads it is never called | `lessons/store.py` |
| `LUNA_CHROME_BIN` | `google-chrome` | browser for the CI runner | `cli/ci.py` |

## State on disk

In the data folder: `lessons.db`, `history.db` (auto budget), `metrics.jsonl`, `recordings/`, `builds/`, `baselines/`, `templates/`, `flag_catalog.json`, `jakefile_patches/`, `jakefile_patches.db`. At startup an existing `~/.luna_mcp` is renamed to the data folder if that folder does not exist yet (`server/src/luna_mcp/config.py`). In the temp folder: `luna_screenshot.jpg` (overwritten each time) and `/tmp/luna_som_*.png`.

## Limits

- macOS and Linux. Windows cannot import the server (D10; read in the code, not run there).
- The playable must be in the first `<iframe>` of the chosen tab, readable from the page (same origin). Unity's [Dev Environment page](https://docs.lunalabs.io/docs/playable/code/plugin-in-browser/dev-environment/) documents that adding `/iframe.html` shows the page without that environment. That the default page embeds the playable as its first iframe is our inference, not tested.
- Animator, editor camera, `show_collider`, `hide_collider`, profiler, reflection, `set_field` and `set_playground_field` tools need Unity's Plugin Debugger extension (`pc.Debugger`).
- `diagnose_object` checks existence, active parents, position, zero scale, layer, mesh and sprite renderers and fallback shaders. It does not check transparency, `CanvasGroup`, masks, parent scale or overlap.
- Live edits are in page memory. A reload drops them. That a transform write redraws a real build is not verified.
- `restore_state` is not a reliable undo: without `__createCopy` it saves `lossyScale` and writes it to `localScale`.
- A Chrome started with a debugging port can be controlled by any program on the machine. Use a throwaway profile.
- `eval_js` runs any JavaScript and is marked read-only.
- Not tested: whether `claude -p` attaches the image paths that `sampling.py` passes as extra arguments.

## Known defects

Found by reading and by offline runs at `8f26057`. Behaviour against a stubbed or mock page is proven; a real Playworks build was not used. Paths are in `server/src/luna_mcp/`.

| # | Defect | Where |
|---|---|---|
| D1 | `get_component`, `set_property`, `set_transform` cannot succeed in `batch`: the guard requires a leading `/`, the page script finds nothing with one. One such line aborts the whole batch, and `_no_validate=true` does not bypass that. | `schema_guard.py`, `tools/batch.py`, `findByPath` in `js/luna_helpers.js` |
| D2 | `batch` passes text for int, float and bool parameters of [54 tools](tools.md#arguments-that-reach-batch-as-strings-d2): `get_console count=10` fails. The bundled templates `check_install_button`, `repro_click` and `diagnose_endcard` fail for this reason. | `server.py` registers the wrappers, so `derive_params` sees `*args, **kw` |
| D3 | **Safety.** `jake_build execute=false` inside `batch` starts the real build, because the text `'false'` is true. Other boolean arguments: D19. | `tools/luna_config_tools.py`, `luna_config/jake_driver.py` |
| D4 | Guard, read-back, budget, offline refusal, hints, lessons, recording and metrics wrap only `batch` calls. | `tools/__init__.py` registers before `apply_composition` runs |
| D5 | `replay`, `record_diff` and `python -m luna_mcp.cli.replay` raise `ImportError`: `tools.batch.dispatch` does not exist. | `tools/record_tools.py`, `cli/replay.py` |
| D6 | `python -m luna_mcp.cli.ci` fails every baseline: nothing fills the registry. Once it does, `size mismatch` would count as a pass (it contains `MATCH`). | `cli/ci.py`, `cli/ci_runner.py` |
| D7 | The client never receives the batch command list: it is appended to `__doc__` after registration. | `server.py` |
| D8 | When the budget downgrades `screenshot`, `analyze_visual` is called without `question` and fails. | `composition.py` |
| D9 | The wheel does not contain `js/luna_helpers.js`. Only a clone with an editable install works. | `luna_runtime.py` |
| D10 | Unconditional `import fcntl` stops startup on Windows. | `regression/store.py` |
| D11 | With Chrome disconnected, `batch` refuses most tools, file-only ones included, and never reconnects by itself. Call `connect` first. | `degradation.py`, `composition.py` |
| D12 | Not wired: `SchemaCache.put` (the property typo check never fires), `BrainScanner.analyze` (`watchdog_report` always reports nothing), lesson writing at run time, the `eval_js` read-back rule. `Page.enable` is never sent and `MarkerMap.expired` is never called, so `click_marker` keeps old coordinates after a reload. | `schema_cache.py`, `watchdog/brain_scan.py`, `lessons/`, `reflect/rules_runtime.py`, `cdp_bridge.py`, `state/marker_map.py` |
| D13 | Clients see `analyze_build_tool` and `get_playground_fields_tool`; `batch` uses the names without `_tool`. | `tools/build_tools.py`, `tools/__init__.py` |
| D14 | The `visual_summary` footer always says `0 errors`. | `js/luna_helpers.js` |
| D15 | `mcp>=1.1.0` has no upper bound; with 2.x the server does not import. | `server/pyproject.toml` |
| D16 | Some code runs in the top page although the playable is in the iframe: `motion_summary` fails with `ReferenceError` (also `analyze_animation` without the LLM); `audit_pc_modules` and `recommend_pc_replacements` see no `pc` there and report every module unused; `pc.*` stubs would not reach the playable; baseline checks seed `Math.random` in the wrong window. `get_connection_info` looks for `pc.Debugger` there and can report `not found` wrongly. The build key of visual baselines also comes from the top page, so a rebuilt playable can reuse old baselines (read in the code). | `tools/timeline_tools.py`, `wiring.py` (`send_fn`), `regression/determinism.py`, `tools/diagnostics_tools.py`, `regression/store.py` |
| D17 | The updater writes wrong values: its job installs `mcp` 2.x, so it counts 1728 tests (1942 exist); its tool count 198 is a text match (115 listed); its version stays 0.1.0 because release headings are `## [vX.Y.Z]`. | `update-readme.yml`, `scripts/update_readme.py` |
| D18 | Keyword routes of `route_intent` fail for errors (`count=`), for multi-word physics questions (unquoted text), and for rebuild and build-size requests (wrong argument name). The `load`, `cta` and `orientation` playtest templates fail at `count=`. | `intent_router/router.py`, `playtest/generator.py` |
| D19 | **Safety.** A boolean argument listed in D2 arrives as text, so any non-empty value is true. In `batch`, `template_save overwrite=false` overwrites the file. `apply_jakefile_patch` and `apply_pc_replacement` only preview with `dry_run=false`; `dry_run=` with nothing after it applies. | `tools/template_tools.py`, `tools/jakefile_tools.py`, `tools/pc_replacer_tools.py` |

## Source text that misleads

Do not copy these docstrings into documentation.

| Says | In fact |
|---|---|
| `set_transform`: world-space xyz | writes the local position, rotation or scale |
| `ping`: use it first | it does not inject the script; on a fresh page it answers `no helpers` until another scene tool has run |
| `get_component`: use `get_components_list` first | that tool is batch only |
| `screenshot`: saved to /tmp | saved in the system temp folder; the reply is the path |
| `eval_js`: runs in the Luna page context | runs in the top page, not the iframe |
| `analyze_visual`, `visual_summary`: token savings | not measured anywhere in the repository |
| `get_deep_property`: requires Luna Debugger | without it, reads the property path directly |

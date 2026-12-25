# Tools

A client sees 115 MCP tools. `batch` accepts 210 names, 99 of which are not MCP tool names (two of those are the short names of D13). 214 distinct names in total. `EXPOSED_TOOLS` has 112.

The model is not told the batch-only names (D7). Defect numbers refer to [the defect list](README.md#known-defects).

Three tools live outside the registry groups: `batch` runs command lines (`tools/batch.py`); `connect` attaches to Chrome again, optionally another port or page filter (`server.py`); `ping` reports whether helpers are in the iframe (`server.py`).

## By source file

Source files are in `server/src/luna_mcp/`. In **Needs**, *helpers* means Chrome plus the injected script in the page's iframe, *Debugger* means Unity's Plugin Debugger extension (`pc.Debugger`), *files* means no browser. While Chrome is disconnected, batch also refuses most of the file-only tools (D11).

| Source | MCP tools | Batch only | Needs | Changes |
|---|---|---|---|---|
| `regression/tools.py` | `visual_baseline_check`, `visual_baseline_invalidate`, `visual_baseline_list`, `visual_baseline_save` | none | Chrome; files in the data folder | save/invalidate write baselines; check seeds `Math.random` in the top page |
| `tools/analysis_tools.py` | none | `compare_objects`, `get_audio_sources`, `get_canvas_info`, `get_deep_property`, `get_physics_settings`, `raycast` | helpers | nothing |
| `tools/asset_tools.py` | `analyze_texture`, `audit_assets`, `recommend_asset_optimization` | `apply_asset_optimization` | files | nothing: real apply is not implemented |
| `tools/budget_tools.py` | `analyze_visual`, `get_budget_status`, `set_budget` | none | `analyze_visual`: helpers | `set_budget`: in-memory budget |
| `tools/build_diff_tools.py` | `diff_builds`, `index_build`, `list_builds` | `bisect_change` | files | `index_build` writes a manifest to the data folder |
| `tools/build_tools.py` | `analyze_build_tool` (batch: `analyze_build`), `get_playground_fields_tool` (batch: `get_playground_fields`) | `get_build_assets` | files: a project with `LunaTemp/` | nothing |
| `tools/compliance_tools.py` | `check_compliance` | none | files; `screenshot_path`: `claude` | nothing. Limits are hard-coded (`compliance/checker.py`) |
| `tools/coverage_tools.py` | `coverage_report` | `coverage_raw` | Chrome profiler | nothing |
| `tools/cs_linter_tools.py` | `audit_required_apis`, `lint_csharp` | none | files: C# sources | nothing |
| `tools/debug_native_tools.py` | `luna_debug_discover` | `luna_debug_invoke` | Debugger | `luna_debug_invoke`: any Debugger message |
| `tools/debugger_tools.py` | none | `debug_pause`, `debug_resume`, `get_call_stack`, `get_scope_variables`, `remove_breakpoint`, `set_breakpoint` | Chrome debugger | breakpoints and pause halt the page |
| `tools/diagnostics_tools.py` | `eval_js`, `get_connection_info`, `get_console`, `get_startup_timing`, `screenshot` | `discover_custom_components`, `get_build_environment`, `list_pages`, `luna_report`, `register_custom_components` | Chrome; custom components: helpers and Debugger; `list_pages`: port only | `eval_js`: any JavaScript (top page); `screenshot`: temp file; `register_custom_components`: Debugger registry |
| `tools/distiller_tools.py` | `distill_hierarchy` | none | text input; `claude` optional | nothing |
| `tools/emulation_tools.py` | `clear_emulation`, `set_cpu_throttle`, `set_device_metrics` | none | Chrome | browser emulation |
| `tools/events_tools.py` | `get_events`, `watch` | `set_event_filter`, `stream_until` | Chrome events | `stream_until` runs the JavaScript you pass (top page); `set_event_filter`: in memory |
| `tools/explainer_tools.py` | `explain_code`, `explain_function` | none | helpers; `claude` optional | nothing |
| `tools/flag_explorer_tools.py` | `discover_flags`, `list_flag_catalog`, `recommend_flags` | `lookup_flag` | files: `Jakefile.js`, `flag_catalog.json` | nothing |
| `tools/heap_tools.py` | `heap_sample` | none | Chrome profiler | nothing |
| `tools/input_tools.py` | `simulate_swipe` | `simulate_click`, `simulate_drag`, `simulate_key`, `simulate_multitouch`, `simulate_pinch`, `simulate_touch` | Chrome input | all: send input to the page |
| `tools/insights_tools.py` | `insights_events`, `insights_state` | `insights_record_start` | helpers | `insights_record_start` wraps `window.pi.logEvent` |
| `tools/intent_tools.py` | `route_intent` | none | what the routed tool needs; `claude` optional | can run other batch tools (D18) |
| `tools/jake_tasks_tools.py` | `discover_jake_tasks` | none | files; `jake` on `PATH` | starts `jake -T` in the folder you pass |
| `tools/jakefile_tools.py` | none | `analyze_jakefile`, `apply_jakefile_patch`, `revert_jakefile_patch`, `suggest_jakefile_patch` | files: `Jakefile.js`, `git`; `suggest_…`: `claude` | `apply_…`/`revert_…` rewrite `Jakefile.js` (`dry_run` defaults to true; in batch see D19) |
| `tools/lifecycle_tools.py` | `lifecycle_events`, `wait_for_lifecycle` | none | helpers | adds event listeners in the page |
| `tools/llm_tools.py` | `analyze_screenshot`, `describe_playable`, `verify_visual_state` | `compare_screenshots` | Chrome and `claude` | temp screenshot files; image content leaves through `claude` |
| `tools/luna_config_tools.py` | `luna_config_diff`, `luna_config_get` | `jake_build`, `luna_config_set` | files: `config.json`, `jake` | `luna_config_set` writes the file (one `.bak`); `jake_build` runs `./jake build` (D3) |
| `tools/macro_tools.py` | `ask`, `do`, `endcard`, `gameplay`, `monetization` | none | `claude` | `do`, `endcard`, `gameplay`, `monetization` run plans that may write; `ask` rejects tools outside `macro/whitelist.py` |
| `tools/modify_tools.py` | `set_property`, `set_transform` | none | helpers | live component values and local transform |
| `tools/netcond_tools.py` | `block_urls`, `clear_network`, `set_network` | none | Chrome | network emulation and URL blocking |
| `tools/network_tools.py` | none | `get_memory_info`, `get_network_requests`, `trigger_gc` | Chrome | `trigger_gc` forces garbage collection |
| `tools/optimize_tools.py` | `optimize_build_size`, `optimize_status` | none | files and Chrome; `claude` for the Jakefile part | nothing: returns a plan |
| `tools/particle_tools.py` | `audit_particles` | none | helpers | nothing |
| `tools/pc_replacer_tools.py` | `audit_pc_modules`, `recommend_pc_replacements` | `apply_pc_replacement`, `revert_pc_replacement`, `validate_pc_replacement` | Chrome (top page, D16); `validate_…`: baseline | `apply_…`/`revert_…` patch `pc.*` in the top page (`dry_run`: see D19) |
| `tools/perf_tools.py` | `cdp_perf_metrics` | none | Chrome | nothing |
| `tools/physics_forensics_tools.py` | `inspect_bodies`, `physics_query` | `contact_pairs` | helpers | nothing |
| `tools/physics_tools.py` | `diagnose_physics`, `physics_health_check` | `compare_physics_states`, `detect_physics_backend` | helpers; `claude` optional | nothing |
| `tools/playground_tools.py` | `set_playground_field` | none | helpers, Debugger | one Playground field until reload |
| `tools/playtest_tools.py` | `generate_playtest`, `run_generated_playtest` | none | `generate_…`: keyword template, else `claude` | `run_generated_playtest` runs any batch script you pass |
| `tools/playworks_tools.py` | `diagnose_rendering`, `get_animator_graph`, `get_gpu_info`, `get_luna_counters`, `get_performance_metrics`, `get_shader_variants`, `get_vram_usage`, `inspect_environment`, `step_frame` | `audit_build_size`, `audit_textures`, `audit_unused_assets`, `audit_unused_modules`, `diagnose_bottlenecks`, `get_build_recommendations`, `get_render_stats`, `move_camera`, `toggle_active` | helpers; `get_animator_graph`: Debugger | `step_frame` (time scale), `toggle_active`, `move_camera` |
| `tools/record_tools.py` | `record_diff`, `record_list`, `record_start`, `record_stop`, `replay` | none | files in the data folder | writes recordings; `replay` and `record_diff` fail (D5) |
| `tools/reflection_tools.py` | none | `debugger_message`, `get_assemblies`, `get_component_fields`, `get_enums`, `get_selection`, `get_type_info`, `log_component`, `log_object`, `select_object` | helpers; most need the Debugger | `select_object`, `log_…`, `debugger_message` |
| `tools/scene_tools.py` | `find_objects`, `find_objects_by_component`, `get_component`, `get_hierarchy`, `get_object_detail` | `get_components_list` | helpers | nothing |
| `tools/som_tools.py` | `click_marker`, `inspect_marker`, `screenshot_som` | `list_markers` | helpers, screenshot | writes `/tmp/luna_som_*.png`; `click_marker` clicks (stale after a reload, D12) |
| `tools/source_tools.py` | none | `find_method`, `get_source_context`, `resolve_stack_trace` | Chrome debugger; typemaps optional | enables the JavaScript debugger |
| `tools/state_tools.py` | none | `restore_state`, `snapshot_state`, `watch_property` | helpers | `restore_state` writes a transform (not a reliable undo, see README) |
| `tools/stats_tools.py` | `mcp_stats` | none | nothing | nothing |
| `tools/tappable_tools.py` | `hit_test`, `why_not_tappable` | none | helpers | nothing |
| `tools/template_tools.py` | `template`, `template_list`, `template_save` | none | what the template needs | `template` runs batch commands; `template_save` writes to the data folder (`overwrite`: see D19) |
| `tools/text_tools.py` | `diagnose_text` | none | helpers | forces a text mesh update |
| `tools/timeline_tools.py` | `analyze_animation`, `motion_summary` | `capture_timeline`, `compare_animation_states` | Chrome; `claude` optional | temp screenshot files; `motion_summary` fails (D16) |
| `tools/trace_tools.py` | `trace_frames` | none | Chrome tracing | nothing |
| `tools/triage_tools.py` | `triage_console` | none | Chrome console; `claude` optional | nothing |
| `tools/tween_tools.py` | `tween_health`, `tween_inventory` | `tween_control` | helpers | `tween_control` pauses, plays, kills or completes tweens |
| `tools/typemap_tools.py` | none | `get_class_api`, `resolve_method` | files: typemaps in `LUNA_PLUGIN_PATH` | nothing |
| `tools/visual_tools.py` | `diagnose_object`, `pause_game`, `resume_game`, `visual_summary` | `audit_materials`, `edit_animator_state`, `get_animator_state`, `get_deep_link`, `get_game_state`, `get_layers`, `get_materials`, `get_shader_report`, `hide_collider`, `hide_collider_overlays`, `set_animator_param`, `set_field`, `show_all_collider_overlays`, `show_collider`, `show_collider_overlay`, `toggle_editor_camera`, `toggle_profiler`, `visual_diff` | helpers; animator, editor camera, `show_collider`, `hide_collider`, profiler and `set_field`: Debugger | pause/resume, animator, collider overlays, `set_field`, editor camera, profiler overlay |
| `tools/watchdog_tools.py` | `watchdog_report` | none | nothing | nothing |

## Read-only annotations

`maybe_expose` marks a tool read-only unless told otherwise. These 16 are marked as writing: `block_urls`, `clear_emulation`, `clear_network`, `diagnose_text`, `index_build`, `set_cpu_throttle`, `set_device_metrics`, `set_network`, `set_playground_field`, `set_property`, `set_transform`, `simulate_swipe`, `step_frame`, `template_save`, `visual_baseline_invalidate`, `visual_baseline_save`.

These MCP tools change state but are marked read-only, so a client may not ask before running them: `eval_js`, `do`, `endcard`, `gameplay`, `monetization`, `route_intent`, `run_generated_playtest`, `template`, `click_marker`, `pause_game`, `resume_game`, `record_start`, `record_stop`, `replay`, `set_budget`, `visual_baseline_check`, `discover_jake_tasks`. `batch`, `connect` and `ping` carry no annotation at all. The list is from reading the handlers; recheck it when you add a tool.

## Arguments that reach batch as strings (D2)

54 tools declare int, float or bool parameters that `batch` does not convert. Omit those arguments where a default exists. Where the parameter is required, the handler receives text.

`analyze_animation`, `apply_asset_optimization`, `apply_jakefile_patch`, `apply_pc_replacement`, `capture_timeline`, `click_marker`, `compare_animation_states`, `coverage_raw`, `coverage_report`, `diagnose_physics`, `distill_hierarchy`, `eval_js`, `get_build_assets`, `get_console`, `get_events`, `get_hierarchy`, `get_network_requests`, `get_scope_variables`, `get_source_context`, `heap_sample`, `hit_test`, `inspect_bodies`, `inspect_marker`, `jake_build`, `lifecycle_events`, `list_pages`, `motion_summary`, `move_camera`, `optimize_build_size`, `physics_query`, `raycast`, `recommend_asset_optimization`, `recommend_pc_replacements`, `replay`, `screenshot_som`, `set_breakpoint`, `set_cpu_throttle`, `set_device_metrics`, `set_transform`, `simulate_click`, `simulate_drag`, `simulate_key`, `simulate_pinch`, `simulate_swipe`, `simulate_touch`, `stream_until`, `template_save`, `trace_frames`, `triage_console`, `tween_health`, `visual_baseline_save`, `wait_for_lifecycle`, `watch`, `watch_property`.

## Regenerate the lists

Run from `server/`. It imports the server without connecting to Chrome.

```sh
LUNA_MCP_DATA_DIR=$(mktemp -d) uv run --frozen python - <<'EOF'
import asyncio, inspect
from luna_mcp import server as s
from luna_mcp.tools.batch import _TOOL_REGISTRY
listed = {t.name for t in asyncio.run(s.mcp.list_tools())}
print(len(listed), len(_TOOL_REGISTRY), "batch only:", len(set(_TOOL_REGISTRY) - listed))
for name, (fn, _) in sorted(s._all_tools.items()):
    where = "mcp" if {name, name + "_tool"} & listed else "batch"
    print(where, name, inspect.getsourcefile(inspect.unwrap(fn)).split("luna_mcp/")[-1])
EOF
```

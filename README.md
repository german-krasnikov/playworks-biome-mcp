# Playworks Biome MCP

**Ask your AI why a button is missing. It checks your running Luna playable.**

Unofficial MCP server for debugging Unity Playworks (formerly Luna) playable ads in Chrome · Claude Code, Codex and other MCP clients · macOS or Linux, Python 3.10+ · runs on your machine · free, MIT license, beta

[!["The button was fine. Its parent was off." A playable ad end card in a browser window, beside its scene layers: Background, Title, Hero and CTA. The install button sits in the CTA layer, which was inactive and is now active. The check on the button reads: OK, active, self and parents.](.github/assets/film.svg)](#when-the-console-is-empty-check-the-object)

Illustration. The replies come from this server running on a small test scene, not on a live ad. [See the requests and replies](#when-the-console-is-empty-check-the-object).

Your AI can read the scene hierarchy by Unity object name, list console errors, take screenshots and check a single object. Setup changes nothing in your Unity project.

[Quick start](#quick-start) · [What you can ask](#what-you-can-ask) · [Limits](#limits-and-safety) · [Changelog](CHANGELOG.md)

## Quick Start

You need Git, Python 3.10 or newer, Chrome, an MCP client, and a develop build from the Unity Playworks Plugin. Windows is not supported.

**1. Install the server and connect your client.**

```sh
git clone https://github.com/german-krasnikov/playworks-biome-mcp.git
cd playworks-biome-mcp/server
python3 -m venv .venv
.venv/bin/pip install -e . "mcp<2"
```

Stay in this folder. For Claude Code:

```sh
claude mcp add -s user playworks-biome-mcp -- "$PWD/.venv/bin/playworks-biome-mcp"
```

For Codex:

```sh
codex mcp add playworks-biome-mcp -- "$PWD/.venv/bin/playworks-biome-mcp"
```

Then check it. Chrome can stay closed. `codex mcp list` shows the server as `enabled`. For Claude Code, run `claude mcp list` in a project folder you already use with it:

```text
playworks-biome-mcp: … - ✔ Connected
```

Keep the cloned folder, because the server runs from it. Keep `"mcp<2"` too: the server does not start with version 2 of that package.

**If something goes wrong:**

- pip mentions `setup.py`: your `python3` is older than 3.10. Delete `.venv` and start again with a newer one, for example `python3.12 -m venv .venv`.
- `Not checked (folder not trusted …)`: start `claude` in that folder once and trust it.
- Any other failure: run `.venv/bin/playworks-biome-mcp` in the `server` folder and read the error. With no debugging Chrome open, a healthy server prints `Chrome not available at startup` and waits. Press Ctrl+D to stop it.

**2. Open your build in a separate Chrome window.** Start Chrome with a debugging port and its own profile:

```sh
# macOS
/Applications/Google\ Chrome.app/Contents/MacOS/Google\ Chrome \
  --remote-debugging-port=9222 --user-data-dir=/tmp/luna-debug-profile

# Linux
google-chrome --remote-debugging-port=9222 --user-data-dir=/tmp/luna-debug-profile
```

Start the develop build from the Playworks Plugin and open its address in **this** window, for example `http://127.0.0.1:8000/`. Use the [Dev Environment](https://docs.lunalabs.io/docs/playable/code/plugin-in-browser/dev-environment/) page, not the address that ends in `/iframe.html`: the server looks for the playable in the page's first iframe, served from the same address.

We have not tested steps 2 and 3 on a live Playworks build yet. If your page behaves differently, [tell us](https://github.com/german-krasnikov/playworks-biome-mcp/issues).

While this window is open, any program on your computer can control it through the port. Do not sign in to accounts there, and close it when you are done.

**3. Ask.** Restart your client and ask: "Show the scene hierarchy of my playable." The reply is a tree of your own objects. This shortened one is from the test scene, and `!` marks an object that is switched off:

```text
EndCard [Canvas]
  Title [Text]
  CTA !
    InstallButton [Image, Button]
```

Now pick an object that should be on screen and [ask why it is not](#when-the-console-is-empty-check-the-object). If a large scene comes back as a `[DISTILLED]` summary, ask for one branch: "Show only `EndCard`."

**If you see an error instead:**

- `Cannot connect to host localhost:9222`: Chrome is closed or runs without the port. Repeat step 2.
- `No debuggable page found`: Chrome answers, but your build is not open in that window, or `LUNA_PAGE_FILTER` matches no tab.
- `luna helpers unavailable after inject attempt`: the page has no iframe the server can use. Check the address in step 2.

<details>
<summary>Cursor, Windsurf and other MCP clients</summary>

Add this to your client's MCP configuration, with the real path to your clone. We have not tested Cursor or Windsurf.

```json
{
  "mcpServers": {
    "playworks-biome-mcp": {
      "command": "/absolute/path/to/playworks-biome-mcp/server/.venv/bin/playworks-biome-mcp"
    }
  }
}
```

</details>

<details>
<summary>Several tabs, another port or a blank screenshot</summary>

**Several tabs.** The server takes the first normal tab. To choose one, set `LUNA_PAGE_FILTER` to a part of its title or address. If the server is already registered, remove it first with `claude mcp remove playworks-biome-mcp -s user` or `codex mcp remove playworks-biome-mcp`.

```sh
# Claude Code
claude mcp add -s user playworks-biome-mcp -e LUNA_PAGE_FILTER=my-build -- "$PWD/.venv/bin/playworks-biome-mcp"

# Codex
codex mcp add playworks-biome-mcp --env LUNA_PAGE_FILTER=my-build -- "$PWD/.venv/bin/playworks-biome-mcp"
```

**Another port.** Set `LUNA_CDP_PORT` the same way. The default is 9222.

**A blank screenshot.** Keep the Chrome window visible, not minimized.

</details>

## What You Can Ask

Change the names to match your project. The [tool map](AI/tools.md) lists every tool and what it needs.

- **Find out why an object is not showing.** "Why is `EndCard/CTA/InstallButton` not showing?" (`diagnose_object`)
- **See the scene and what is switched off.** "Show the hierarchy and list the inactive objects." (`get_hierarchy`)
- **Check the errors and the picture.** "List the console errors and take a screenshot." The screenshot is saved as a file, and your client gets its path. (`get_console`, `screenshot`)
- **Try a value without a rebuild.** "Set the scale of `Level/Player` to 2, then read it back." A page reload drops the change. We have not checked on a live build that the picture follows. (`set_transform`, `get_object_detail`)
- **Compare two build folders.** "Index `builds/v1` and `builds/v2`, then show which files grew." This one does not need Chrome. (`index_build`, `diff_builds`)

## When the Console Is Empty, Check the Object

A button whose parent is switched off throws no error. The scene still has the answer. Ask with the path of your own object:

> Why is `EndCard/CTA/InstallButton` not showing?

If you do not know the path, ask "Find the objects called Install" first (`find_objects`). The check itself is `diagnose_object`. This is its reply for the scene in the film:

```text
DIAGNOSE: EndCard/CTA/InstallButton
[OK] exists
[!!] INACTIVE: parent "CTA" is inactive
[OK] position: (0.0, 0.0, 0.0)
[OK] scale: (1.0, 1.0, 1.0)
[OK] layer: 0 (Default)
[--] no renderer component
[--] no console errors mentioning "InstallButton"
```

The button is there. Its parent `CTA` is off. Switch it on in Unity, rebuild and ask again. The line then reads `[OK] active (self + parents)`.

`no renderer component` is normal for a UI button. That check covers meshes and sprites, not UI images.

The same check names other causes:

| The object… | The reply says |
|---|---|
| has scale zero | `[!!] scale: (0.0, 0.0, 0.0) (ZERO SCALE)` |
| has its sprite renderer off | `[!!] renderer: SpriteRenderer (DISABLED)` |
| is not at that path | `[!!] NOT FOUND: EndCard/InstallButton` |

<details>
<summary>The scene, the check and the console in one call, with the full reply</summary>

Paste this with your own path. Put quotes around a path with spaces.

```text
Call batch from playworks-biome-mcp:

get_hierarchy depth=3
diagnose_object path=EndCard/CTA/InstallButton
get_console level=E
```

```text
--- get_hierarchy ---
Main Camera [Camera]
EndCard [Canvas]
  Background [Image]
  Title [Text]
  Hero [Image]
  CTA !
    InstallButton [Image, Button]

--- diagnose_object ---
DIAGNOSE: EndCard/CTA/InstallButton
[OK] exists
[!!] INACTIVE: parent "CTA" is inactive
[OK] position: (0.0, 0.0, 0.0)
[OK] scale: (1.0, 1.0, 1.0)
[OK] layer: 0 (Default)
[--] no renderer component
[--] no console errors mentioning "InstallButton"

--- get_console ---
(no console messages)
```

If a batch answers `[DEGRADED:chrome:offline …]`, the server is not connected to Chrome. Ask your assistant to call `connect`, then try again.

`get_component`, `set_property` and `set_transform` do not work inside a batch. Your assistant has to call them on their own.

</details>

All replies come from the real server and its page script. They ran on a small scene built with the repository's [test mocks](tests/js/mocks/scene.js), with a stand-in for Chrome. The scene itself is not in the repository. For the second reading we switched `CTA` on in that scene. No ad was rebuilt.

## How It Works

[![Your AI asks why the install button is missing. Biome, on your computer, checks the object in the playable open in Chrome and gets the result back. Your AI answers: its parent CTA is off.](.github/assets/how-it-works.svg)](AI/architecture.md)

1. Your AI client starts a Python server on your machine and calls its tools.
2. The server connects to the Chrome window you opened and adds a helper script to the running page.
3. The script reads the Luna scene by object path. The server returns the result as text, and your AI answers from it.

## Limits and Safety

- **Status.** Beta. The automated tests use mock scenes, not live builds. [Known defects](AI/README.md#known-defects)
- **What the object check covers.** Existence, active parents, zero scale, a position beyond 9,999 on any axis, mesh and sprite renderers, and fallback shaders. It does not check UI images, transparency, `CanvasGroup`, masks, a parent's scale or what lies on top. If no line says `[!!]`, check those yourself.
- **What it can change.** The running page. Reload it to drop live edits.
- **Your files.** `batch` runs several commands in one call, and some of them reach your project. `luna_config_set` overwrites Luna's `config.json` without a preview and keeps one `.bak` copy. `jake_build` can start a build. **Never write `execute=false` there: it starts the build.** Leave `execute` out to get a preview.
- **Approval.** Keep your client's approval on for this server. `eval_js` runs any JavaScript, and `run_generated_playtest` and `template` can run `batch` commands. All three are marked read-only, so your client may not ask by itself. [Full list](AI/tools.md#read-only-annotations)
- **Your data.** Replies go to your AI client and its provider. The server's own image analysis is off unless you set `LUNA_VISUAL_LLM=1`.
- **Extra extension.** Animator, editor camera and some collider tools need Unity's Plugin Debugger extension.

## When Another Tool Fits Better

Stay here when the question is about a Unity object in the running scene. Otherwise:

- **To click through the scene and edit values by hand:** Unity's own [Playworks Plugin Debugger](https://docs.lunalabs.io/docs/playable/code/plugin-in-browser/plugin-debugger/).
- **For ordinary web pages, network and performance work:** [Chrome DevTools MCP](https://github.com/ChromeDevTools/chrome-devtools-mcp).

Checked December 25, 2026.

## Documentation

| Goal | Page |
|---|---|
| Find a tool and what it needs | [Tool map](AI/tools.md) |
| Follow a request through the code | [Architecture](AI/architecture.md) |
| Set up, test and maintain the project | [Maintainer notes](AI/README.md) |

## Contributing

[Open an issue](https://github.com/german-krasnikov/playworks-biome-mcp/issues) or send a pull request. The tests need no Chrome. The commands are in the [maintainer notes](AI/README.md#setup-and-gates).

## More from Biome

| Repository | What it does |
|---|---|
| [unity-biome-mcp](https://github.com/german-krasnikov/unity-biome-mcp) | Edit and playtest an open Unity project from an AI client, a terminal or a chat in the editor |
| [biome-unity-spark-mcp](https://github.com/german-krasnikov/biome-unity-spark-mcp) | Experimental: let an AI client take screenshots of a Unity Spark tab |
| [biome-cocos-mcp](https://github.com/german-krasnikov/biome-cocos-mcp) | Edit Cocos Creator scenes and assets from an MCP client or a terminal |
| [biome-html](https://github.com/german-krasnikov/biome-html) | Play the browser games built with these engines |
| [biome-mcp](https://github.com/german-krasnikov/biome-mcp) | The Python framework under the Unity, Cocos and Spark servers |

## License

[MIT](LICENSE). This is an independent community project. It is not affiliated with, endorsed by or sponsored by Unity or Luna Labs.

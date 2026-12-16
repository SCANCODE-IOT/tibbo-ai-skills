<div align="center">

# Tibbo Skills for AI agents

**Agent skills that turn your AI into a Tibbo firmware and AppBlocks engineer.**

Write and review Tibbo BASIC firmware, pick Tibbits and check TPS power budgets,
read, fix and generate AppBlocks projects - with real Tibbo API data instead of guesswork.

Claude · ChatGPT / Codex · Gemini · Kimi · DeepSeek · GLM

[![Tests](https://github.com/scancode-iot/tibbo-ai-skills/actions/workflows/tests.yml/badge.svg)](https://github.com/scancode-iot/tibbo-ai-skills/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Skills](https://img.shields.io/badge/skills-2-6f42c1)](#the-skills)
[![Python](https://img.shields.io/badge/python-3.9%2B%20·%20stdlib%20only-3776ab)](#requirements)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-open%20standard-2ea44f)](https://agentskills.io)
[![Telegram](https://img.shields.io/badge/Telegram-news%20(RU)-26A5E4?logo=telegram&logoColor=white)](https://t.me/tibbotechnologyru)

**English** · [Русский](README.ru.md) · [繁體中文](README.zh-TW.md)

</div>

---

<p align="center"><img src="docs/images/demo.gif" alt="tps_check.py numbers the mistakes of a TPP3 layout on the board; the fixed layout has no errors and uses 563 of 1500 mA of the 5 V budget" width="820"></p>

## Why

Tibbo devices run TiOS - an event-driven OS with its own BASIC dialect, static memory, per-channel cursors
(`sock.num`, `ser.num`), and 60+ libraries that silently do nothing unless every callback and `*_proc_*` hook is wired.
Tibbit selection has its own traps: socket shapes, UART/interrupt lines, 9–18 V inputs on some power Tibbits, ±15 V rails.

General-purpose AI models know little of this and invent API names. These skills give the model the exact reference
data, working rules and offline checking tools, so its answers can be verified rather than trusted. They follow the open
[Agent Skills](https://agentskills.io) format, so the same folders work in Claude, Codex, Gemini CLI, Kimi Code,
Deep Code and other agents; a chat pack covers web chats.

> Tested by Tibbo Technology engineers in Taiwan.

## The skills

| Skill | What your AI can do with it |
|---|---|
| [**tibbo-firmware**](skills/tibbo-firmware/) | Write, review and debug Tibbo BASIC / Tibbo C firmware for TiOS (TPP2/TPP3, DS, EM, WM, WS devices); start a project from a generator or one of 23 ready programs (`tibbo_new.py`, `recipes/`, including a TLS root certificate that can be replaced over the network); check the code against the exact API of your platform (`tibbo_lint.py`) and **compile it with Tibbo's own compiler** (`tibbo_build.py`); find devices on the network and upload firmware without opening TIDE (`tibbo_device.py`, experimental); choose Tibbits for a task, lay them out in TPS sockets and check lines, UART/INT, connectors, PoE and the +5 V power budget; draw the board and firmware state machines. Linux boards LTPP3(G2): Tibbits, power, sockets and first steps. |
| [**appblocks**](skills/appblocks/) | Explain, review, edit and generate [AppBlocks](https://appblocks.io) projects (exported JSON); draw the logic flow; check the hardware through `tibbo-firmware`; start from one of 6 ready projects for TiOS; compile the generated firmware with Tibbo's TIDE compiler; set up MQTT with your own broker; work with the AppBlocks Cloud API (projects, devices, OTA, workflows) with confirmation before any write; explain **Zephyr**, which Tibbo recommends for new TPS projects (when TiOS is still the right choice, how to load it into a TPS, how to move a project); find a ready project among the 79 on appblocks.io and know what the editor fixes in them on opening; offer Tibbo's ready products first (Modbus → MQTT and Modbus ↔ SNMP gateways, Modbus TCP → RTU with LCD, e-mail alarms) and check projects with several part numbers (one Tibbit per socket in every variant). |

The two skills are designed to work together: AppBlocks hardware goes through the TPS checker of `tibbo-firmware`,
and firmware that AppBlocks generates for TiOS is reviewed with the `tibbo-firmware` checklist.

```mermaid
flowchart LR
    U([Your request]) --> C{Your AI agent}
    C -->|firmware, Tibbits, power| F[tibbo-firmware]
    C -->|AppBlocks project or cloud| A[appblocks]
    A -->|hardware of the project| T[tps_check.py]
    F --> T
    F --> G[tibbo_new.py + 23 recipes:<br/>project that compiles]
    G --> N[tibbo_lint.py: exact API of the platform]
    N --> B[tibbo_build.py: Tibbo's compiler]
    B --> D[tibbo_device.py: upload, run]
    F --> R[(TiOS API · 47 platforms<br/>libraries · 84 Tibbits)]
    A --> K[(182 editor blocks · 79 projects<br/>Cloud API reference)]
    T --> S[Board SVG + power budget]
    A --> L[Logic flow SVG]
```

## What it looks like

<table>
<tr>
<td width="50%" valign="top">

**TPS board check** - sockets, Tibbits, `PL_IO_NUM_*` lines, `ser.num`, +5 V budget, drawn in the style of the Tibbo configurator.

<img src="docs/images/tps-board-tpp3.svg" alt="TPP3 board with Tibbits and power budget" />

</td>
<td width="50%" valign="top">

**Errors are numbered on the board** - wrong socket, 24 V into a 9–18 V supply, missing connector.

<img src="docs/images/tps-board-error.svg" alt="TPS configuration with numbered errors" />

</td>
</tr>
<tr>
<td colspan="2">

**AppBlocks logic flow** - groups, nodes at their editor positions, coloured by role, port labels on links.

<img src="docs/images/appblocks-flow.svg" alt="AppBlocks logic flow diagram" />

</td>
</tr>
<tr>
<td colspan="2">

**Firmware state machine** - states, outputs, transitions and fault paths taken from the code.

<img src="docs/images/state-diagram.svg" alt="Firmware state machine diagram" />

</td>
</tr>
</table>

> Diagram labels are in Russian, as in the original tooling. The AI answers in the language you write in.

## Works with

| Your AI | How | Runs the checks itself |
|---|---|---|
| **Claude** - apps, Claude Code, API | skills (zip upload, plugin, folder) | yes |
| **ChatGPT / Codex** - Codex CLI, Codex IDE extension | skills folder `~/.agents/skills` | yes |
| **Gemini** - Gemini CLI | skills folder | yes |
| **Kimi** - Kimi Code | skills folder | yes |
| **Kimi app (K3, K3.1 Pro)** - desktop and kimi.com, Agent mode | skill from Word documents: [Kimi set](docs/kimi/tibbo-skills-kimi-app.zip) | gives you the commands |
| **DeepSeek** - Deep Code, OpenCode, Claude Code | skills folder | yes |
| **GLM (Z.ai)** - Z Code, Claude Code, OpenCode, Codex | skills folder of the agent | yes |
| **Web chats** - ChatGPT, Gemini, Kimi, DeepSeek, GLM | chat pack | ChatGPT with code interpreter: yes; others give you the commands |

The quality still depends on the model: smaller models skip steps more often, so let the scripts check their work.

## Installation

Download from the [latest release](https://github.com/SCANCODE-IOT/tibbo-ai-skills/releases/latest).
Install **both** skills - `appblocks` uses the board checker from `tibbo-firmware`.
**Step-by-step guide for every AI: [docs/INSTALL.md](docs/INSTALL.md).**

| You use | Quick start |
|---|---|
| Claude apps | Customize → Skills → + → Upload a skill: `tibbo-firmware.zip`, then `appblocks.zip` |
| Claude Code | `/plugin marketplace add SCANCODE-IOT/tibbo-ai-skills`, then `/plugin install tibbo-skills@scancode` |
| Codex, Gemini CLI, Kimi Code, Deep Code and other agents | unpack *Source code (zip)* and run `python tools/install.py` |
| Kimi app (K3, K3.1 Pro) | [tibbo-skills-kimi-app.zip](docs/kimi/tibbo-skills-kimi-app.zip): Agent mode → Skills → "Convert Office Documents into a Skill" ([guide](docs/kimi/tibbo-skills-kimi-guide.ru.docx), Word, RU) |
| ChatGPT, Gemini, Kimi, DeepSeek, GLM in the browser | `tibbo-chat-pack.zip`: instructions + knowledge files + scripts |

The installer puts both skills into `~/.agents/skills/` (read by Codex, Gemini CLI, Kimi Code, Deep Code, Cline, Zed)
and into `~/.claude/skills/` if Claude Code is installed, then runs a self-test. `--agent opencode|cursor|copilot|all`,
`--project <folder>` and `--uninstall` are also available.

### Updating

Tell your agent **"Update the Tibbo skills"** - it runs the updater that ships with the skill
(`skills/tibbo-firmware/scripts/skills_update.py`, `--check` shows the installed and the latest version).
Or run `python tools/install.py --update` from the unpacked repository: it updates every agent where the skills are
installed. Claude Code plugin: `/plugin marketplace update scancode`, then `/plugin update tibbo-skills@scancode`.
Claude apps, the Kimi app and web chats: replace the files with the new ones.
**Every platform step by step: [docs/INSTALL.md → Updating](docs/INSTALL.md#updating).**
To get notified about new versions: **Watch → Custom → Releases** on this page, or follow our
[Telegram channel](https://t.me/tibbotechnologyru) (in Russian) - new versions, recipes and Tibbo news.

## Usage examples

Just describe the task - the agent picks the skill by itself.

```text
I need a TPP3 controller that reads 4 Modbus RTU meters over RS485 and publishes
to MQTT over Wi-Fi. Powered from 24 V in the cabinet, up to 50 °C. Pick the Tibbits
and check the power.
```

```text
Review this Tibbo BASIC project for TPP2W(G3): main.tbs, device.tbs, global.tbh (attached).
Focus on socket handling and DHCP.
```

```text
Here is my AppBlocks export (attached). Explain what the device does,
draw the logic and the board, and list the problems.
```

```text
Add a "pump runtime" variable to this AppBlocks project and reset it every day at midnight.
```

Good habits that make answers better:

- **Name the platform exactly** - `TPP3W(G2)`, `TPP2W(G3)`, `DS1102W`, `EM2000W`.
- **Say which Tibbits sit in which sockets** and **what feeds the power** (12/24/48 V through which Tibbit, PoE).
- For library code, mention `src_lib_ver` from your `.tpr`.

The agent checks the code against the reference data and, where it can run scripts, compiles it with Tibbo's own
compiler: the Node.js port (needs Node.js 18+ and git, installed once with your consent, the code stays on your
computer), your TIDE when it is installed, or - only with your consent - Tibbo's cloud build service. It says what
was and was not verified; in a web chat nothing is compiled and the answer says so. A clean build is not a test:
always try the firmware on real hardware. What the agent can reach in your setup: [docs/INSTALL.md](docs/INSTALL.md#building-and-uploading-firmware).

## Measured

The repository has [19 control tasks with automatic checks](evals/README.md): the result is compiled by Tibbo's
compiler and checked by the skills' tools. First run (the first 14 tasks), 10 November 2026:

| | Tasks solved | Checks passed |
|---|---|---|
| Claude Sonnet 5.5 with the skills | 14 of 14 | 64 of 64 |
| Claude Haiku 5.5 (the small model) with the skills | 14 of 14 | 64 of 64 |
| Claude Sonnet 5.5 without the skills | 4 of 14 | 39 of 64 |

Without the skills not one firmware project built. The checks are narrow ("builds and contains what was asked", not
"works on the device"), and other agents have not been run yet: one command does it, see `evals/README.md`.
Run of 16 November 2026 (skills 2.4, all 16 tasks): Sonnet 5.5 with the skills 16 of 16 (70 of 70 checks), without
them 5 of 16 (39 of 70). Run of 6 December 2026 (skills 2.6, 19 tasks): with the skills 19 of 19 (83 of 83; 18 of 19 before one check's pattern was widened to accept a correct answer); the three
new tasks without the skills - 1 of 3 (5 of 13). Details: [evals/RESULTS.md](evals/RESULTS.md).

## Repository layout

```text
tibbo-ai-skills/
├── skills/
│   ├── tibbo-firmware/        # SKILL.md, references/, data/, scripts/, tests/
│   └── appblocks/             # SKILL.md, references/, scripts/, examples/, tests/
├── evals/                     # control tasks with automatic checks, results of the first run
├── chat-pack/                 # PROMPT.md and README for web chats (knowledge files are built from the skills)
├── .claude-plugin/
│   └── marketplace.json       # Claude Code plugin catalog
├── docs/                      # INSTALL.md / INSTALL.ru.md, images generated by the skills' own scripts
├── tools/install.py           # installs both skills into Codex, Gemini CLI, Kimi Code, Claude Code and others
├── tools/package.sh           # builds dist/*.zip: two skills + tibbo-chat-pack.zip (tools/build_chat_pack.py)
├── tools/recipes_src/         # sources of the firmware recipes (tools/build_recipes.py, tools/check_recipes.py)
└── .github/workflows/         # tests on every push, release packages on tags
```

## Requirements

The bundled scripts need **Python 3.9+ and nothing else** - only the standard library. Compiling with Tibbo's compiler
and working with devices additionally need **Node.js 18+ and git** (or TIDE on Windows) - see
[Building and uploading firmware](docs/INSTALL.md#building-and-uploading-firmware)
(optional: `truststore` or `certifi` for `ab_api.py` on Windows, see [docs/INSTALL.md](docs/INSTALL.md#troubleshooting)).
The agent runs them by itself; you can also run them yourself:

```bash
cd skills/tibbo-firmware
python3 scripts/tps_check.py find "rs485 modbus"
python3 scripts/tps_check.py check tests/gallery_tpp3.json --svg board.svg
python3 scripts/tibbo_lint.py tests/lint/bad.tbs --platform "TPP3W(G2)"
python3 scripts/tibbo_new.py my_app --platform "TPP3W(G2)" --libs dhcp,settings   # a project that compiles
python3 scripts/tibbo_build.py --doctor            # which way of building works on this computer
python3 scripts/tibbo_build.py my_app              # compile with Tibbo's compiler
```

The AppBlocks Cloud API client reads the key only from the `APPBLOCKS_API_KEY` environment variable.
If your agent runs in a cloud sandbox with a list of allowed sites (for example claude.ai, **Settings → Capabilities**),
add `api.appblocks.io` and `appblocks.io` to it first.

## Tests

```bash
sh skills/tibbo-firmware/tests/run.sh
sh skills/appblocks/tests/run.sh
```

Both suites run offline and on every push, together with the installer, the Agent Skills validator and the chat pack
limits; a separate job installs Tibbo's compiler and builds all Tibbo BASIC recipes on their platforms (see [Actions](https://github.com/scancode-iot/tibbo-ai-skills/actions)).

## Data sources

The reference files were compiled in October-November 2026 from:

- [github.com/tibbotech](https://github.com/tibbotech) - TiOS API, platforms, libraries, Tibbit catalog, examples (extracted automatically, names and signatures are exact); the per-platform API is dumped from Tibbo's compiler itself;
- [docs.tibbo.com](https://docs.tibbo.com) - power supply, sockets and tiles, PoE (written up by hand);
- [appblocks.io](https://appblocks.io) - example projects and the editor's node catalog.

Tibbo releases new libraries and Tibbits from time to time. If something is out of date,
please [open an issue](https://github.com/scancode-iot/tibbo-ai-skills/issues).

## Contributing

Bug reports with a real project or a real editor error are the most valuable contribution.
See [CONTRIBUTING.md](CONTRIBUTING.md). News about new versions - in our [Telegram channel](https://t.me/tibbotechnologyru).

## License

Code and skill instructions: [MIT](LICENSE) © 2026 Scancode.
Reference data and example projects derived from Tibbo Technology materials remain the property of their owners -
see [NOTICE](NOTICE).

Tibbo, Tibbit, TiOS, TIDE and AppBlocks are trademarks of Tibbo Technology Inc. This project is not an official
Tibbo product. Claude is a product of Anthropic; ChatGPT and Codex - of OpenAI; Gemini - of Google; Kimi - of Moonshot AI;
DeepSeek - of DeepSeek; GLM and Z.ai - of Zhipu AI.

<div align="center">

Made by **[Scancode](https://github.com/scancode-iot)**, a Tibbo Technology distributor.

</div>

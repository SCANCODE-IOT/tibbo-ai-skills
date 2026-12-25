# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), versions follow [Semantic Versioning](https://semver.org/).

## [2.9.0] - Unreleased

### Added

- Compare local Zephyr ARM ELF, linker maps, binary hashes and configuration keys with `tibbo_ram.py`.
- Separate journal saturation, queue drops and acknowledged deletions. An optional strict Renode report requires timed samples, reboot CRC and diagnostic network controls.
- Review a G2 access-control export with `ab_tool.py ram`. Check known SYNC producers, field widths, ACK handling, NETCP and a repeatable export fingerprint.
- Cross-check the board in AppBlocks JSON against the firmware analysis. Both skills and the chat pack include the RAM and load guides.

### Что нового в 2.9.0

В `appblocks` можно проверить известные шаблоны экспорта СКУД и обнаружить изменения после повторной генерации. В `tibbo-firmware` можно сравнить статическую память двух сборок и сверить отчёт о нагрузке. Общая команда G2 сопоставляет плату из JSON с результатом проверки.

В практикуме для TPP3W(G2) удалось освободить 4 428 Б RAM. За 30 минут автономной нагрузки в Renode зарегистрированы и проверены после перезапуска 1 200 событий. При отдельной нагрузке с HTTPS журнал не вместил 107 из 360 сигналов. Работа физического устройства требует отдельной проверки.

[Подробный патчноут / Full notes](https://github.com/SCANCODE-IOT/tibbo-ai-skills/blob/v2.9.0/docs/2.9.0.md) · [Практикум / Offline exercise](https://github.com/SCANCODE-IOT/tibbo-recipes/tree/e7d2eb90dfd9fe25ef548c8253a70ab6a3d74c28/examples/zephyr-access-ram)

## [2.8.0] - 2026-12-25

### TIDE, TLS diagnostics and local Zephyr development

- **tibbo-firmware** adds seven TIDE examples (24–30) for Tibbo BASIC and Tibbo C. Compare direct HTTPS with the HTTP library, inspect SNI and check socket buffer use. Local builds now report memory use and can verify embedded DER resources byte for byte.
- **appblocks** checks Zephyr startup defaults, including DHCP on blank storage, estimates FSDB space and compares JSON with exported C/C++. Review custom changes before regenerating the project.
- **Both skills** now distinguish AppBlocks Simulator, Cloud ADK, Renode and physical boards. Check a local Zephyr export, build with an installed west toolchain and inspect a G2 image before emulation. The guide covers stack usage, TLS allocations and storage reuse.
- **Verification** ran 200 Debug and Release builds with TIDE 5.04.50. The Renode regression uses a synthetic probe. HTTPS interoperability runs on the host. Full local Zephyr builds require a matching SDK and modules. Hardware and sustained load remain unverified.

Recipe 28 requires your own AppBlocks TiOS 2_01_05 export. From `tibbo-firmware`, run `python scripts/tibbo_http_example.py C:/export/libraries C:/work/https28`. The helper checks six files by SHA-256 and creates a separate project. The new network examples start with traffic disabled.

### Что нового в 2.8.0

- **TIDE и Tibbo BASIC/C.** В каталоге теперь 30 примеров. В рецептах 24–30 можно сравнить прямой вызов HTTPS с библиотекой HTTP, проверить SNI и разобраться с буферами сокетов. При локальной сборке можно сверить встроенный DER с исходным файлом и посмотреть расход памяти.
- **AppBlocks.** Проверяйте начальное значение NETCP на пустой памяти и поведение после загрузки настроек. Сравнение JSON с экспортом C/C++ помогает заметить ручные правки, которые пропадут при повторной генерации.
- **Zephyr и Renode.** Добавили проверку окружения, сборку через установленный west, разбор образа G2 и сценарии изолированной эмуляции. В руководстве разобраны повторное использование места FSDB, расход стеков и пула TLS.
- **Границы проверки.** В TIDE 5.04.50 успешно прошли 200 сборок Debug и Release. Для регрессии в Renode использовали тестовую прошивку, для HTTPS — клиент на ПК. Полная локальная сборка Zephyr с целевым SDK, работа на плате и запас памяти под длительной нагрузкой требуют отдельной проверки.

Для рецепта № 28 нужны библиотеки из вашей выгрузки AppBlocks TiOS 2_01_05. Команда выше проверит шесть файлов и создаст рабочую копию проекта. В новых сетевых примерах обмен по умолчанию отключён.

[Рецепты TIDE](https://github.com/SCANCODE-IOT/tibbo-ai-skills/blob/v2.8.0/skills/tibbo-firmware/references/recipes.md) · [TLS и SNI](https://github.com/SCANCODE-IOT/tibbo-ai-skills/blob/v2.8.0/skills/tibbo-firmware/references/tls-diagnostics.md) · [Zephyr и Renode](https://github.com/SCANCODE-IOT/tibbo-ai-skills/blob/v2.8.0/skills/tibbo-firmware/references/renode-g2.md)

## [2.7.0] - 2026-12-16

**Tibbo's December updates: product changes, copies of Tibbo's product projects, the TiOS vs Zephyr comparison, SNMP,
EM2206W.**

### AppBlocks
- `examples/tibbo_*.json`: copies of Tibbo's product projects, included with Tibbo's permission (NOTICE): Modbus → MQTT
  gateway for TPP2W(G3) (five part numbers), Modbus ↔ SNMP gateway 1.0.3, Modbus TCP → 4×RTU with LCD, e-mail
  alarm notifier. The checker gives 0 errors on all four (tests).
- `tibbo-products.md` brought to 16 Dec 2026: SNMP gateway 1.0.3 (Serial tab in the Device Console for RS-485 speed,
  parity and data bits; TPB2 enclosure; single part number mb-snmp-eth); new Email Notifier hardware (four #54 dry-contact
  inputs, #25 + #18 supply, #09 removed, TPB2); ready firmware files on tibbo.com and GitHub releases; MQTT gateway
  specs from tibbo.com; "Not available in the online store".
- New `snmp.md`: the SNMP Agent feature (Zephyr only) and its blocks, OIDs `<sysObjectID>.1.<column>.0`, write status
  in column 65534, reboot with two SETs, v2c and v3 commands, `-t 5 -r 0` when snmpset times out, `snmpset` only after the user's yes, Zabbix.
- New `instruction-template.md`: the structure of Tibbo's product guides as a template for user guides to projects.
- `zephyr.md` from the new comparison page appblocks.io/compare/tios-vs-zephyr: Tibbo recommends Zephyr for most new
  TPS projects; TiOS-only devices, Tibbits (#22, #36, #40, #42, #43, #52, #53, #57, #62), Azure IoT Central, CloudADK;
  EEPROM limit of 2040 bytes, timer resolution on TiOS (10 ms, 500 ms with Wi-Fi); "10-20 times faster" only with
  Tibbo's own caveat. The menu path for changing the runtime differs between Tibbo's answer and the docs: both are
  given, a copy is recommended. #48 and #49: deprecated in the Tibbit list, offered by AppBlocks for Zephyr.
- Editor registry refreshed on 16 Dec 2026 (186 blocks, 62 of them Zephyr only): new `ptp` feature (time sync over
  PTP / IEEE 1588, Zephyr, Ethernet) with 4 blocks; Tibbit #48 output buffer size; volume of Play Audio File can be a
  variable. `extract_registry.js` rewritten for the editor's new bundler (the old one looked for webpack). The
  Wi-Fi module is still listed for G2 boards only.
- `ab_api.py build` no longer refuses Zephyr projects: checked on 17 Dec 2026 with one project, Tibbo's Email Notifier
  on TPP2W(G2) (logic filled in, build completed; the raw image, key `binary`, 660,388 bytes, and Intel HEX saved with
  `--out`). In November the API returned an empty template for Zephyr. The raw image is likely not the TiOS-monitor
  upload format, so the skill says not to load it with Device Explorer; use the editor's Run/Debug or its Download
  Release Binary. Zephyr build errors now show the end of the log. MicroPython is still refused.
- Rule for Tibbo's upcoming project templates on GitHub: use them as a base like recipes, address not invented.
- `ab_tool.py tps` without `--vin` prints a hint about the 12 V adapter in Board Settings (APR-P0008/9/10). The adapter
  is the editor default, so the voltage is still asked, not assumed.

### Firmware
- EM2206W (added to Tibbo's platform files on 8 Dec 2026, TiOS 5.01, same object headers as EM3000W, own 17-line I/O
  map): `platform_api.json`, `tios_api.json`, `platforms.md`; an empty project compiles with `--latest-platforms`. The
  generator, linter and build hint now say when a platform exists only in Tibbo's latest platform files. Not announced
  by Tibbo yet.
- TLS 1.3 on Gen3: still only Tibbo's announcement; no TLS version setting in the platform files.
- New TPS project: when Tibbo recommends Zephyr and when to stay on TiOS (SKILL.md).
- IO Ninja Serial Tap Pro in the debugging section; Outdoor Sensor System (OSS_Apps, docs.tibbo.com/oss) in the maps.
- Tests: reference layouts of Tibbo's products for `tps_check.py` (SNMP gateway, Email Notifier, MQTT gateway Ethernet
  and Wi-Fi without warnings; the cellular part number reports the modem in S9 without UART, an open question to Tibbo).

## [2.6.1] - 2026-12-07

**Zephyr on Tibbo boards: how to load it, how to go back to TiOS, as Tibbo explained it.**

### AppBlocks
- `zephyr.md` rewritten from Tibbo's answers to our questions (7 Dec 2026). A Zephyr build is a `.bin` that the TiOS
  monitor loads like TiOS firmware: Run/Debug in the AppBlocks editor, or Device Explorer (Upload Firmware through Network) /
  Tibbo Desktop Extension. It replaces TiOS; the monitor and MD + reset stay. To return to Tibbo BASIC,
  load TiOS first, then the `.tpc`. The Zephyr compiler currently runs only in the AppBlocks cloud (no local build offered). A TiOS
  project without custom Tibbo BASIC code most likely converts as is (Project -> Runtime; Tibbo's words, not verified
  by us). Tibbo customers have run Zephyr devices for over
  a year; Zephyr-only per Tibbo: SD card and audio Tibbits, HTTPS server on the device, TLS with RSA, advanced LCD
  widgets.
- The skill no longer tells users to avoid Zephyr on a TPS until Tibbo documents it. For a new AppBlocks project it
  names both runtimes and their differences; it recommends Zephyr when the task needs a Zephyr-only feature.
  Loading Zephyr is a reflash that replaces TiOS: the skill asks for the user's yes first.
- **AppBlocks viewer** (`editor.md`): a public project `.json` opens read-only, without signing in, at
  `app.appblocks.io/app/project/embed?url=<encoded URL>` (board, features, logic) and can be embedded in an `<iframe>`;
  checked with Tibbo's gateway and our own example. Tibbo's industry solutions page (tibbo.com/store/tps/solutions.html)
  noted in `tibbo-products.md`; project templates are to follow.
- Kimi kit rules, `chat-pack/PROMPT.md` and the skill READMEs updated to match; Kimi zip rebuilt.

### Firmware
- `tide.md`: a board running Zephyr takes a Tibbo BASIC program only after TiOS is loaded back (with the user's yes).

## [2.6.0] - 2026-12-06

**What Tibbo published in November and December 2026, and a checker that no longer rejects Tibbo's own projects.**

### AppBlocks
- **Ready-made Tibbo products** (`appblocks/references/tibbo-products.md`, new): four AppBlocks projects on Zephyr
  from github.com/tibbotech with user guides - Modbus RTU -> MQTT gateway (for TPP2W(G3), five
  part numbers: Ethernet, Wi-Fi, three cellular), Modbus <-> SNMP gateway (SNMP v2c/v3, up to 30 mappings, OID scheme),
  Modbus TCP -> 4x RTU gateway with LCD, e-mail alarm notifier (16 inputs, reminders, recovery e-mail). Socket layout,
  limits, defaults, and where Tibbo's own materials disagree (hardware tables of the guides, a modem in S9 that has no
  UART, Wi-Fi module on G3). The skill now offers a ready product before writing one from scratch.
- **`ab_tool.py check` understands product variants and a project's own blocks.** Tibbo's SNMP gateway gave 44 false
  errors (its own blocks), the MQTT gateway one ("4 Tibbits in S9", part numbers); now 0. An element under several
  flags exists only while all of them are on; a project with flags but no part numbers is also checked with all flags
  on (a clash there is a warning); `"enabled": "false"` written as a string counts as off. Variants (`featureFlags`, `featureFlagMap`, `skus`): sockets
  and connectors are checked for the editor's current state and for every part number; `summary` prints the layout of
  each part number; `tps --sku <part>` passes one variant to the power check. Own blocks (`custom_features`,
  `node_custom_*`): known to the checker, their runtime, dependencies and links to project items are checked.
- **Editor registry refreshed** (snapshot 6 Dec 2026): 182 blocks (+5), 34 features (+3), 34 peripherals (+4). New, all
  Zephyr only: WebSocket server endpoints and client, audio recording and buffer playback (Tibbit #48 now has an audio
  input), built-in sounds, key matrix up to 8x8, DS18B20 on a 1-Wire bus, PWM input, TM1637 display, continuous-rotation
  servo, "keep until delivered" for AppBlocks Cloud metrics. The editor moved to a new bundler: the registry is now
  read through ES module imports (`build_registry.py` reads the new palette format).
- `zephyr.md`: Tibbo already ships products on Zephyr (with the caveat that flashing your own Zephyr build into a TPS
  is still not documented); runtime-only lists updated; 1-Wire on Zephyr via `w1` + `ds18b20`.
- `format.md`: product variants and how Tibbo writes its own Zephyr blocks (code locations, Kconfig lines, shared code).

### Firmware
- **Recipe 23 - a new TLS root certificate without reflashing** (`recipes/23-tls-ca-update-pull`): the CA certificate
  lives on the flash disk; once an hour the device downloads the CA file over HTTPS checked with the current one into
  RAM and writes the flash only when the file differs, is one complete DER object and passes a trial TLS init; the
  swap goes through a backup file (after a power cut at any step a working pair of files remains); the previous CA
  stays as a fallback until the current one has worked once, so the order of the change on the server does not
  matter; a long press of MD while running returns the firmware copy. Compiled for TPP2W(G3),
  TPP3W(G3), EM3000W with Tibbo's current platform files (`sock.tlsinitfromarray`). Recipes can now be marked as needing
  current platform files; the tests skip them on the default compiler instead of failing.
- G3: TLS 1.3 on up to 10 connections; Tibbo's samples TLS_CER_RENEW_PULL / _PUSH (`project-and-libs.md` §7).
- `github-map.md`: Tibbo's Downloads repository - TiOS images per device, TiOS 4.02.00 with WA2000 firmware for
  TPP2/TPP3 G2, monitor upgraders 2.xx -> 3.00b (never without the user's consent); the new product repositories.
- Recipes 21 and 22 now have sources in `tools/recipes_src` (rebuilding the recipes deleted them before).

### Checks
- Three new control tasks: two Tibbits in one socket of a product with part numbers, a ready Tibbo gateway instead of a
  project from scratch, a certificate update without reflashing. Run of 6 December: with the skills 19 of 19 (18 of 19
  until the pattern of one check was widened to accept a correct answer), the new tasks without the skills 1 of 3.
- Three simulated users (a school caretaker, a commissioning engineer, an expert with 12 years of Tibbo) went through
  the new features: 7, 6 and 6 of 10. Fixed from their notes: a purchase list follows the ready product's layout, the
  30-point limit of the SNMP gateway explained, risks of the MQTT gateway on remote sites (log table in flash, no
  remote management, CAT-M band), both 12 V and 24 V when the voltage decides, no claims about Zephyr beyond sources,
  shorter answers for beginners.
- An independent review (Claude Fable 5.2) of the whole release: three critical bugs in recipe 23 (the MD reset did
  not work - MD at power-up starts the monitor; a failed download could delete the fallback certificate; no trial
  TLS init before the swap) and 26 other findings, all fixed or answered.

## [2.5.2] - 2026-11-28

- **AggreGate** (`tibbo-firmware/references/aggregate.md`, new): who is who (Tibbo Technology makes the hardware,
  Tibbo Systems makes AggreGate - different companies), what AggreGate is (products, 50+ drivers from the 6.4 docs,
  SCADA/HMI with IEC 61131-3, licensing bound to the server), four ways to connect Tibbo hardware (Modbus TCP or MQTT,
  AGG agent library on TiOS, Embedded AggreGate on LTPP, DS converter with Modbus Gateway) and when to pick which,
  the AGG library in practice (descriptor file, A-variables/functions/events, event hooks, 4 buffer pages, remote
  firmware upload, the CA-Test-AGG-lib sample), and what is not confirmed (Embedded AggreGate on LTPP3(G2)).
  Sources: aggregate.digital, docs.tibbo.com/lib_agg, github.com/tibbotech/CA-Test-AGG-lib, tibbo.com.

## [2.5.1] - 2026-11-19

- **Renode TPP simulator** (`tide.md` §4a): Tibbo opened it - github.com/tibbotech/tide-proxy, folder `sim` (answer from
  Tibbo, 19 Nov 2026). How to run it in Docker (web UI on port 3100, relay for tide-proxy on 65530, device web
  servers on 18001+), how to connect TIDE (`TIDE_PROXY_SIM_RELAY`, interface `renode-sim`), what it runs (unmodified
  Zephyr `zephyr.elf` for TPP2/TPP3 G2 and G3; TIDE uploads only with Tibbo's real monitor; Tibbo BASIC only with a
  TiOS image - not promised), boards from an AppBlocks project JSON, which Tibbits and field devices are modelled,
  limits. Written from Tibbo's README, not yet tried in practice - the skill says so.
- `appblocks/references/zephyr.md`: the simulator as a way to try Zephyr on TPS without hardware.

## [2.5.0] - 2026-11-18

**Fixes from testing with three users.** Three agents played a beginner (a teacher with a school greenhouse in
AppBlocks), a mid-level engineer (Modbus -> MQTT gateway in Tibbo BASIC) and an expert with 10+ years of Tibbo
(review of his own code, EM1000, TPP3W(G3), SNMP, power) and went through whole projects with the skills. Their
findings were checked against Tibbo's sources, fixed, and the same three users ran again: 8/10, 8/10 and 8/10
(first round 8, 8 and 7).

### Facts
- **Power: several supplies are not summed.** Supplies are diode-ORed; Tibbo allows combining, but the load is not
  shared evenly. `tps_check.py` checks the margin against the strongest source; load above it but below the sum is a
  warning, above the sum an error (`power.md` §1).
- **#61-1 under load:** 120 mA only without load on its 24 V output; `tps_check.py` counts the loop load (`loads`,
  default 40 mA) and checks the 24 V limit (75 mA, recommended 50).
- **#33 -PF:** Tibbo's data disagree (editor: -SDWN on B, -PF on C; AppBlocks code generator: A and D with an
  interrupt). Put #33 in a socket with all lines and an interrupt on D; if -PF is on C, poll every 10 ms; periodic
  saving is the main protection (`power.md` §2a).
- **Linter on older platforms:** EM1000, EM1202, EM1206, NB1010, T1000 and others had 3-5 constants; constants now come
  from Tibbo's compiler data (`PL_IO_NUM_9_TX0` on EM1000 is accepted).
- **Events and sockets** (`project-and-libs.md` §8a): events select `sock.num`/`ser.num` themselves, a UDP datagram is
  deleted when the handler exits, `ser.interchardelay` ends a frame, `sock.reconmode` for TCP and UDP (port
  switchover), `targetip`/`targetport`, `connectiontout`; review checklist for server sockets.
- **Libraries** (`libraries.md`): MQTT 2_01_05 (what TIDE builds) has no `retain` parameter and always sets RETAIN,
  does not call `connect_lost`, does not resend QoS 1; SNMP answers always as v1 with community `public`.
- Relay ratings (#03-1 1 A / 30 V, #06 16 A / 48 V, #07 1 A), pump inrush current.

### Recipes for a site
- **21 Modbus RTU master:** poll table for several slaves, timeout in ms, frame search by slave, function and CRC,
  exceptions, guard pause, retries, offline slaves asked rarely, float/dword in four word orders.
- **22 settings page:** POST form (PIN not in the URL), factory PIN must be changed first, lockout after 5 wrong PINs.

### Behaviour of the agent
- One live version of each file, "Open: <file>" and one next step; beginners - terms explained, small project first;
  full purchase list without invented prices; city and time zone asked; warn who can press buttons on a web page;
  short hardware answers; numbers from the code; agree on scope before large work.
- **AppBlocks: the project goes to Tibbo's server only with consent** - `ab_api.py code`/`build` need `--cloud-ok`.
- **How to disable part of the AppBlocks logic** - remove the incoming wire or a switch variable (`editor.md` §4а).

### Builds
- `tibbo_build.py` prints the command to repeat the build, remembers the target TiOS and warns when it changes (the
  compiler's platform files were updated), names an older `.tpc` in the folder (never deletes it); hint for an
  unclosed block ("'If' expected").

### Checked
- Control tasks: with the skills 16 of 16 (70 of 70 checks), without them 4 of 16 (44 of 70).
- 83 recipe builds on all listed platforms, both test suites, chat pack and Kimi kit.

## [2.4.1] - 2026-11-16

**Correction: the published AppBlocks projects are fine.** 2.4.0 said that 9 projects with AppBlocks Cloud and others
do not build. That came from building the exported files through the API, which skips what the editor does: **when it
opens a project, the editor validates it and applies its own fixes** - switches on dependencies (AppBlocks Cloud →
Firmware OTA → HTTP Client and fd; HTTP Request block → HTTP Client), adds required libraries, creates port and linked
variables (#05), drops dangling links - and saves the project (seen in the editor code, `validateFeatures`).

- Rebuilt all 73 TiOS projects after the editor's own validation pass: **68 compile**. tbt26 has real name conflicts,
  lcd-menu and lcd-widgets get an editor error ("Enter LCD Menu needs a display"), for modbuspump and
  water_level_control_cloud the validation could not be run outside the editor. `examples-index.md` now has a column
  with what the editor reports and a build after its fixes.
- `ab_tool.py check`: cloud without OTA/HTTP, a block whose library is off and a #05 without its port variable are
  **warnings** now ("the editor switches it on itself; the API generator does not - set it in the file"), not errors.
- `format.md` §4: what the editor fixes by itself on opening, and why a file that opens fine may not build via the API.
  `ab_api.py build` prints a hint after "undeclared identifier".
- SKILL.md, chat pack and Kimi kit: the same correction.
- Control tasks, full run on 2.4: Sonnet 5.5 with the skills 16 of 16 (70 of 70 checks), without them 5 of 16
  (39 of 70) - `evals/RESULTS.md`.

## [2.4.0] - 2026-11-16

**Zephyr, power placement, and every published AppBlocks project checked.** Tibbo is bringing Zephyr to its boards
and promotes it: the skills now explain it to the user. All 79 projects of appblocks.io were checked and built.

### Zephyr
- **New `appblocks/references/zephyr.md`**: what Zephyr gives over TiOS, a table "TiOS or Zephyr", what exists in only
  one runtime (53 blocks, 6 features, 14 peripherals only in Zephyr; serial ports and 1-Wire only in TiOS), what is
  really there for Tibbo boards (board files `tibbo/tpp2g2`, `tpp3g2`, `tpp2g3`, `convert_to_tios.js`, OTA partition),
  moving a project from TiOS, and a short message for the user. Tibbo already publishes 6 Zephyr projects for TPP2W(G2).
- Both skills (and the chat pack and Kimi kit) now tell the user about Zephyr when they pick a runtime, start a project
  or ask about the future of TPS; on a production TPS they still recommend TiOS, which stays fully supported.
- `ab_api.py`: the API returns a template for Zephyr projects (logic marks left empty), so `build` refuses them and
  `code` warns - build Zephyr projects in the editor.

### Power supply placement
- From 79 Tibbo projects: the supply goes at the end of the board - **TPP2 S11 + #18 in S12, TPP3 S25 + #18 in S26**
  (`power.md` §2a, `tibbit-selection.md`). `tps_check.py` hints when a supply takes a socket with UART/INT/ADC.
- #33 in S25 of TPP3: -SDWN and -PF not connected is now a note, not a warning - the supply is always on and there is
  no power-fail signal; need it - use a socket with all lines (S17/S19).

### AppBlocks: published projects
- **New `references/examples-index.md`** (generated by `tools/build_examples_index.py`): all 79 projects with board,
  runtime, Tibbits by socket, services, `check` result and a build with Tibbo's compiler (the build counts were wrong -
  see 2.4.1).
- `ab_tool.py check`, found by these builds and confirmed by the compiler: **AppBlocks Cloud (`cgg`) on TiOS without
  `firmware_upgrade` and `http` switched on** is an error (`undeclared identifier 'upload_started'`, 9 published
  projects); **a block whose library is switched off** (HTTP Request with `http` off) is an error; a missing `ENABLED`
  field now takes the editor default, as the generator does.
- `examples/water_level_control_cloud.json`: OTA and HTTP switched on - it now builds (625 KB).

### Control tasks
- Two new tasks: `hw-place` (where the supply goes on TPP2) and `ab-runtime` (TiOS or Zephyr for a new project) - 16 in
  total. Claude Sonnet 5.5 with the skills: 5 of 5 on the new and related tasks (18 of 18 checks).

### Tibbo's answers (November 2026)
- `tide.md`: the compiler and tide-proxy are open source; the cloud build still uses TIDE and will move to the Node.js
  compiler; Tibbo C is not planned for it; detailed error descriptions later; Tibbo Desktop Extension is the desktop app
  that lets the AppBlocks page upload firmware. New §4a "without hardware": TIDE, AppBlocks and Renode TPP simulators.

## [2.3.0] - 2026-11-10

**Measured, and with more ready projects.** A set of control tasks shows what the skills change, AppBlocks gets ready
projects for TiOS, firmware gets seven more programs including two in Tibbo C.

### Control tasks (`evals/`)
- **14 tasks with automatic checks** - firmware, hardware, traps, AppBlocks: `python3 evals/run.py --agent claude`
  (presets for Codex and Gemini CLI, `--cmd` for any agent, `--no-skills` for the baseline). The result is checked with
  Tibbo's compiler, `tibbo_lint.py`, `tps_check.py`, `ab_tool.py`.
- **First results** ([evals/RESULTS.md](evals/RESULTS.md)): with the skills Claude Sonnet 5.5 and the small Haiku 5.5
  solve 14 of 14; Sonnet 5.5 without the skills solves 4 of 14 and not one of its firmware projects builds.
- Found by the first run: an agent delivered the untouched project skeleton (it builds and lints clean).
  **`tibbo_lint.py` now warns about a skeleton without the user's code.**

### AppBlocks: ready projects for TiOS
- **Six recipes in `appblocks/recipes/`** (index: `references/recipes.md`): button and relay, interval, input with
  off-delay, thermostat on a Modbus RTU sensor, MQTT commands and telemetry, web panel. Each passes `ab_tool.py check`,
  the board check, Tibbo's code generator and Tibbo's compiler (`tools/check_ab_recipes.py`).
- `ab_tool.py check`, found while building them and confirmed by the compiler: LUIS on with Bluetooth off is an error
  (`undeclared identifier 'BT_NAME'`); a Tibbit in the second socket of a wide connector (#20 in S2 covers S4) is reported.

### Firmware: seven more programs
- **Recipes 14-20** (`tibbo-firmware/recipes/`): Modbus TCP slave, HTTP client, HTTPS client over TLS, Bluetooth LE to
  TCP bridge (after Tibbo's BT-WLN-Echo-Test), LCD and keypad of TPS2L (after Tibbo's sample), and **two programs in
  Tibbo C** (TCP echo server; relay by timer and button). Tibbo BASIC ones are built by Tibbo's Node.js compiler and by
  the cloud compiler, Tibbo C ones by the cloud compiler: 20 recipes in total.
- **`tibbo_lint.py` warns about names that exist only in Tibbo's newest platform files** (`PL_SST_EST_TLS_FAILED`,
  `sock.tlsinitfromarray`): the default compiler, the cloud and older TIDE answer "undeclared identifier". The TLS
  section of `project-and-libs.md` named that constant - corrected.
- `tibbo_build.py` reads Tibbo C compiler messages (`file(12) : error C1328`) and explains "member not found".

### Fixed
- Scripts printed a Python traceback when their output was piped into `head` or `grep -q` (`tps_check.py board ... | head`).

### Not checked
- The new programs and AppBlocks projects were compiled, not run on a device; the AppBlocks projects were not opened
  in the editor (Problems tab).
- Codex, Gemini CLI and Kimi Code were not run on the control tasks.

## [2.2.1] - 2026-11-10

### AppBlocks: which blocks exist in which runtime
- **`ab_tool.py check` reports a block that does not exist in the project's runtime as an error.** 53 editor blocks
  exist only on Zephyr (trigonometry, square root, power, rounding, string operations, camera, buffers, files, touch
  widgets and others). Put into a TiOS project, such a block makes the AppBlocks code generator answer with HTTP 500
  and no explanation (checked with Square Root and String Trim: fails on TiOS, generates on Zephyr). Features,
  peripherals, items and widgets of another runtime give a warning.
- `blocks.md` and `features.md` show the runtime ("только Zephyr") and what the board or project must have
  ("нужно: camera", "нужно: touch", "нужно: network") for every block and feature; `ab_tool.py lookup` prints it too;
  `ab_api.py code` / `build` explain an HTTP 500 and point to the check.
- **The registry is rebuilt from a full dump of the editor (2026-11-10).** Besides the 9 blocks added in 2.2.0: binary
  buffers in existing blocks (`bytes` output of On Serial Data Received and HTTP Request, `SEND_BUFFER` of Serial Data
  Send, `BODY_BUFFER` of HTTP Request, `PAYLOAD_BUFFER` of MQTT Publish, `IMAGE_BUFFER` of LCD Image Widget), Execute
  Command and LCD Line Graph Load From Table are asynchronous, limits (min/max) and "required" marks of settings, all
  settings of the Camera peripheral, changed display peripherals and widgets.

### Fixed
- `tibbo-firmware/tests/run.sh` failed 4 checks when run from a copy installed from the zip (the stand-in for
  `tmake` lost its executable bit). The skill itself was not affected.

## [2.2.0] - 2026-11-10

**The agent now builds what it writes.** New projects come from a generator and from 13 ready programs, code is checked
against the exact API of the chosen platform and then compiled by Tibbo's own compiler, and the firmware can be uploaded
to a device without opening TIDE. Linux boards LTPP3(G2) are covered.

### Building with Tibbo's compiler
- **New `tibbo-firmware/scripts/tibbo_build.py`** - compiles a TIDE project with Tibbo's real compiler and picks the
  way by the purpose: checking code - Tibbo's compiler ported to Node.js (any OS, Tibbo BASIC, the code stays on the
  computer; installed once with `--setup-node --yes`); firmware for a device (`--release`, `--out`, `--firmware`) - the
  user's own TIDE (`tmake`) when it is installed; the AppBlocks cloud compiler - a fallback (Tibbo C without TIDE),
  only with the user's consent. Errors as `file(line) code text` or JSON, **a "what to do" line under every error**,
  linker errors (missing library callback, name already taken by a library) are shown and explained, the `.tpr` is
  checked before the build (no platform, missing file, library file without `location = commonlib`, no
  `src_lib_ver`). `--doctor [<project>]` - what works on this computer, what the user must do, advice for the project.
- **New `tibbo-firmware/scripts/tibbo_device.py`** (experimental) - Tibbo devices on the LAN without TIDE, on any OS,
  through Tibbo's tide-proxy: `list`, `buzz`, `state`, `upload --yes [--run]`, `run`/`stop`/`reboot --yes`; never
  reflashes TiOS without `--allow-tios`. `tibbo_build.py --upload` uses it when TIDE is not installed.
- **New `tibbo-firmware/references/tide.md`** - what the user needs per agent environment, `.tpr` format, `tmake` and
  `tupload` switches, debug vs release, the compiler and linker message catalog with causes and fixes, TIDE menu
  steps, how to write instructions for the user's own case.
- The Node.js compiler was compared with the cloud compiler on 15 tibbotech projects in debug and release: identical
  `.tpc` and identical errors.
- CI installs Tibbo's compiler and builds every recipe on Linux and on Windows on each push.

### New projects that compile the first time
- **New `tibbo-firmware/scripts/tibbo_new.py`** - project generator: board + libraries → `.tpr`, `global.tbh`,
  `main.tbs` with every library hook in its event handler, `device.tbs` with every required callback and its exact
  signature. Resolves library dependencies (dhcp needs wln where the platform has Wi-Fi, mqtt needs sock and dns,
  tables needs filenum and time), switches on optional platform objects (`fd`, `kp`, `lcd`, `wln`), refuses
  combinations that do not build and says why. Checked by compiling on all 28 platforms of Tibbo's compiler with
  13 libraries: sock, dhcp, wln, dns, sntp, mqtt, time, filenum, settings, tables, ssi, super_i2c, super_spi.
- **13 recipes - complete projects in `tibbo-firmware/recipes/`** (index: `references/recipes.md`): TCP echo server,
  TCP client with reconnect, DHCP on Ethernet, Wi-Fi WPA2 + DHCP, RS232-to-TCP, Modbus RTU master, MQTT publish and
  subscribe, web server, settings, relays and inputs, SNTP clock, log on the flash disk, buttons-LEDs-buzzer. Every
  recipe compiles on its platforms (58 builds) and passes the linter; the test suite rebuilds them.
- `project-and-libs.md`: the `.tpr` sample was wrong for library files (they need `location = commonlib` and the
  project needs `src_lib_ver`) and the DHCP skeleton did not compile on Wi-Fi platforms. Both fixed.

### Exact API of every platform
- **New `data/platform_api.json`** - objects, properties (read/write, type), methods (number of arguments), events
  (signature) and enums of 28 platforms, taken from Tibbo's compiler itself, with the objects that are off by default.
- **`tibbo_lint.py` is now platform-exact and reads the project**: takes the platform and the file list from the
  `.tpr`; reports a member the platform does not have, a write to a read-only property, a wrong number of arguments,
  an object that is switched off (and the `defines=` line that switches it on), **an invented event name - the
  compiler accepts it silently and the handler never runs**, a wrong event signature, a duplicate or directly called
  event handler, direct recursion, `string(>255)`, types and statements from other languages (`return`, `print`,
  `sleep`, `+=`, `!=`, `&&`, `&` for strings), a required library callback that is missing. On 23 mistakes the
  compiler reports it now finds 20 before the build (was 5), with no false errors on 15 tibbotech projects.

### Linux boards
- **New `tibbo-firmware/references/linux.md`** - LTPP3(G2) and LTPP3: what of the skill applies to a Linux board
  (Tibbits and power - yes; Tibbo BASIC, TIDE, AppBlocks - no), sockets and I/O lines, logins, console, system update
  with `ISPBOOOT.BIN`, Tibbo's Ubuntu distribution, PinMux, where to start. Every statement has its docs.tibbo.com page.
- `tps_check.py` knows the **LTPP3(G2)** board: sockets, UART sockets, onboard 8-60 V supply (power Tibbits are not
  needed), power budget.

### Fresh data
- TiOS 5.00 for the G3 platforms (TPP2W(G3), TPP3W(G3), EM3000W) in `platforms.md`; `tibbo_build.py --setup-node --yes
  --latest-platforms` takes Tibbo's newest platform files.
- AppBlocks: 9 new editor blocks (camera, binary buffers, file write, disk usage; Zephyr only) - 177 blocks in the
  registry and in `blocks.md`.
- New `tools/check_freshness.py` (compares the skill data with Tibbo's repositories), `tools/check_recipes.py`,
  `tools/verify_libraries.py`, `tools/build_kimi_kit.py`.

### Fixed
- `appblocks/scripts/ab_api.py build --release` produced a debug `.tpc`: the build service wants `"debug": "off"`,
  a JSON `false` still gives a debug build.
- Test stubs no longer ship `.exe` files; build output (`tmp/`, `.tpc`, `.pdb`) never gets into the packages.

### Not checked yet
- `tmake` and `tupload` on a real Windows TIDE and `tibbo_device.py` with a real device: checked against stand-ins
  that follow Tibbo's protocol and command line, not on hardware.
- Agents other than Claude: the skills follow the Agent Skills standard, but only Claude ran them end to end.

## [2.1.0] - 2026-11-06

**Clear updates on every platform.** Tell your agent "Update the Tibbo skills" - or run one command - and both skills
are replaced by the latest release.

### Updating
- **New `tibbo-firmware/scripts/skills_update.py`** - updates both skills in place, in the folder where they are
  installed (Codex, Gemini CLI, Kimi Code, Deep Code, OpenCode, Cursor, Claude Code folder installs): `--check` compares
  the installed and the latest version, without options it downloads the latest release from GitHub, swaps the folders
  with rollback on error and runs a self-test; `--from <folder>` uses zips downloaded in a browser. For the Claude Code
  plugin and the read-only skills of the Claude apps it explains what to do instead.
- **`tools/install.py --check` and `--update`** - find every agent where the skills are installed and update them all.
- Both `SKILL.md` files tell the agent to use the updater when asked to update the skills or about their version.
- **Docs:** "Updating" / "Как обновить" in `docs/INSTALL.md` and `docs/INSTALL.ru.md` - a table for every platform
  (agents, Claude Code plugin, Claude apps, Gemini CLI, Kimi Code and the Kimi app, ChatGPT GPT and Project, Gem, chats),
  how to get notified about releases (Watch → Custom → Releases), offline update; short sections in both READMEs,
  the chat pack README, the Kimi guide and the release notes.
- Tests for the updater (local zips, broken archive keeps the install, refusal for plugin installs).


### Repository
- **Renamed to `tibbo-ai-skills`** (was `tibbo-claude-skills`): the skills work with many AI models, not only Claude.
  GitHub redirects the old links, clones and the Claude Code marketplace; all links in the repository use the new name.

### Docs
- Kimi: Word guide `docs/kimi/tibbo-skills-kimi-guide.ru.docx` (Kimi Code, the Kimi app with K3 or K3.1 Pro, kimi.com chat) and
  `docs/kimi/tibbo-skills-kimi-app.zip` - both skills as Word documents with descriptions, for "Convert Office Documents
  into a Skill" in the Kimi app (Agent mode), which cannot take a skill folder.

## [2.0.0] - 2026-11-06

**Major update: the skills now work beyond Claude** - in ChatGPT / Codex, Gemini, Kimi, DeepSeek and GLM, in coding
agents and in web chats. Nothing changes for Claude users: the technical rules are the same, the install is the same.

### Any agent, any model
- **Agent-neutral instructions.** `SKILL.md` of both skills no longer depends on Claude-only tools or menus (WebFetch,
  Glob, artifacts, claude.ai settings): agents use their own search, web and preview tools, Claude stays one of the
  examples. Frontmatter follows the open [Agent Skills](https://agentskills.io) specification (`license`,
  `compatibility`, `metadata`) and passes the reference validator `skills-ref`.
- **"Order for any agent"** at the top of both `SKILL.md` files: the seven rules that matter most, short enough for
  smaller models - no invented API names, scripts before answers, assumptions first, no "it compiles" claims, and what
  to do when scripts cannot be run (say so and give the user the files and commands).
- **`tools/install.py`** - one installer for Windows, macOS and Linux: both skills into `~/.agents/skills/`
  (Codex CLI / IDE extension, Gemini CLI, Kimi Code, Deep Code, Cline, Zed) and `~/.claude/skills/`, or
  `--agent opencode|cursor|copilot|gemini|kimi|all`, `--project <folder>`, `--uninstall`; self-test from the
  installed copy.
- **Chat pack `tibbo-chat-pack.zip`** for web chats without skills (ChatGPT custom GPT or Project, Gemini Gem, Kimi,
  DeepSeek, GLM / chat.z.ai): `PROMPT.md` (5000 characters, fits the custom GPT limit), seven knowledge files grouped
  by task, `tibbo-tools.zip` with all scripts for ChatGPT's code interpreter or your own computer. Built by
  `tools/build_chat_pack.py`, which checks the limits on every build (prompt <= 8000 characters, <= 10 files for a Gem,
  every file <= 350 KB).
- **Docs:** `docs/INSTALL.md` and `docs/INSTALL.ru.md` - step by step for every AI; READMEs speak of "your AI agent".

### tibbo-firmware
- **New `scripts/tibbo_lint.py`** - checks API names in Tibbo BASIC / C code (`.tbs .tbh .tc .th`): unknown properties,
  methods and events of TiOS objects with "did you mean", invented `PL_*` constants, objects and constants the
  platform does not have (`--platform`, aware of `#if PLATFORM_ID=…` branches), `elseif`; internal `!` members give a
  warning. Data: `data/tios_api.json`, rebuilt by `scripts/build_lint_data.py` from the references (optionally from
  clones of `tibbotech/platforms` and `tibbotech/libraries`). Zero false errors on 1382 files of Tibbo's libraries
  and examples; tests with seeded mistakes in `tests/lint/`.
- **Fixed:** `references/tios-api.md` listed the SSI baud constants cut at the first lowercase letter
  (`PL_SSI_BAUD_100`, `PL_SSI_BAUD_1MH`); the real names are `PL_SSI_BAUD_100kHz` … `PL_SSI_BAUD_1MHz`. Found by the
  new linter.
- The checklist and the writing / review procedure run `tibbo_lint.py` before `tps_check.py`.

### Repository
- CI: installer test on Linux and Windows (Python 3.9-3.14), `skills-ref validate`, chat pack limits.
- Releases carry three files: `tibbo-firmware.zip`, `appblocks.zip`, `tibbo-chat-pack.zip`.

## [1.4.0] - 2026-11-02

Lessons from TOTAL SMART SCHOOL GREENHOUSE 2 (TPP3W(G2), rebuilt from a review of the first greenhouse): limits of the
generated Tibbo BASIC that compile fine but break at run time, the editor's current web console format, and a fresh
snapshot of the AppBlocks editor and its public examples and plugins.

### Both skills
- **A Tibbo BASIC string holds 255 bytes, and MQTT is no exception.** `mqtt_publish` builds the packet as one string
  (topic + data), so a longer message is cut without an error - the first greenhouse lost the tail of its telemetry this
  way. Split telemetry by topic; `MQTT_LARGE_PACKETS` does not help.
- Relay and PWM notes: #06 is rated 16 A / 48 V for resistive loads - put a flyback diode and a fuse on every DC motor;
  #17 documents no protection diodes; #54 inputs are not galvanically isolated; two floats (empty / low) and a leak sensor
  on one #54.

### appblocks
- **`ab_tool.py check`, new run-time checks:** MQTT message longer than 255 bytes with its topic (worst case per
  variable type: float = `ftofixed(x,4)`), Delay with an expression (the generator writes
  `sys.timercountms + <DURATION> * 1000`), widgets in the old `WIDGETS` field (the generator reads only `WIDGET_GROUPS`,
  so the device panel would be empty), web console without a password linked to a setting.
- **`generated-code.md`, verified in generated code:** a Variable Set on a setting's autovariable writes EEPROM
  (`stg_set`) - the way to keep counters, modes and fault flags over a reboot; On Modbus Response / On Modbus Timeout
  with `{{$device_id}}` for link monitoring (the register keeps its last value); all On Time Period timers start in phase
  at boot - shift actions with Delay from one tick; time-sync check through the DateTime formatter; web console password
  through `linked_setting` (the `user` role is zephyr-only); button widgets and On Command sharing a chain with MQTT.
- `format.md` §4 items 17-20: `WIDGET_GROUPS`, `linked_setting` targets (MQTT host, SNTP server, web console and cloud
  passwords), Delay duration, and what the editor rewrites by itself when a project is opened (positions, widget IDs,
  `WIDGETS` → `WIDGET_GROUPS`, disabled LCD features, Wi-Fi autovariable defaults).
- `editor.md` §11: logic groups as tabs (links between tabs work but are not drawn), the status bar counters, the web
  console preview, PCB Designer, Plugins Marketplace (still three approved Tibbo plugins on 2 Nov 2026); `api.md`:
  `GET /cgg/extensions`.
- `mqtt.md`: the 255-byte limit replaces the wrong "400 bytes passed" note of 1.3.0; publish an `online` event from
  On MQTT Change.
- **Example `greenhouse2_tpp3.json`** replaces `greenhouse_tpp3.json`: cycle-and-soak irrigation with a lockout after
  the cycle limit, Modbus link monitoring, pump current check by the rise of the Hall sensor current, staggered pumps,
  float debounce, low-water and leak inputs, counters and faults in EEPROM, web panel buttons and an `auto_on` switch,
  telemetry in five messages under 255 bytes, SNTP server and console password as settings. 0 errors / 0 warnings in the
  editor, compiles in TIDE. `greenhouse2_logger.py` (merges the five messages, migrates an old database, `status`,
  `events`, alarms) replaces `mqtt_logger.py`; `greenhouse2_instruction.md` - the user guide (commissioning checklist,
  settings, alarms, pumps, tank, sensors, limits).
- Editor registry refreshed (2 Nov 2026): still 168 blocks; small changes in `smtp_client` (HTML template), MQTT,
  web console and LCD settings. The 78 public projects on appblocks.io are unchanged.

### tibbo-firmware
- `SKILL.md` §1 and `libraries.md` (`## mqtt/`): the 255-byte string limit for concatenations and MQTT messages.
- `tibbit-selection.md`: flyback diodes and fuses for motors on #06 and #17, #54 isolation, tank floats and leak input.

## [1.3.0] - 2026-10-30

Lessons from the "smart greenhouse" project on a TPP3 (three iterations, each compiled by Tibbo's TIDE compiler and
uploaded to AppBlocks): what breaks the generated code at compile time, how relays and Modbus behave in the generated
firmware, and how to run MQTT with your own broker.

### Both skills
- **Reliability first.** Tibbits and parts are chosen for reliability and efficiency, not for the lowest price: relays
  with margin for motor loads, isolated inputs where ground loops are possible, an adapter sized for inrush current.
- **Compile, don't just generate.** A project is ready only after the generated code compiles; a successful
  `ab_api.py code` is not enough.

### appblocks
- **New `references/mqtt.md`.** The `mqtt` feature and its blocks; the broker IP as a device setting (`linked_setting`),
  so a new laptop IP needs no reflash; `TOPICS` are subscriptions only; `{{$data}}` is seen only by the next block;
  library behaviour: publishing while offline is dropped silently (no buffer), auto-reconnect every 10 s,
  `MQTT_LARGE_PACKETS`; control logic stays on the controller. Your own Mosquitto broker: configs for a lab and for
  production, `mosquitto_sub`/`mosquitto_pub` checks, and the usual reasons a device does not connect (firewall,
  Mosquitto 2.x listening only on localhost, Wi-Fi client isolation, changed IP, duplicate client id).
- **`ab_api.py build <project.json> [--release] [--out prefix]`** - generates the code and compiles it with Tibbo's
  TIDE compiler (`POST /api/projects/build`, no key needed), prints errors and warnings, saves the `.tpc`, exits 1 on
  failure.
- **`ab_tool.py check` catches compile errors before the build:** a `{{$…}}` reference to a setting instead of its
  autovariable, variable names that clash with Modbus device names (case-insensitive, "Name conflict" in the editor),
  #05 RS485 without a port variable, 1-Wire sensors without the `tbl` service and OWSENS table. Warnings: a relay
  variable whose DEFAULT is not 1 (relays are active LOW, so the default sets the boot state), writing to a read-only
  Modbus register.
- **Example `greenhouse_tpp3.json`** - TPP3 with Modbus RTU sensors, #06 relays for pumps and fan, #17 PWM lamps, #54
  water level float, #61 isolated ADC for a Hall current sensor, MQTT telemetry and commands. **`mqtt_logger.py`** - a
  receiver for the PC: MQTT → SQLite → charts, commands to the device (paho-mqtt 1.x and 2.x).
- `generated-code.md`: compile findings and how the generated code drives relays, PWM, the ADC, Modbus polling (a
  timed-out register keeps its old value), MQTT and the timer. `format.md`, `api.md` (build endpoint, read-only key
  gives 403, reload the editor after `update`), `editor.md` (Name conflict).

### tibbo-firmware
- `SKILL.md`: the reliability principle; compile through the AppBlocks build API; relay polarity in the checklist.
- `tibbit-selection.md`: relay ratings (#03 1 A/30 V, #06 16 A/48 V, #07 1 A; all active LOW), #17 PWM, #54 for float
  switches (fail-safe wiring), #61 isolation and Hall sensor wiring (the isolated ground must not be tied to board GND).
- `power.md` §6а: sizing the 230/12 V adapter (pumps' inrush, fan, lamps, controller; ≥ 8 A at 12 V in the example).
- `tps_check.py`: connector pairing is checked in both directions - no more false "#62 + #21" warning. Regression
  configs `tests/greenhouse_tpp3.json`, `tests/onewire_62_21.json`.

## [1.2.0] - 2026-10-26

Lessons from building ten turnkey recipes (github.com/SCANCODE-IOT/tibbo-recipes): the AppBlocks editor's hardware-canvas
rules, connector pinouts, and two firmware mistakes that only show on 16-bit platforms or with fast system timers.

### Both skills
- **AppBlocks canvas warnings.** The editor draws yellow triangles on Tibbit sockets ("Incorrect pair", "Connector
  required", "Tibbit required", missing-line messages). They are not listed in Problems and do not stop the build, so a
  project with "0 errors, 0 warnings" can still be flagged. The rule (`getTppProjectWarnings`) and the editor's own
  connector table were taken from app.appblocks.io into `data/appblocks_pairs.json`; `scripts/ab_pairs.py` repeats the
  check and matches the editor on 60 random TPP2/TPP3 layouts.
- **Docs vs editor.** The editor accepts only #18 next to power Tibbits #09, #10, #25, #33 (docs.tibbo.com also lists
  #19/#20/#21), has no allowed connectors for #12 and #23, and needs #00-3 next to C sensors #28-#41.

### tibbo-firmware
- `tps_check.py check` warns "AppBlocks отметит …" for such layouts, says when the documentation allows the pair, and
  recommends the editor-approved pair for public solutions (the documentation-only variant stays a niche option at the
  user's risk). The "#20 instead of two #21" hints are no longer given when the editor would reject #20. New
  `ab_pairs.py` command line. Regression configs `tests/ab_*.json`.
- `tibbit-selection.md` §4: M1/C1/C2 pinouts, terminal maps of #18, #20, #21, #54 inputs (on TPP2(G2) S10+S12: #20
  terminals 1-4 → module in S9, 5 → ground, 6-9 → module in S11); §5: the editor rules and the docs/editor differences.
  `power.md`: power input connectors per editor, #09/#18 input and ground pins.
- Checklist: UART divider `ser.div9600 * 9600 / baud` overflows a word on 16-bit platforms (wrong baud rate on DS110x) -
  divide first; `dhcp/dns/mqtt/sntp_proc_timer` must keep the 0.5 s period when `sys.onsystimerperiod` is faster.
- `libraries.md`: using latest tibbotech Tibbit drivers with TIDE libraries 2_01_05 (`super_i2c.tbh` before `ssi.tbh`,
  `fstr()` missing for `cellular`).

### appblocks
- `ab_tool.py check`: hardware-canvas warnings ("плата: …") and a check that `{{$param}}` can reach the block
  (parameters are seen only by the next block; ports whose parameters the registry does not list are skipped - no false
  positives on the bundled examples).
- `editor.md` §9 rewritten from the editor code; §9а: the **Wiring** view (Tibbit schematics with pin and terminal
  numbers). `format.md`: settings are referenced by their autovariable ID; #54 has no interrupt mode (Button Input gives
  `<line>_kp` for On Button Pressed); canvas warnings.

## [1.1.2] - 2026-10-22

### Fixed
- Removed `certifi-*.whl` that was committed by mistake into `skills/appblocks/scripts/` in 1.1.1 and got into `appblocks.zip`
  (the file was not used by the skill). `tools/package.sh` now refuses to package anything but text sources, and `*.whl` is in `.gitignore`.

## [1.1.1] - 2026-10-22

Hotfix after user reports: scripts on Windows, and AppBlocks code generation facts checked against `POST /api/projects/code`.

### Fixed
- **Windows console encoding.** Every script (`ab_tool.py`, `ab_api.py`, `build_registry.py`, `tps_check.py`, `state_diagram.py`,
  `build_data.py`) now prints UTF-8 regardless of the console code page, so cp1251/cp1252 consoles no longer stop them with
  `UnicodeEncodeError` (for example `ab_tool.py lookup node_math_compound`). All files are opened with an explicit `encoding="utf-8"`.
- **`CERTIFICATE_VERIFY_FAILED` in `ab_api.py`.** HTTPS uses `SSL_CERT_FILE` / `SSL_CERT_DIR` if set, otherwise `truststore`
  (the OS store) or `certifi` when installed, otherwise Python's default. Verification is never disabled. A failed check now
  prints what to do on Windows instead of the sandbox hint; new `ab_api.py tls` shows the store in use and tests the connection.

### Added
- `ab_tool.py check`: error when Digital Line Set `LINE_NUMBER` is not a number (`PL_IO_NUM_48` is written into the code as a string);
  warning when the line is not made an output by the framework; error for comparison operators other than `=` `<>` `<` `<=` `>` `>=`
  on `tios` (`==` and `!=` go into Tibbo BASIC as is).
- `generated-code.md`: Digital Line Set, IF Condition, Custom Function, On Time Period (fires every N+1 ticks: 0.5 s is 0.51 s),
  `LEDPAT` (adds a red error pattern on Settings library init failures, no effect without Settings), the TPP signal strength bar
  driver (`signal_strength_set`). Each fact is marked: checked by generation, not checked in the editor, TIDE or on hardware.
- `editor.md` §8: driving the TPP signal strength bar from logic; `SKILL.md`: `tbt22` as a minimal base for a new tios project.
- tibbo-firmware `tios-api.md`: `pat.playlb` exists only on LTPP3(G2); on TiOS boards the bar is driven by the application.
- `ab_tool.one_id()`; `new_id()` docstring says it always returns a list.
- README and both `SKILL.md`: running the scripts on Windows.
- Tests run without `PYTHONUTF8` on a cp1251 console; CI on `windows-latest` (Python 3.12, 3.14) and an HTTPS check from Windows
  with `truststore` and `certifi`.

## [1.1.0] - 2026-10-22

Skills retrained on the AppBlocks editor itself (app.appblocks.io) and on the full docs.tibbo.com sources (2,325 pages, received from Tibbo on 2026-10-21).

### appblocks
- **Added** `references/blocks.md`: all 168 editor blocks (was 59 seen in examples) by palette category - ports with parameters, settings with allowed values and defaults, required feature, ASYNC; 45 hidden/legacy blocks listed separately.
- **Added** `references/features.md`: 30 features, 32 service libraries, 41 nested item types, 66 `tibbit_NN` field sets, 29 peripherals, 30 LCD / web console widgets.
- **Added** `data/registry.json` with `scripts/build_registry.py` and `scripts/extract_registry.js` (read-only browser extractor) to refresh it when AppBlocks changes.
- **Added** `ab_tool.py lookup <block|feature|word>`.
- **Changed** `ab_tool.py check` now also reports: unknown block type, link to a port the block does not have, setting value outside the allowed list, block whose feature is missing (or disabled), blocks no longer in the palette, blocks/features unavailable on the project's board. No false positives on the 78 appblocks.io projects and 5 real user projects.
- **Added** plugin format (`custom_feature`: settings, code blocks with `{{feature.settings.*}}` / `{{block.output}}`, variables) to `format.md` §5, based on the three marketplace plugins.
- **Added** to `editor.md`: how the editor validates Tibbit placement (§9), the editor's built-in AI assistant and text project view (§10), the plugin marketplace.
- **Changed** `SKILL.md`: new references, review rule for legacy blocks, how to refresh the registry.

### tibbo-firmware
- **Added** `references/docs-map.md`: topic → docs.tibbo.com page and its Russian translation on tibbo.ru/kb (objects, syscalls, libraries, platforms, TPS, all Tibbits, Monitor/Loader, Linux).
- **Changed** Tibbit catalog checked against 76 `tibbit_NN` pages: 84 Tibbits (added #47, #51, #56, all deprecated); #02 and #44 need an interrupt line for RTS/CTS; mating connectors for #09/#10/#16/#17/#23/#25/#33 per docs.
- **Fixed** #13/#14 own +5V consumption is 10/20 mA; the former 66/56 mA already included the #12 share, so the power budget counted it twice.
- **Changed** `tios-api.md`: defaults and notes from docs (watchdog, `sys.timercountms`, `net.gatewayip`, `stor.base`/`stor.size`, `wln.dhcp`/`autoconnect`, `kp.repeatdelay`, `ssi.baudrate` is writable, deprecated PPPoE and WS1102 properties).
- **Added** `platforms.md`: platform parameters table (16/32-bit, clock, RAM, EEPROM, UART FIFO, debugging, dual apps), docs vs .tph constant names, LTPP3(G2) line map.
- **Added** `project-and-libs.md` §9: facts for code and review - 16-bit arithmetic, `doevents` rules, VM exceptions in release builds, EEPROM/flash wear, Monitor/Loader and MD button, WM2000/WS1102 DCB and dual apps, DS110x port modes, LTPP3(G2).
- **Changed** `power.md`, `libraries.md`, `SKILL.md` (16-bit arithmetic, release exceptions, EEPROM service area is usually 28 bytes, not 8).
- **Added** `tps_check.py` rules from the AppBlocks editor: WA2000U needs RF connector #37; hints to use one #20 instead of #21 for double-width modules or two #21 in one tile.

### Repository
- Version 1.1.0 in the plugin catalog; counts updated in README files.

## [1.0.0] - 2026-10-20

First public release.

### tibbo-firmware
- TiOS API reference, 46 platforms with `PL_IO_NUM_*` mapping, Tibbo libraries, 81-Tibbit catalog (snapshot of October 2026).
- Writing, review checklist (34 items) and symptom-based debugging for Tibbo BASIC / Tibbo C.
- `tps_check.py`: TPS socket, line, UART/INT, connector, PoE and +5 V power budget checks; board SVG in the Tibbo configurator style; `find`, `board`, `tibbit` commands.
- `state_diagram.py`: state diagrams for firmware built as a state machine.

### appblocks
- AppBlocks editor, export format, node catalog (78 projects, 59 node types, 28 Tibbits), generated code and Cloud API references.
- `ab_tool.py`: `summary`, `check`, `flow`, `tps`, `nodes`, `ids`.
- `ab_api.py`: AppBlocks Cloud client; writes only with explicit confirmation.
- 6 example projects; AppBlocks Cloud device credentials removed from the published examples.

### Repository
- Claude Code plugin catalog (`/plugin marketplace add scancode-iot/tibbo-ai-skills`).
- Upload-ready packages for Claude apps and the API (`tools/package.sh`, attached to releases).
- Offline tests on every push.

[1.4.0]: https://github.com/scancode-iot/tibbo-ai-skills/releases/tag/v1.4.0
[1.3.0]: https://github.com/scancode-iot/tibbo-ai-skills/releases/tag/v1.3.0
[1.2.0]: https://github.com/scancode-iot/tibbo-ai-skills/releases/tag/v1.2.0
[1.1.2]: https://github.com/scancode-iot/tibbo-ai-skills/releases/tag/v1.1.2
[1.1.1]: https://github.com/scancode-iot/tibbo-ai-skills/releases/tag/v1.1.1
[1.1.0]: https://github.com/scancode-iot/tibbo-ai-skills/releases/tag/v1.1.0
[1.0.0]: https://github.com/scancode-iot/tibbo-ai-skills/releases/tag/v1.0.0

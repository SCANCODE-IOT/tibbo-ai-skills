# github.com/tibbotech — what to use for what (≈180 public repos, surveyed Oct 2026)

## Изменения, проверенные 24.12.2026

- [tibbotech/libraries, 16 декабря](https://github.com/tibbotech/libraries/commit/2d952fe41fb7a3c5058035b6582bcd197ddf8b63) изменяет upgrade/upgrade.tbs. При ревью обновления прошивки сверяйте именно этот файл с локальной версией. Это не изменение http.tbs.
- [tide-proxy, 17 декабря](https://github.com/tibbotech/tide-proxy/commit/69de7d58e03b8961818d60ca7d40bc1214401638) исправляет написание JLink.exe. Загрузка не проверялась.
- [Platforms, 8 декабря](https://github.com/tibbotech/platforms/tree/970c7872fcb76d310f187ce7bfcb1075ec1cc199/Platforms) содержит EM2206W. Для G2 и G3 сравнение с установленным набором показано в [матрице TLS](tls-compatibility.md).
- [Wiegand Gateway](https://github.com/tibbotech/wiegand-gateway/tree/78e628c73ef58c96e402165b153a07c9dfa29602) опубликован для AppBlocks и Zephyr. Описание и предупреждения в [tibbo-products.md](../../appblocks/references/tibbo-products.md).

Raw files: `https://raw.githubusercontent.com/tibbotech/<repo>/master/<path>` (some repos use `main`).
Clone works with `git clone --depth 1 https://github.com/tibbotech/<repo>`.

## Core references (authoritative for names/signatures)
| Repo | Content |
|---|---|
| `platforms` | TIDE platform files: `Platforms/<PLATFORM>/<PLATFORM>.tph` (I/O, enums, feature defines), `Platforms/*.tph` (object declarations: sock, ser, sys, io, net, wln, bt, fd, stor, romfile, tls, i2c, ssi, adc, pwm, kp, lcd, beep, pat, button, rtc, ppp, pppoe, dhcp), `Platforms/src/<ver>/<lib>/trunk/` library sets per `src_lib_ver`, `Platforms/<P>/firmware/tios-*.bin` TiOS firmware, `Platforms/<P>/templates/` empty projects. → tios-api.md, platforms.md |
| `libraries` | Latest Tibbo BASIC libraries: aggregate, azure, cell/cellular, cgg, dhcp, dns, dsman, filenum, gprs, http, http_server, lcd, luis, modbus, mqtt, pic, pppoe, scap, settings (STG), smtp, snmp, sntp, sock, ssi, stgcmd, super_i2c, super_spi, tables, tibbits/tbtNN, time, ui, upgrade, utils, wln. → libraries.md |
| `TibbitDefinitions` | tibbits.json — catalog of Tibbit modules, lines, mates, power. → tibbits.md |
| `tibbo-basic` | Tibbo BASIC language server: ANTLR grammar (`server/language/TibboBasic/*.g4`), TextMate syntax. Ground truth for syntax. Branch `feature/compiler`: Tibbo's `tmake`/`tbc`/`tlink` ported to Node.js (`server/out/compiler/compile-project.js <folder> -o x.tpc`), byte-identical `.tpc`, Tibbo BASIC only, platforms from the `platforms` submodule - used by `tibbo_build.py` (`--setup-node`). |
| `tibbo-basic-vscode`, `tibbo-development-vscode` | VS Code extension for Tibbo BASIC projects. |
| `tide-proxy` | Node proxy between IDE and devices (UDP broadcast port 65535, Socket.IO `/tide` on 3535): discovery (`_?`), `.tpc` upload (`Q`/`QF` → 128-byte `D` blocks → `T`, TiOS prepended if needed), run/pause/step/breakpoints, memory and properties, `debug_print`, buzz, reboot, serial bridge, GDB server for Zephyr boards. README documents the device protocol. `sim/` - Renode simulator of TPP2/TPP3 G2/G3 boards (LCD, LEDs, buttons, Tibbits, Modbus/Wiegand field devices, web UI and HTTP API, Docker with NET_ADMIN); runs Zephyr firmware, classic TiOS + `.tpc` not confirmed. |
| `tide-desktop-extension-publish` | Releases of "Tibbo Desktop Extension" for Windows/macOS/Linux (exe/dmg/AppImage), purpose not documented - likely the local bridge (tide-proxy) for Tibbo web tools. |
| Cody (cody.tibbo.tech, not on GitHub) | Tibbo's online project configurator (board, Tibbits in sockets, settings) saving a project `.json`; the tide-proxy simulator creates devices from it. |
| `web-serial-library` | JS API for web apps to reach USB devices through Tibbo Web232/Web485 boards. |

## Sample applications (Tibbo BASIC, "CA-" = code application)
| Task | Repos |
|---|---|
| Minimal sockets | `CA-TCP-Server`, `CA-Simple-DS`, `Serial_Ethernet_test`, `RS485_Device_Server`, `CA-PING`, `CA-DNS-Demo`, `CA-NetBIOS` |
| Serial-over-IP / device server | `CA-SOI` (full SOI firmware), `Dev_Serv-4`, `DEV_BASE`, `CA-Asynchronous-Serial-Data-Splitter`, `CA-Inband` |
| Modbus | `Modbus-Gateway`, `modbus-gateway-appblocks`, `modbus-mqtt-gateway-appblocks`, `snmp_modbus_gateway` (the three `*appblocks*`/`snmp_*` ones are AppBlocks projects on Zephyr - appblocks skill, tibbo-products.md), `CA-Modbus-Converter`, `CA-Modbus-Energy-Meter`, `web-modbus-library` (JS) |
| MQTT / cloud | `CA-MQTT-Publisher`, `CA-MQTT-Subscriber`, `MQTT-Library-Update` (packets up to 16383 bytes), `CA-TPSG3-Azure`, `tps-monitoring-azure-iothub`, `AggreGate-server-demo`, `CA-Test-AGG-lib` |
| HTTP / HTTPS / TLS (G3) | `HTTPS_GET`, `HTTPS_HTTP` (built-in HTTPS server), `HTTPS_MTLS`, `SSL_MULTI_CLIENT`, `SSL_MULTI_SERVER` (TLS 1.3), `TLS_CER_RENEW_PULL` / `TLS_CER_RENEW_PUSH` (certificate on the flash disk, replaced without reflashing; recipes.md, recipe 23), `HTTP-Helper`, `CA-HTML-Form`, `CA-LED-and-Webserver`, `JSON-Requests` |
| Settings / storage | `CA-Test-STG-lib`, `CA-EEPROM-and-Resource`, `CA-External-EEPROM`, `CA-Memory-Wipe`, `CA-L-Convert` |
| Network config | `CA-Test-DHCP-lib`, `CA-PPPoE`, `CA-SNTP`, `CA-IP-Authentication`, `GPRS-with-wifi-and-Ethernet`, `myNetwork` (Wi-Fi AP) |
| Wi-Fi / Bluetooth | `CA-Test-WLN-lib`, `CA-Wifi-Settings-Example` (settings over BLE), `Bluetooth-test`, `BT-WLN-Echo-Test`, `WM2000_Companion`, `wm2000ev` |
| Tibbit drivers / tests | `CA-Test-Tibbit-22/26/28/29/30/35/36/40/41/42/52/53/57/61/62`, `CA-Test-Tibbits-13-14`, `CA-Test-Tibbits-16-17-31`, `CA-One_Wire`, `CA-PCA9555`, `CA-Update-PIC-Firmware`, `Tibbit_43-1/-2` (PIC firmware) |
| UI on TPS2L (LCD/keypad) | `CA-TPS2L-LCD-Keypad`, `LCD-Set-Color`, `TPS2L_Screen_Capture`, `CA-Screen-Capture`, `ui_demo`, `CA-KP-Demo`, `CA-Segment-LED-Display-with-SSI-Object` |
| Alarms / e-mail | `alarm_notifier` (AppBlocks on Zephyr: 16 inputs, e-mail with reminders and recovery - appblocks tibbo-products.md) |
| Outdoor sensors | `OSS_Apps` - прошивки Outdoor Sensor System (уличные беспроводные датчики Tibbo на TiOS, два приложения в устройстве): `OSS_Azure` (Azure IoT Hub, файлы выпуска `.tcu`), `OSS_Alicloud`; последний коммит в июне 2026. Описание устройства - docs.tibbo.com/oss, tibbo.com/store/oss/oss.html |
| Firmware/app update | `Downloads` (files of tibbo.com Downloads: TiOS images `tios-tide-5/`, monitor upgraders `monitor/`, catalogs - below), `tibbo_self_updater` (upgrade methods), `OSS_Apps` (WM2000 app0 = essential config, app1 = main app), `wm2000_recovery_tool` |
| Misc | `CA-LED-Blinker`, `Watchdog_test`, `CA-CRC`, `CA-LZO-Demo`, `Float-To-Hex`, `CA-FTP-Client`, `CA-MySQL-Client`, `CA-Aircon-Control`, `CA-Dehumidifier-Control`, `Remote-IO`, `Sentinel` |

## `Downloads` - firmware files of tibbo.com (checked 6 Dec 2026)
- `tios-tide-5/`: TiOS images for TIDE 5, one per device: `tios-tpp2w(g3)-5_00_00.bin` (G3, next to the older
  `4_01_08`), `tios-tpp2w(g2)-4_02_02.bin`, `tios-tpp3w(g2)-4_02_02.bin`, `tios-em2000w-4_02_02.bin`,
  `tios-wm2000-4_03_08.bin`, `tios-ws1102-4_03_08.bin`, `tios-EM510W-3_80_26.bin`, 3.60/3.70 images for DS110x,
  EM1000, EM1202/1206, TPP2/TPP3 G1; `TPP2W(G2)`/`TPP3W(G2)-tios-4.02.00-WA2000-00.02.27.tcu` - TiOS 4.02.00 together
  with the WA2000 Wi-Fi module firmware 00.02.27. The newest TiOS per platform is in platforms.md.
- `monitor/`: `monitor_upgrader_v2xx_to_300b_em2000w_d4b9099487.bin`, `..._tpp2g2_99cc482154.bin`,
  `..._tpp3g2_81f4a977ae.bin` - upgrade of the monitor (loader) from
  2.xx to 3.00b for EM2000W, TPP2(G2), TPP3(G2). Tibbo publishes no notes here on what 3.00 changes.
- **A monitor or TiOS upgrade is never done without the user's explicit consent** (a failed monitor upgrade can leave
  the device unbootable): give the file name and Tibbo's instruction, and recommend asking Tibbo support first.
- Also catalogs (TPS catalog, autumn 2026, Japanese) and other documents.

## Linux-based Tibbo (LTPP3 / LTPP3G2, Size 3 Linux TPS) — NOT TiOS
Yocto/Buildroot (`yocto_layers`, `meta-tibbo`, `meta-sunplus`, `br2_external`, `plus1_kernel`, `plus1_uboot`),
kernel modules (`kern-mod-tpsleds`, `kern-mod-twg` Wiegand, `kern-mod-tpsid`), Node.js (`node-ltps`,
`tps-gpio-tutorials`, `gpio-indicators`, `wiegand-demo`, `ltps-capi-node`), C API (`ltps-capi`), `ntios_dev_env`
(NTIOS: TiOS-like API on Linux). Apps there are Linux programs (C/C++/Node/Python), not Tibbo BASIC —
do not mix the two worlds. In platforms.md the LTPP3/LKLM601 targets expose `lsock`/`lfd` objects instead of `sock`/`fd`.

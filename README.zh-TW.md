<div align="center">

# Tibbo Skills for AI agents

**讓 AI 代理會寫 Tibbo 韌體、會看 AppBlocks 專案的技能包。**

寫 Tibbo BASIC 韌體並做程式碼審查、挑選 Tibbit 並檢查 TPS 的 5 V 電源預算、
閱讀、修改與產生 AppBlocks 專案。答案依據 Tibbo 的實際 API 資料，不靠猜。

Claude · ChatGPT / Codex · Gemini · Kimi · DeepSeek · GLM

[![Tests](https://github.com/scancode-iot/tibbo-ai-skills/actions/workflows/tests.yml/badge.svg)](https://github.com/scancode-iot/tibbo-ai-skills/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-open%20standard-2ea44f)](https://agentskills.io)

[English](README.md) · [Русский](README.ru.md) · **繁體中文**

</div>

---

<p align="center"><img src="docs/images/demo.gif" alt="tps_check.py 在 TPP3 電路板上標出配置錯誤的編號；修正後沒有錯誤，5 V 用掉 1500 mA 中的 563 mA" width="820"></p>

## 為什麼需要

Tibbo 裝置跑的是 TiOS：事件驅動的作業系統，有自己的 BASIC 方言、靜態記憶體、用 `sock.num`、`ser.num`
選擇通道的寫法，以及 60 多個函式庫。函式庫的每個回呼函式和 `*_proc_*` 都要接上，否則它什麼都不做，也不會報錯。
選 Tibbit 也有不少陷阱：插槽形狀、UART 與中斷線、有些電源 Tibbit 的輸入範圍只有 9–18 V、ADC 需要 ±15 V。

一般的 AI 模型對這些所知不多，常會編出不存在的 API 名稱。這兩個技能把精確的參考資料、工作規則和離線檢查工具交給模型，
讓它的答案可以驗證，而不是只能相信。技能採用開放的 [Agent Skills](https://agentskills.io) 格式，
同一份資料夾可以用在 Claude、Codex、Gemini CLI、Kimi Code、Deep Code 等代理；網頁版聊天另有 chat pack。

> 已由台灣 Tibbo Technology 的工程師測試。

## 兩個技能

| 技能 | AI 可以做什麼 |
|---|---|
| [**tibbo-firmware**](skills/tibbo-firmware/) | 為 TiOS（TPP2/TPP3、DS、EM、WM、WS 系列）撰寫、審查、除錯 Tibbo BASIC / Tibbo C 韌體；從產生器或 23 個現成程式開始（`tibbo_new.py`、`recipes/`，其中一個示範如何透過網路更換 TLS 根憑證）；依照你的平台檢查 API 是否正確（`tibbo_lint.py`），並**用 Tibbo 自己的編譯器編譯**（`tibbo_build.py`）；在網路上找裝置、不開 TIDE 上傳韌體（`tibbo_device.py`，實驗性）；依需求挑選 Tibbit、排進 TPS 插槽，檢查訊號線、UART/中斷、接頭、PoE 與 +5 V 電源預算；畫出電路板與韌體狀態圖。也涵蓋 Linux 板 LTPP3(G2) 的 Tibbit、電源、插槽與入門。 |
| [**appblocks**](skills/appblocks/) | 說明、審查、修改與產生 [AppBlocks](https://appblocks.io) 專案（匯出的 JSON）；畫出邏輯流程圖；透過 `tibbo-firmware` 檢查硬體；從 6 個 TiOS 現成專案開始；用 Tibbo 的 TIDE 編譯器編譯產生的韌體；設定自己的 MQTT broker；操作 AppBlocks Cloud API（專案、裝置、OTA、workflow），任何寫入前都先確認；說明 Tibbo 建議新的 TPS 專案採用的 **Zephyr**（何時仍適合 TiOS、如何載入 TPS、如何轉換專案）；在 appblocks.io 的 79 個專案中找現成範例；優先推薦 Tibbo 的現成產品（Modbus → MQTT 與 Modbus ↔ SNMP 閘道器、附 LCD 的 Modbus TCP → RTU 閘道器、e-mail 警報通知），並檢查有多個料號的專案（每個料號的每個插槽只能有一個 Tibbit）。 |

兩個技能要一起安裝：AppBlocks 專案的硬體由 `tibbo-firmware` 的 TPS 檢查器驗證，
AppBlocks 為 TiOS 產生的韌體也用 `tibbo-firmware` 的檢查清單審查。

## 實際畫面

<table>
<tr>
<td width="50%" valign="top">

**TPS 電路板檢查**：插槽、Tibbit、`PL_IO_NUM_*` 訊號線、`ser.num`、+5 V 預算，畫法與 Tibbo 的組態工具相同。

<img src="docs/images/tps-board-tpp3.svg" alt="TPP3 電路板、Tibbit 與電源預算" />

</td>
<td width="50%" valign="top">

**錯誤直接編號標在板上**：插錯插槽、24 V 接到輸入範圍只有 9–18 V 的電源、少了接頭。

<img src="docs/images/tps-board-error.svg" alt="標出錯誤編號的 TPS 組態" />

</td>
</tr>
</table>

> 圖中的說明文字是俄文，與原始工具相同。AI 會用你提問的語言回答。

## 支援的 AI

| 你的 AI | 安裝方式 | 能自己執行檢查 |
|---|---|---|
| **Claude**：App、Claude Code、API | 技能（上傳 zip、plugin、資料夾） | 是 |
| **ChatGPT / Codex**：Codex CLI、Codex IDE 擴充功能 | 技能資料夾 `~/.agents/skills` | 是 |
| **Gemini**：Gemini CLI | 技能資料夾 | 是 |
| **Kimi**：Kimi Code | 技能資料夾 | 是 |
| **DeepSeek**：Deep Code、OpenCode、Claude Code | 技能資料夾 | 是 |
| **GLM (Z.ai)**：Z Code、Claude Code、OpenCode、Codex | 代理的技能資料夾 | 是 |
| **網頁聊天**：ChatGPT、Gemini、Kimi、DeepSeek、GLM | chat pack | ChatGPT 的程式碼直譯器可以；其他會給你指令自行執行 |

結果仍取決於模型：小模型比較常跳過步驟，所以請讓腳本檢查它的成果。

## 安裝

從[最新版本](https://github.com/SCANCODE-IOT/tibbo-ai-skills/releases/latest)下載。
兩個技能**都要**安裝，`appblocks` 會用到 `tibbo-firmware` 的電路板檢查器。
各種 AI 的逐步說明（英文）：[docs/INSTALL.md](docs/INSTALL.md)。

| 你使用 | 快速開始 |
|---|---|
| Claude App | Customize → Skills → + → Upload a skill：先 `tibbo-firmware.zip`，再 `appblocks.zip` |
| Claude Code | `/plugin marketplace add SCANCODE-IOT/tibbo-ai-skills`，接著 `/plugin install tibbo-skills@scancode` |
| Codex、Gemini CLI、Kimi Code、Deep Code 等代理 | 解壓 *Source code (zip)*，執行 `python tools/install.py` |
| 瀏覽器中的 ChatGPT、Gemini、Kimi、DeepSeek、GLM | `tibbo-chat-pack.zip`：指示、知識檔與腳本 |

更新：對代理說「Update the Tibbo skills」，它會執行技能內附的更新程式
（`skills/tibbo-firmware/scripts/skills_update.py`，加 `--check` 可看已安裝與最新版本）。
想收到新版本通知：在本頁按 **Watch → Custom → Releases**。

## 提問範例

直接描述需求即可，代理會自己選用技能。

```text
我需要一台 TPP3 控制器，透過 RS485 讀 4 個 Modbus RTU 電表，經 Wi-Fi 發布到 MQTT。
電箱裡是 24 V，溫度最高 50 °C。請挑選 Tibbit 並檢查電源。
```

```text
請審查這個給 TPP2W(G3) 的 Tibbo BASIC 專案：main.tbs、device.tbs、global.tbh（附件）。
重點看 socket 處理和 DHCP。
```

```text
這是我的 AppBlocks 匯出檔（附件）。說明裝置在做什麼，畫出邏輯與電路板，列出問題。
```

讓答案更準的習慣：

- **平台寫完整型號**：`TPP3W(G2)`、`TPP2W(G3)`、`DS1102W`、`EM2000W`。
- **說明哪個 Tibbit 插在哪個插槽**，以及**電源從哪裡來**（12/24/48 V 經由哪個 Tibbit，或 PoE）。
- 用到函式庫時，附上 `.tpr` 裡的 `src_lib_ver`。

代理會依參考資料檢查程式碼；能執行腳本時，會用 Tibbo 自己的編譯器編譯：Node.js 版本（需要 Node.js 18+ 與 git，
經你同意安裝一次，程式碼留在你的電腦上）、你已安裝的 TIDE，或在你同意後使用 Tibbo 的雲端編譯服務。
它會說明哪些有驗證、哪些沒有；網頁聊天裡不會編譯，回答也會註明。能編譯不等於能用：請一定要在實機上測試。

## 實測結果

儲存庫內有 [19 個附自動檢查的測試任務](evals/README.md)：結果會用 Tibbo 的編譯器編譯，再用技能的工具檢查。
2026 年 12 月 6 日，Claude Sonnet 5.5 加上技能：19 題全部通過，83 項檢查全部通過（有一項檢查原本的比對規則沒有認出正確答案，放寬後重新判定；未調整前為 18 題、82 項。詳見 [evals/RESULTS.md](evals/RESULTS.md)，俄文）。
這些檢查範圍有限（「能編譯、包含要求的內容」，不是「在裝置上能動」），其他代理尚未測過。

## 需求

附帶的腳本只需要 **Python 3.9+**，只用標準函式庫。用 Tibbo 編譯器編譯或操作裝置時，另外需要
**Node.js 18+ 與 git**（Windows 上也可以用 TIDE）。

```bash
cd skills/tibbo-firmware
python3 scripts/tps_check.py find "rs485 modbus"
python3 scripts/tps_check.py check tests/gallery_tpp3.json --svg board.svg
python3 scripts/tibbo_lint.py tests/lint/bad.tbs --platform "TPP3W(G2)"
python3 scripts/tibbo_new.py my_app --platform "TPP3W(G2)" --libs dhcp,settings
python3 scripts/tibbo_build.py my_app
```

## 資料來源

參考資料整理自 [github.com/tibbotech](https://github.com/tibbotech)（TiOS API、平台檔、函式庫、Tibbit 目錄、範例，
名稱與函式簽名自動擷取）、[docs.tibbo.com](https://docs.tibbo.com)（電源、插槽、PoE）與
[appblocks.io](https://appblocks.io)（範例專案與編輯器的區塊目錄）。
發現過時或錯誤的內容，歡迎[開 issue](https://github.com/scancode-iot/tibbo-ai-skills/issues)。

## 授權

程式碼與技能說明：[MIT](LICENSE) © 2026 Scancode。
衍生自 Tibbo Technology 資料的參考資料與範例專案，版權屬於原權利人，詳見 [NOTICE](NOTICE)。

Tibbo、Tibbit、TiOS、TIDE 與 AppBlocks 是 Tibbo Technology Inc. 的商標。本專案不是 Tibbo 官方產品。

<div align="center">

由 **[Scancode](https://github.com/scancode-iot)**（Tibbo Technology 經銷商）製作。

</div>

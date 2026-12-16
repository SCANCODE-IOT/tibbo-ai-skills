#!/usr/bin/env python3
"""Build skills/appblocks/references/examples-index.md - every published appblocks.io project with its board, runtime,
Tibbits, services in use and the result of `ab_tool.py check` and of a cloud build.

  python3 tools/build_examples_index.py DIR [--sitemap sitemap.xml] [--builds results.txt] [--date "16 ноября 2026"]

DIR holds <name>.json downloaded from https://appblocks.io/projects/<name>.json (names from the /tutorials/ and
/examples/ pages of the sitemap); files that are not projects are skipped. results.txt has lines
"OK <name>", "FAIL <name> | <compiler message>" and "EDERR <name> | <editor error>; <editor error>": each project was
first passed through the editor's own validation pass (its fixes applied, as the editor does on opening) and then built
with Tibbo's compiler through the API. Without it the build column says "не собирали". Needs no network and no API key.
"""
import collections, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SK = os.path.join(ROOT, "skills", "appblocks")
OUT = os.path.join(SK, "references", "examples-index.md")
# services worth naming in the index (present in nearly every export, so only the ones switched on count)
SERVICES = {"mqtt": "MQTT", "modbus_master": "Modbus master", "modbus_slave": "Modbus slave", "web_dashboard": "веб-панель",
            "httpserver": "HTTP-сервер", "http": "HTTP-клиент", "cgg": "AppBlocks Cloud", "lcd": "LCD", "luis": "LUIS",
            "wifi": "Wi-Fi", "cell": "сотовая связь", "bt": "Bluetooth", "unowiresensors": "1-Wire",
            "cron": "расписание", "tbl": "таблицы", "firmware_upgrade": "OTA", "smtp_client": "SMTP", "snmp_agent": "SNMP",
            "azure": "Azure", "kp": "клавиатура", "beep": "зуммер", "mbedtls": "TLS", "flash_devices": "флеш"}


def args():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    return a[0], opt("--sitemap"), opt("--builds"), opt("--date", "")


def kinds(sitemap):
    if not sitemap:
        return {}
    locs = re.findall(r"<loc>https://appblocks\.io/(tutorials|examples)/([^<]+)</loc>", open(sitemap, encoding="utf-8").read())
    return {n: ("урок" if k == "tutorials" else "пример") for k, n in locs}


def builds(path):
    res, ed = {}, {}
    if not path:
        return res, ed
    for line in open(path, encoding="utf-8", errors="replace"):
        m = re.match(r"(OK|FAIL|EDERR) (\S+)(?: \| (.*))?", line.rstrip("\n"))
        if not m:
            continue
        st, name, rest = m.groups()
        if st == "EDERR":
            ed[name] = rest or ""
        elif st == "FAIL":
            ids = re.findall(r"undeclared identifier '(\w+)'", rest or "")
            res[name] = "не собирается" + (f": '{ids[0]}'" if ids else "")
        else:
            res[name] = "собирается"
    return res, ed


sys.path.insert(0, os.path.join(SK, "scripts"))
import ab_tool  # noqa: E402  (enabled_state: a missing ENABLED takes the editor default, as the generator does)
REG = ab_tool.load_registry() or {}


def used(f, node_feats):
    """A service counts when the project uses it: switched on (ENABLED or the editor default) and, for services that are
    on by default or have no ENABLED field, also used by a block or holding items (Modbus devices, 1-Wire sensors...)."""
    fid = f["id"]
    freg = next((REG[k][fid] for k in ("features", "libraries") if fid in (REG.get(k) or {})), None)
    en = ((freg or {}).get("set") or {}).get("ENABLED")
    if en is not None and not ab_tool.enabled_state(f["settings"], freg)[0]:
        return False
    if en is not None and str(en.get("d")) == "0":
        return True
    return fid in node_feats or any(isinstance(v, list) and v for v in f["settings"].values())


def check(path):
    r = subprocess.run([sys.executable, os.path.join(SK, "scripts", "ab_tool.py"), "check", path],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    errs = [l[len("[ОШИБКА] "):] for l in r.stdout.splitlines() if l.startswith("[ОШИБКА]")]
    warns = sum(l.startswith("[ВНИМАНИЕ]") for l in r.stdout.splitlines())
    return errs, warns


def short(err):
    for pat, txt in ((r"AppBlocks Cloud \(cgg\) включён", "Cloud без OTA/HTTP"), (r"нужна .*\((\w+)\), а она выключена", None),
                     (r"нет авто-переменной порта", "нет переменной порта #05"), (r"Name conflict", "конфликт имён"),
                     (r"только в среде", "блок не той среды"), (r"BT_NAME", "LUIS без Bluetooth")):
        m = re.search(pat, err)
        if m:
            return txt or f"{m.group(1)} выключена"
    return err[:60].rstrip() + "…"


def main():
    d_in, sitemap, bfile, date = args()
    kind, (bres, ederr) = kinds(sitemap), builds(bfile)
    rows, stats = [], collections.Counter()
    for fn in sorted(os.listdir(d_in)):
        if not fn.endswith(".json"):
            continue
        p = os.path.join(d_in, fn)
        try:
            d = json.load(open(p, encoding="utf-8"))
        except (ValueError, UnicodeDecodeError):
            continue
        if not isinstance(d, dict) or "features" not in d:
            continue
        name = fn[:-5]
        F = d["features"]
        tb = sorted({(int(re.sub(r"\D", "", str(f["settings"].get("SOCKET", "0"))) or 0), f["id"][7:].replace("_", "-"))
                     for f in F if f["id"].startswith("tibbit_")})
        nf = {(REG.get("nodes") or {}).get(f["id"], {}).get("feat") for f in F if f["id"].startswith("node_")}
        svc = [SERVICES[f["id"]] for f in F if f["id"] in SERVICES and used(f, nf)]
        svc = list(dict.fromkeys(svc))
        nodes = sum(f["id"].startswith("node_") and f["id"] != "node_link" for f in F)
        errs, warns = check(p)
        rt = d.get("runtime") or "tios"
        stats["err"] += bool(errs)
        st = "0 ошибок" if not errs else "; ".join(dict.fromkeys(short(e) for e in errs))
        ed = ederr.get(name)
        ed = "—" if ed is None and rt != "tios" else ("0 ошибок" if not ed else ed)
        rows.append((name, kind.get(name, ""), d.get("name") or name, d.get("device") or "", rt,
                     " ".join(f"S{s}:#{m}" for s, m in tb), ", ".join(svc), nodes, st, warns,
                     bres.get(name, "Zephyr - не собирали" if rt != "tios" else "не собирали"), ed))
    boards = collections.Counter(r[3] for r in rows)
    rts = collections.Counter(r[4] for r in rows)
    built = collections.Counter(r[10].split(":")[0] for r in rows)
    L = [f"# Опубликованные проекты appblocks.io: что в них и в каком они состоянии",
         "",
         f"Все {len(rows)} проектов уроков и примеров appblocks.io (`https://appblocks.io/projects/<имя>.json`, имя - последний",
         "сегмент страницы `appblocks.io/tutorials/*` или `appblocks.io/examples/*`)" + (f", снято {date}." if date else "."),
         "Читай, когда пользователь просит пример под задачу («есть готовый проект с Modbus и MQTT?»), берёт проект Tibbo за",
         "основу или спрашивает, почему пример не собирается. Сгенерировано `tools/build_examples_index.py`.",
         "",
         "Платы: " + ", ".join(f"{k} - {v}" for k, v in boards.most_common()) + ". Среды: "
         + ", ".join(f"{k} - {v}" for k, v in rts.most_common()) + ".",
         "Сборка компилятором Tibbo (проект сначала прошёл проверку редактора с её автоисправлениями - как при открытии в",
         "редакторе): " + ", ".join(f"{k} - {v}" for k, v in built.most_common()) + ".",
         "",
         "**Как читать столбцы.**",
         "- **check** - `ab_tool.py check` по файлу как он опубликован. Предупреждения «Редактор ... включит сам» (облако без",
         "  OTA/HTTP, выключенная библиотека блока, нет переменной порта #05) - не поломка: редактор исправляет это сам при",
         "  открытии (format.md §4). Но если собираешь файл через API (`ab_api.py build`), внеси исправления в файл.",
         "- **Редактор** - ошибки, которые остаются после проверки редактора (их он не исправит; вкладка Problems). Проверку",
         "  запускали кодом самого редактора вне его окна - в редакторе список может немного отличаться.",
         "- **Сборка** - компилятор Tibbo после проверки редактора. Zephyr: 17 декабря 2026 через API собрался один проект (Email Notifier, zephyr.md §4), примеры из таблицы не пересобирали.",
         "",
         "Сокеты Tibbit смотри в столбце «Tibbit»: в проектах Tibbo источник питания почти всегда в S11 + #18 в S12 на TPP2 и",
         "S25 + #18 в S26 на TPP3 (power.md §2a скилла tibbo-firmware). В публичных примерах встречаются логин и пароль",
         "облака в открытом виде - в свой проект не переноси, задай свои через настройки.",
         "",
         "| Проект | Вид | Название | Плата | Среда | Tibbit (сокет:модель) | Сервисы | Блоков | check | Редактор | Сборка |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| `{r[0]}` | {r[1]} | {r[2]} | {r[3]} | {r[4]} | {r[5] or '—'} | {r[6] or '—'} | {r[7]} | {r[8]}"
                 + (f", предупр. {r[9]}" if r[9] else "") + f" | {r[11]} | {r[10]} |")
    open(OUT, "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")
    print(f"{OUT}: {len(rows)} projects")


if __name__ == "__main__":
    main()

#!/bin/sh
# Offline regression for ab_tool.py on bundled example projects (no network, no key)
cd "$(dirname "$0")/.." || exit 2
# python3 on Linux/macOS, python on Windows (Git Bash); override with PY=...
if [ -z "$PY" ]; then if python3 -c "" >/dev/null 2>&1; then PY=python3; else PY=python; fi; fi
fail=0; T=$(mktemp -d)
"$PY" -m unittest discover -s tests -p 'test_*.py' || fail=1
for f in examples/*.json; do
  "$PY" scripts/ab_tool.py check "$f" >/dev/null || { echo "FAIL check $f"; fail=1; }
  "$PY" scripts/ab_tool.py summary "$f" | grep -q "Плата:" || { echo "FAIL summary $f"; fail=1; }
  "$PY" scripts/ab_tool.py flow "$f" "$T/f.svg" && grep -q "<svg" "$T/f.svg" || { echo "FAIL flow $f"; fail=1; }
  "$PY" scripts/ab_tool.py tps "$f" --vin 24 --out "$T/c.json" && grep -q '"board"' "$T/c.json" || { echo "FAIL tps $f"; fail=1; }
done
[ "$fail" = 0 ] && echo "ok   ab_tool on $(ls examples/*.json | wc -l) examples"
n=$("$PY" scripts/ab_tool.py ids 3 | sort -u | wc -l); [ "$n" = 3 ] && echo "ok   ids unique" || { echo "FAIL ids"; fail=1; }
# regression (Oct 2026): references inside Web Console and the Update Interval minimum must be caught
"$PY" - "$T" <<'PY' || fail=1
import json, sys, subprocess
T = sys.argv[1]
p = json.load(open("examples/accesscontrol6.json", encoding="utf-8"))
for f in p["features"]:
    if f["id"] == "stg":
        f["settings"]["SETTINGS"] = [x for x in f["settings"]["SETTINGS"] if x["settings"]["SETTINGID"] != "lock_activation_duration"]
    if f["id"] == "commands":
        f["settings"]["COMMANDS"] = []
    if f["id"] == "global_vars":
        f["settings"]["INTERVAL"] = "0.1"
json.dump(p, open(T + "/bad.json", "w"))
out = subprocess.run([sys.executable, "scripts/ab_tool.py", "check", T + "/bad.json"], capture_output=True, text=True, encoding="utf-8").stdout
need = ["SETTINGID=lh8ofi29e1ipb5hcn9n", "VARIABLE=lh8r5ppokuuzhvk8hbh", "INTERVAL=0.1"]
miss = [n for n in need if n not in out]
print("ok   panel/interval regression" if not miss else "FAIL panel/interval regression: " + ", ".join(miss))
sys.exit(1 if miss else 0)
PY
# editor registry (data/registry.json): unknown block, missing port, bad option, missing feature must be caught
"$PY" - "$T" <<'PY' || fail=1
import json, sys, subprocess
T = sys.argv[1]
p = json.load(open("examples/accesscontrol6.json", encoding="utf-8"))
F = p["features"]
F[:] = [f for f in F if f["id"] != "timers"]
for f in F:
    if f["id"] == "node_beep":
        f["settings"]["CANINT"] = "maybe"
link = next(f for f in F if f["id"] == "node_link")
link["settings"]["SOURCE_PORT"] = "no_such_port"
F.append({"id": "node_bogus", "settings": {"ID": "lzz00000000000bogus", "X": 0, "Y": 0}})
json.dump(p, open(T + "/reg.json", "w"))
out = subprocess.run([sys.executable, "scripts/ab_tool.py", "check", T + "/reg.json"], capture_output=True, text=True, encoding="utf-8").stdout
need = ["неизвестный тип блока node_bogus", "'no_such_port'", "CANINT='maybe'", "нужна feature timers"]
miss = [n for n in need if n not in out]
print("ok   registry checks" if not miss else "FAIL registry checks: " + ", ".join(miss))
lk = subprocess.run([sys.executable, "scripts/ab_tool.py", "lookup", "node_pid"], capture_output=True, text=True, encoding="utf-8").stdout
ok = "setpoint:float" in lk
print("ok   lookup" if ok else "FAIL lookup")
sys.exit(1 if miss or not ok else 0)
PY
# generated-code pitfalls: LINE_NUMBER must be a number, comparison operators of Tibbo BASIC only
"$PY" - "$T" <<'PY' || fail=1
import json, sys, subprocess
T = sys.argv[1]
base = json.load(open("examples/accesscontrol6.json", encoding="utf-8"))
base["device"] = "TPP3W(G2)"
def run(line, op):
    p = json.loads(json.dumps(base))
    F = p["features"]
    cmp_ = next(f for f in F if f["id"] == "node_comparison")
    for a in cmp_["settings"]["ARGUMENTS"]:
        if a["settings"]["TARGETPARAM"] == "operator":
            a["settings"]["ARGVALUE"] = op
    dl = {"id": "node_digital_line_set", "settings": {"ID": "lzz00000000000line1", "DISPLAY_NAME": "", "FEATURE": "", "X": 0, "Y": 0,
          "INPUTS": [], "OUTPUTS": [], "GROUP": "", "ARGUMENTS": [], "LINE_NUMBER": line, "VALUE": "0"}}
    F.append(dl)
    F.append({"id": "node_link", "settings": {"ID": "lzz00000000000link1", "SOURCE": "", "SOURCE_FEATURE": cmp_["settings"]["ID"],
              "SOURCE_PORT": "true_output", "TARGET": "", "TARGET_FEATURE": dl["settings"]["ID"], "TARGET_PORT": "digital_line_set", "ARGUMENTS": []}})
    json.dump(p, open(T + "/cg.json", "w", encoding="utf-8"))
    r = subprocess.run([sys.executable, "scripts/ab_tool.py", "check", T + "/cg.json"], capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout
rc_bad, out_bad = run("PL_IO_NUM_48", "==")
rc_ok, out_ok = run("48", "=")
_, out_warn = run("5", "<>")
ok = (rc_bad == 1 and "LINE_NUMBER='PL_IO_NUM_48'" in out_bad and "оператор '=='" in out_bad
      and rc_ok == 0 and "LINE_NUMBER" not in out_ok and "оператор" not in out_ok
      and "линия 5 - блок не переводит линию в выход" in out_warn)
print("ok   codegen checks (LINE_NUMBER, operator)" if ok else "FAIL codegen checks\n" + out_bad + out_ok + out_warn)
sys.exit(0 if ok else 1)
PY
# a cp1251 console (Windows) must not break the output: run without PYTHONUTF8
encfail=0
for cmd in "lookup node_math_compound" "check examples/sprinkler5.json" "summary examples/sprinkler5.json"; do
  env -u PYTHONUTF8 PYTHONIOENCODING=cp1251 "$PY" scripts/ab_tool.py $cmd >/dev/null 2>"$T/err" || { echo "FAIL cp1251 console: ab_tool.py $cmd"; cat "$T/err"; encfail=1; }
done
# code/build send the project to Tibbo's server: without --cloud-ok nothing is sent, the agent is told to ask first
out=$(env -u APPBLOCKS_CLOUD_OK APPBLOCKS_BASE=http://127.0.0.1:9 "$PY" scripts/ab_api.py build examples/sprinkler5.json 2>&1); rc=$?
[ "$rc" != 0 ] && echo "$out" | grep -q "Спроси пользователя ОДИН раз" && echo "ok   build asks before sending the project to Tibbo" || { echo "FAIL cloud consent: $out"; fail=1; }
env -u PYTHONUTF8 PYTHONIOENCODING=cp1251 "$PY" scripts/ab_api.py >/dev/null 2>"$T/err"; [ $? = 2 ] || { echo "FAIL cp1251 console: ab_api.py"; cat "$T/err"; encfail=1; }
grep -q UnicodeEncodeError "$T/err" && { echo "FAIL cp1251 console: ab_api.py"; encfail=1; }
[ "$encfail" = 0 ] && echo "ok   non-UTF-8 console" || fail=1
# Tibbo product copies (Dec 2026): checker understands their SKUs and own blocks
for f in tibbo_mqtt_gateway_g3 tibbo_snmp_gateway tibbo_tcp_gateway tibbo_email_notifier; do
  "$PY" scripts/ab_tool.py check "examples/$f.json" | grep -q "ошибок 0" && echo "ok   $f: 0 errors" || { echo "FAIL $f"; fail=1; }
done
"$PY" scripts/ab_tool.py summary examples/tibbo_snmp_gateway.json | grep -q "mb-snmp-eth" && echo "ok   SNMP gateway SKU listed" || { echo "FAIL SNMP SKU"; fail=1; }
"$PY" scripts/ab_tool.py summary examples/tibbo_email_notifier.json | grep -q "S1   #54" && echo "ok   Email Notifier on #54" || { echo "FAIL Email Notifier #54"; fail=1; }
"$PY" scripts/ab_tool.py tps examples/tibbo_mqtt_gateway_g3.json --sku mb-mqtt-cell-sa | grep -q '"S9": "45_1"' && echo "ok   MQTT cellular SKU layout" || { echo "FAIL MQTT cellular SKU"; fail=1; }
TPS=$(ls ../tibbo-firmware/scripts/tps_check.py 2>/dev/null)
if [ -n "$TPS" ]; then
  "$PY" scripts/ab_tool.py tps examples/ModbusMQTTGateway.json --vin 24 --out "$T/m.json"
  "$PY" "$TPS" check "$T/m.json" >/dev/null && echo "ok   bridge to tps_check" || { echo "FAIL bridge"; fail=1; }
  # no --vin: the adapter of Board Settings (editor default APR-P0008) is a hint, the voltage is not assumed
  err=$("$PY" scripts/ab_tool.py tps recipes/01-button-relay.json --out "$T/a.json" 2>&1 >/dev/null)
  grep -q '"vin": null' "$T/a.json" && echo "$err" | grep -q "APR-P0008 (12 В" && echo "ok   tps: adapter is a hint, vin asked" || { echo "FAIL tps: adapter hint"; echo "$err"; cat "$T/a.json"; fail=1; }
  "$PY" scripts/ab_tool.py tps examples/greenhouse2_tpp3.json 2>&1 >/dev/null | grep -q "APR-P0009" && echo "ok   tps: EU adapter hint" || { echo "FAIL tps: EU adapter hint"; fail=1; }
  # Tibbo's product copies straight into tps_check: Ethernet and Wi-Fi part numbers pass, SNMP and Email at 12 V pass
  for k in mb-mqtt-eth mb-mqtt-wifi; do
    "$PY" scripts/ab_tool.py tps examples/tibbo_mqtt_gateway_g3.json --sku $k --vin 24 --out "$T/p.json" 2>/dev/null
    "$PY" "$TPS" check "$T/p.json" | grep -q "ошибок 0" && echo "ok   $k through tps_check" || { echo "FAIL $k through tps_check"; fail=1; }
  done
  for f in tibbo_snmp_gateway tibbo_email_notifier; do
    "$PY" scripts/ab_tool.py tps examples/$f.json --vin 12 --out "$T/p.json" 2>/dev/null
    "$PY" "$TPS" check "$T/p.json" | grep -q "ошибок 0, предупреждений 0" && echo "ok   $f through tps_check" || { echo "FAIL $f through tps_check"; "$PY" "$TPS" check "$T/p.json" | tail -3; fail=1; }
  done
  "$PY" scripts/ab_tool.py tps recipes/01-button-relay.json --vin 24 --out "$T/b.json" 2>/dev/null
  grep -q '"vin": 24' "$T/b.json" && ! grep -q "_vin_hint" "$T/b.json" && echo "ok   tps: --vin wins" || { echo "FAIL tps: --vin wins"; fail=1; }
fi
# AppBlocks canvas warnings (yellow triangles, not in Problems): #10 with #20 is "Incorrect pair", #29 needs #00-3
"$PY" - "$T" <<'PY' || fail=1
import json, sys, subprocess
T = sys.argv[1]
def run(mod):
    p = json.load(open("examples/accesscontrol6.json", encoding="utf-8"))
    mod(p)
    json.dump(p, open(T + "/hw.json", "w"))
    return subprocess.run([sys.executable, "scripts/ab_tool.py", "check", T + "/hw.json"], capture_output=True, text=True, encoding="utf-8").stdout
def pair20(p):
    p["features"] = [f for f in p["features"] if f["id"] != "tibbit_18"]
    p["features"].append({"id": "tibbit_20", "settings": {"ID": "hwtest20", "SOCKET": "10", "TIBBIT": "20", "PLATFORM": ""}})
def sensor29(p):
    p["features"].append({"id": "tibbit_29", "settings": {"ID": "hwtest29", "SOCKET": "10", "TIBBIT": "29", "PLATFORM": ""}})
out = run(pair20) + run(sensor29) + run(lambda p: None)
ok = "#20 рядом с #10" in out and "нужен #00_3" in out and out.count("плата:") == 2
print("ok   hardware canvas warnings" if ok else "FAIL hardware canvas warnings\n" + out)
sys.exit(0 if ok else 1)
PY
# compile pitfalls (Smart Greenhouse, Oct 2026) and runtime limits (Greenhouse 2, Nov 2026): STG setting ref, Modbus name conflict,
# #05 port autovar, 1-Wire tables, relay boot level, MQTT payload > 255, Delay with an expression, legacy WIDGETS, open web console
"$PY" - "$T" <<'PY' || fail=1
import json, sys, subprocess
T = sys.argv[1]
base = json.load(open("examples/greenhouse2_tpp3.json", encoding="utf-8"))
def run(mod):
    p = json.loads(json.dumps(base)); mod(p)
    json.dump(p, open(T + "/gh.json", "w", encoding="utf-8"))
    r = subprocess.run([sys.executable, "scripts/ab_tool.py", "check", T + "/gh.json"], capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout
F = lambda p, k: next(f for f in p["features"] if f["id"] == k)
gv = lambda p: F(p, "global_vars")["settings"]
def stg_ref(p):
    st = next(x["settings"] for x in F(p, "stg")["settings"]["SETTINGS"] if x["settings"]["SETTINGID"] == "pump_sec")
    av = next(v["settings"]["ID"] for v in gv(p)["AUTOVARS"] if v["settings"]["FEATURE"] == st["ID"])
    for f in p["features"]:
        if f["id"] == "node_time_delay" and f["settings"].get("DURATION") == "{{$" + av + "}}":
            f["settings"]["DURATION"] = "{{$" + st["ID"] + "}}"
def name_conflict(p):
    F(p, "modbus_master")["settings"]["MODBUSDEVICES"][0]["settings"]["NAME"] = "SOIL1"
def no_port_var(p):
    t = F(p, "tibbit_05")["settings"]["ID"]
    gv(p)["AUTOVARS"] = [v for v in gv(p)["AUTOVARS"] if v["settings"]["FEATURE"] != t]
def onewire(p):
    F(p, "unowiresensors")["settings"]["SENSORS"] = [{"id": "unowiresensor", "settings": {"ID": "ghtestow1", "NAME": "probe",
        "SENSORTYPE": "DS18B20", "TIBBIT": "", "CHANNEL": "1", "VALUES": []}}]
def relay0(p):
    t = F(p, "tibbit_06")["settings"]["ID"]
    for v in gv(p)["AUTOVARS"]:
        if v["settings"]["FEATURE"] == t:
            v["settings"]["DEFAULT"] = "0"
def long_mqtt(p):
    for f in p["features"]:
        if f["id"] == "node_mqtt_pub":
            for a in f["settings"]["ARGUMENTS"]:
                if a["settings"]["TARGETPARAM"] == "publish_data" and "soil1=" in a["settings"]["ARGVALUE"]:
                    a["settings"]["ARGVALUE"] += ";" + a["settings"]["ARGVALUE"] + ";comment=" + "x" * 60
def delay_expr(p):
    st = next(x["settings"] for x in F(p, "stg")["settings"]["SETTINGS"] if x["settings"]["SETTINGID"] == "pump_sec")
    av = next(v["settings"]["ID"] for v in gv(p)["AUTOVARS"] if v["settings"]["FEATURE"] == st["ID"])
    next(f for f in p["features"] if f["id"] == "node_time_delay")["settings"]["DURATION"] = "{{$" + av + "}} - 2"
def legacy_widgets(p):
    wd = F(p, "web_dashboard")["settings"]
    wd["WIDGETS"] = wd["WIDGET_GROUPS"][0]["settings"]["WIDGETS"]; wd["WIDGET_GROUPS"] = []
def open_console(p):
    w = F(p, "web_dashboard")["settings"]["ID"]
    p["features"] = [f for f in p["features"] if not (f["id"] == "linked_setting" and f["settings"].get("FEATURE") == w)]
rc0, out0 = run(lambda p: None)
cases = [(stg_ref, "это ID настройки STG"), (name_conflict, "Name conflict: soil1"), (no_port_var, "нет авто-переменной порта"),
         (onewire, "OWSENS"), (relay0, "реле активно по LOW"), (long_mqtt, "строка Tibbo BASIC вмещает 255"),
         (delay_expr, "умножится только последнее слагаемое"), (legacy_widgets, "старом поле WIDGETS"), (open_console, "веб-консоль открыта")]
bad = [m for f, m in cases if m not in run(f)[1]]
ok = rc0 == 0 and not bad and "ОШИБКА" not in out0
print("ok   compile pitfalls and runtime limits (greenhouse2)" if ok else "FAIL compile pitfalls: " + ", ".join(bad) + "\n" + out0)
sys.exit(0 if ok else 1)
PY
"$PY" - "$T" <<'PY' || fail=1
import json, subprocess, sys
T = sys.argv[1]
reg = json.load(open("data/registry.json", encoding="utf-8"))
def probe(example, src_type):
    d = json.load(open("examples/" + example, encoding="utf-8"))
    src = [f for f in d["features"] if f["id"] == src_type][0]
    port = list(reg["nodes"][src_type]["out"])[0]
    d["features"].append({"id": "node_sqrt", "settings": {"ID": "probe01", "DISPLAY_NAME": "", "FEATURE": "", "X": 0, "Y": 900,
                          "INPUTS": [], "OUTPUTS": [], "GROUP": "", "ARGUMENTS": [], "VARIABLE": ""}})
    d["features"].append({"id": "node_link", "settings": {"ID": "probe02", "SOURCE": "", "SOURCE_FEATURE": src["settings"]["ID"],
                          "SOURCE_PORT": port, "TARGET": "", "TARGET_FEATURE": "probe01", "TARGET_PORT": "exec", "ARGUMENTS": []}})
    json.dump(d, open(T + "/rt.json", "w", encoding="utf-8"), ensure_ascii=False)
    r = subprocess.run([sys.executable, "scripts/ab_tool.py", "check", T + "/rt.json"], capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout
rc_t, out_t = probe("sprinkler5.json", "node_cron_event")          # TiOS project
rc_z, out_z = probe("ModbusMQTTGateway.json", "node_system")       # Zephyr project
ok = rc_t == 1 and "только в среде Zephyr" in out_t and "только в среде" not in out_z
print("ok   Zephyr-only block in a TiOS project is an error" if ok else "FAIL runtime of blocks: rc=%s\n%s\n%s" % (rc_t, out_t[-600:], out_z[-400:]))
sys.exit(0 if ok else 1)
PY
# regression (16 Nov 2026, found by building 79 appblocks.io projects): AppBlocks Cloud without Firmware OTA / HTTP,
# and a block whose library is off (ENABLED missing = editor default 0), fail to compile
"$PY" - "$T" <<'PY' || fail=1
import json, subprocess, sys
T = sys.argv[1]
def run(path, edit):
    d = json.load(open(path, encoding="utf-8")); edit(d)
    json.dump(d, open(T + "/cg.json", "w", encoding="utf-8"), ensure_ascii=False)
    r = subprocess.run([sys.executable, "scripts/ab_tool.py", "check", T + "/cg.json"], capture_output=True, text=True, encoding="utf-8")
    return r.stdout
def setf(k, v):
    def e(d):
        for f in d["features"]:
            if f["id"] == k:
                if v is None: f["settings"].pop("ENABLED", None)
                else: f["settings"]["ENABLED"] = v
    return e
W = "examples/water_level_control_cloud.json"
def node_http(d):
    setf("http", None)(d)
    d["features"].append({"id": "node_http", "settings": {"ID": "probe_http", "DISPLAY_NAME": "", "FEATURE": "", "X": 0, "Y": 900,
                          "INPUTS": [], "OUTPUTS": [], "GROUP": "", "ARGUMENTS": [], "VARIABLE": ""}})
res = {"ok": "AppBlocks Cloud" not in run(W, lambda d: None),
       "no http": "а http выключена" in run(W, setf("http", None)),
       "fw off": "а firmware_upgrade выключена (ENABLED=0)" in run(W, setf("firmware_upgrade", "0")),
       "cgg off": "AppBlocks Cloud" not in run(W, lambda d: (setf("cgg", "0")(d), setf("http", None)(d))),
       "node_http": "Поставь http.ENABLED = 1" in run(W, node_http)}
bad = [k for k, v in res.items() if not v]
print("ok   AppBlocks Cloud / HTTP library switched off" if not bad else "FAIL cloud/http checks: " + ", ".join(bad))
sys.exit(1 if bad else 0)
PY
# product variants (featureFlags/skus) and the project's own blocks (custom_features), as in Tibbo's GitHub products
# (Dec 2026): alternatives for one socket are not an error, a real clash is; own blocks are known, their links checked
"$PY" - "$T" <<'PY' || fail=1
import json, sys, subprocess
T = sys.argv[1]
base = json.load(open("examples/sprinkler5.json", encoding="utf-8"))
var_id = next(f for f in base["features"] if f["id"] == "global_vars")["settings"]["VARS"][0]["settings"]["ID"]
def run(mod, *extra):
    p = json.loads(json.dumps(base)); mod(p)
    json.dump(p, open(T + "/v.json", "w", encoding="utf-8"), ensure_ascii=False)
    r = subprocess.run([sys.executable, "scripts/ab_tool.py", *(extra or ("check",)), T + "/v.json"],
                       capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout + r.stderr
def flags(p, a_on=False, b_on=False, bad_sku=False):
    p["features"].append({"id": "tibbit_00_1", "settings": {"ID": "vtesta001", "SOCKET": "9", "TIBBIT": "00_1", "PLATFORM": ""}})
    p["features"].append({"id": "tibbit_00_2", "settings": {"ID": "vtestb002", "SOCKET": "9", "TIBBIT": "00_2", "PLATFORM": ""}})
    p["featureFlags"] = [{"id": "flaga", "name": "A", "enabled": a_on}, {"id": "flagb", "name": "B", "enabled": b_on}]
    p["featureFlagMap"] = {"flaga": ["vtesta001"], "flagb": ["vtestb002"]}
    p["skus"] = [{"id": "s1", "name": "Var A", "partNumber": "p-a", "flags": {"flagb": False}},
                 {"id": "s2", "name": "Var B", "partNumber": "p-b", "flags": {"flaga": False, **({"nope": True} if bad_sku else {})}}]
def custom(p, rts="tios", ref=None, kind="node_custom_t"):
    p["features"].append({"id": "custom_features", "settings": {"ID": "vtestcf01", "FEATURES": [{"id": "custom_feature", "settings": {
        "ID": "vtestcf02", "NAME": "Test Block", "FEATURE_ID": "node_custom_t", "VERSION": "1.0.0", "RUNTIMES": rts, "TYPE": "block",
        "DEPENDENCIES": "", "SETTINGS": [{"id": "custom_feature_setting", "settings": {"ID": "vtestcf03", "SETTING_ID": "VAR",
        "TYPE": "feature", "FEATURE_CAPABILITY": "variable", "REQUIRED": "1"}}, {"id": "custom_feature_setting", "settings": {
        "ID": "vtestcf04", "SETTING_ID": "TABLE", "TYPE": "value", "REQUIRED": "1"}}], "CODE_BLOCKS": [], "VARIABLES": []}}]}})
    n = next(f for f in p["features"] if f["id"] == "node_variable_set")["settings"]["ID"]
    p["features"].append({"id": kind, "settings": {"ID": "vtestnode01", "DISPLAY_NAME": "", "FEATURE": "", "X": 0, "Y": 900,
        "INPUTS": [], "OUTPUTS": [], "GROUP": "", "ARGUMENTS": [], "VAR": ref or var_id, "TABLE": "SOME_TABLE_NAME"}})
    p["features"].append({"id": "node_link", "settings": {"ID": "vtestlink01", "SOURCE": "", "SOURCE_FEATURE": n,
        "SOURCE_PORT": "variable_set_done", "TARGET": "", "TARGET_FEATURE": "vtestnode01", "TARGET_PORT": "trigger", "ARGUMENTS": []}})
res = {}
rc, out = run(lambda p: flags(p)); res["alternatives are not an error"] = rc == 0 and "поставлено" not in out
rc, out = run(lambda p: flags(p, a_on=True, b_on=True)); res["clash in the editor state"] = rc == 1 and "в сокет S9 поставлено 2 Tibbit" in out
rc, out = run(lambda p: flags(p, bad_sku=True)); res["SKU with an unknown flag"] = rc == 1 and "флаг nope не существует" in out
rc, out = run(lambda p: flags(p), "summary"); res["summary lists variants"] = "Вариант «Var A» (p-a)" in out and "S9:#00_1" in out
rc, out = run(lambda p: flags(p), "tps"); res["tps: one Tibbit per socket"] = '"S9"' not in out
p = json.loads(json.dumps(base)); flags(p); json.dump(p, open(T + "/v.json", "w", encoding="utf-8"))
out = subprocess.run([sys.executable, "scripts/ab_tool.py", "tps", T + "/v.json", "--sku", "p-b"], capture_output=True, text=True, encoding="utf-8").stdout
res["tps --sku picks the variant"] = '"S9": "00_2"' in out
rc, out = run(lambda p: custom(p)); res["own block is known"] = rc == 0 and "неизвестный тип блока" not in out and "TABLE=" not in out
rc, out = run(lambda p: custom(p, ref="lzz00000000nonexist")); res["own block: link to a missing item"] = rc == 1 and "VAR=lzz00000000nonexist не найден (свой блок" in out
rc, out = run(lambda p: custom(p, rts="zephyr")); res["own block for another runtime"] = rc == 1 and "написан для zephyr" in out
rc, out = run(lambda p: custom(p, kind="node_custom_other")); res["undefined own block"] = rc == 1 and "неизвестный тип блока node_custom_other" in out
def sku_clash(p):           # the editor state is fine, one part number puts two Tibbits into S9
    flags(p); p["skus"][1]["flags"] = {}
rc, out = run(sku_clash); res["clash only in one SKU"] = rc == 1 and "вариант «Var B» (p-b): в сокет S9 поставлено 2 Tibbit" in out
def two_flags(p):           # an element under two flags exists only while both are on
    flags(p, a_on=True, b_on=True); p["featureFlags"].append({"id": "flagc", "name": "C", "enabled": False})
    p["featureFlagMap"] = {"flagb": ["vtestb002"], "flaga": ["vtesta001"], "flagc": ["vtestb002"]}; p["skus"] = []
rc, out = run(two_flags); res["element under two flags"] = rc == 0 and "[ОШИБКА]" not in out
def no_skus(p):             # flags without SKUs: both off now, both could be switched on
    flags(p); p["skus"] = []
rc, out = run(no_skus); res["flags without SKUs: all-on is a warning"] = rc == 0 and "если включить все флаги: в сокет S9 поставлено 2 Tibbit" in out
def str_false(p):
    flags(p, a_on=True, b_on=True); p["featureFlags"][1]["enabled"] = "false"; p["skus"] = []
rc, out = run(str_false); res["enabled: \"false\" is off"] = rc == 0 and "[ОШИБКА]" not in out
def odd(p):                 # SOCKET written as "S9", a flag map key without a flag
    flags(p); p["features"][-1]["settings"]["SOCKET"] = "S9"; p["featureFlagMap"]["ghost"] = []
rc, out = run(odd); res["odd SOCKET and unknown map key"] = "Traceback" not in out and "флага ghost нет" in out
bad = [k for k, v in res.items() if not v]
print("ok   product variants and own blocks" if not bad else "FAIL variants/own blocks: " + ", ".join(bad))
sys.exit(1 if bad else 0)
PY
n=0; for f in recipes/[0-9]*.json; do n=$((n+1)); "$PY" scripts/ab_tool.py check "$f" >"$T/rc.out" 2>&1 || { echo "FAIL recipe $f"; cat "$T/rc.out"; fail=1; }; done
[ "$n" -ge 6 ] && [ "$fail" = 0 ] && echo "ok   $n recipes pass the check" || { echo "FAIL recipes ($n found)"; fail=1; }
rm -rf "$T"; exit $fail

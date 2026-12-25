"""AppBlocks Zephyr JSON inventory and optional comparison with an exported source tree."""
import argparse
import json
from pathlib import Path
import re
import sys

def settings(items):
    for item in items:
        value=item.get("settings",{})
        if not isinstance(value,dict):
            raise ValueError("Expected feature settings")
        yield value

def positive(value):
    if not re.fullmatch(r"[1-9]\d*",str(value)):
        raise ValueError("Expected a positive integer in storage geometry")
    return int(value)

def enabled(value):
    return str(value).lower() in ("1","true","y","yes")

def estimate(table,target):
    """Only model packed S/F fields in normal tables in the tested generator."""
    if table.get("STRUCT")!="T" or not table.get("FIELDS"):
        return None
    fields=[("id",4)]
    for field in settings(table["FIELDS"]):
        kind=field["FIELDTYPE"]
        if kind=="S":
            width=positive(field["P2"])+1
        elif kind=="F":
            width=4
        else:
            return None
        fields.append((field["NAME"],width))
    rows=positive(table["MAXRECORDS"])
    record=4+sum(size for _,size in fields)
    count=target//record
    if not count:
        raise ValueError("Row exceeds segment target")
    segments=(rows+count-1)//count
    return {"name":table["NAME"],"rows":rows,"record_bytes":record,
            "fields":fields,"per_segment":count,"segments":segments,
            "logical_bytes":record*rows+40*segments}

def schema_matches(row, cpp):
    match=re.search(r"struct\s+__attribute__\s*\(\(packed\)\)\s+"+
                    re.escape(row["name"])+r"_row\s*\{([^}]+)\}",cpp)
    if not match:
        return False
    actual=[]
    for part in match[1].split(";"):
        if not part.strip():
            continue
        decl=re.fullmatch(r"\s*(uint32_t|float|char)\s+(\w+)\s*(?:\[(\d+)\])?\s*",part)
        if not decl or (decl[1]=="char")!=bool(decl[3]):
            return False
        actual.append((decl[2],int(decl[3] or 4)))
    return actual==row["fields"]

def inspect(project, *, source=None, segment=None, page=None, reserve=0, https=False,
            build_log=None, runtime_log=None, config=None, baseline=None, strict=False,
            min_stack=0, min_ram=0, board=None, expect_dhcp=False):
    if project.get("runtime")!="zephyr":
        raise ValueError("Expected runtime=zephyr")
    if page is not None:
        positive(page)
    if segment is not None:
        positive(segment)
    if reserve<0:
        raise ValueError("Negative settings reserve")
    features=project["features"]
    def items(name):
        return list(settings(x for x in features if x["id"]==name))
    def on(name):
        return any(enabled(v.get("ENABLED")) for v in items(name))
    model=project.get("device")
    match=re.fullmatch(r"TPP([23])W\(G([23])\)",str(model),re.I)
    expected="tpp"+match[1]+"g"+match[2] if match else None
    warnings,errors=[],[]
    if board and expected and board!=expected:
        errors.append("board_conflicts_with_device")
    board=board or expected
    http=items("node_http")
    dynamic=sum("{{" in str(v.get("URL","")) for v in http)
    https=https or any(str(v.get("URL","")).lower().startswith("https://") for v in http)
    if dynamic:
        warnings.append("resolve_dynamic_http_url")
    if http and not on("http"):
        warnings.append("check_http_feature")
    if https and not on("mbedtls"):
        warnings.append("check_mbedtls_feature")
    if https and not on("sntp"):
        warnings.append("confirm_clock_source")
    if https and not source:
        warnings.append("verify_tls_in_exported_code")
    result={"scope":"offline-json","device":model,"board":board,"warnings":warnings,"errors":errors,
            "http":{"nodes":len(http),"dynamic":dynamic,"https_requested":https,
                    "inline_certificates":sum(bool(v.get("CERTIFICATEFILE")) for v in http),
                    "sntp":on("sntp"),"mbedtls":on("mbedtls")}}
    native=None
    if source:
        sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"tibbo-firmware"/"scripts"))
        import tibbo_zephyr as z
        native=result["firmware"]=z.audit(source,board=board,config=config,https=https,
                    build_log=build_log,runtime_log=runtime_log,baseline=baseline,
                    min_stack=min_stack,min_ram=min_ram,strict=strict)
        target=native["bytes"]["fsdb_segment"]
        if target and segment and target!=segment:
            errors.append("segment_size_mismatch")
        segment=segment or target
    elif any((build_log,runtime_log,config,baseline,min_stack,min_ram)):
        raise ValueError("Supply --source with source, build or memory checks")
    def netcp(group,key,field):
        found=[str(s.get("DEFAULT","")) for f in items(group)
               for s in settings(f.get(key,[])) if s.get(field)=="NETCP"]
        return int(found[0]) if len(found)==1 and found[0] in ("0","1") else None
    init=netcp("global_vars","AUTOVARS","VARNAME")
    reset=netcp("stg","SETTINGS","SETTINGID")
    cpp=native["netcp"]["initializer"] if native else None
    result["netcp"]={"variable_default":init,"settings_default":reset,"cpp_initializer":cpp,
                     "saved_value":"unknown","expect_dhcp":expect_dhcp}
    if init is not None and reset is not None and init!=reset:
        warnings.append("netcp_defaults_differ")
    if cpp is not None and init is not None and cpp!=init:
        warnings.append("netcp_export_differs")
    if expect_dhcp:
        observed=cpp if source else init
        if observed!=1:
            errors.append("netcp_initial_zero" if observed==0 else "netcp_initial_unknown")
        if not source:
            warnings.append("verify_netcp_in_export")
        warnings.append("test_erased_and_saved_settings")
    tables=[t for group in items("tbl") if enabled(group.get("ENABLED"))
            for t in settings(group.get("TABLES",[]))]
    if tables:
        if segment is None:
            warnings.append("assuming_segment_8448")
        segment=positive(segment or 8448)
        rows=[estimate(t,segment) for t in tables]
        partitions=[(dev.get("BUILTINID"),p) for group in items("flash_devices")
                    for dev in settings(group.get("FLASH_DEVICES",[]))
                    for p in settings(dev.get("PARTITIONS",[])) if p.get("MOUNT_POINT")=="/lfs"]
        storage=result["storage"]={"rows":rows,"segment_target":segment,"reserve":reserve,
                                   "logical_bytes":None,"usable":None}
        if len(partitions)==1:
            chip,p=partitions[0]
            partition=storage["partition"]=positive(p["SIZE"])
            if page is None and chip=="at45db081e" and expected and expected.endswith("g2"):
                page=264
            if chip=="at45db081e" and expected and expected.endswith("g2"):
                dts=Path(source)/"dts/tpp_g2.dtsi" if source else None
                matches=re.findall(r"\bpage-size\s*=\s*<(\d+)>\s*;",z.read(dts)) if dts and dts.is_file() else []
                if len(matches)!=1:
                    warnings.append("verify_page_in_dts")
                elif page!=int(matches[0]):
                    errors.append("page_size_mismatch")
                else:
                    storage["dtsi_page"]=page
            if page is not None:
                page=positive(page)
                storage.update(page=page,usable=partition//page*page,remainder=partition%page)
            else:
                warnings.append("unknown_page_geometry")
        else:
            warnings.append("missing_or_ambiguous_lfs_partition")
        if None in rows:
            warnings.append("unsupported_schema_no_total")
        else:
            logical=storage["logical_bytes"]=sum(r["logical_bytes"] for r in rows)
            if any(r["segments"]>512 for r in rows):
                warnings.append("check_fsdb_segment_limit")
            limit=storage.get("usable")
            if limit is None:
                limit=storage.get("partition")
            if limit is not None and logical+reserve>limit:
                errors.append("logical_storage_overflow")
        warnings.append("measure_littlefs_overhead_and_churn")
        if source:
            main=Path(source)/"app/src/main.cpp"
            cpp=z.strip_c(z.read(main)) if main.is_file() else ""
            for row in rows:
                if row and not schema_matches(row,cpp):
                    errors.append("packed_schema_mismatch:"+row["name"])
            overlay=Path(source)/"app/app.overlay"
            text=z.read(overlay) if overlay.is_file() else ""
            size=re.search(r"\bstorage_partition\s*:[^{}]*\{[^}]*?\breg\s*=\s*<\s*\w+\s+(\w+)\s*>",text)
            if not size:
                warnings.append("check_partition_in_dts")
            elif storage.get("partition") and int(size[1],0)!=storage["partition"]:
                errors.append("partition_size_mismatch")
    result["ok"]=not errors and (native is None or native["ok"]) and not (strict and warnings)
    return result

def g2(args,load):
    """Use the firmware launcher with the board fixed by the project."""
    if len(args)<2 or args[1] not in ("build","inspect","run","ram"):
        print("g2 project.json {build|inspect|run|ram} ...",file=sys.stderr)
        return 2
    try:
        project=load(args[0])
        board=inspect(project)["board"]
        if board not in ("tpp2g2","tpp3g2"):
            raise ValueError("Expected Zephyr TPP2W(G2) or TPP3W(G2)")
        sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"tibbo-firmware"/"scripts"))
        if args[1] == "ram":
            import tibbo_ram
            return tibbo_ram.main(args[2:], board=board)
        import tibbo_g2
        tail=args[1:]
        if tail[0]=="build":
            if any(x.startswith("--board") for x in tail):
                raise ValueError("Board is taken from the JSON")
            tail=tail+["--board",board]
        return tibbo_g2.main(tail)
    except (OSError,ValueError,TypeError,KeyError,AttributeError,ImportError) as exc:
        print(str(exc),file=sys.stderr)
        return 2

def main(args,load):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("project")
    for option in ("source","build-log","runtime-log","config","baseline","board"):
        p.add_argument("--"+option)
    for option in ("page","segment","reserve","min-stack","min-ram"):
        p.add_argument("--"+option,type=int,default=None if option in ("page","segment") else 0)
    p.add_argument("--strict",action="store_true")
    p.add_argument("--https",action="store_true")
    p.add_argument("--expect-dhcp",action="store_true",help="Require explicit NETCP=1 for cold start")
    opts=vars(p.parse_args(args))
    try:
        report=inspect(load(opts.pop("project")),**opts)
        print(json.dumps(report,indent=2,ensure_ascii=False))
        return 0 if report["ok"] else 1
    except (OSError,ValueError,TypeError,KeyError,AttributeError,ImportError) as exc:
        print(str(exc),file=sys.stderr)
        return 2

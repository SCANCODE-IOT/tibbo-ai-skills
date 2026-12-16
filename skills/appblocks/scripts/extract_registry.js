// Refresh data/registry.json from the AppBlocks editor (run in the browser console / javascript tool
// on any https://app.appblocks.io page, for example the read-only project viewer). Downloads appblocks_defs.json; then:
//     python3 scripts/build_registry.py appblocks_defs.json
// Read-only: it calls the editor's own getList()/getItem()/getCodeItem() and fetches the editor's own JS bundles
// (GET, same site); it changes nothing in the account.
// Since December 2026 the editor is built with Vite: the registries are exports of the FeatureUtils bundle (found by
// shape, export names change between builds) and the block palette is a literal in the hiddenBlocks bundle.
(async () => {
  const urls = [...document.querySelectorAll('link[rel=modulepreload], script[type=module]')].map(l => l.href || l.src);
  const fu = urls.find(u => /FeatureUtilsbundle/.test(u));
  if (!fu) throw new Error('FeatureUtils bundle not found: open an AppBlocks page first');
  const mod = await import(fu);
  const idsOf = R => (R.getList() || []).map(x => (typeof x === 'string' ? x : x.id)).filter(Boolean);
  const regs = [];          // registries with getItem(id, {runtime})
  let code = null;          // the code-item registry (getCodeItem): libraries live only there
  for (const v of Object.values(mod)) {
    if (!v || (typeof v !== 'function' && typeof v !== 'object')) continue;
    if (typeof v.getList === 'function' && typeof v.getCodeItem === 'function') code = v;
    else if (typeof v.getList === 'function' && typeof v.getItem === 'function') regs.push(v);
  }
  const kindOf = ids => ids.some(i => /^node_/.test(i)) ? 'nodes'
    : ids.some(i => /^tibbit_\d/.test(i)) ? 'tibbits'
    : ids.includes('variable') || ids.includes('tbl_table') ? 'items'
    : ids.some(i => /_widget$/.test(i)) ? 'widgets'
    : ids.includes('general') || ids.includes('boardsetting') || ids.includes('net') ? 'features' : 'peripherals';
  const port = p => ({ id: p.portId ?? p.id, n: p.name, p: (p.params || []).map(q => ({ n: q.name, t: q.dataType })) });
  const set = s => ({ id: s.id, n: s.name, t: s.settingType, refId: s.refId, default: s.default, required: s.required,
    readonly: s.readonly, min: s.min, max: s.max, o: (s.options || []).map(o => (typeof o === 'object' ? { v: o.value, n: o.name } : { v: o })) });
  const COMMON = new Set(['ID', 'DISPLAY_NAME', 'FEATURE', 'X', 'Y', 'INPUTS', 'OUTPUTS', 'GROUP']);
  const one = it => it && ({
    name: it.name, description: it.description, linkedFeature: it.linkedFeature, isAsync: it.isAsync,
    singleInstance: it.singleInstance, featureType: it.featureType, priority: it.priority, devices: it.devices,
    unsupportedDevices: it.unsupportedDevices, requirements: it.requirements, capabilities: it.capabilities,
    in: it.inputs && it.inputs.map(port), out: it.outputs && it.outputs.map(port),
    set: (it.settings || []).filter(s => !COMMON.has(s.id)).map(set)
  });
  const RT = ['tios', 'zephyr', 'micropython'];
  const entry = get => {
    const e = {};
    for (const rt of RT) { try { e[rt] = one(get(rt)); } catch (err) { e[rt] = { err: String(err) }; } }
    for (const rt of RT.slice(1)) if (JSON.stringify(e[rt]) === JSON.stringify(e.tios)) delete e[rt];
    return e;
  };
  const dump = {};
  const seen = new Set();
  for (const R of regs) {
    let ids; try { ids = idsOf(R); } catch (e) { continue; }
    if (!ids.length) continue;
    const kind = kindOf(ids);
    dump[kind] = dump[kind] || {};
    for (const id of ids) { seen.add(id); dump[kind][id] = entry(rt => R.getItem(id, { runtime: rt })); }
  }
  if (code) {               // libraries: code items that no other registry lists
    dump.libraries = {};
    for (const id of idsOf(code)) if (!seen.has(id)) dump.libraries[id] = entry(rt => code.getCodeItem(id, { runtime: rt }));
  }
  // palette: [{name:`System`,nodes:[...]}, ... {name:`Hidden`,nodes:[...]}] in the hiddenBlocks bundle (backticks,
  // some lists written as `a.b`.split(`.`)); build_registry.py parses both quote styles
  let paletteSrc = '';
  for (const u of urls.filter(u => /hiddenBlocksbundle|FeatureUtilsbundle|indexbundle/.test(u))) {
    const src = await (await fetch(u)).text();
    const m = src.match(/\[\{name:[`"]System[`"],nodes:[\s\S]*?name:[`"]Hidden[`"],nodes:(?:\[[^\]]*\]|[`"'][^`"']*[`"']\.split\([`"'][^`"']*[`"']\))\}\]/);
    if (m) { paletteSrc = m[0]; break; }
  }
  if (!dump.nodes || !dump.features || !dump.libraries || !paletteSrc)
    throw new Error('registry incomplete: ' + Object.keys(dump) + ', palette ' + paletteSrc.length);
  const out = { snapshot: new Date().toISOString().slice(0, 10), dump, paletteSrc };
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([JSON.stringify(out)], { type: 'application/json' }));
  a.download = 'appblocks_defs.json'; a.click();
  return Object.assign(Object.fromEntries(Object.entries(dump).map(([k, v]) => [k, Object.keys(v).length])),
    { palette: paletteSrc.length });
})();

// Dependency-free checks for the standalone explorer's settings and mathematical planning.
// Run with: node test_explorer.cjs
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const html = fs.readFileSync(path.join(__dirname, 'index.html'), 'utf8');
const script = html.split('<script>')[1].split('</script>')[0];
const elements = new Map(), labels = new Map();
class Element {
  constructor(tag, attrs = {}, rest = '') {
    this.tagName = tag.toUpperCase();
    Object.assign(this, attrs);
    this._value = attrs.value ?? '';
    this.checked = /\bchecked\b/.test(rest);
    this.disabled = false;
    this.hidden = false;
    this.children = [];
    this.style = {};
    this.listeners = new Map();
  }
  get value() { return this._value; }
  set value(v) { this._value = String(v); }
  get options() { return this.children.flatMap(el => el.tagName === 'OPTION' ? [el] : el.options); }
  append(el) { this.children.push(el); }
  addEventListener(type, callback) { if (!this.listeners.has(type)) this.listeners.set(type, []); this.listeners.get(type).push(callback); }
  dispatch(type) { for (const callback of this.listeners.get(type) ?? []) callback({target: this}); }
  setAttribute(name, value) { this[name] = String(value); }
  removeAttribute(name) { delete this[name]; }
  setPointerCapture() {}
  focus() {}
  closest(tag) {
    return tag === 'label' && html.includes('<label class="check"><input id="' + this.id + '"')
      ? labelFor(this.id) : null;
  }
}
function labelFor(id) {
  if (!labels.has(id)) labels.set(id, new Element('label'));
  return labels.get(id);
}
for (const m of html.matchAll(/<(input|select|canvas|button|div|span|output|p|summary|details)\b([^>]*?\bid="([^"]+)"[^>]*?)>/g)) {
  const [, tag, rest, id] = m;
  const attrs = Object.fromEntries(Array.from(rest.matchAll(/([\w-]+)="([^"]*)"/g), x => [x[1], x[2]]));
  const el = new Element(tag, attrs, rest);
  if (tag === 'select') {
    const options = html.slice(m.index + m[0].length).split('</select>')[0];
    for (const [, flags, label] of options.matchAll(/<option([^>]*)>([^<]*)/g)) {
      const option = new Element('option', {value: flags.match(/value="([^"]+)"/)?.[1] ?? label});
      option.textContent = label;
      el.append(option);
      if (flags.includes('selected') || el.options.length === 1) el.value = option.value;
    }
  }
  elements.set(id, el);
}
const document = {
  getElementById: id => elements.get(id),
  querySelector(sel) {
    const id = sel.match(/^label\[for="(.*)"\]$/)?.[1];
    return html.includes('<label for="' + id + '">') ? labelFor(id) : null;
  },
  createElement: tag => new Element(tag)
};
const context = {
  console, document, assert, Buffer, TextEncoder, TextDecoder, Blob, CompressionStream,
  inflateSync: require('node:zlib').inflateSync, realSetTimeout: setTimeout,
  performance: {now: () => 0}, setTimeout: () => 0, clearTimeout() {}, requestAnimationFrame() {},
};
const boot = script.lastIndexOf('populateCatalogs();markRandomSettings();');
assert.ok(boot >= 0, 'Explorer boot sequence found');
vm.runInNewContext(script.slice(0, boot) + `
gl={deleteProgram(){},getParameter(p){return p===1?[8192,8192]:8192},MAX_VIEWPORT_DIMS:1,MAX_TEXTURE_SIZE:2};
populateCatalogs();markRandomSettings();updatePresetHint();load({});
assert.equal(fields.length,$('field').options.length);
assert.equal(fields.length,$('companion').options.length);
assert.equal(scenes.length+1,$('preset').options.length);
assert.equal(randomMarkers.size,ids.length);
const minimal={...defaults,zoom:1,panX:0,panY:0,resolution:256};
for(const form of scenes){
  const s={...minimal,...form[4],resolution:256};
  load(s);
  const snapshot=settings(),p=passPlan(snapshot);
  assert.equal(p.length,s.depth);assert.equal(snapshot.layer,s.layer);
  assert.equal(JSON.stringify(parseSettings(JSON.stringify(envelope(snapshot)))),JSON.stringify(snapshot),form[0]);
  checkLayout(snapshot,layout(snapshot));
}
assert.deepEqual(Array.from(offsets({...minimal,depth:6,scheduleKind:3,offset:2})),[2,2,4,6,10,16]);
assert.deepEqual(Array.from(offsets({...minimal,depth:5,scheduleKind:4,offset:1})),[2,3,5,7,11]);
assert.deepEqual(Array.from(offsets({...minimal,depth:4,scheduleKind:3,schedule:'3,7'})),[3,7,7,7]);
// Fractional base offsets scale the schedule before per-pass rounding.
const fractional={...minimal,offset:4.4,ratio:.83,depth:7,layer:7,scheduleKind:0};
const fractionalOffsets=[4,4,3,3,2,2,1];
assert.deepEqual(Array.from(offsets(fractional)),fractionalOffsets);
assert.notDeepEqual(Array.from(offsets({...fractional,offset:4})),fractionalOffsets);
assert.equal(Number($('offset').step),.1);
for(const version of [2,3,4,5,6,7]){
  const loaded=parseSettings(JSON.stringify({format:'recursive-moire-settings',version,settings:fractional}));
  assert.equal(loaded.offset,4.4);
  assert.deepEqual(Array.from(offsets(loaded)),fractionalOffsets);
  load(loaded);
  assert.equal(settings().offset,4.4);
  assert.equal(JSON.stringify(settings()),JSON.stringify(loaded));
  assert.equal(JSON.stringify(parseSettings(JSON.stringify(envelope(settings())))),JSON.stringify(loaded));
}
assert.equal(parseSettings(JSON.stringify(fractional)).offset,4.4);
for(const offset of [.9,4096.1,'4.4',null]){
  assert.throws(()=>parseSettings(JSON.stringify(envelope({...fractional,offset}))),/Out of range|Invalid offset/);
}
load(minimal);
const sequence=passPlan({...minimal,depth:4,stencilPattern:1,combinePattern:1});
assert.deepEqual(Array.from(sequence,p=>p.stencil),[0,3,0,3]);
assert.deepEqual(Array.from(sequence,p=>p.combine),[0,1,0,1]);
for(let f=0;f<fields.length;f++)for(let warp=0;warp<=5;warp++)for(let shape=0;shape<=4;shape++){
  const evaluate=fieldEvaluator({...minimal,field:f,warp,shape,rotation:30});
  for(const [x,y] of [[0,0],[.1,-.7],[-.4,.8],[2,-1.25]])assert.ok(Number.isFinite(evaluate(x,y)),[f,warp,shape]);
}
for(const v of [2,3,4,5,6]){
  const raw={...minimal,boundary:1,zoomMode:0};
  if(v===2){delete raw.zoomMode;delete raw.offsetMode;delete raw.zoom;delete raw.panX;delete raw.panY;}
  const s=parseSettings(JSON.stringify({format:'recursive-moire-settings',version:v,settings:raw}));
  assert.equal(s.boundary,v===3?3:1);assert.equal(s.coupling,0);assert.equal(s.metric,0);assert.equal(s.scheduleKind,0);
  assert.equal(s.zoomMode,v===2?1:0);
}
// Old inverted choices migrate to independent switches without renumbering other palettes.
assert.equal(envelope(minimal).version,7);
assert.deepEqual(Array.from($('palette').options,o=>Number(o.value)),[0,1,2,3,4,6,7,8,9,10,11]);
assert.deepEqual(Array.from($('tone').options,o=>Number(o.value)),[0,1,2,3]);
for(const version of [2,3,4,5]){
  for(const palette of [1,5,11])for(const tone of [0,3,4]){
    const old={...minimal,palette,tone};
    delete old.paletteReverse;delete old.toneInvert;
    const loaded=parseSettings(JSON.stringify({format:'recursive-moire-settings',version,settings:old}));
    assert.equal(loaded.palette,palette===5?1:palette);
    assert.equal(loaded.paletteReverse,palette===5);
    assert.equal(loaded.tone,tone===4?0:tone);
    assert.equal(loaded.toneInvert,tone===4);
  }
}
const legacyInverted={...minimal,palette:5,tone:4};
delete legacyInverted.paletteReverse;delete legacyInverted.toneInvert;
const unwrapped=parseSettings(JSON.stringify(legacyInverted));
assert.equal(unwrapped.palette,1);assert.equal(unwrapped.paletteReverse,true);
assert.equal(unwrapped.tone,0);assert.equal(unwrapped.toneInvert,true);
for(const patch of [{palette:5},{tone:4},{paletteReverse:1},{toneInvert:'true'}]){
  assert.throws(()=>parseSettings(JSON.stringify(envelope({...minimal,...patch}))),/Unsupported|Invalid/);
}
for(const paletteReverse of [false,true])for(const toneInvert of [false,true]){
  const chosen={...minimal,palette:7,tone:3,paletteReverse,toneInvert};
  load(chosen);assert.equal(JSON.stringify(settings()),JSON.stringify(chosen));
  assert.equal(JSON.stringify(parseSettings(JSON.stringify(envelope(chosen)))),JSON.stringify(chosen));
  assert.equal($('paletteReverse').disabled,false);
  load({...chosen,colorMode:3});
  assert.equal($('paletteReverse').disabled,true);assert.equal($('toneInvert').disabled,false);
  assert.equal(settings().paletteReverse,paletteReverse);
  load({...chosen,colorMode:9,graphStyle:1});
  assert.equal($('paletteReverse').disabled,false);
}
// Exact numeric controls preserve nonpreset values and ignore incomplete edits.
const fine={...minimal,resolution:1537,rotation:137.125,feedback:.3715,bondThreshold:.12345,couplingAmount:.71234,bandCount:23,graphThreshold:.04213,hueShift:177.125,chroma:1.12345,gamma:.73219};
load(fine);
assert.equal(JSON.stringify(settings()),JSON.stringify(fine));
assert.equal(JSON.stringify(parseSettings(JSON.stringify(envelope(fine)))),JSON.stringify(fine));
checkLayout(fine,layout(fine));
for(const id of Object.keys(fineControls)){
  const slider=$(id),number=$(id+'Value');
  assert.equal(Number(number.value),fine[id],id);
  assert.equal(Number(number.min),Number(slider.min),id);
  assert.equal(Number(number.max),Number(slider.max),id);
}
for(const [id,value,rounded] of [['rotation',137.128,137.1],['feedback',.37456,.375],['bondThreshold',.02185,.022],['couplingAmount',.71234,.712],['resolution',1538,1538],['bandCount',47,47],['graphThreshold',.04156,.042],['hueShift',177.128,177.1],['chroma',1.12345,1.123],['gamma',.73219,.732]]){
  const slider=$(id),number=$(id+'Value');
  slider.value=value;slider.dispatch('input');assert.equal(settings()[id],rounded,id);
  assert.equal(Number(number.value),rounded,id);
  number.value=fine[id];number.dispatch('input');assert.equal(settings()[id],fine[id],id);
  assert.equal(number['aria-invalid'],undefined);
  number.value='';number.dispatch('input');assert.equal(settings()[id],fine[id],id);
  assert.equal(number['aria-invalid'],'true');
  number.dispatch('blur');assert.equal(Number(number.value),fine[id],id);
  number.value=Number(slider.max)+1;number.dispatch('input');assert.equal(settings()[id],fine[id],id);
  number.dispatch('change');assert.equal(Number(number.value),fine[id],id);
}
for(const id of ['resolution','bandCount']){
  const number=$(id+'Value');number.value=fine[id]+.5;number.dispatch('input');
  assert.equal(settings()[id],fine[id]);assert.equal(number['aria-invalid'],'true');number.dispatch('blur');
}
for(const patch of [{resolution:255},{resolution:4097},{resolution:1000.5},{bandCount:1},{bandCount:41.5},{bandCount:129},{feedback:1.01},{feedback:-.1},{graphThreshold:-.1},{bondThreshold:1.1},{couplingAmount:1.1},{rotation:361}]){
  assert.throws(()=>parseSettings(JSON.stringify(envelope({...minimal,...patch}))),/Out of range|Expected integer/);
}
setResolutionLimit(3000);
assert.equal(Number($('resolution').max),3000);assert.equal(Number($('resolutionValue').max),3000);
assert.throws(()=>parseSettings(JSON.stringify(envelope({...minimal,resolution:4096}))),/Out of range/);
setResolutionLimit(8192);assert.equal(Number($('resolution').max),4096);
for(const version of [2,3,4,5,6])for(const feedback of [0,1,2,3]){
  const old={...minimal,feedback};
  assert.equal(parseSettings(JSON.stringify({format:'recursive-moire-settings',version,settings:old})).feedback,.25*feedback);
}
assert.equal(parseSettings(JSON.stringify({...minimal,feedback:3})).feedback,.75);
assert.throws(()=>parseSettings(JSON.stringify({format:'recursive-moire-settings',version:6,settings:{...minimal,feedback:.25}})),/Unsupported feedback/);
assert.equal(presets.bonds.feedback,.25);assert.equal(presets.memory.feedback,.5);
const smooth={...fine,offset:4.4,offsetMode:1,zoom:1.5,paletteReverse:true,toneInvert:true};
load(smooth);assert.equal(settings().zoom,1.5);assert.equal(layout(settings()).stride,1);
assert.equal(parseSettings(JSON.stringify(envelope(smooth))).zoom,1.5);
assert.throws(()=>parseSettings(JSON.stringify(envelope({...smooth,offsetMode:0}))),/Invalid zoom/);
load({...minimal,zoom:4,panX:.1,panY:-.15,field:8,colorMode:3,warp:1,coupling:2,companion:4});
const initial=settings();
for(const scope of ['scene','field','recursion','color']){
  $('randomScope').value=scope;updateRandomMarkers();
  const declared=Object.keys(randomPatch(initial,scope,()=>.5)).sort();
  for(let seed=1;seed<=50;seed++){
    let state=seed;const rng=()=>((state=Math.imul(1664525,state)+1013904223|0)>>>0)/2**32;
    const patch=randomPatch(initial,scope,rng);
    assert.deepEqual(Object.keys(patch).sort(),declared);
    if('palette' in patch){assert.notEqual(patch.palette,5);assert.notEqual(patch.tone,4);assert.equal(typeof patch.paletteReverse,'boolean');assert.equal(typeof patch.toneInvert,'boolean');}
    const merged={...initial,...patch};
    for(const id of Object.keys(initial))if(!declared.includes(id))assert.equal(merged[id],initial[id]);
  }
  for(const [id,marker] of randomMarkers)assert.equal(marker.hidden,scope==='scene'?declared.includes(id):!declared.includes(id));
}
$('randomScope').value='field';exploreRandom();assert.equal(backStack.length,1);
const after=settings();assert.equal(after.zoom,initial.zoom);assert.equal(after.colorMode,initial.colorMode);assert.equal(after.coupling,initial.coupling);
travelHistory(backStack,forwardStack);assert.equal(JSON.stringify(settings()),JSON.stringify(initial));
travelHistory(forwardStack,backStack);assert.equal(JSON.stringify(settings()),JSON.stringify(after));
const tiny=new Uint8Array(Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a8uoAAAAASUVORK5CYII=','base64'));
const png=embedSettings(tiny,smooth);
assert.equal(JSON.stringify(parseSettings(extractPngSettings(png))),JSON.stringify(smooth));
const bad=png.slice();const chunk=pngChunks(bad).find(c=>c.type==='iTXt');bad[chunk.end-5]^=1;
assert.throws(()=>extractPngSettings(bad),/checksum/);
assert.throws(()=>extractPngSettings(tiny),/does not contain/);
// Small graphs expose diagonal, circular-wrap, disconnected and fully-connected cases.
function graphOf(phases,n,threshold,neighbors){
  const bytes=new Uint8Array(phases.length*4);
  phases.forEach((v,i)=>{const p=Math.round(v*16777215);bytes[i*4]=p>>>16;bytes[i*4+1]=(p>>>8)&255;bytes[i*4+2]=p&255;});
  const result=componentColors(bytes,n,threshold,neighbors);
  return [result,bytes];
}
let [stats,colors]=graphOf([.01,.5,.5,.99],2,.1,4);assert.equal(stats.components,4);
[stats,colors]=graphOf([.01,.5,.5,.99],2,.1,8);assert.equal(stats.components,2);assert.equal(stats.largest,2);
assert.deepEqual(Array.from(colors.slice(0,4)),Array.from(colors.slice(12,16)));
assert.notDeepEqual(Array.from(colors.slice(0,4)),Array.from(colors.slice(4,8)));
[stats,colors]=graphOf([0,1,0,1],2,0,4);assert.equal(stats.components,1);assert.equal(stats.largest,4);
assert.ok(colors.every((v,i)=>i%4!==2||v===255));
const largeGraph={...minimal,resolution:4096,colorMode:9};
checkLayout(largeGraph,layout(largeGraph));
const coupledGraph={...largeGraph,coupling:1};
checkLayout(coupledGraph,layout(coupledGraph));
assert.equal(parseSettings(JSON.stringify(envelope(largeGraph))).resolution,4096);
assert.equal(randomColor(largeGraph,()=>.999).colorMode,9);
const oversizedGraph={...largeGraph,resolution:8192};
assert.throws(()=>checkLayout(oversizedGraph,layout(oversizedGraph)),/4096/);
const paddedGraph={...largeGraph,zoom:128};
assert.throws(()=>checkLayout(paddedGraph,layout(paddedGraph)),/working lattice/);
const key=renderKey(minimal,layout(minimal),passPlan(minimal));
const fullTurn={...minimal,rotation:360};
assert.equal(key,renderKey(fullTurn,layout(fullTurn),passPlan(fullTurn)));
const a0=fieldEvaluator({...minimal,shape:3,warp:1});
const a360=fieldEvaluator({...fullTurn,shape:3,warp:1});
assert.equal(a0(.123,-.456),a360(.123,-.456));
for(const patch of [{field:7},{rotation:30},{shape:1},{warp:2},{metric:1},{response:2},{feedback:1},{coupling:1},{stencilPattern:1},{scheduleKind:3},{gainPattern:1}]){
  const s={...minimal,...patch};assert.notEqual(key,renderKey(s,layout(s),passPlan(s)));
}
assert.equal(key,renderKey({...minimal,palette:7,paletteReverse:true,tone:3,toneInvert:true},layout(minimal),passPlan(minimal)));
assert.equal(key,renderKey({...minimal,colorMode:9,graphThreshold:.2},layout(minimal),passPlan(minimal)));
// Export planning does not reinterpret the reference offsets, settings, or viewport.
const exportScene={...minimal,resolution:4096,offset:9,ratio:2,depth:2,layer:2,stencil:1,colorMode:3,zoom:2,panX:.1,panY:-.2};
for(const boundary of [0,1,2,3])for(const m of [1,2,3,4]){
  const s={...exportScene,boundary},p=exportPlan(s,m);
  assert.equal(p.size,4096*m);
  assert.equal(p.grid,p.size*p.sampleStep);
  assert.equal(p.sampleStep,boundary===2&&m%2===0?2:1);
  assert.equal(p.stride,layout(s).stride*m*p.sampleStep);
  assert.equal(JSON.stringify(p.steps),JSON.stringify(passPlan(s)));
  assert.equal(p.zoom,2);assert.deepEqual(Array.from(p.position),[.1,-.2]);
  assert.equal(p.halo,p.stride*(9+18+s.tensorRadius+1)+p.low);
  if(boundary===2){
    assert.equal((p.low+p.center)/p.grid,.5/4096);
    assert.equal((p.high+p.center)/p.grid,1-.5/4096);
    assert.equal(mapExportAxis(-100,p,boundary),p.low);
    assert.equal(mapExportAxis(p.grid+100,p,boundary),p.high);
  }
  if(boundary===0||boundary===1){
    // A lifted stencil at an extended sample maps each displacement to the
    // same canonical point as sampling the original finite-domain recurrence.
    for(const q of [-3*p.grid-5,-p.grid,-1,0,17,p.grid-1,p.grid,3*p.grid+4]){
      const mod=((q%(2*p.grid))+2*p.grid)%(2*p.grid),sign=boundary===0&&mod>=p.grid?-1:1;
      for(const d of [-2*p.grid-3,-p.stride,0,p.stride,4*p.grid+5])
        assert.equal(mapExportAxis(q+sign*d,p,boundary),mapExportAxis(mapExportAxis(q,p,boundary)+d,p,boundary));
    }
  }
  const t=exportTile(p,23,37,17,19);
  assert.equal(t.workWidth,17*p.sampleStep+2*p.halo);
  assert.equal(t.workHeight,19*p.sampleStep+2*p.halo);
  assert.deepEqual(Array.from(t.origin),[23*p.sampleStep-p.halo,37*p.sampleStep-p.halo]);
  const first=t.origin[0]+p.halo+p.sampleStep-1;
  assert.equal((first+p.center)/p.grid,23.5/p.size);
}
const inspection={...exportScene,zoomMode:1,zoom:8,panX:.2,panY:-.1};
const inspectionPlan=exportPlan(inspection,3);
assert.equal(inspectionPlan.zoom,1);assert.equal(inspectionPlan.stride,3);
assert.deepEqual(Array.from(inspectionPlan.position),[0,0]);
assert.throws(()=>exportPlan({...exportScene,colorMode:9},2),/Connected components/);
assert.throws(()=>exportPlan(exportScene,1.5),/integer/);
assert.throws(()=>exportPlan(exportScene,9),/integer/);
assert.throws(()=>exportPlan({...exportScene,zoom:128},8),/halo/);
assert.equal(exportMaxMultiplier(exportScene),8);
assert.equal(exportName(exportScene,1),nameFor(exportScene));
assert.ok(exportName(exportScene,3).startsWith('moire_12288x12288_'));
assert.ok(exportName(exportScene,3).endsWith('_ref4096'));
assert.equal(JSON.stringify(parseSettings(JSON.stringify(envelope(exportScene,3)))),JSON.stringify(exportScene));
assert.equal(readExportMultiplier(JSON.stringify(envelope(exportScene,3)),exportScene),3);
assert.equal(readExportMultiplier(JSON.stringify(envelope(exportScene,9)),exportScene),1);
assert.equal(readExportMultiplier(JSON.stringify(envelope({...exportScene,colorMode:9},3)),{...exportScene,colorMode:9}),1);
load(exportScene);$('exportMultiplier').value='3';$('exportMultiplier').dispatch('input');
assert.equal($('exportMultiplier').disabled,false);
assert.equal(Number($('exportMultiplier').value),3);
assert.equal(settings().resolution,4096);
assert.equal('exportMultiplier' in settings(),false);
$('exportMultiplier').value='2.5';$('exportMultiplier').dispatch('input');
assert.equal(exportMultiplier(exportScene),3);assert.equal($('exportMultiplier')['aria-invalid'],'true');
$('exportMultiplier').dispatch('blur');assert.equal(Number($('exportMultiplier').value),3);
load({...exportScene,colorMode:9});
assert.equal($('exportMultiplier').disabled,true);
assert.equal(Number($('exportMultiplier').value),1);
load(exportScene);assert.equal($('exportMultiplier').disabled,false);
load(minimal);
// Compare actual CPU base values at shared centers for all four boundary rules.
for(const boundary of [0,1,2,3]){
  const s={...minimal,resolution:16,field:12,freqNum:51,boundary,rotation:90,zoom:1,depth:1,layer:1,offset:3};
  const p1=exportPlan(s,1),p3=exportPlan(s,3),t1=exportTile(p1,0,0,16,16),t3=exportTile(p3,0,0,48,48);
  const a=exportBaseData(s,p1,t1,true),b=exportBaseData(s,p3,t3,true);
  for(let y=0;y<16;y++)for(let x=0;x<16;x++)
    assert.equal(a[(y+p1.halo)*t1.workWidth+x+p1.halo],b[(3*y+1+p3.halo)*t3.workWidth+3*x+1+p3.halo]);
}

// Exercise the real streaming PNG encoder with uneven tiles and uneven bands,
// bottom-up readPixels orientation, filters, chunk CRCs and exact settings.
(async()=>{
  setTimeout=realSetTimeout;
  const s={...minimal,colorMode:7},m=2,p={...exportPlan(s,m),core:173,bandHeight:193};
  const renderer={plan:p,renderTile(x,y,w,h){
    const rgba=new Uint8Array(w*h*4);
    for(let row=0;row<h;row++)for(let col=0;col<w;col++){
      const i=4*(row*w+col);rgba[i]=(x+col)%256;rgba[i+1]=(y+row)%256;rgba[i+2]=(x+col+2*(y+row))%256;rgba[i+3]=255;
    }
    return rgba;
  }};
  const progress=[];
  const blob=await encodeExportPng(s,m,renderer,v=>progress.push(v));
  const bytes=new Uint8Array(await blob.arrayBuffer()),chunks=pngChunks(bytes);
  const header=new DataView(chunks[0].data.buffer,chunks[0].data.byteOffset,13);
  assert.equal(header.getUint32(0),512);assert.equal(header.getUint32(4),512);assert.equal(header.getUint8(9),2);assert.equal(chunks.find(c=>c.type==='sRGB').data[0],0);
  for(const c of chunks)assert.equal(c.crc,crc32(bytes.subarray(c.pos+4,c.end-4)));
  assert.equal(JSON.stringify(parseSettings(extractPngSettings(bytes))),JSON.stringify(s));
  assert.equal(JSON.parse(extractPngSettings(bytes)).exportMultiplier,2);
  const raw=inflateSync(Buffer.concat(chunks.filter(c=>c.type==='IDAT').map(c=>Buffer.from(c.data))));
  const rowBytes=1+3*p.size;
  assert.equal(raw.length,p.size*rowBytes);
  for(let top=0;top<p.size;top++){
    const at=top*rowBytes,y=p.size-1-top;assert.equal(raw[at],1);
    for(let i=at+4;i<at+rowBytes;i++)raw[i]+=raw[i-3];
    for(let x=0;x<p.size;x++){const i=at+1+3*x;assert.equal(raw[i],x%256);assert.equal(raw[i+1],y%256);assert.equal(raw[i+2],(x+2*y)%256);}
  }
  assert.equal(progress.at(-1),1);
  assert.ok(progress.every((v,i)=>i===0||v>=progress[i-1]));
  let cancelled=false;
  await assert.rejects(encodeExportPng(s,m,renderer,()=>{cancelled=true;},()=>cancelled),/canceled/);
  console.log('Explorer checks passed: settings, schedules, export planning, lossless tiled PNG assembly, metadata, cancellation and existing regression checks.');
})();

`,context).catch(error=>{console.error(error);process.exitCode=1;});

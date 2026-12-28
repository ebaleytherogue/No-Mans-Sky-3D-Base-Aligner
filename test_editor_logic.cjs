const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),path=require('node:path');
const template=fs.readFileSync(path.join(__dirname,'nms_base_editor.html'),'utf8').match(/<script>([\s\S]*)<\/script>/)[1].replace('/*EDITOR_GPU*/',fs.readFileSync(path.join(__dirname,'editor_gpu.js'),'utf8'));
const part=(id,p)=>({ObjectID:id,Position:p,Up:[0,2,0],At:[0,0,3],UserData:{keep:42}});
const fixture=()=>({Owner:{UID:'synthetic'},Position:[1,2,3],Forward:[0,0,1],GalacticAddress:'test',Objects:[part('^BASE_FLAG',[0,0,0]),part('^FLOOR',[2,3,4]),part('^FLOOR',[8,9,10]),part('^OTHER',[-2,0,4])]});
async function load(before=fixture(),after=null,models={},graphics=null,prefs=null,storage=null){const els={},ctx=new Proxy({},{get:()=>()=>{}});let blob;
 const el=id=>els[id]??={value:['mode'].includes(id)?'orbit':0,checked:true,disabled:false,style:{},options:[],showModal(){this.open=true},close(){this.open=false;this.onclose?.();const listener=this.closeListener;this.closeListener=null;listener?.()},addEventListener(type,listener){if(type==='close')this.closeListener=listener;else (this.listeners??={})[type]=listener},append(o){this.options.push(o)},replaceChildren(){this.options=[]},clientWidth:900,clientHeight:700,getContext:kind=>kind==='webgl2'?graphics:ctx};
 const animation=[];let clock=0;
 const s={requestAnimationFrame:fn=>animation.push(fn),performance:{now:()=>clock},document:{getElementById:el,createElement:()=>({click(){},append(){}})},window:{devicePixelRatio:1,addEventListener(){},localStorage:storage},Blob,URL:{createObjectURL(b){blob=b;return 'test'},revokeObjectURL(){}},setTimeout(){},console};vm.createContext(s);
 vm.runInContext(template.replace('/*VIEWER_PREFS*/null',JSON.stringify(prefs)).replace('/*BASE_DATA*/null',JSON.stringify({before,after,models})).replace('(async()=>{await initialize(DATA.after','globalThis.editorReady=(async()=>{await initialize(DATA.after'),s);
 const editor={e:expr=>vm.runInContext(expr,s),els,getBlob:()=>blob,tick:(ms=16)=>{clock+=ms;const frames=animation.splice(0);frames.forEach(fn=>fn())}};
 if(els.changedReferenceDialog?.open){els.changedReferenceList.value='0';els.acceptChangedReference.onclick()}
 await s.editorReady;if(prefs===null&&!storage)editor.e("$('lockBase').checked=false;lockChanged()");return editor;}
const json=x=>JSON.parse(JSON.stringify(x));const near=(a,b)=>{if(Array.isArray(a)){assert.equal(a.length,b.length);a.forEach((v,i)=>near(v,b[i]))}else assert.ok(Math.abs(a-b)<1e-9,`${a} != ${b}`)};
(async()=>{
 const mesh={vertices:[[0,0,0],[1,0,0],[0,1,0]],indices:[0,1,2]};
 const {mockGL}=require('./test_editor_gpu.cjs');
 const memory=new Map(), storage={getItem:k=>memory.get(k)||null,setItem:(k,v)=>memory.set(k,v)};
 const locked=await load(fixture(),null,{FLOOR:mesh},null,null,storage);
 const originalLocked=json(locked.e('result()'));
 assert.equal(locked.els.lockBase.checked,true);assert.equal(locked.els.rememberDisplay.checked,false);assert.equal(locked.els.display.value,'points');
 locked.e("$('tx').value=9;$('tx').oninput();$('apply').onclick();applyManualMovement();$('reset').onclick();$('undo').onclick();$('redo').onclick()");
 assert.deepEqual(json(locked.e('result()')),originalLocked);
 assert.equal(locked.els.tx.disabled,true);assert.equal(locked.els.apply.disabled,true);
 locked.e("$('mode').value='move';canvas.onpointerdown({button:0,pointerId:1,clientX:10,clientY:10});canvas.onpointermove({clientX:20,clientY:30})");
 assert.equal(locked.e('drag'),null);assert.deepEqual(json(locked.e('result()')),originalLocked);
 locked.e("$('mode').value='rotate';canvas.onpointerdown({button:0,pointerId:1,clientX:10,clientY:10})");
 assert.equal(locked.e('drag'),null);assert.deepEqual(json(locked.e('result()')),originalLocked);

 locked.e("$('selective').checked=true;changeScope();changeMembers(new Set([1]));$('hideLogic').checked=true;draw();camera.yaw+=1;draw()");
 assert.deepEqual(json(locked.e('result()')),originalLocked);assert.equal(locked.e('members.has(1)'),true);
 locked.e("$('lockBase').checked=false;lockChanged();$('tx').value=4;$('tx').oninput()");
 const pending=json(locked.e('result()'));assert.notDeepEqual(pending,originalLocked);
 locked.e("$('lockBase').checked=true;lockChanged()");
 assert.deepEqual(json(locked.e('result()')),pending);assert.throws(()=>locked.e('exportText()'),/Unlock/);
 locked.e("$('lockBase').checked=false;lockChanged();$('apply').onclick();$('lockBase').checked=true;lockChanged()");
 assert.deepEqual(JSON.parse(locked.e('exportText()')),pending);
 locked.e("$('rememberDisplay').checked=true;$('rememberDisplay').onchange();$('display').value='shapes';$('display').onchange()");
 const noMesh=await load(fixture(),null,{},null,null,storage);
 assert.equal(noMesh.els.display.value,'points');assert.equal(noMesh.els.rememberDisplay.checked,true);
 const remembered=await load(fixture(),null,{FLOOR:mesh},null,null,storage);
 assert.equal(remembered.els.display.value,'shapes');assert.equal(remembered.els.lockBase.checked,true);
 remembered.e("$('rememberDisplay').checked=false;$('rememberDisplay').onchange();$('lockBase').checked=false;lockChanged()");
 assert.equal(remembered.els.display.value,'shapes');
 const next=await load(fixture(),null,{FLOOR:mesh},null,null,storage);
 assert.equal(next.els.display.value,'points');assert.equal(next.els.lockBase.checked,false);
 const corrected=fixture();corrected.Objects[1].Position[0]+=5;
 const pairedLocked=await load(fixture(),corrected,{},null,{locked:true});
 const priorPaired=json(pairedLocked.e('result()'));
 pairedLocked.e("$('apply').onclick();$('tx').value=5;$('tx').oninput();$('selective').checked=true;changeScope();changeMembers(new Set([1,2]));$('apply').onclick()");
 assert.deepEqual(json(pairedLocked.e('result()')),priorPaired);
 pairedLocked.e("$('lockBase').checked=false;lockChanged();$('apply').onclick()");
 const committedMeasured=json(pairedLocked.e('result()'));
 assert.notDeepEqual(committedMeasured,priorPaired);
 pairedLocked.e("$('lockBase').checked=true;lockChanged();changeMembers(new Set([2]));$('apply').onclick()");
 assert.deepEqual(JSON.parse(pairedLocked.e('exportText()')),committedMeasured);
 pairedLocked.e("$('lockBase').checked=false;lockChanged()");
 assert.deepEqual(json(pairedLocked.e('result()')),committedMeasured);

 const browse=await load(fixture(),null,{FLOOR:mesh},null,{locked:true,remember:true,display:'shapes'});
 const browserFiles="[{name:'other.nmsbase',text:async()=>JSON.stringify({...DATA.before,Name:'Other',Objects:[...DATA.before.Objects,DATA.before.Objects[1]]})},{name:'bad.nmsbase',text:async()=>'{'}]";
 await browse.e('browseFiles('+browserFiles+",'folder')");
 assert.equal(browse.e('browseRecords.length'),1);assert.match(browse.e('browseRecords[0].label'),/Other.*5 parts.*other.nmsbase/);
 assert.equal(browse.e('DATA.before.Objects.length'),4);
 await browse.e('openBrowsedEntry(browseRecords[0])');
 assert.equal(browse.e('DATA.before.Objects.length'),5);assert.equal(browse.els.lockBase.checked,true);assert.equal(browse.els.display.value,'shapes');
 await browse.e("browseFiles([{name:'save.json',text:async()=>JSON.stringify({BaseContext:{PlayerStateData:{PersistentPlayerBases:[DATA.before,{Name:'invalid'}]}}})}],'gamesave')");
 assert.equal(browse.e('browseRecords.length'),1);assert.match(browse.e('browseRecords[0].label'),/save.json.*base #1/);
 console.log('Standalone folder and gamesave parsing, saved counts, cancellation isolation and reopening passed.');
 console.log('Viewer preference defaults, persistence, missing models, locked movement and pending/committed export passed.');
 const graphics=mockGL(),g=await load(fixture(),null,{FLOOR:mesh},graphics.gl);
 const original=json(g.e('result()'));
 g.e("$('display').value='shapes';draw()");
 assert.match(g.els.diagnostics.textContent,/WebGL 2/);
 assert.equal(g.e("gpu.layers.get('original').shaped.size"),2);
 assert.equal(g.e("gpu.layers.get('proposed').shaped.size"),2);
 const uploadCount=graphics.uploads.length,preview=g.e('displayResult');
 g.e("camera.yaw+=.3;draw();camera.pan=[4,8];draw();$('quality').value='high';draw()");
 assert.equal(graphics.uploads.length,uploadCount);assert.equal(g.e('displayResult'),preview);
 g.e('focusPart(2)');assert.equal(graphics.uploads.length,uploadCount);
 assert.equal(g.e('displayResult'),preview);
 const originalBatch=g.e("gpu.layers.get('original')");
 g.e("$('tx').value=4;$('tx').oninput()");assert.ok(graphics.uploads.length>uploadCount);assert.equal(g.e("gpu.layers.get('original')"),originalBatch);
 assert.deepEqual(json(g.e("DATA.before.Objects[1].Position")),original.Objects[1].Position);
 const moved=json(g.e('result()'));assert.notDeepEqual(moved,original);
 assert.deepEqual(JSON.parse(g.e('handoffSnapshot()')),moved);
 g.e("$('undo').onclick()");assert.deepEqual(json(g.e('result()')),original);
 g.e("$('redo').onclick()");assert.deepEqual(json(g.e('result()')),moved);
 g.e("$('original').checked=false;draw();$('original').checked=true;draw()");
 const yaw=g.e('camera.yaw'),hist=g.e('history.length');
 g.e("$('benchmark').onclick()");for(let n=0;n<5;n++)g.tick(1000);
 assert.match(g.els.benchmarkResult.textContent,/FPS/);assert.equal(g.e('camera.yaw'),yaw);assert.equal(g.e('history.length'),hist);
 g.e("$('benchmark').onclick()");g.tick(1000);g.e("$('benchmark').onclick()");
 assert.equal(g.e('camera.yaw'),yaw);assert.match(g.els.benchmarkResult.textContent,/Canceled/);
 g.e("$('renderer').value='canvas';draw();$('download').onclick()");
 assert.deepEqual(JSON.parse(await g.getBlob().text()),moved);
 assert.equal(await g.getBlob().text(),g.e('handoffSnapshot()'));
 g.e("$('renderer').value='gpu';draw();$('download').onclick()");
 assert.deepEqual(JSON.parse(await g.getBlob().text()),moved);
 g.els.gpuView.listeners.webglcontextlost({preventDefault(){}});
 assert.match(g.els.diagnostics.textContent,/WebGL context lost/);assert.equal(g.els.gpuView.style.visibility,'hidden');
 g.els.gpuView.listeners.webglcontextrestored();
 assert.match(g.els.diagnostics.textContent,/WebGL 2/);assert.deepEqual(json(g.e('result()')),moved);
 const soft=await load(fixture(),null,{FLOOR:mesh},mockGL('SwiftShader').gl);
 soft.e("$('display').value='shapes';draw()");assert.match(soft.els.diagnostics.textContent,/Software WebGL detected/);
 soft.e("$('renderer').value='gpu';draw()");assert.match(soft.els.diagnostics.textContent,/WebGL 2 \(software\)/);
 const failed=mockGL();failed.gl.getShaderParameter=()=>false;
 const fallback=await load(fixture(),null,{FLOOR:mesh},failed.gl);
 fallback.e("$('display').value='shapes';draw()");assert.match(fallback.els.diagnostics.textContent,/Fallback/);assert.equal(fallback.els.gpuView.style.visibility,'hidden');
 assert.deepEqual(json(fallback.e('result()')),original);
 // Exercise measured correction, selective membership, filters and replacement of cached models.
 const pairedBefore=fixture(),pairedAfter=structuredClone(pairedBefore);
 pairedBefore.Objects.push(part('^U_SWITCHPROX',[4,0,0]),part('^U_POWERLINE',[2,3,4]));
 pairedAfter.Objects.push(...structuredClone(pairedBefore.Objects.slice(4)));
 pairedAfter.Objects[1].Position[0]+=3;
 const pg=await load(pairedBefore,pairedAfter,{FLOOR:mesh,U_SWITCHPROX:mesh},mockGL().gl);
 pg.e("$('display').value='shapes';draw();$('selective').checked=true;changeScope();changeMembers(new Set([1,2,4]));$('apply').onclick();$('rz').value=20;draw()");
 const pairedGPU=json(pg.e('result()')),pairedReport=json(pg.e('connectionReport'));
 const oldGpu=pg.e('gpu'),originalLayer=pg.e("gpu.layers.get('original')");
 pg.e("$('hideLogic').checked=true;draw()");
 assert.notEqual(pg.e("gpu.layers.get('original')"),originalLayer);
 assert.equal(pg.e("gpu.layers.get('original').shaped.has(4)"),false);
 pg.e("$('renderer').value='canvas';draw()");
 assert.deepEqual(json(pg.e('result()')),pairedGPU);assert.deepEqual(json(pg.e('connectionReport')),pairedReport);
 pg.e("DATA.models={FLOOR:{vertices:[[0,0,0],[2,0,0],[0,2,0]],indices:[0,1,2]}};$('renderer').value='gpu';draw()");
 assert.notEqual(pg.e('gpu'),oldGpu);assert.equal(pg.e("gpu.meshes.size"),1);
 assert.deepEqual(json(pg.e('result()')),pairedGPU);
 console.log('GPU integration: mutable previews, undo/redo, camera/focus cache, measured/selective alignment, filters, model replacement, benchmark, export equivalence and fallback passed.');
 for(const paired of [false,true]){
  const source=fixture(), corrected=paired?structuredClone(source):null;
  if(corrected)corrected.Objects[1].Position[0]+=5;
  const points=await load(source,corrected),shapes=await load(source,corrected,{FLOOR:mesh});
  assert.equal(points.els.shapesMode.disabled,true);
  assert.equal(shapes.els.shapesMode.disabled,false);
  assert.equal((await load(source,corrected,{UNMATCHED:mesh})).els.shapesMode.disabled,true);
  shapes.e("$('display').value='shapes';draw()");
  assert.ok(shapes.e("(()=>{let faces=[];appendModelFaces(faces,DATA.before.Objects[1],'#fff');return faces.length})()")>0);
  assert.equal(shapes.e("(()=>{let faces=[];appendModelFaces(faces,DATA.before.Objects[3],'#fff');return faces.length})()"),0);
  assert.ok(shapes.e('points.some(p=>p.i===3)'), 'Unmatched objects retain their point markers');
  for(const editor of [points,shapes])editor.e("$('tx').value=2;draw();$('apply').onclick();$('download').onclick()");
  assert.deepEqual(JSON.parse(await points.getBlob().text()),JSON.parse(await shapes.getBlob().text()));
 }
 console.log('Model display checks passed: no matches, partial coverage, single/paired exports independent of meshes.');
 for(const mode of ['different','missing','empty','null','missing_after']){
  const before=fixture(),after=structuredClone(before);after.Objects[1].Position[0]+=5;
  if(mode==='different')after.Owner={LID:'other',UID:'other',PTK:'other',USN:'other',TS:123,Extra:{keep:[1,2]}};
  else if(mode==='missing'){delete before.Owner;delete after.Owner}
  else if(mode==='missing_after')delete after.Owner;
  else before.Owner=after.Owner=mode==='empty'?{}:null;
  const snapshot=structuredClone({before,after}),editor=await load(before,after);
  editor.e("$('apply').onclick();$('download').onclick()");
  const exported=JSON.parse(await editor.getBlob().text());
  assert.equal(Object.hasOwn(exported,'Owner'),Object.hasOwn(after,'Owner'));
  assert.deepEqual(exported.Owner,after.Owner);assert.deepEqual({before,after},snapshot);
 }
 let b=fixture(),t=await load(b);assert.equal(t.els.apply.disabled,true);assert.deepEqual(json(t.e('result()')),b);assert.match(t.els.status.textContent,/No meaningful/);
 t.e("$('rz').value=17;draw()");let edited=json(t.e('result()'));t.e('select(selected)');assert.deepEqual(json(t.e('result()')),edited);t.e('select(2)');near(t.e('result().Objects.map(o=>o.Position)'),edited.Objects.map(o=>o.Position));t.e("$('undo').onclick()");near(t.e('result().Objects.map(o=>o.Position)'),edited.Objects.map(o=>o.Position));
 t.e("$('download').onclick()");assert.deepEqual(JSON.parse(await t.getBlob().text()),json(t.e('result()')));
 t.e("$('reset').onclick()");assert.deepEqual(json(t.e('result()')),b);
 let after=structuredClone(b);after.Objects[1].Position=[7,13,24];after.Objects[1].Up=[-2,0,0];after.Objects[2].UserData={color:'changed'};after.Name='latest';after.Objects.reverse();t=await load(b,after);assert.equal(t.e('calibrationIndex'),1);assert.equal(t.e('pair()[0]'),1);assert.equal(t.els.apply.disabled,false);assert.match(t.els.calibrationInfo.textContent,/Unrelated/);
 for(let mask=0;mask<8;mask++){t.e("$('reset').onclick()");t.e(`setOptions({axes:[${!!(mask&1)},${!!(mask&2)},${!!(mask&4)}],rotate:false});$('apply').onclick()`);const out=t.e('result()');near(out.Objects[2].Position,b.Objects[2].Position.map((v,k)=>v+((mask&(1<<k))?[5,10,20][k]:0)));assert.deepEqual(json(out.Objects[2].Up),b.Objects[2].Up);assert.deepEqual(json(out.Objects[0]),b.Objects[0]);assert.deepEqual(json(out.Objects[1]),after.Objects[2]);assert.deepEqual(json(out.Objects[2].UserData),{color:'changed'});}
 for(let mask=0;mask<8;mask++){t.e("$('reset').onclick()");t.e(`setOptions({axes:[${!!(mask&1)},${!!(mask&2)},${!!(mask&4)}],rotate:true});$('apply').onclick()`);near(t.e('result().Objects[2].Position'),[-4,9,10].map((v,k)=>v+((mask&(1<<k))?[5,10,20][k]:0)));near(t.e('result().Objects[2].Up'),[-2,0,0]);}
 t.e("$('reset').onclick();setOptions({axes:[true,true,true],rotate:true});$('rz').value=11;$('tx').value=4;draw();$('apply').onclick()");const once=json(t.e('result()'));assert.equal(t.e("Number($('rz').value)"),11);t.e("$('apply').onclick()");assert.deepEqual(json(t.e('result()')),once);t.e("$('download').onclick()");assert.deepEqual(JSON.parse(await t.getBlob().text()),once);
 t.e('select(2)');near(t.e('result().Objects.map(o=>o.Position)'),once.Objects.map(o=>o.Position));
 const noise=structuredClone(b);noise.Objects[2].Position[0]+=5e-7;t=await load(b,noise);assert.equal(t.els.apply.disabled,true);t.e("$('apply').onclick()");assert.deepEqual(json(t.e('result().Objects[1]')),b.Objects[1]);
 const metadata=structuredClone(b);metadata.Objects[2].UserData={color:'new'};t=await load(b,metadata);assert.equal(t.els.apply.disabled,true);assert.match(t.els.calibrationInfo.textContent,/Unrelated/);
 const multiple=structuredClone(b);multiple.Objects[1].Position[1]+=2;multiple.Objects[2].Position[1]+=2;t=await load(b,multiple);assert.equal(t.e("calibrationIndex"),1);
 const scaled=structuredClone(b);scaled.Objects[1].Up=[0,4,0];await assert.rejects(()=>load(b,scaled),/scale/);
 t=await load(b);t.e("$('rz').value=8;draw()");const pre=json(t.e('result()'));t.e(`initialize(${JSON.stringify(after)})`);near(t.e('result().Objects.map(o=>o.Position)'),pre.Objects.map(o=>o.Position));assert.equal(t.e('calibrationIndex'),1);t.e("$('apply').onclick()");assert.equal(t.e("Number($('rz').value)"),8);t.e("$('undo').onclick();$('undo').onclick()");assert.equal(t.e('DATA.after'),null);
 // Exercise the actual upload handler, including rejection without losing edits.
 t=await load(b);t.els.afterFile.files=[{text:async()=>JSON.stringify(after)}];await t.els.afterFile.onchange();assert.equal(t.els.apply.disabled,false);const good=json(t.e('result()'));t.els.afterFile.files=[{text:async()=>JSON.stringify(multiple)}];const canceledUpload=t.els.afterFile.onchange();await new Promise(setImmediate);t.els.changedReferenceDialog.close();await canceledUpload;assert.match(t.els.calibrationInfo.textContent,/Selection canceled/);assert.deepEqual(json(t.e('result()')),good);
 // Moved wiring must not become a reference or receive the incidental After movement twice.
 const wired=fixture();wired.Objects.push(part('^U_POWERLINE',[10,20,30]),part('^U_POWERLINE',[-4,8,12]));
 wired.Objects[4].Up=[1,2,3];wired.Objects[4].At=[4,5,6];
 const wireAfter=structuredClone(wired);wireAfter.Objects[1].Position=[7,13,24];wireAfter.Objects[1].Up=[-2,0,0];
 wireAfter.Objects[4].Position=[999,888,777];wireAfter.Objects[4].At=[9,9,9];wireAfter.Objects[4].UserData={latest:true};wireAfter.Objects.reverse();
 t=await load(wired,wireAfter);assert.equal(t.e('calibrationIndex'),1);assert.equal(t.e('DATA.pairs.some(([i])=>isWiring(DATA.before.Objects[i]))'),false);
 t.e("$('apply').onclick()");let wireOut=json(t.e('result()'));
 for(const i of [4,5]){const [x,y,z]=wired.Objects[i].Position;near(wireOut.Objects[i].Position,[10-y,x+11,z+20]);for(const k of ['Up','At']){const [u,v,w]=wired.Objects[i][k];near(wireOut.Objects[i][k],[-v,u,w])}}
 assert.deepEqual(wireOut.Objects[4].UserData,{latest:true});assert.deepEqual(wireOut.Objects[0],wired.Objects[0]);
 t.e("$('apply').onclick()");assert.deepEqual(json(t.e('result()')),wireOut);t.e("$('download').onclick()");assert.deepEqual(JSON.parse(await t.getBlob().text()),wireOut);
 const wireOnly=structuredClone(wired);wireOnly.Objects[4].Position[0]+=3;t=await load(wired,wireOnly);assert.equal(t.els.apply.disabled,true);assert.deepEqual(json(t.e('result()')),wired);
 t=await load(wired);t.els.afterFile.files=[{text:async()=>JSON.stringify(wireAfter)}];await t.els.afterFile.onchange();assert.equal(t.e('calibrationIndex'),1);t.e("$('apply').onclick()");near(t.e('result().Objects[4].Position'),wireOut.Objects[4].Position);
 const badWired=structuredClone(wireAfter);badWired.Objects[3].Position[0]+=2;t=await load(wired,badWired);assert.ok([1,2].includes(t.e("calibrationIndex")));assert.equal(t.e('detection.changedCandidates.length'),2);
 const addedWire=structuredClone(wireAfter);addedWire.Objects.push(part('^U_POWERLINE',[0,0,0]));t=await load(wired,addedWire);assert.equal(t.e('calibrationIndex'),1);t.e("$('apply').onclick()");assert.deepEqual(json(t.e('result()')),wireOut);
 const removedWires=structuredClone(wireAfter);removedWires.Objects=removedWires.Objects.filter(o=>o.ObjectID!=='^U_POWERLINE');t=await load(wired,removedWires);assert.equal(t.e('calibrationIndex'),1);t.e("$('apply').onclick()");near(t.e('result().Objects[4].Position'),wireOut.Objects[4].Position);assert.equal(t.e('result().Objects.length'),wired.Objects.length);
 // Optional private reproduction: never require or embed the user's exports.
 if(fs.existsSync('Before.nmsbase')&&fs.existsSync('After.nmsbase')){const original=JSON.parse(fs.readFileSync('Before.nmsbase')),latest=JSON.parse(fs.readFileSync('After.nmsbase'));t=await load(original,latest);assert.equal(t.e('DATA.before.Objects[calibrationIndex].ObjectID'),'^U_MINIPORTAL');t.e("$('apply').onclick()");assert.equal(t.e('result().Objects.length'),original.Objects.length);near(t.e('result().Objects[calibrationIndex].Position'),latest.Objects[0].Position);console.log('Private Before/After reproduction passed.');}

 // Selective mode must preserve all unselected geometry and fixed computer.
 t=await load(fixture());t.e("$('selective').checked=true;changeScope()");assert.equal(t.els.download.disabled,false);
 t.e("changeMembers(new Set([1]));$('ty').value=5;draw()");let selective=json(t.e('result()'));
 near(selective.Objects[1].Position,[2,8,4]);assert.deepEqual(selective.Objects[2],fixture().Objects[2]);
 t.e("$('undo').onclick()");assert.equal(t.e('members.size'),0);
 t.e("$('selective').checked=false;changeScope();$('ty').value=5;draw()");near(t.e('result().Objects[2].Position'),[8,14,10]);

 t=await load(fixture(),after);t.e("$('selective').checked=true;changeScope();changeMembers(new Set([2]));$('apply').onclick()");
 assert.deepEqual(json(t.e('result().Objects[1]')),fixture().Objects[1]);
 near(t.e('result().Objects[2].Position'),[1,19,30]);
 t.e("$('undo').onclick()");assert.equal(t.e('applied'),false);
 // Both wire types, shared junctions, crossing endpoints, rotation, unresolved export guard.
 for(const id of ['^U_POWERLINE','^U_PORTALLINE']){
 const b=fixture();b.Objects[1].Position=[2,0,0];b.Objects[2].Position=[12,0,0];
 b.Objects.push(part(id,[2,0,0]));b.Objects[4].At=[11,0,0];b.Objects[4].Up=[0,1,0];
 t=await load(b);t.e("$('selective').checked=true;changeScope();changeMembers(new Set([1]));$('ty').value=5;draw()");
 let out=json(t.e('result()'));near(out.Objects[4].Position,[2,5,0]);near(t.e('wireEnd(result().Objects[4])'),[12,0,0]);assert.equal(t.e('connectionReport.crossing'),1);assert.equal(t.els.download.disabled,false);
 assert.deepEqual(out.Objects[2],b.Objects[2]);assert.deepEqual(out.Objects[0],b.Objects[0]);
 t.e("$('rz').value=35;draw()");near(t.e('wireEnd(result().Objects[4])'),[12,0,0]);
 t.e("bindings[1]='unresolved';draw()");assert.equal(t.els.download.disabled,true);
 const previous=t.getBlob();t.e("$('download').onclick()");assert.equal(t.getBlob(),previous);
 t.e("bindings[1]='2';changeMembers(new Set([1,2]));$('rz').value=0;draw()");near(t.e('wireEnd(result().Objects[4])'),[12,5,0]);assert.equal(t.e('connectionReport.internal'),1);
 }
 // Offset sockets, scaled/rotated owner, shared socket precision, and free ends.
 {
 const b=fixture();b.Objects[1]=part('^U_BATTERY_S',[2,0,0]);
 b.Objects[1].Up=[-2,0,0];b.Objects[1].At=[0,0,1];
 const start=[2-.4816,0,1.5516],end=[20,5,3];
 const wire=(a,z)=>{const o=part('^U_POWERLINE',a),v=z.map((x,k)=>x-a[k]),n=Math.hypot(...v);o.At=v.map(x=>x*(n+1)/n);o.Up=[0,1,0];return o};
 b.Objects.push(wire(start,end),wire(start.map((x,k)=>x+(k===0?.00002:0)),[23,2,5]));
 t=await load(b);assert.equal(t.e('junctions.length'),3);
 assert.equal(t.e("junctions.filter(n=>n.owner===1).length"),1);
 t.e("$('selective').checked=true;changeScope();changeMembers(new Set([1]));$('ty').value=5;draw()");
 assert.equal(t.e('connectionReport.unresolved'),0);assert.equal(t.els.download.disabled,false);
 near(t.e('result().Objects[4].Position'),start.map((x,k)=>x+(k===1?5:0)));
 near(t.e('wireEnd(result().Objects[4])'),end);
 near(t.e('result().Objects[4].Position'),t.e('result().Objects[5].Position'));
 t.e("$('rz').value=37;draw()");near(t.e('wireEnd(result().Objects[4])'),end);
 t.e("changeMembers(new Set([2]));draw()");
 assert.deepEqual(json(t.e('result().Objects[4]')),b.Objects[4]);
 }

 // Applying single-file movement commits once, keeps an unresolved record intact,
 // and can be undone and redone independently of the pending preview.
 {
 const b=fixture();
 b.Objects[1].Position=[2,0,0];b.Objects[2].Position=[2,0,0];
 b.Objects.push({...part('^U_POWERLINE',[2,0,0]),At:[11,0,0]});
 t=await load(b);t.e("$('selective').checked=true;changeScope();changeMembers(new Set([1]));$('ty').value=5;draw();$('apply').onclick()");
 assert.equal(t.els.movementWarning.open,true);
 t.els.movementWarning.close();
 assert.deepEqual(json(t.e('baseline')),b);
 t.e("$('apply').onclick();$('moveAnyway').onclick()");
 const moved=json(t.e('result()'));
 assert.deepEqual(moved.Objects[1].Position,[2,5,0]);
 assert.deepEqual(moved.Objects[2],b.Objects[2]);
 assert.deepEqual(moved.Objects[4],b.Objects[4]);
 t.e("$('undo').onclick()");assert.deepEqual(json(t.e('result()')),b);
 t.e("$('redo').onclick()");assert.deepEqual(json(t.e('result()')),moved);
 t.e("changeMembers(new Set());$('tx').value=3;draw();$('apply').onclick()");
 assert.equal(t.els.apply.disabled,true);
 assert.equal(t.els.tx.disabled,true);
 assert.deepEqual(json(t.e('result()')),moved);
 t.e("$('moveWholeBase').onclick();$('apply').onclick()");
 near(t.e('result().Objects[4].Position'),[5,0,0]);
 }

 t=await load(fixture());
 t.e("window.location={protocol:'aligner:'};canvas.setPointerCapture=()=>{};canvas.getBoundingClientRect=()=>({left:0,top:0})");
 for(const expected of ['pan','orbit']){
  t.e('canvas.onpointerdown({button:0,pointerId:1,clientX:50,clientY:50,ctrlKey:true});canvas.onpointermove({clientX:70,clientY:55,ctrlKey:false})');
  assert.equal(t.e('drag.mode'),expected);
  t.e('canvas.onpointerup({clientX:70,clientY:55,ctrlKey:false})');
  assert.equal(t.els.mode.value,expected);
 }

 // Hidden logic devices are recorded by the actual area gesture, not by the
 // camera at commit time. Connections are never ordinary selection members.
 {
 const b=fixture();b.Objects[1].Position=[2,0,0];b.Objects[2].Position=[10,0,0];b.Objects[3].Position=[14,0,0];
 const device=(id,x)=>({...part(id,[x,0,0]),Up:[0,1,0],At:[0,0,1]});
 b.Objects.push(device('^U_SWITCHPROX',3),device('^U_TRANSISTOR1',4),device('^U_SWITCHWALL',12),device('^U_SWITCHBUTTON',13),device('^U_SWITCHPRESS',15),device('^U_TRANSISTOR2',16),device('^BYTEBEATSWITCH',17));
 const start=[3-.3542,.1448,0],end=[10,0,0],v=end.map((x,k)=>x-start[k]),n=Math.hypot(...v);
 b.Objects.push({...part('^U_POWERLINE',start),Up:[0,0,1],At:v.map(x=>x*(n+1)/n)},part('^U_PIPELINE',[3,0,2]),part('^U_PORTALLINE',[4,0,2]));
 const setup=t=>t.e("$('selective').checked=true;changeScope();$('mode').value='select';$('hideLogic').checked=true;camera={yaw:0,pitch:0,zoom:20,pan:[0,0],center:[0,0,0]};canvas.setPointerCapture=()=>{};canvas.getBoundingClientRect=()=>({left:0,top:0})");
 const area=(t,shape,action,x,y,xx,yy)=>t.e(`$('shape').value='${shape}';$('selectionAction').value='${action}';canvas.onpointerdown({button:0,pointerId:1,clientX:${x},clientY:${y}});canvas.onpointerup({clientX:${xx},clientY:${yy}})`);
 const membersOf=t=>json(t.e('[...members].sort((a,b)=>a-b)'));
 const hiddenOf=t=>json(t.e('[...hiddenMembers].sort((a,b)=>a-b)'));
 t=await load(b);setup(t);
 assert.equal(t.e('DATA.before.Objects.slice(4,11).every(o=>!visiblePart(o))'),true);
 assert.equal(t.e('DATA.before.Objects.slice(11).every(visiblePart)'),true);
 t.e("$('hideElectrical').checked=true;draw()");assert.equal(t.e('DATA.before.Objects.slice(11).every(o=>!visiblePart(o))'),true);
 t.e("$('hideLogic').checked=false;draw()");assert.equal(t.e('DATA.before.Objects.slice(4,11).every(visiblePart)'),true);
 t.e("$('hideLogic').checked=true;draw()");
 area(t,'rectangle','replace',480,340,535,360);assert.deepEqual(membersOf(t),[1]);assert.deepEqual(hiddenOf(t),[4,5]);
 area(t,'circle','remove',530,350,538,350);assert.deepEqual(hiddenOf(t),[4]);
 area(t,'circle','add',530,350,538,350);assert.deepEqual(hiddenOf(t),[4,5]);
 t.e("$('top').onclick();$('hideLogic').checked=false;draw();$('ty').value=5;draw()");
 assert.deepEqual(hiddenOf(t),[4,5]);assert.equal(t.e('result().Objects[4].Position[1]'),0);
 assert.equal(t.e('handoffSnapshot()'),null);
 t.e("$('apply').onclick()");assert.equal(t.els.hiddenMovementWarning.open,true);assert.match(t.els.hiddenMovementText.textContent,/2 electrical logic/);
 t.els.hiddenMovementWarning.close();assert.deepEqual(membersOf(t),[1]);assert.deepEqual(hiddenOf(t),[4,5]);assert.deepEqual(json(t.e('baseline')),b);
 t.e("$('apply').onclick();$('includeHidden').onclick()");assert.deepEqual(membersOf(t),[1,4,5]);assert.deepEqual(hiddenOf(t),[]);
 near(t.e('result().Objects[4].Position'),[3,5,0]);near(t.e('result().Objects[5].Position'),[4,5,0]);near(t.e('result().Objects[6].Position'),[12,0,0]);
 near(t.e('result().Objects[11].Position'),[start[0],start[1]+5,0]);near(t.e('wireEnd(result().Objects[11])'),end);
 t.e("$('undo').onclick()");assert.deepEqual(membersOf(t),[1]);assert.deepEqual(hiddenOf(t),[4,5]);assert.deepEqual(json(t.e('result()')),b);
 t.e("$('redo').onclick()");near(t.e('result().Objects[4].Position'),[3,5,0]);assert.deepEqual(hiddenOf(t),[]);
 t.e("$('download').onclick()");assert.ok(t.getBlob());assert.equal(t.els.hiddenMovementWarning.open,false);
 // No keeps a device stationary; direct export also presents the safeguard.
 t=await load(b);setup(t);area(t,'rectangle','replace',480,340,535,360);t.e("$('ty').value=5;draw();$('download').onclick()");assert.equal(t.els.hiddenMovementWarning.open,true);assert.equal(t.getBlob(),undefined);
 t.els.hiddenMovementWarning.close();assert.equal(t.getBlob(),undefined);t.e("$('download').onclick();$('excludeHidden').onclick()");let exported=JSON.parse(await t.getBlob().text());near(exported.Objects[1].Position,[2,5,0]);assert.deepEqual(exported.Objects[4],b.Objects[4]);assert.deepEqual(exported.Objects[11],b.Objects[11]);
 // Rotation and two-file measured alignment each use the same selection review.
 const a=structuredClone(b);a.Objects[1].Position[1]+=5;
 t=await load(b,a);setup(t);area(t,'rectangle','replace',480,340,535,360);t.e("$('apply').onclick();$('includeHidden').onclick()");near(t.e('result().Objects[4].Position'),[3,5,0]);near(t.e('wireEnd(result().Objects[11])'),end);
 t.e("$('undo').onclick()");assert.equal(t.e('applied'),false);assert.deepEqual(hiddenOf(t),[4,5]);t.e("$('redo').onclick()");near(t.e('result().Objects[4].Position'),[3,5,0]);
 // A newly recorded area after measured alignment is reviewed at export as well.
 t=await load(b,a);setup(t);area(t,'rectangle','replace',480,340,495,360);t.e("$('apply').onclick()");area(t,'rectangle','add',505,340,535,360);t.e("$('download').onclick()");assert.equal(t.els.hiddenMovementWarning.open,true);t.e("$('includeHidden').onclick()");exported=JSON.parse(await t.getBlob().text());near(exported.Objects[4].Position,[3,5,0]);
 // An unchanged preview does not prompt; hidden hits still remain for later movement.
 t=await load(b);setup(t);area(t,'rectangle','replace',480,340,535,360);t.e("$('download').onclick()");assert.ok(!t.els.hiddenMovementWarning?.open);assert.deepEqual(hiddenOf(t),[4,5]);
 t=await load(b);setup(t);area(t,'rectangle','replace',480,340,535,360);t.e("$('rz').value=90;draw();$('download').onclick();$('includeHidden').onclick()");exported=JSON.parse(await t.getBlob().text());near(exported.Objects[4].Position,[2,1,0]);
 // Canceling the existing unresolved-connection warning also rolls back a provisional Yes.
 const ambiguous=structuredClone(b);ambiguous.Objects.push(device('^U_SWITCHPROX',3));
 t=await load(ambiguous);setup(t);area(t,'rectangle','replace',480,340,535,360);t.e("$('ty').value=5;draw();$('apply').onclick();$('includeHidden').onclick()");assert.equal(t.els.movementWarning.open,true);t.els.movementWarning.close();assert.deepEqual(membersOf(t),[1]);assert.deepEqual(hiddenOf(t),[4,5,14]);assert.deepEqual(json(t.e('baseline')),ambiguous);
 // Clear, replace and whole-base scope do not retain an unintended area hit.
 t=await load(b);setup(t);area(t,'rectangle','replace',480,340,535,360);t.e("$('clearSelection').onclick()");assert.deepEqual(hiddenOf(t),[]);
 area(t,'rectangle','replace',480,340,535,360);area(t,'rectangle','replace',640,340,655,360);assert.deepEqual(hiddenOf(t),[]);
 area(t,'rectangle','replace',480,340,535,360);t.e("$('selective').checked=false;changeScope();$('ty').value=5;draw();$('apply').onclick()");near(t.e('result().Objects[4].Position'),[3,5,0]);assert.ok(!t.els.hiddenMovementWarning?.open);
 console.log('Hidden logic checks passed: independent filters, area Add/Remove/Replace, camera stability, Yes/No/Cancel, export, undo/redo, rotation, measured alignment, wire sockets, whole base.');
 }

 // Optional G007 export stays outside the repository and is only read.
 if(process.env.NMS_G007){
 const base=JSON.parse(fs.readFileSync(process.env.NMS_G007));t=await load(base);
 for(const [id,count] of [['^U_POWERLINE',112],['^U_PORTALLINE',4],['^U_PIPELINE',19]]){
  const records=t.e('Array.from(wireNodes, ([i,nodes])=>({i,owners:nodes.map(j=>junctions[j].owner)}))')
   .filter(({i})=>base.Objects[i].ObjectID===id);
  assert.equal(records.length,count);
  if(id!=='^U_POWERLINE')assert.ok(records.every(({owners})=>owners.every(i=>i!==null)));
  for(const {i,owners} of records.filter(({owners})=>owners[0]!==null&&owners[1]!==null&&owners[0]!==owners[1])){
   const oldEnd=t.e('wireEnd(DATA.before.Objects['+i+'])');
   t.e("$('selective').checked=true;scope=true;members=new Set(["+owners[0]+"]);$('ty').value=5");
   const start=t.e('result().Objects['+i+'].Position');
   assert.ok(Math.hypot(...start.map((v,k)=>v-base.Objects[i].Position[k]-(k===1?5:0)))<.001);
   const end=t.e('wireEnd(result().Objects['+i+'])');
   assert.ok(Math.hypot(...end.map((v,k)=>v-oldEnd[k]))<.001);
  }
 }
 console.log('G007 endpoint checks passed.');
 }
 console.log('Socket checks passed: rotated/scaled owner, shared socket, fixed free ends, unaffected wire preservation.');
 console.log('Selective checks passed: scope, empty selection, undo, unselected geometry, electrical/teleporter endpoints, crossing rotation, export guard.');
 console.log('Editor regression checks passed: manual mode, detection, 8 movement combinations, optional rotation, metadata, pivot, undo/reset, upload, Z export, repeated alignment.');
})();


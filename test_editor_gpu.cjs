/* Regression harness adapted from No Man's Sky Base Replicator v1.5.0 (6381448).
MIT License

Copyright (c) 2026 ebaleytherogue

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
*/
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const source=fs.readFileSync(path.join(__dirname,'editor_gpu.js'),'utf8');
function mockGL(adapter='Test renderer'){
 let serial=0,bound=null,uploads=[],draws=[],deleted=[],uniforms=[];
 const gl=new Proxy({ARRAY_BUFFER:1,ELEMENT_ARRAY_BUFFER:2,STATIC_DRAW:3,FLOAT:4,TRIANGLES:5,UNSIGNED_SHORT:6,NO_ERROR:0,COMPILE_STATUS:7,LINK_STATUS:8,RENDERER:9,
 createBuffer:()=>++serial,createVertexArray:()=>++serial,createShader:()=>++serial,createProgram:()=>++serial,
 getShaderParameter:()=>true,getProgramParameter:()=>true,getExtension:()=>null,getParameter:()=>adapter,
 getUniformLocation:(_,name)=>name,getError:()=>0,isContextLost:()=>false,bindBuffer:(_,buffer)=>{bound=buffer},
 bufferData:(target,values)=>uploads.push({target,buffer:bound,values:[...values]}),
 drawElementsInstanced:(...args)=>draws.push(args),deleteBuffer:b=>deleted.push(b),uniform1f:(...a)=>uniforms.push(a)
 },{get:(o,k)=>o[k]??(()=>{})});
 return {gl,uploads,draws,deleted,uniforms};
}
module.exports={mockGL};
if(require.main===module){
 const {gl,uploads,draws,deleted,uniforms}=mockGL();
 const canvas={width:0,height:0,getContext:kind=>kind==='webgl2'?gl:null};
 const part=(i,id,p)=>({i,o:{ObjectID:id,Position:p,Up:[0,2,0],At:[0,0,1]},color:[1,.5,0,1]});
 const objects=Array.from({length:1000},(_,i)=>part(i,'^FLOOR',[i*.01,0,0]));
 objects.push(part(1000,'^FLOOR',[1000,0,0]),part(1001,'^MISSING',[0,0,0]),part(1002,'^U_POWERLINE',[0,0,0]));
 const DATA={models:{FLOOR:{vertices:[[0,0,0],[1,0,0],[0,1,0]],indices:Array.from({length:300},(_,i)=>i%3)}}};
 const camera={yaw:0,pitch:0,zoom:2,pan:[0,0],center:[0,0,0]};
 const layers=[{id:'original',objects,key:'same'}];
 const sub=(a,b)=>a.map((v,i)=>v-b[i]);
 const project=p=>[100+(p[0]-camera.center[0])*camera.zoom+camera.pan[0],100-(p[1]-camera.center[1])*camera.zoom+camera.pan[1],p[2]];
 const context=vm.createContext({canvas,DATA,camera,layers,project,partType:o=>o.ObjectID.slice(1),isWiring:o=>o.ObjectID==='^U_POWERLINE',frame:o=>o.At[0]===1?[[0,0,-1],[0,1,0],[1,0,0]]:[[1,0,0],[0,1,0],[0,0,1]],sub});
 vm.runInContext(source+'\nconst gpu=new EditorGPU(canvas,DATA);',context);
 const run=(ratio=1)=>vm.runInContext(`gpu.render(layers,camera,1000,200,200,${ratio},project)`,context);
 const first=run();assert.equal(first.geometries,1);assert.equal(first.shaped.get('original').size,1001);assert.equal(first.instances,1000);assert.equal(first.triangles,100000);assert.equal(first.calls,1);assert.equal(draws[0][4],1000);
 assert.equal(uploads.filter(u=>u.target===gl.ELEMENT_ARRAY_BUFFER).length,1);
 assert.deepEqual(uploads.find(u=>u.values.length===16000).values.slice(0,16),[2,0,0,0,2,0,0,0,2,0,0,0,1,.5,0,1]);
 const before=uploads.length;camera.pan=[2,5];camera.yaw=.5;run(.65);assert.equal(uploads.length,before);assert.equal(canvas.width,130);
 const proposed=part(0,'^FLOOR',[5,0,0]);proposed.o.At=[1,0,0];proposed.color=[0,0,1,1];layers.push({id:'proposed',objects:[proposed],key:'first'});
 const pair=run();assert.equal(pair.shaped.get('proposed').size,1);assert.equal(pair.shaped.get('original').size,1001);
 assert.deepEqual(uploads.at(-1).values.slice(0,9),[0,0,-2,0,2,0,2,0,0]);assert.deepEqual(uploads.at(-1).values.slice(12),[0,0,1,1]);
 assert.ok(uniforms.some(([name,v])=>name==='ghost'&&v===1));
 const two=uploads.length;layers[1]={id:'proposed',objects:[part(0,'^FLOOR',[8,0,0])],key:'edit'};run();assert.equal(uploads.length,two+1);assert.equal(deleted.length,1);
 layers.pop();run();assert.equal(uploads.filter(u=>u.target===gl.ELEMENT_ARRAY_BUFFER).length,1);
 console.log('GPU engine: 100,000 triangles, culling, scale/rotation, independent layers, shared geometry, camera cache and disposal passed.');
}

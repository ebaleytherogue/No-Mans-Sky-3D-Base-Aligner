/* Adapted from No Man's Sky Base Replicator v1.5.0 preview_gpu.js (6381448).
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
/* Offline WebGL 2 renderer. One indexed geometry per part type, spatially grouped instances. */
class EditorGPU {
  constructor(canvas, data) {
    this.canvas=canvas; this.data=data; this.meshes=new Map(); this.layers=new Map(); this.radii=new Map();
    const gl=this.gl=canvas.getContext('webgl2',{alpha:true,antialias:false,depth:true,premultipliedAlpha:true,powerPreference:'high-performance'});
    if(!gl) throw Error('WebGL 2 unavailable');
    const ext=gl.getExtension('WEBGL_debug_renderer_info');
    this.renderer=ext?gl.getParameter(ext.UNMASKED_RENDERER_WEBGL):gl.getParameter(gl.RENDERER);
    this.software=/swiftshader|llvmpipe|softpipe|software|basic render|warp raster/i.test(this.renderer);
    const vs=`#version 300 es
      precision highp float;
      layout(location=0) in vec3 vertex;
      layout(location=1) in vec3 right;
      layout(location=2) in vec3 up;
      layout(location=3) in vec3 forward;
      layout(location=4) in vec3 position;
      layout(location=5) in vec4 tint;
      uniform vec3 offset, viewRight, viewUp, viewDepth;
      uniform vec2 scale, pan;
      uniform float depthScale, bias;
      out vec3 viewPosition;
      flat out vec4 color;
      void main(){
        vec3 p=offset+position+mat3(right,up,forward)*vertex;
        viewPosition=vec3(dot(viewRight,p),dot(viewUp,p),dot(viewDepth,p));
        gl_Position=vec4(viewPosition.xy*scale+pan,-viewPosition.z*depthScale+bias,1.0);
        color=tint;
      }`;
    const fs=`#version 300 es
      precision highp float;
      in vec3 viewPosition;
      flat in vec4 color;
      uniform float ghost;
      out vec4 outputColor;
      void main(){
        vec3 n=cross(dFdx(viewPosition),dFdy(viewPosition));
        float facing=abs(n.z)/max(length(n),1e-20);
        // A screen-door ghost keeps Proposed visible through Original without translucent depth sorting.
        if(ghost>0.5 && mod(floor(gl_FragCoord.x)+floor(gl_FragCoord.y),2.)<1.) discard;
        outputColor=vec4(color.rgb*(.60+.40*facing),1.);
      }`;
    const shader=(type,source)=>{const s=gl.createShader(type);gl.shaderSource(s,source);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS)){const log=gl.getShaderInfoLog(s);gl.deleteShader(s);throw Error(log||'Shader compilation failed')}return s};
    const v=shader(gl.VERTEX_SHADER,vs),f=shader(gl.FRAGMENT_SHADER,fs),p=this.program=gl.createProgram();
    gl.attachShader(p,v);gl.attachShader(p,f);gl.linkProgram(p);gl.deleteShader(v);gl.deleteShader(f);
    if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(p)||'Shader linking failed');
    this.uniforms=Object.fromEntries(['offset','viewRight','viewUp','viewDepth','scale','pan','depthScale','bias','ghost'].map(k=>[k,gl.getUniformLocation(p,k)]));
    gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LEQUAL); gl.clearColor(0,0,0,0);
  }
  dispose() {
    const gl=this.gl;
    for(const layer of this.layers.values())for(const b of layer.batches){gl.deleteVertexArray(b.vao);gl.deleteBuffer(b.buffer)}
    for(const g of this.meshes.values()){gl.deleteBuffer(g.v);gl.deleteBuffer(g.i)}
    gl.deleteProgram(this.program);
  }
  geometry(id) {
    if(this.meshes.has(id))return this.meshes.get(id);
    const gl=this.gl,mesh=this.data.models[id],v=gl.createBuffer(),i=gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER,v);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(mesh.vertices.flat()),gl.STATIC_DRAW);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,i);gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,new Uint16Array(mesh.indices),gl.STATIC_DRAW);
    const geometry={v,i,count:mesh.indices.length};this.meshes.set(id,geometry);return geometry;
  }
  rebuild(layer, span) {
    const {id,objects,key}=layer, previous=this.layers.get(id);
    if(previous?.objects===objects && previous.key===key)return previous;
    const gl=this.gl;
    if(previous)for(const b of previous.batches){gl.deleteVertexArray(b.vao);gl.deleteBuffer(b.buffer)}
    const state={objects,key,batches:[],shaped:new Set()};
    this.layers.set(id,state);
    // Spatial buckets keep culling useful even when the same model occurs throughout a large base.
    const groups=new Map(),cell=Math.max(1,span/8),origin=objects[0]?.o.Position||[0,0,0];
    for(const {o,i,color} of objects){
      const id=partType(o);if(isWiring(o)||!Object.hasOwn(this.data.models,id)||!o.Up||!o.At)continue;
      let basis;try{basis=frame(o)}catch{continue}
      if(!this.radii.has(id))this.radii.set(id,Math.max(...this.data.models[id].vertices.map(v=>Math.hypot(...v))));
      const scale=Math.hypot(...o.Up),radius=this.radii.get(id)*scale;
      if(!Number.isFinite(radius)||!basis.flat().every(Number.isFinite)||!o.Position.every(Number.isFinite))continue;
      const bucket=id+'|'+o.Position.map((v,k)=>Math.floor((v-origin[k])/cell)).join(',');
      if(!groups.has(bucket))groups.set(bucket,{id,origin:o.Position,values:[],radius:0,count:0});
      const g=groups.get(bucket),offset=sub(o.Position,g.origin);
      g.values.push(...basis.flatMap(v=>v.map(x=>x*scale)),...offset,...color);
      g.radius=Math.max(g.radius,Math.hypot(...offset)+radius);g.count++;state.shaped.add(i);
    }
    for(const g of groups.values()){
      const geometry=this.geometry(g.id),vao=gl.createVertexArray(),buffer=gl.createBuffer();
      gl.bindVertexArray(vao);gl.bindBuffer(gl.ARRAY_BUFFER,geometry.v);gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,3,gl.FLOAT,false,0,0);
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,geometry.i);gl.bindBuffer(gl.ARRAY_BUFFER,buffer);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(g.values),gl.STATIC_DRAW);
      for(let a=1;a<=5;a++){gl.enableVertexAttribArray(a);gl.vertexAttribPointer(a,a===5?4:3,gl.FLOAT,false,64,(a-1)*12);gl.vertexAttribDivisor(a,1)}
      gl.bindVertexArray(null);state.batches.push({vao,buffer,origin:g.origin,radius:g.radius,count:g.count,indexCount:geometry.count});
    }
    const error=gl.getError();if(error!==gl.NO_ERROR)throw Error('WebGL buffer allocation failed ('+error+')');
    return state;
  }
  render(layers,cam,span,w,h,ratio,project) {
    const gl=this.gl;if(gl.isContextLost())throw Error('WebGL context lost');
    const active=layers.map(layer=>({id:layer.id,...this.rebuild(layer,span)}));
    const batches=active.flatMap(l=>l.batches);
    const width=Math.max(1,Math.round(w*ratio)),height=Math.max(1,Math.round(h*ratio));
    if(this.canvas.width!==width||this.canvas.height!==height){this.canvas.width=width;this.canvas.height=height}
    gl.viewport(0,0,width,height);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.useProgram(this.program);
    const c=Math.cos(cam.yaw),s=Math.sin(cam.yaw),cp=Math.cos(cam.pitch),sp=Math.sin(cam.pitch);
    const u=this.uniforms;gl.uniform3f(u.viewRight,c,0,-s);gl.uniform3f(u.viewUp,-s*sp,cp,-c*sp);gl.uniform3f(u.viewDepth,s*cp,sp,c*cp);
    gl.uniform2f(u.scale,2*cam.zoom/w,2*cam.zoom/h);gl.uniform2f(u.pan,2*cam.pan[0]/w,-2*cam.pan[1]/h);
    // The bounds-based span contains the complete scene even when centered on an individual part.
    let depth=1;for(const b of batches)depth=Math.max(depth,Math.hypot(...sub(b.origin,cam.center))+b.radius);
    gl.uniform1f(u.depthScale,.999/depth);
    let calls=0,triangles=0,instances=0;
    for(const layer of active){
      gl.uniform1f(u.ghost,layer.id==='original'&&active.length>1?1:0);
      gl.uniform1f(u.bias,layer.id==='proposed'?-0.000001:0);
      for(const b of layer.batches){
      const p=project(b.origin),r=b.radius*cam.zoom;
      if(p[0]+r<0||p[0]-r>w||p[1]+r<0||p[1]-r>h)continue;
      gl.uniform3fv(u.offset,sub(b.origin,cam.center));gl.bindVertexArray(b.vao);gl.drawElementsInstanced(gl.TRIANGLES,b.indexCount,gl.UNSIGNED_SHORT,0,b.count);
      calls++;triangles+=b.indexCount/3*b.count;instances+=b.count;
      }
    }
    gl.bindVertexArray(null);
    return {calls,triangles,instances,shaped:new Map(active.map(l=>[l.id,l.shaped])),geometries:this.meshes.size};
  }
}

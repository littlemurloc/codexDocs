async function createOrbitViewer(canvas, scene) {
  const gl=canvas.getContext('webgl2',{alpha:false,antialias:true});
  if(!gl)throw Error('WebGL 2 unavailable');
  const compressed=Uint8Array.from(atob(scene.binary),c=>c.charCodeAt(0));
  const stream=new Blob([compressed]).stream().pipeThrough(new DecompressionStream('gzip'));
  const bytes=await new Response(stream).arrayBuffer();
  const floats=([p,n])=>new Float32Array(bytes,p,n);
  const uints=([p,n])=>new Uint32Array(bytes,p,n);
  const vs=`#version 300 es
    layout(location=0) in vec3 position;
    layout(location=1) in vec3 normal;
    layout(location=2) in vec2 texcoord;
    uniform vec3 eye, rightAxis, upAxis, forwardAxis;
    uniform float aspect;
    out vec2 uv; out vec3 N; out vec3 V;
    void main(){
      vec3 rel=position-eye;float depth=dot(rel,forwardAxis);
      gl_Position=vec4(dot(rel,rightAxis)*3.95/aspect,dot(rel,upAxis)*3.95,
                       depth*1.0004-0.0040008,depth);
      uv=texcoord;N=normal;V=-rel;
    }`;
  const fs=`#version 300 es
    precision highp float;
    in vec2 uv; in vec3 N; in vec3 V;
    uniform sampler2D baseTex;uniform vec3 color;uniform bool textured;
    uniform float rough;
    out vec4 outColor;
    void main(){
      vec3 n=normalize(N),v=normalize(V);
      if(dot(n,v)<0.)n=-n;
      vec3 l=normalize(vec3(-.55,-.78,.78));
      float key=max(dot(n,l),0.);
      float fill=max(dot(n,normalize(vec3(.7,-.5,.25))),0.);
      float rim=max(dot(n,normalize(vec3(.35,.7,.75))),0.);
      vec3 albedo=textured?pow(texture(baseTex,uv).rgb,vec3(2.2)):color;
      vec3 lit=albedo*(vec3(.36,.37,.39)+key*vec3(.76,.71,.66)+fill*.35+rim*.39);
      lit+=.035*pow(max(dot(n,normalize(l+v)),0.),mix(65.,8.,rough));
      outColor=vec4(pow(clamp(lit,0.,1.),vec3(1./2.2)),1.);
    }`;
  const program=gl.createProgram();
  for(const [type,src] of [[gl.VERTEX_SHADER,vs],[gl.FRAGMENT_SHADER,fs]]){
    const shader=gl.createShader(type);gl.shaderSource(shader,src);gl.compileShader(shader);
    if(!gl.getShaderParameter(shader,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(shader));
    gl.attachShader(program,shader);
  }
  gl.linkProgram(program);
  if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program));
  gl.useProgram(program);
  const u=Object.fromEntries(['eye','rightAxis','upAxis','forwardAxis','aspect','color','textured','rough'].map(k=>[k,gl.getUniformLocation(program,k)]));
  const textures={};
  function makeTexture(image){
    const tex=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,tex);
    if(image){
      gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,true);
      gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,image);
    }else gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,1,1,0,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array([255,255,255,255]));
    gl.generateMipmap(gl.TEXTURE_2D);return tex;
  }
  const white=makeTexture(null);
  await Promise.all(Object.entries(scene.textures).map(async ([name,src])=>{
    const img=new Image();img.src=src;await img.decode();textures[name]=makeTexture(img);
  }));
  const meshes=scene.objects.map(o=>{
    const ids=uints(o.vid),basis=floats(o.pos),normals=floats(o.normal);
    const vao=gl.createVertexArray();gl.bindVertexArray(vao);
    const expanded=new Float32Array(ids.length*3);
    function expand(pos){
      for(let i=0;i<ids.length;i++){const j=ids[i]*3,k=i*3;expanded[k]=pos[j];expanded[k+1]=pos[j+1];expanded[k+2]=pos[j+2];}
    }
    function attribute(location,width,data){
      const buf=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,buf);
      gl.bufferData(gl.ARRAY_BUFFER,data,o.keys.length?gl.DYNAMIC_DRAW:gl.STATIC_DRAW);
      gl.enableVertexAttribArray(location);gl.vertexAttribPointer(location,width,gl.FLOAT,false,0,0);return buf;
    }
    expand(basis);
    const pb=attribute(0,3,expanded),nb=attribute(1,3,normals);
    attribute(2,2,floats(o.uv));
    const parts=o.parts.map(([name,r])=>{
      const eb=gl.createBuffer();gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,eb);
      gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,uints(r),gl.STATIC_DRAW);
      return {material:scene.materials[name],eb,count:r[1]};
    });
    const keys=o.keys.map(k=>({...k,vi:uints(k.vi),ni:uints(k.ni),dp:floats(k.dp),dn:floats(k.dn)}));
    const pos=basis.slice(),ns=normals.slice();
    let last=[];
    function addDelta(dst,indices,delta,w){
      for(let i=0;i<indices.length;i++){let j=indices[i]*3,k=i*3;dst[j]+=delta[k]*w;dst[j+1]+=delta[k+1]*w;dst[j+2]+=delta[k+2]*w;}
    }
    function pose(weights){
      if(!keys.length||weights.length===last.length&&weights.every((w,i)=>w===last[i]))return;
      pos.set(basis);ns.set(normals);
      keys.forEach((k,i)=>{const w=weights[i]||0;if(w){addDelta(pos,k.vi,k.dp,w);addDelta(ns,k.ni,k.dn,w);}});
      expand(pos);
      gl.bindBuffer(gl.ARRAY_BUFFER,pb);gl.bufferSubData(gl.ARRAY_BUFFER,0,expanded);
      gl.bindBuffer(gl.ARRAY_BUFFER,nb);gl.bufferSubData(gl.ARRAY_BUFFER,0,ns);last=weights.slice();
    }
    return {name:o.name,keys,vao,parts,pose,visible:true};
  });
  const down=new Set();
  let yaw=0,pitch=0,distance=.365,target=[0,.005,.783],enabled=false;
  let drag=null,raf=0,previous=0,currentKey='';
  function reset(){yaw=0;pitch=0;distance=.365;target=[0,.005,.783];invalidate();}
  function axes(){
    const sy=Math.sin(yaw),cy=Math.cos(yaw),sp=Math.sin(pitch),cp=Math.cos(pitch);
    return {r:[cy,sy,0],f:[-sy*cp,cy*cp,-sp],up:[-sy*sp,cy*sp,cp]};
  }
  function invalidate(){if(enabled&&!raf)raf=requestAnimationFrame(draw);}
  function draw(now){
    raf=0;if(!enabled)return;
    const {r,f,up}=axes();
    const dt=previous?Math.min((now-previous)/1000,.06):.016;previous=now;
    const step=distance*dt*(down.has('ShiftLeft')||down.has('ShiftRight')?2.4:.85);
    const lateral=Number(down.has('KeyD'))-Number(down.has('KeyA'));
    const forward=Number(down.has('KeyW'))-Number(down.has('KeyS'));
    const rise=Number(down.has('KeyE'))-Number(down.has('KeyQ'));
    for(let i=0;i<3;i++)target[i]+=step*(r[i]*lateral+f[i]*forward+(i===2?rise:0));
    const eye=target.map((x,i)=>x-distance*f[i]);
    const dpr=Math.min(devicePixelRatio,2);
    const w=Math.max(1,Math.round(canvas.clientWidth*dpr)),h=Math.max(1,Math.round(canvas.clientHeight*dpr));
    if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;}
    gl.viewport(0,0,w,h);gl.clearColor(.17,.215,.245,1);gl.enable(gl.DEPTH_TEST);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
    gl.uniform3fv(u.eye,eye);gl.uniform3fv(u.rightAxis,r);gl.uniform3fv(u.upAxis,up);gl.uniform3fv(u.forwardAxis,f);gl.uniform1f(u.aspect,w/h);
    for(const m of meshes){
      if(!m.visible)continue;gl.bindVertexArray(m.vao);
      for(const p of m.parts){
        const mat=p.material;gl.uniform3fv(u.color,mat.color);gl.uniform1f(u.rough,mat.rough);gl.uniform1i(u.textured,Boolean(mat.texture));
        gl.bindTexture(gl.TEXTURE_2D,textures[mat.texture]||white);gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,p.eb);
        gl.drawElements(gl.TRIANGLES,p.count,gl.UNSIGNED_INT,0);
      }
    }
    if(down.size)invalidate();
  }
  function setFrame(key){
    if(currentKey===key)return;currentKey=key;
    const [clip,n]=key.split('_'),idx=Number(n);
    const starts={blink:70,jaw:108,smirk:146};
    const sample=scene.timeline[(clip==='pose'?idx:starts[clip]+idx*2)-1];
    for(const m of meshes){
      if(!m.keys.length)continue;
      const [visible,weights]=sample[m.name];
      m.visible=visible;
      if(visible)m.pose(weights);
    }
    invalidate();
  }
  canvas.addEventListener('contextmenu',e=>e.preventDefault());
  canvas.addEventListener('pointerdown',e=>{
    canvas.focus({preventScroll:true});
    if(e.button!==2&&e.pointerType!=='touch')return;
    e.preventDefault();drag={id:e.pointerId,x:e.clientX,y:e.clientY};canvas.setPointerCapture(e.pointerId);
  });
  canvas.addEventListener('pointermove',e=>{
    if(!drag||drag.id!==e.pointerId)return;
    yaw-=(e.clientX-drag.x)*.007;pitch=Math.max(-1.52,Math.min(1.52,pitch+(e.clientY-drag.y)*.007));
    drag.x=e.clientX;drag.y=e.clientY;invalidate();
  });
  function release(){drag=null;}
  canvas.addEventListener('lostpointercapture',release);canvas.addEventListener('pointerup',release);
  canvas.addEventListener('wheel',e=>{e.preventDefault();distance=Math.max(.055,Math.min(3.8,distance*Math.exp(Math.sign(e.deltaY)*.1)));invalidate();},{passive:false});
  function clearKeys(){down.clear();drag=null;previous=0;}
  window.addEventListener('keydown',e=>{
    if(!enabled||e.ctrlKey||e.metaKey||e.altKey||/INPUT|SELECT|TEXTAREA/.test(e.target.tagName))return;
    if(['KeyW','KeyS','KeyA','KeyD','KeyQ','KeyE','ShiftLeft','ShiftRight'].includes(e.code)){
      if(!e.code.startsWith('Shift'))e.preventDefault();down.add(e.code);invalidate();
    }
  });
  window.addEventListener('keyup',e=>down.delete(e.code));window.addEventListener('blur',clearKeys);
  document.addEventListener('visibilitychange',()=>{if(document.hidden)clearKeys();});
  new ResizeObserver(invalidate).observe(canvas);
  return {setFrame,reset,enable(on){enabled=on;clearKeys();if(on)invalidate();}};
}




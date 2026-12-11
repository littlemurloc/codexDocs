const {spawn}=require("node:child_process");
const {mkdtempSync}=require("node:fs");
const os=require("node:os"),path=require("node:path");
const {pathToFileURL}=require("node:url");
const proc=spawn("C:/Program Files/Google/Chrome/Application/chrome.exe",["--headless=new","--remote-debugging-pipe","--use-angle=swiftshader","--enable-unsafe-swiftshader","--disable-extensions","--disable-background-networking","--no-first-run","--user-data-dir="+mkdtempSync(path.join(os.tmpdir(),"waitress-preview-")),"about:blank"],{windowsHide:true,stdio:["ignore","ignore","ignore","pipe","pipe"]});
let id=0,buffer="",pending=new Map();
proc.stdio[4].on("data",b=>{buffer+=b.toString();let i;while((i=buffer.indexOf("\0"))>=0){const msg=JSON.parse(buffer.slice(0,i));buffer=buffer.slice(i+1);if(pending.has(msg.id)){const [res,rej]=pending.get(msg.id);pending.delete(msg.id);msg.error?rej(msg.error):res(msg.result);}}});
function rpc(method,params={},sessionId){return new Promise((res,rej)=>{pending.set(++id,[res,rej]);proc.stdio[3].write(JSON.stringify({id,method,params,sessionId})+"\0");});}
const timeout=setTimeout(()=>{proc.kill();process.exit(2)},90000);
(async()=>{
const {targetId}=await rpc("Target.createTarget",{url:"about:blank"});
const {sessionId}=await rpc("Target.attachToTarget",{targetId,flatten:true});
const cmd=(m,p)=>rpc(m,p,sessionId);
const ev=async expression=>{const r=await cmd("Runtime.evaluate",{expression,awaitPromise:true,returnByValue:true});if(r.exceptionDetails)throw Error(JSON.stringify(r.exceptionDetails));return r.result.value;};
await cmd("Page.navigate",{url:pathToFileURL(path.resolve(__dirname,"../index.html")).href});
for(let i=0;i<50&&!await ev("document.querySelectorAll('nav button').length===15 && typeof selectClip==='function'");i++)await new Promise(r=>setTimeout(r,100));
await cmd("Page.bringToFront");
await cmd("Emulation.setDeviceMetricsOverride",{width:1100,height:860,deviceScaleFactor:1,mobile:false});
await ev("(async()=>{for(let i=0;i<100&&!orbitActive;i++)await new Promise(r=>setTimeout(r,100));if(!orbitActive)throw Error(el('cameraHint').textContent)})()");
const pause=ms=>new Promise(r=>setTimeout(r,ms));
const snap=async name=>{
 await pause(350);
 const shot=await cmd("Page.captureScreenshot",{format:"png"});
 require("node:fs").writeFileSync(path.join(__dirname,name),Buffer.from(shot.data,"base64"));return shot.data;
};
await ev("selectClip(2,false);show(14)");
const front=await snap("web3d_front.png");
const box=await ev("(()=>{const r=el('view3d').getBoundingClientRect();return [Math.floor(r.x+r.width/2),Math.floor(r.y+r.height/2)]})()");
const [x,y]=box;
await cmd("Input.dispatchMouseEvent",{type:"mousePressed",x,y,button:"right",buttons:2,clickCount:1});
await cmd("Input.dispatchMouseEvent",{type:"mouseMoved",x:x+165,y:y+15,buttons:2});
await cmd("Input.dispatchMouseEvent",{type:"mouseReleased",x:x+165,y:y+15,button:"right",buttons:0});
const side=await snap("web3d_side.png");if(side===front)throw Error("no orbit change");
await cmd("Input.dispatchKeyEvent",{type:"keyDown",key:"w",code:"KeyW"});await pause(420);
await cmd("Input.dispatchKeyEvent",{type:"keyUp",key:"w",code:"KeyW"});
const moved=await snap("web3d_move.png");if(moved===side)throw Error("no WASD motion");
await ev("el('resetView').click();selectClip(1,false);show(14)");
await snap("web3d_grin.png");
await ev("selectClip(10,false);show(clips[10].cover)");
await snap("web3d_dizzy.png");
await ev("selectClip(11,false);show(clips[11].cover)");
await snap("web3d_wink.png");
const results=await ev(`(async()=>{
 const results=[];
 for(let i=0;i<clips.length;i++){selectClip(i,true);await new Promise(r=>setTimeout(r,250));if(!frame||!playing)throw Error('play '+i);
 stop();show(Math.min(frame,clips[i].frames.length-2));const f=frame;el('next').click();if(frame!==f+1)throw Error('step '+i);
 show(clips[i].cover);switchView(false);await el('face').decode();if(el('face').naturalWidth!==512)throw Error('reference');
 switchView(true);if(frame!==clips[i].cover)throw Error('sync');results.push(clips[i].name);}
  if(clips.length!==15||clips[0].frames.length!==453)throw Error('playlist');
 for(const c of clips){for(const key of c.frames){if(!pictures[key])throw Error('missing '+key);}}
 selectClip(11,false);show(28);el('loop').checked=false;play();await new Promise(r=>setTimeout(r,310));if(playing||frame!==29)throw Error('clip end');
 el('loop').checked=true;play();await new Promise(r=>setTimeout(r,310));if(!playing||frame>=27)throw Error('loop');stop();
 return results;
})()`);
console.log("Verified local WebGL, camera, playback and reference",results);await rpc("Browser.close");
})().catch(e=>{console.error(e);process.exitCode=1;proc.kill()}).finally(()=>clearTimeout(timeout));





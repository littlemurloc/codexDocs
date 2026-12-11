const {spawn}=require("node:child_process");
const {mkdtempSync}=require("node:fs");
const os=require("node:os"),path=require("node:path");
const {pathToFileURL}=require("node:url");
const proc=spawn("C:/Program Files/Google/Chrome/Application/chrome.exe",["--headless=new","--remote-debugging-pipe","--disable-gpu","--disable-extensions","--disable-background-networking","--no-first-run","--user-data-dir="+mkdtempSync(path.join(os.tmpdir(),"waitress-preview-")),"about:blank"],{windowsHide:true,stdio:["ignore","ignore","ignore","pipe","pipe"]});
let id=0,buffer="",pending=new Map();
proc.stdio[4].on("data",b=>{buffer+=b.toString();let i;while((i=buffer.indexOf("\0"))>=0){const msg=JSON.parse(buffer.slice(0,i));buffer=buffer.slice(i+1);if(pending.has(msg.id)){const [res,rej]=pending.get(msg.id);pending.delete(msg.id);msg.error?rej(msg.error):res(msg.result);}}});
function rpc(method,params={},sessionId){return new Promise((res,rej)=>{pending.set(++id,[res,rej]);proc.stdio[3].write(JSON.stringify({id,method,params,sessionId})+"\0");});}
const timeout=setTimeout(()=>{proc.kill();process.exit(2)},22000);
(async()=>{
const {targetId}=await rpc("Target.createTarget",{url:"about:blank"});
const {sessionId}=await rpc("Target.attachToTarget",{targetId,flatten:true});
const cmd=(m,p)=>rpc(m,p,sessionId);
const ev=async expression=>{const r=await cmd("Runtime.evaluate",{expression,awaitPromise:true,returnByValue:true});if(r.exceptionDetails)throw Error(JSON.stringify(r.exceptionDetails));return r.result.value;};
await cmd("Page.navigate",{url:pathToFileURL(path.resolve(__dirname,"../index.html")).href});
for(let i=0;i<50&&!await ev("document.querySelectorAll('nav button').length===6 && typeof selectClip==='function'");i++)await new Promise(r=>setTimeout(r,100));
const result=await ev(`(async()=>{
 const btns=[...document.querySelectorAll('nav button')];const checks=[];
 for(const [i,b] of btns.entries()){
 b.click();await new Promise(r=>setTimeout(r,140));if(frame===0||!playing)throw Error('play '+i);
 stop();const f=frame;el('next').click();if(frame!==f+1)throw Error('next');
 el('prev').click();if(frame!==f)throw Error('prev');
 el('seek').value=clips[i].cover+1;el('seek').dispatchEvent(new Event('input'));await el('face').decode();if(el('face').naturalWidth!==512)throw Error('image');
 checks.push([el('title').textContent,clips[i].frames.length]);
 }
 el('loop').checked=false;selectClip(2,false);show(35);play();await new Promise(r=>setTimeout(r,230));if(playing||frame!==36)throw Error('end');
 el('loop').checked=true;play();await new Promise(r=>setTimeout(r,160));if(!playing||frame>10)throw Error('loop');stop();
 return checks;
})()`);
console.log(JSON.stringify(result));await rpc("Browser.close");
})().catch(e=>{console.error(e);process.exitCode=1;proc.kill()}).finally(()=>clearTimeout(timeout));


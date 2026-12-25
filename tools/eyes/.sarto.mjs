// eye.mjs <name> place:s[:yaw[:far]] ... [--from=folder] [--size=WxH] [--crop=k] [--q=high] [--webgl] [--js=...] : the game as it is in this worktree, with the actors of a folder in place of the usual ones
import { spawn } from "node:child_process"; import { existsSync, readFileSync, mkdirSync } from "node:fs"; import { chromium } from "playwright-core";
const argv=process.argv.slice(2), opt=Object.fromEntries(argv.filter(a=>a.startsWith("--")).map(a=>{const [k,...v]=a.slice(2).split("=");return [k,v.join("=")||true]})), [name,...specs]=argv.filter(a=>!a.startsWith("--"));
const [W,H]=(opt.size??"1512x945").split("x").map(Number), port=5500+Math.floor(Math.random()*300), url=`http://localhost:${port}/`, out=".lavoro/foto/sarto"; mkdirSync(out,{recursive:true});
const server=spawn("npx",["vite","--port",String(port),"--strictPort","--logLevel","error"],{stdio:["ignore","inherit","inherit"]}); for(let i=0;i<80;i++){try{if((await fetch(url)).ok)break}catch{} await new Promise(r=>setTimeout(r,150))}
const browser=await chromium.launch({channel:"chrome",headless:true,args:["--enable-unsafe-webgpu","--ignore-gpu-blocklist","--enable-gpu-rasterization","--use-angle=metal","--mute-audio","--hide-scrollbars"]});
const stop=async c=>{try{await browser.close()}catch{} server.kill(); process.exit(c)};
const page=await (await browser.newContext({viewport:{width:W,height:H},deviceScaleFactor:+(opt.dpr??2)})).newPage(), bad=new Set();
page.on("console",m=>{if(["error","warning"].includes(m.type()))bad.add(m.text().slice(0,300))}); page.on("pageerror",e=>bad.add("crash "+e.stack?.slice(0,500)));
if(opt.from) await page.route("**/assets/actors/*.glb",r=>{const f=`${opt.from}/${new URL(r.request().url()).pathname.split("/").pop()}`; return existsSync(f)?r.fulfill({body:readFileSync(f),contentType:"model/gltf-binary"}):r.continue()});
if(opt.hide!=="no") await page.addInitScript(()=>addEventListener("DOMContentLoaded",()=>{const s=document.createElement("style");s.textContent="#who,#ways,#keys,#say,#hint,#wait{display:none!important}";document.head.append(s)}));
try{ let here=null;
 for(const spec of specs){ const [p,s="",yaw="",far="",up=""]=spec.split(":"); if(p!==here){const u=new URL(url);u.searchParams.set("at",p);if(opt.q)u.searchParams.set("q",opt.q);if(opt.webgl)u.searchParams.set("webgl","1");await page.goto(u.href,{waitUntil:"domcontentloaded"});await page.waitForFunction(()=>window.roma?.started,null,{timeout:60000});await page.waitForTimeout(500);here=p}
  await page.evaluate(([s,y,f,up])=>{const g=window.roma;g.stand(+s,+y||0,+f||1)},[s,yaw,far,up]); if(opt.js) await page.evaluate(js=>(0,eval)(`(async()=>{const g=window.roma;${js}})()`),opt.js); await page.waitForTimeout(+(opt.wait??900));
  const f=`${out}/${name}-${p}-${s}${yaw?"-y"+yaw:""}.jpg`, k=+(opt.crop??0); const st=await page.evaluate(()=>window.roma.state);
  const clip=k?{x:W/2-H*k*0.36+(+(opt.dx??0)),y:H*(+(opt.top??0.36)),width:H*k*0.72,height:H*k}:undefined; await page.screenshot({path:f,type:"jpeg",quality:92,scale:k?"device":"css",clip}); console.log(f,"calls",st.calls,"tris",st.tris,st.tier); }
}catch(e){bad.add("eye "+e.message)} [...bad].slice(0,8).forEach(b=>console.log("!",b)); await stop(0);

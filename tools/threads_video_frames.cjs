// Read a public Threads post's video without logging in.
// Usage: PW=$(npm root -g)/playwright NODE_EXTRA_CA_CERTS=/root/.ccr/ca-bundle.crt \
//        node tools/threads_video_frames.cjs "<threads url>" <outDir> [secondsPerFrame=2]
// 1) Opens the post logged out (no cookies) in headless Chromium and waits for the main post's <video>.
// 2) Takes the first video's source URL (video.currentSrc, else the first .mp4 request) and downloads it.
// 3) ffmpeg takes one frame every N seconds and tiles them 4x2 into gridNN.jpg.
// Prints CAPTION / VIDEO / GRID lines and STOP=end | STOP=no_video | STOP=login_wall | STOP=error.
// Never likes, replies, follows, reposts or saves anything.
const {chromium}=require(process.env.PW||'playwright');
const fs=require('fs'),path=require('path'),{execFileSync}=require('child_process');
(async()=>{
  const [url,out,stepArg]=process.argv.slice(2); const step=stepArg||'2';
  if(!url||!out){console.log('usage: url outDir [sec]');process.exit(1)}
  fs.mkdirSync(out,{recursive:true});
  const b=await chromium.launch(); const c=await b.newContext({locale:'zh-TW',viewport:{width:1280,height:1000}});
  const p=await c.newPage(); const mp4=[];
  p.on('request',r=>{const u=r.url(); if(/\.mp4(\?|$)/.test(u)&&!/static\.cdninstagram\.com\/rsrc/.test(u)) mp4.push(u)});
  try{
    await p.goto(url,{waitUntil:'domcontentloaded',timeout:60000});
    await p.waitForSelector('video',{timeout:20000}).catch(()=>{});
    await p.waitForTimeout(3000);
    const info=await p.evaluate(()=>{
      const v=document.querySelector('video');
      const t=document.body.innerText;
      return {src:v?(v.currentSrc||v.src||(v.querySelector('source')||{}).src||''):'',poster:v?v.poster:'',text:t.slice(0,1500),
              wall:/登入以查看|Log in to see|登入或註冊/.test(t)&&!v};
    });
    console.log('CAPTION',info.text.replace(/\n+/g,' | ').slice(0,800));
    let src=(info.src&&!info.src.startsWith('blob:'))?info.src:(mp4[0]||'');
    if(!src){console.log(info.wall?'STOP=login_wall':'STOP=no_video');await b.close();process.exit(2)}
    console.log('VIDEO',src.slice(0,160)+'…');
    const r=await c.request.get(src,{timeout:120000});
    if(!r.ok()){console.log('download HTTP',r.status());console.log('STOP=error');await b.close();process.exit(2)}
    const f=path.join(out,'v.mp4'); fs.writeFileSync(f,await r.body()); await b.close();
    console.log('SAVED',f,fs.statSync(f).size,'bytes');
    for(const g of fs.readdirSync(out)) if(/^grid\d+\.jpg$/.test(g)) fs.unlinkSync(path.join(out,g));
    execFileSync('ffmpeg',['-loglevel','error','-i',f,'-vf',`fps=1/${step},scale=360:-1,tile=4x2`,'-q:v','4',path.join(out,'grid%02d.jpg')]);
    for(const g of fs.readdirSync(out).sort()) if(/^grid\d+\.jpg$/.test(g)) console.log('GRID',path.join(out,g));
    console.log('STOP=end');
  }catch(e){console.log('ERR',e.message);console.log('STOP=error');await b.close().catch(()=>{});process.exit(2)}
})();

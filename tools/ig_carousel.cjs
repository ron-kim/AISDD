// Walk an Instagram carousel post slide by slide, logged out, by clicking the "Next" arrow,
// and save each slide's full-size image as <outDir>/slideNN.jpg.
// Usage: PW=$(npm root -g)/playwright NODE_EXTRA_CA_CERTS=/root/.ccr/ca-bundle.crt \
//        node ig_carousel.cjs "<instagram post url>" <outDir> [maxSlides=20]
// Read-only: never logs in, likes, comments, follows or saves. No user-agent spoofing.
// Prints one line per slide, then CAPTION, then STOP=<reason>:
//   STOP=end            no Next arrow left (normal end of carousel)
//   STOP=login_wall@N   a login dialog/redirect appeared after slide N; do not guess the rest
//   STOP=max            reached maxSlides
//   STOP=rate_limited   Instagram kept answering 429; wait a few minutes and run again
const fs=require('fs'),path=require('path');const {chromium}=require(process.env.PW||'playwright');
function chrome(){if(process.env.CHROME_PATH)return process.env.CHROME_PATH;const d='/opt/pw-browsers';try{for(const x of fs.readdirSync(d).filter(n=>/^chromium-\d+$/.test(n)).sort().reverse()){const f=path.join(d,x,'chrome-linux','chrome');if(fs.existsSync(f))return f;}}catch(e){}return undefined;}
const [url,outDir='ig_carousel',maxArg]=process.argv.slice(2);const MAX=+maxArg||20;
if(!url){console.error('usage: node ig_carousel.cjs <url> <outDir> [max]');process.exit(2);}
const clean=url.split(/[?#]/)[0];
(async()=>{
  fs.mkdirSync(outDir,{recursive:true});
  const e=chrome();
  const b=await chromium.launch({...(e?{executablePath:e}:{}),...(process.env.HTTPS_PROXY?{proxy:{server:process.env.HTTPS_PROXY}}:{})});
  const ctx=await b.newContext({viewport:{width:1280,height:1000}});const p=await ctx.newPage();
  // Instagram answers HTTP 429 (shows as ERR_HTTP_RESPONSE_CODE_FAILURE) after many requests
  // from this IP. Back off and retry up to 3 times; if still limited, report and stop.
  let ok=false;for(const w of [0,30000,90000]){if(w){console.log('RATE_LIMITED, waiting '+w/1000+'s');await p.waitForTimeout(w);}
    try{const r=await p.goto(clean,{waitUntil:'domcontentloaded',timeout:60000});if(r&&r.status()===429)continue;ok=true;break}catch(err){}}
  if(!ok){console.log('STOP=rate_limited');await b.close();return;}
  await p.waitForTimeout(6000);
  const wall=async()=>/accounts\/login/.test(p.url())||await p.locator('input[name="username"]:visible').count()>0;
  // Current slide = the large image whose left edge is furthest left but still on screen.
  const current=()=>p.evaluate(()=>{const v=[...document.querySelectorAll('article img, main img')]
    .filter(im=>im.naturalWidth>=600).map(im=>({src:im.currentSrc||im.src,w:im.naturalWidth,h:im.naturalHeight,alt:im.alt||'',r:im.getBoundingClientRect()}))
    .filter(x=>x.r.width>200&&x.r.x>=-5&&x.r.x<900).sort((a,b)=>a.r.x-b.r.x);return v[0]?{src:v[0].src,w:v[0].w,h:v[0].h,alt:v[0].alt}:null});
  let stop='max',seen=new Set();
  for(let i=1;i<=MAX;i++){
    await p.waitForTimeout(2500);
    if(await wall()){stop='login_wall@'+(i-1);break;}
    const c=await current();
    if(!c){stop='no_image@'+i;break;}
    const key=c.src.split('?')[0];
    if(seen.has(key)){stop='repeat@'+i;break;}seen.add(key);
    const f=path.join(outDir,'slide'+String(i).padStart(2,'0')+'.jpg');
    const r=await ctx.request.get(c.src);fs.writeFileSync(f,await r.body());
    console.log(`slide ${i}\t${c.w}x${c.h}\t${f}\t${c.alt.slice(0,120)}`);
    const nx=p.locator('button[aria-label="Next"], button[aria-label="次へ"], button[aria-label="下一步"], button[aria-label="繼續"], button[aria-label="다음"]').first();
    if(!(await nx.count())){stop='end';break;}
    let clicked=false;
    for(let t=0;t<2&&!clicked;t++){
      try{await nx.click({timeout:5000});clicked=true;}
      catch(err){ // an overlay (cookie banner / "sign up" popup) may cover the arrow: close it, then retry once
        await p.keyboard.press('Escape').catch(()=>{});
        for(const nm of ['Close','閉じる','關閉','닫기','Decline optional cookies','Allow all cookies']){const x=p.getByRole('button',{name:nm});if(await x.count())await x.first().click({timeout:2000}).catch(()=>{});}
        await p.waitForTimeout(1500);}
    }
    if(!clicked){await p.screenshot({path:path.join(outDir,'stuck.png')});stop=(await wall())?'login_wall@'+i:'click_fail@'+i+' (see stuck.png)';break;}
  }
  const cap=await p.evaluate(()=>{const h=document.querySelector('article h1, main h1');return h?h.innerText:''});
  console.log('CAPTION\t'+cap.replace(/\n+/g,' / '));
  console.log('STOP='+stop);
  await b.close();
})();

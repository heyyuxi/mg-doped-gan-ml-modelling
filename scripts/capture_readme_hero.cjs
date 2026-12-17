// Requires an existing Playwright installation and Chrome. Optional PLAYWRIGHT_MODULE points to the module.
// Run with a scratch directory; encode the 48 frames at 12 fps using ffmpeg libwebp_anim (lossless, loop 0).
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const fs = require('node:fs');
const path = require('node:path');
const http = require('node:http');
const root = path.resolve(__dirname, '..');
if (!process.argv[2]) throw new Error('Usage: node scripts/capture_readme_hero.cjs <scratch-output-directory>');
const out = path.resolve(process.argv[2]);
const frames = path.join(out, 'hero-frames');
fs.mkdirSync(frames,{recursive:true});
const mime={'.html':'text/html; charset=utf-8','.css':'text/css','.js':'text/javascript','.json':'application/json','.svg':'image/svg+xml','.png':'image/png','.jpg':'image/jpeg','.webp':'image/webp','.woff2':'font/woff2'};
const server=http.createServer((req,res)=>{
  const name=decodeURIComponent(new URL(req.url,'http://localhost').pathname).replace(/^\/+/,'');
  const file=path.resolve(root,name);
  if(!file.startsWith(root+path.sep)||! /^(research|examples\/showcase_visuals)\//.test(name)){res.writeHead(404).end();return;}
  fs.readFile(file,(err,data)=>{if(err){res.writeHead(404).end();return;}res.setHeader('Content-Type',mime[path.extname(file)]||'application/octet-stream');res.end(data);});
});
(async()=>{
  let browser;
  try{
    await new Promise(r=>server.listen(0,'127.0.0.1',r));
    browser=await chromium.launch({channel:'chrome',headless:true});
    const page=await browser.newPage({viewport:{width:1200,height:760},deviceScaleFactor:1,reducedMotion:'no-preference'});
    const errors=[];page.on('pageerror',e=>errors.push(e.message));
    await page.goto('http://127.0.0.1:'+server.address().port+'/research/index.html');
    const hero=page.locator('.observatory'), canvas=page.locator('#crystal');
    await canvas.waitFor({state:'visible'});
    await page.evaluate(()=>document.fonts.ready);
    await page.waitForTimeout(400);
    const box=await canvas.boundingBox(), crop=await hero.boundingBox();
    console.log(JSON.stringify({box,crop,composition:await page.locator('#composition').textContent()}));
    if(!box||!crop)throw new Error('Hero unavailable');
    const clip={x:Math.round(crop.x),y:Math.round(crop.y),width:Math.round(crop.width),height:Math.round(crop.height)};
    await page.mouse.move(10,10);
    await page.screenshot({path:path.join(out,'initial.png'),clip});
    const cx=box.x+box.width*.5,cy=box.y+box.height*.5;
    for(let i=0;i<48;i++){
      const t=i/47;
      if(t<.12||t>.91) await page.mouse.move(10,10);
      else {
        const u=(t-.12)/.79;
        await page.mouse.move(cx+box.width*.19*Math.sin(u*2*Math.PI),cy+box.height*.13*Math.sin(u*Math.PI*2+.6));
      }
      await page.waitForTimeout(35);
      await page.screenshot({path:path.join(frames,'frame-'+String(i).padStart(3,'0')+'.png'),clip});
    }
    fs.copyFileSync(path.join(frames,'frame-024.png'),path.join(out,'gan-hero-poster.png'));
    if(errors.length)throw new Error(errors.join('\n'));
    console.log('Captured 48 actual browser frames; page errors: 0');
  }finally{if(browser)await browser.close();server.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
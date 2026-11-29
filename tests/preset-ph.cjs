/* 해원고 역학과 에너지 빌드업(학습지 2264-3736, 168문항): 자동 등록 · 잠금 · 쪽 단위 채점 · 다시 출력 · 소단원별 재출제 · 문항 표시(수식 · 그림) */
const assert=require('node:assert/strict');const {chromium,browserOptions}=require('./runtime.cjs');
(async()=>{const browser=await chromium.launch(browserOptions());try{
 const page=await browser.newPage({viewport:{width:1280,height:900}});const errors=[];page.on('pageerror',e=>errors.push(e.message));page.on('dialog',d=>d.accept());
 const bad=[];page.on('response',r=>{if(r.status()>=400&&/fig\/phhw|presets\/ph|ph\/phw/.test(r.url()))bad.push(r.url())});
 await page.addInitScript(()=>{localStorage.setItem('omr_subj_v1','ph');localStorage.setItem('omr_sess_v1',JSON.stringify({access_token:'test',user:{id:'test',email:'Teacher@Example.com'}}));
  window.__posts=[];const f=window.fetch.bind(window);
  window.fetch=(u,o)=>{const url=String(typeof u==='string'?u:u.url);if(!url.includes('supabase.co'))return f(u,o);
   if(o&&o.method==='POST'&&url.includes('/rest/v1/worksheets')){window.__posts.push(JSON.parse(o.body));return Promise.resolve(new Response('',{status:201}))}
   return Promise.resolve(new Response('[]',{headers:{'Content-Type':'application/json'}}))}});
 await page.goto(process.env.BASE+'/index.html?app=1');await page.waitForFunction(()=>typeof presetSeed==='function'&&Object.keys(BIDX).length&&teacher());
 const r=await page.evaluate(async()=>{
  const out={};const P=PRESETS.find(x=>x.key==='ph-haewon-buildup');out.hasPreset=!!P;
  const d=await presetData(P.key);out.n=d.codes.length;out.pages=d.pages.length;out.pdf=d.pdf;out.ids=d.id;
  out.pagesFlat=d.pages.flat().join()===d.codes.join();
  const rp=await fetch(d.pdf);out.pdfOk=rp.ok&&(await rp.arrayBuffer()).byteLength>100000;
  P.owner=await sha256hex('teacher@example.com');await presetSeed();
  const w=WSH.find(x=>x.id===P.id);out.seeded=!!w;out.locked=w&&w.locked;out.subject=w&&w.cover.subject;out.posted=__posts.filter(x=>x.wid===P.id).length;
  await ensureCodes(d.codes);
  out.allLoaded=d.codes.every(c=>byCode[c]);out.subj=[...new Set(d.codes.map(c=>subjOf(c)))];
  out.mc=d.codes.filter(c=>byCode[c].set==='bank').length;out.essay=d.codes.filter(c=>byCode[c].set==='essay').length;
  out.mcAns=d.codes.filter(c=>byCode[c].set==='bank').every(c=>/^[1-5](,[1-5])*$/.test(String(byCode[c].ans)));
  out.mcFive=d.codes.filter(c=>byCode[c].set==='bank').every(c=>(byCode[c].q.match(/<div><b>[①-⑤]<\/b>/g)||[]).length===5);
  out.noEmptyAns=d.codes.every(c=>String(byCode[c].ans||'').trim());
  out.noHtmlErr=d.codes.every(c=>!/undefined|NaN/.test(byCode[c].q+byCode[c].exp));
  out.imgs=[...new Set(d.codes.flatMap(c=>[...(byCode[c].q+byCode[c].exp).matchAll(/fig\/phhw\/([\w.\-]+)/g)].map(m=>m[1])))];
  out.subs=[...new Set(d.codes.map(c=>byCode[c].hwsub))];
  const menu=wsOpts2(w);out.menuDel=/wsDel\(/.test(menu);out.menuPick=/wsReprintPick\(/.test(menu);
  wsReprintPick(P.id);out.pick=[...document.querySelectorAll('#cfgBox .pkc b')].map(b=>b.textContent);closeCfg();
  STU.push({id:'s9',name:'예시'});CUR_S='s9';
  return out});
 console.log({...r,imgs:r.imgs.length});
 assert.equal(r.hasPreset,true);assert.equal(r.n,168);assert.equal(r.pages,60);assert.equal(r.ids,'22643736');assert.equal(r.pagesFlat,true,'쪽 ↔ 문항 순서가 문항 목록과 같다');assert.equal(r.pdfOk,true,'PDF 내려받기');
 assert.equal(r.seeded,true);assert.equal(r.locked,1);assert.equal(r.subject,'역학과 에너지');assert.equal(r.posted,1);
 assert.equal(r.allLoaded,true);assert.deepEqual(r.subj,['ph']);assert.equal(r.mc+r.essay,168);assert.equal(r.mcAns,true);assert.equal(r.mcFive,true);assert.equal(r.noEmptyAns,true);assert.equal(r.noHtmlErr,true);
 assert.equal(r.menuDel,false);assert.equal(r.menuPick,true);assert.deepEqual(r.pick,['빌드업 PDF','앱 인쇄 양식']);
 assert.deepEqual(r.subs,['Ⅱ-3','Ⅱ-4','Ⅱ-5','Ⅲ-1','Ⅲ-2','Ⅲ-3','Ⅲ-4','Ⅲ-5']);
 // 쪽 단위 채점
 const d=await page.evaluate(async()=>{const d=await presetData('ph-haewon-buildup');return {p3:d.pages[2],p4:d.pages[3]}});
 await page.evaluate(()=>openByNumber('2264-3736'));await page.waitForSelector('#bpw .bpw-i.on');
 assert.equal(await page.locator('#bpw .bpw-i').count(),60);
 await page.evaluate(()=>{document.getElementById('bpw').scrollTop=2*44});await page.waitForFunction(()=>BP.n===3);
 await page.click('.bpgo-b');await page.waitForFunction(()=>cur&&cur.ws&&cur.ws.pg===3);
 assert.deepEqual(await page.evaluate(()=>cur.qs.map(q=>q.code)),d.p3);
 // 문항이 실제로 그려진다: 수식(MathML) · 그림이 깨지지 않는다
 await page.waitForTimeout(600);
 const shown=await page.evaluate(()=>({txt:document.body.innerText.length,imgOk:[...document.querySelectorAll('img[src*="phhw"]')].every(i=>i.complete&&i.naturalWidth>0)}));
 assert.ok(shown.txt>200);assert.equal(shown.imgOk,true);
 await page.evaluate(()=>{cur.qs.forEach((q,i)=>cur.ans[i]=String(q.ans||'1'))});await page.evaluate(()=>finish(true));await page.waitForFunction(()=>cur&&cur.done);
 const rec=await page.evaluate(()=>{const h=hist[hist.length-1];return {set:h.set,sub:h.sub,rng:h.rng,n:h.items.length,right:h.items.filter(x=>x.r).length}});
 assert.equal(rec.set,'ws');assert.equal(rec.sub,'22643736');assert.equal(rec.rng,'p3');assert.equal(rec.n,d.p3.length);
 await page.getByRole('button',{name:'다음 쪽(4쪽) 채점'}).click();await page.waitForFunction(()=>cur&&cur.ws&&cur.ws.pg===4&&!cur.done);
 assert.deepEqual(await page.evaluate(()=>cur.qs.map(q=>q.code)),d.p4);
 // 소단원별 재출제: 같은 소단원 · 유형 · 난이도의 다른 문항으로 1:1 교체
 const g=await page.evaluate(async()=>{await leaveGradeNow&&leaveGradeNow();const w=WSH.find(x=>x.id==='22643736');await presetRegen(w.id);const chips=document.querySelectorAll('#cfgBox .prs .chp').length;
  PRSEL=new Set(['Ⅱ-A']);let opened=null;await presetRegenGo(w.id);const nw=WSH[WSH.length-1];
  const from=w.codes.filter(c=>byCode[c].sub==='Ⅱ-A');const to=nw.codes;
  return {chips,n:to.length,expect:from.length,mcFrom:from.filter(c=>byCode[c].set==='bank').length,allSub:to.every(c=>byCode[c].sub==='Ⅱ-A'),notOrig:to.filter(c=>byCode[c].hw!=='o').length,uniq:new Set(to).size===to.length,setSame:to.every((c,i)=>byCode[c].set===byCode[from[i]].set)}});
 console.log(g);
 assert.equal(g.chips,5);assert.equal(g.n,g.expect);assert.equal(g.allSub,true);assert.ok(g.notOrig>=g.mcFrom,'5지선다 원본은 모두 다른 문항으로 교체(서술형은 변형 문항이 없어 원본 그대로)');assert.equal(g.uniq,true);assert.equal(g.setSame,true);
 assert.deepEqual(bad,[],'404 없음');assert.deepEqual(errors,[]);
 console.log('PASS 해원고 역학과 에너지 빌드업: 등록·잠금·PDF·쪽 채점·재출제');
}finally{await browser.close()}})().catch(e=>{console.error(e);process.exitCode=1});

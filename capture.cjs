const {chromium}=require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const {spawn}=require('child_process');
(async()=>{
 const server=spawn(process.env.PYTHON_EXE||'python',['finance_kb.py','serve','--port','8766'],{windowsHide:true});
 await new Promise((resolve,reject)=>{server.stdout.on('data',resolve);server.on('error',reject);server.on('exit',code=>reject(Error('server exit '+code)))});
 try {
 const b=await chromium.launch({channel:'msedge',headless:true});
 try {
 const p=await b.newPage({viewport:{width:1360,height:1100},deviceScaleFactor:1});
 await p.goto('http://127.0.0.1:8766');
 await p.waitForFunction(()=>document.querySelectorAll('#source option').length===13);
 const errors=[];p.on('pageerror',e=>errors.push(String(e)));
 for(const [metric,name,expected] of [['营业收入','跨公司第8题_收入排名.png','891.75'],['归属于上市公司股东的净利润','跨公司第9题_归母净利润排名.png','318.53']]){
 await p.locator('#q').fill(`比较知识库全部公司2024年${metric}，逐家公司列出金额、证据页，并从高到低排名。`);
 await p.locator('#source').selectOption('');
 await p.locator('#submit').click();await p.waitForFunction(v=>document.querySelector('#answerText').textContent.includes(v),expected);
 if(await p.locator('#results article').count()!==11)throw Error('缺少公司证据');
 await p.screenshot({path:name,fullPage:true});
 if(metric==='营业收入')await p.screenshot({path:'问答页面截图.png',fullPage:true});
 }
 await p.locator('#q').fill('2024年营业收入是多少？');await p.locator('#source').selectOption('2024A');
 await p.locator('#submit').click();await p.waitForFunction(()=>!document.querySelector('#submit').disabled);
 await p.locator('#results > details').evaluate(e=>e.open=true);
 await p.locator('#results > details').scrollIntoViewIfNeeded();
 await p.locator('#results > details').screenshot({path:'混合检索记录.png'});
 // 额外检查窄屏无横向溢出。
 await p.setViewportSize({width:390,height:844});
 console.log('mobile overflow',await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth));
 if(errors.length)throw Error(errors.join('\n'));
 console.log('Both comparison screenshots and browser checks passed');
 } finally {await b.close()}
 } finally {server.kill()}
})();

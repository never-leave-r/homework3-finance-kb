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
 await p.waitForFunction(()=>document.querySelectorAll('#source option').length===11);
 await p.locator('#q').fill('2024年末国内经销商数量是多少？');
 await p.locator('#source').selectOption('2024A');
 await p.locator('#submit').click();await p.waitForSelector('article');
 if(!(await p.locator('#answerText').innerText()).includes('2,143'))throw Error('答案未出现');
 await p.screenshot({path:'问答页面截图.png',fullPage:true});
 // 额外检查窄屏无横向溢出。
 await p.setViewportSize({width:390,height:844});
 console.log('mobile overflow',await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth));
 } finally {await b.close()}
 } finally {server.kill()}
})();

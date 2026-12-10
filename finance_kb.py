"""公开财报下载、保留版式的抽取、BM25 检索和有来源的原文摘录问答。"""
from pathlib import Path
import json, re, math, hashlib, argparse, urllib.request, collections
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

ROOT = Path(__file__).resolve().parent
def read(name):
    return json.loads((ROOT/name).read_text(encoding='utf-8'))
def write(name, obj):
    (ROOT/name).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')
def download():
    from pypdf import PdfReader
    (ROOT/'raw').mkdir(exist_ok=True)
    manifest=[]
    for s in read('sources.json'):
        path=ROOT/'raw'/f"{s['id']}.pdf"
        if not path.exists():
            with urllib.request.urlopen(s['url'], timeout=90) as r:
                body=r.read()
            if not body.startswith(b'%PDF'): raise ValueError('不是 PDF：'+s['url'])
            path.write_bytes(body)
        pdf=PdfReader(path)
        first=pdf.pages[0].extract_text() or ''
        if '600519' not in first: raise ValueError('公司代码校验失败')
        compact=re.sub(r'\s','',first)
        if s['title'] not in compact: raise ValueError('标题校验失败：'+s['id'])
        manifest.append(dict(s, company='贵州茅台', pages=len(pdf.pages),sha256=hashlib.sha256(path.read_bytes()).hexdigest(), downloaded='2026-12-10'))
        print(s['id'],len(pdf.pages),'pages',flush=True)
    write('manifest.json',manifest)

def build():
    from pypdf import PdfReader
    chunks=[]; pages=[]; tables=[]
    for s in read('manifest.json'):
        pdf=PdfReader(ROOT/'raw'/f"{s['id']}.pdf")
        section='封面与提示'
        for pn,p in enumerate(pdf.pages,1):
            text=p.extract_text(extraction_mode='layout') or ''
            lines=[]
            for line in text.splitlines():
                line=line.strip()
                if not line or re.fullmatch(r'\d+\s*/\s*\d+',line): continue
                if re.match(r'^第[一二三四五六七八九十]+节\s*\S',line) and len(line)<65: section=re.sub(r'\s+',' ',line)
                # 布局模式中两个以上空格表示列间距；保留空白单元格的坐标能力有限。
                cells=re.split(r'\s{2,}',line)
                if len(cells)>1:
                    tables.append(dict(source=s['id'],page=pn,cells=cells))
                    line=' | '.join(cells)
                lines.append(line)
            body='\n'.join(lines)
            pages.append(dict(source=s['id'],page=pn,section=section,text=body))
            # 页内按行切块：最多约 900 字，重叠 2 行；不跨页，长表的列头可能丢失。
            group=[]; size=0
            for line in lines:
                if size+len(line)>900 and group:
                    chunks.append(dict(id=len(chunks),source=s['id'],title=s['title'],company='贵州茅台',page=pn,section=section,text='\n'.join(group),url=s['url']+f'#page={pn}'))
                    group=group[-2:];size=sum(map(len,group))
                group.append(line);size+=len(line)
            if group:
                chunks.append(dict(id=len(chunks),source=s['id'],title=s['title'],company='贵州茅台',page=pn,section=section,text='\n'.join(group),url=s['url']+f'#page={pn}'))
        print('extracted',s['id'],flush=True)
    write('pages.json',pages);write('table_rows.json',tables);write('chunks.json',chunks)
    print('chunks',len(chunks),'pages',len(pages),'layout rows',len(tables))

def tokens(text):
    # 中文单字+双字，英文/数字词；没有外部词典依赖。
    text=text.lower(); parts=re.findall(r'[\u4e00-\u9fff]+|[a-z0-9.]+',text)
    out=[]
    for p in parts:
        if re.match(r'[\u4e00-\u9fff]',p): out.extend(list(p));out.extend(p[i:i+2] for i in range(len(p)-1))
        else: out.append(p)
    return out

class BM25:
    def __init__(self):
        self.chunks=read('chunks.json');self.docs=[collections.Counter(tokens(c['text'])) for c in self.chunks]
        self.lens=[sum(d.values()) for d in self.docs];self.avg=sum(self.lens)/len(self.lens)
        self.df=collections.Counter(t for d in self.docs for t in d)
    def ask(self,q,source='',k=5):
        qt=set(tokens(q)); n=len(self.docs); scores=[]
        for i,d in enumerate(self.docs):
            c=self.chunks[i]
            if source and c['source']!=source:continue
            score=0
            for t in qt:
                f=d.get(t,0)
                if f: score+=math.log(1+(n-self.df[t]+.5)/(self.df[t]+.5))*f*2.5/(f+1.5*(.25+.75*self.lens[i]/self.avg))
            if score: scores.append((score,i))
        scores.sort(reverse=True)
        hits=[dict(self.chunks[i],score=round(score,3)) for score,i in scores[:k]]
        # 原文摘录式回答：不调用语言模型、不自动计算，不把相关性当事实。
        if not hits:return dict(question=q,answer='没有检索到证据，请修改问题或报告筛选。',hits=[])
        lines=hits[0]['text'].splitlines()
        ranked=sorted(range(len(lines)), key=lambda i:len(set(tokens(lines[i]))&qt),reverse=True)[:3]
        chosen=set()
        for i in ranked: chosen.update(range(max(0,i-1),min(len(lines),i+2)))
        excerpt='\n'.join(lines[i] for i in sorted(chosen))
        return dict(question=q,answer='原文摘录（需核对表头、单位和期间）：\n'+excerpt,hits=hits)

def serve(port):
    import os
    os.chdir(ROOT);index=BM25()
    class Handler(SimpleHTTPRequestHandler):
        def do_GET(self):
            u=urlparse(self.path)
            if u.path=='/api/ask':
                p=parse_qs(u.query); result=index.ask(p.get('q',[''])[0],p.get('source',[''])[0])
                data=json.dumps(result,ensure_ascii=False).encode('utf-8')
                self.send_response(200);self.send_header('Content-Type','application/json; charset=utf-8');self.end_headers();self.wfile.write(data)
            else: super().do_GET()
    print(f'打开 http://127.0.0.1:{port}',flush=True)
    ThreadingHTTPServer(('127.0.0.1',port),Handler).serve_forever()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=['download','build','serve']);p.add_argument('--port',type=int,default=8765);a=p.parse_args()
    if a.command=='download':download()
    elif a.command=='build':build()
    else:serve(a.port)

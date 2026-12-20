"""公开财报下载、保留版式的抽取、BM25 检索和有来源的原文摘录问答。"""
from pathlib import Path
import json, re, math, hashlib, argparse, urllib.request, collections
from datetime import datetime
from decimal import Decimal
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
        first=''.join(p.extract_text() or '' for p in pdf.pages[:10])
        if s.get('code','600519') not in first: raise ValueError('公司代码校验失败')
        compact=re.sub(r'\s','',first)
        if s['title'] not in compact: raise ValueError('标题校验失败：'+s['id'])
        manifest.append(dict(s, company=s.get('company','贵州茅台'), pages=len(pdf.pages),sha256=hashlib.sha256(path.read_bytes()).hexdigest(), downloaded=datetime.now().astimezone().isoformat()))
        print(s['id'],len(pdf.pages),'pages',flush=True)
    write('manifest.json',manifest)

def build(incremental=False):
    from pypdf import PdfReader
    chunks=read('chunks.json') if incremental else []
    pages=read('pages.json') if incremental else []
    tables=read('table_rows.json') if incremental else []
    existing={p['source'] for p in pages}
    for s in read('manifest.json'):
        if s['id'] in existing: continue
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
                    chunks.append(dict(id=len(chunks),source=s['id'],title=s['title'],company=s['company'],page=pn,section=section,text='\n'.join(group),url=s['url']+f'#page={pn}'))
                    group=group[-2:];size=sum(map(len,group))
                group.append(line);size+=len(line)
            if group:
                chunks.append(dict(id=len(chunks),source=s['id'],title=s['title'],company=s['company'],page=pn,section=section,text='\n'.join(group),url=s['url']+f'#page={pn}'))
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
    def retrieve(self,q,source='',k=5):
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
        return hits
    def ask(self,q,source='',k=5):
        companies=[c for c in ['贵州茅台','五粮液','泸州老窖'] if c in q]
        if len(companies)>=2 and any(t in q for t in ['比较','排名','排序']):
            return self.compare(q,companies,source)
        qt=set(tokens(q)); hits=self.retrieve(q,source,k)
        # 原文摘录式回答：不调用语言模型、不自动计算，不把相关性当事实。
        if not hits:return dict(question=q,answer='没有检索到证据，请修改问题或报告筛选。',hits=[])
        lines=hits[0]['text'].splitlines()
        ranked=sorted(range(len(lines)), key=lambda i:len(set(tokens(lines[i]))&qt),reverse=True)[:3]
        chosen=set()
        for i in ranked: chosen.update(range(max(0,i-1),min(len(lines),i+2)))
        excerpt='\n'.join(lines[i] for i in sorted(chosen))
        return dict(question=q,answer='原文摘录（需核对表头、单位和期间）：\n'+excerpt,hits=hits)

    def compare(self,q,companies,source=''):
        """限定已支持的2024年年报主要会计数据表；数值从抽取原文动态解析，不读取测试答案。"""
        metric='归属于上市公司股东的净利润' if any(t in q for t in ['净利润','归母']) else '营业收入'
        years=set(re.findall(r'20\d{2}',q))
        if years!={'2024'} or any(t in q for t in ['半年','季度']):return dict(question=q,answer='比较功能目前仅支持明确指定2024年全年年报口径。',hits=[],comparisons=[])
        if not any(t in q for t in ['营业收入','归母','归属于上市公司股东的净利润']):return dict(question=q,answer='比较功能目前支持营业收入、归属于上市公司股东的净利润，请明确指标。',hits=[],comparisons=[])
        manifests=read('manifest.json'); pages=read('pages.json');rows=[];hits=[]
        for company in companies:
            reports=[s for s in manifests if s['company']==company and s.get('year')==2024 and s.get('period')=='annual' and (not source or source==s['id'])]
            row=dict(company=company,metric=metric,status='证据不足',value_yuan=None)
            for s in reports:
                # 主要指标表必须同时具有本年度、比较年度、两项指标和元单位。
                candidates=[p for p in pages if p['source']==s['id'] and '2024' in p['text'] and '2023' in p['text'] and '营业收入' in p['text'] and '归属于上市公司股东' in p['text'] and '元' in p['text']]
                for p in candidates:
                    text=p['text'];lines=text.splitlines();match=None
                    # 跨行指标名：数字常在第一行、名称后半在下一行；列粘连时按千分位金额边界取首列。
                    for i,line in enumerate(lines):
                        head=re.sub(r'[\s|]','',line.split('|')[0])
                        relevant=head.startswith('营业收入') if metric=='营业收入' else head.startswith('归属于上市公司股东')
                        if not relevant:continue
                        label=re.sub(r'[\d,.%|\s]','',line)
                        if i+1<len(lines) and not re.search(r'\d',lines[i+1]):label+=re.sub(r'[\s|]','',lines[i+1])
                        label=re.sub(r'[（(]元[）)]','',label)
                        if metric=='归属于上市公司股东的净利润' and not label.startswith(metric):continue
                        if '扣除' in label:continue
                        match=re.search(r'\d{1,3}(?:,\d{3})+\.\d{2}',line)
                        if match:break
                    if not match:continue
                    # 必须位于主要会计数据/财务指标章节，排除附注和季度表。
                    if not any(t in text for t in ['主要会计数据','主要财务指标']):continue
                    value=Decimal(match.group(0).replace(',',''))
                    evidence=dict(id=f"comparison-{s['id']}-{p['page']}",source=s['id'],company=company,title=s['title'],page=p['page'],section=p['section'],text=text,url=s['url']+f"#page={p['page']}",score=None)
                    hits.append(evidence)
                    row.update(status='已提取，待核对',value_yuan=str(value),value_yi=str((value/Decimal('100000000')).quantize(Decimal('.01'))),source=s['id'],page=p['page'],url=evidence['url'],evidence_text=text,unit='人民币元',scope='2024年度、合并口径',report=s['title'])
                    break
                if row['value_yuan'] is not None:break
            rows.append(row)
        complete=all(r['value_yuan'] is not None for r in rows)
        if complete:
            rows.sort(key=lambda r:Decimal(r['value_yuan']),reverse=True)
            for i,r in enumerate(rows,1):r['rank']=i
        answer=f'2024年度{len(companies)}家公司{metric}比较（合并口径；人民币；从大到小）：\n'
        answer+='\n'.join(f"{r.get('rank','未排名')}. {r['company']}：{r['value_yuan']}元（{r.get('value_yi','?')}亿元）；《{r.get('report','未找到报告')}》PDF第{r.get('page','?')}页。" if r['value_yuan'] else r['company']+'：证据不足。' for r in rows)
        answer+='\n判断：'+(' > '.join(r['company'] for r in rows) if complete else '有公司缺少同口径证据，不给完整排名。')
        return dict(question=q,answer=answer,hits=hits,comparisons=rows,complete=complete,method='限定口径的财务表规则抽取与Decimal排序；不调用大模型；不读取参考答案')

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
    p=argparse.ArgumentParser();p.add_argument('command',choices=['download','build','serve']);p.add_argument('--port',type=int,default=8765);p.add_argument('--incremental',action='store_true');a=p.parse_args()
    if a.command=='download':download()
    elif a.command=='build':build(a.incremental)
    else:serve(a.port)

import re
from decimal import Decimal
from finance_kb import read,write
def clean(s):return re.sub(r'\s','',s or '')
def run():
 manifests={s['id']:s for s in read('manifest.json')};pages={(p['source'],p['page']):p for p in read('pages.json')}
 records=[];chunks=[c for c in read('chunks.json') if c.get('kind')!='structured_table'];used=set()
 for t in read('tables.json'):
  s=manifests[t['source']]
  if s['period']!='annual':continue
  p=pages[t['source'],t['page']]
  if not any(x in p['text'] for x in ['主要会计数据','主要财务指标']):continue
  headers=[r for r in t['rows'] if any('2024' in clean(v) for v in r) and any('2023' in clean(v) for v in r)]
  if not headers:continue
  header=headers[0];col=next(i for i,x in enumerate(header) if '2024' in clean(x))
  for ri,row in enumerate(t['rows']):
   label=''.join(clean(v) for v in row[:col]);metric=None
   for extra in t['rows'][ri+1:ri+4]:
    if col<len(extra) and clean(extra[col]):break
    label+=''.join(clean(v) for v in extra[:col])
   if label in ['营业收入','营业收入（元）','营业收入(元)']:metric='营业收入'
   if label in ['归属于上市公司股东的净利润','归属于上市公司股东的净利润（元）','归属于上市公司股东的净利润(元)']:metric='归属于上市公司股东的净利润'
   if metric is None or col>=len(row):continue
   raw=clean(row[col]).replace(',','')
   if not re.fullmatch(r'-?\d+\.\d{2}',raw):continue
   key=(s['company'],metric)
   if key in used:continue
   used.add(key)
   records.append(dict(company=s['company'],source=s['id'],metric=metric,value_yuan=str(Decimal(raw)),unit='人民币元',scope='2024年度、合并口径',page=t['page'],table_id=t['table_id'],raw_cell=row[col],column_index=col,header=header,bbox=t['bbox'],url=t['url']))
  if any(r['table_id']==t['table_id'] for r in records):
   text=f"{s['company']} 2024年年度报告 主要会计数据 单位：人民币元\n"+'\n'.join(' | '.join((v or '').replace('\n','') for v in row) for row in t['rows'])
   chunks.append(dict(id=0,source=s['id'],company=s['company'],title=s['title'],page=t['page'],section=p['section'],text=text,url=t['url'],kind='structured_table',table_id=t['table_id']))
 for i,c in enumerate(chunks):c['id']=i
 write('financial_table_cells.json',records);write('chunks.json',chunks)
 print('financial cells',len(records));print([(r['company'],r['metric'],r['value_yuan'],r['page']) for r in records])
 missing=[(s['company'],m) for s in manifests.values() if s['period']=='annual' for m in ['营业收入','归属于上市公司股东的净利润'] if (s['company'],m) not in used]
 if missing:raise ValueError('关键表格待核对:'+str(missing))
if __name__=='__main__':run()

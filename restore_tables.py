"""在有财务数值行的页上按PDF线框恢复单元格；保留bbox、原始行列及未检测到线框的页。
为比较题单独提取主要会计数据表，禁止无单位/无表头直接取首个数字。
"""
import pdfplumber,re
from finance_kb import read,write,ROOT
from concurrent.futures import ThreadPoolExecutor
def one(s):
 pages=[p for p in read('pages.json') if p['source']==s['id']]
 selected={p['page'] for p in pages if len(re.findall(r'\d{1,3}(?:,\d{3})+\.\d{2}',p['text']))>=3}
 tables=[];audit=[]
 with pdfplumber.open(ROOT/'raw'/(s['id']+'.pdf')) as pdf:
  for pn in sorted(selected):
   p=pdf.pages[pn-1]
   detected=p.find_tables(table_settings={'vertical_strategy':'lines','horizontal_strategy':'lines','snap_tolerance':4})
   for i,t in enumerate(detected):
    cells=t.extract(x_tolerance=2,y_tolerance=3)
    if len(cells)<2 or max(map(len,cells))<2:continue
    tables.append(dict(source=s['id'],company=s['company'],page=pn,section=next(x['section'] for x in pages if x['page']==pn),bbox=list(t.bbox),table_id=f"{s['id']}-p{pn}-t{i}",rows=cells,url=s['url']+f'#page={pn}',method='pdfplumber ruled cells'))
   audit.append(dict(source=s['id'],page=pn,detected_tables=len(detected),status='line_tables' if detected else 'no_ruled_table: retain layout text; manual review needed'))
   p.close()
 print('tables',s['company'],len(tables),flush=True)
 return tables,audit
if __name__=='__main__':
 results=list(ThreadPoolExecutor(max_workers=3).map(one,read('manifest.json')))
 write('tables.json',[t for ts,_ in results for t in ts]);write('table_extraction_audit.json',[a for _,aa in results for a in aa])
 print('tables saved',flush=True)

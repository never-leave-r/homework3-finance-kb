"""独立参考提取：pypdf普通阅读顺序；不读取pdfplumber单元格结果。输出待视觉复核清单。"""
from pypdf import PdfReader
from finance_kb import read,write,ROOT
import re
def run():
 refs=[]
 for s in read('manifest.json'):
  if s['period']!='annual':continue
  reader=PdfReader(ROOT/'raw'/(s['id']+'.pdf'));found={}
  for pn,p in enumerate(reader.pages[:20],1):
   text=p.extract_text() or ''
   if '主要会计数据' not in text:continue
   t=re.sub(r'\s','',text)
   for metric in ['营业收入','归属于上市公司股东的净利润']:
    m=re.search(re.escape(metric)+r'(?:[（(]元[）)])?(-?[\d,]+\.\d{2})',t)
    if m and metric not in found:found[metric]=dict(company=s['company'],source=s['id'],page=pn,metric=metric,value_yuan=m.group(1).replace(',',''),unit='人民币元',scope='2024年度、合并口径')
  refs.extend(found.values())
  print(s['company'],[(r['metric'],r['value_yuan'],r['page']) for r in found.values()])
 write('independent_references.json',refs)
 assert len(refs)==22,len(refs)
if __name__=='__main__':run()

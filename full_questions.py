from finance_kb import read,write
from decimal import Decimal
qs=read('questions.json');refs=read('independent_references.json')
for n,metric in [(8,'营业收入'),(9,'归属于上市公司股东的净利润')]:
 rr=[r for r in refs if r['metric']==metric];rr.sort(key=lambda r:Decimal(r['value_yuan']),reverse=True)
 qs[n-1]=dict(id=n,q=f'比较知识库全部公司2024年{metric}，逐家公司列出金额、证据页，并从高到低排名。',source='',gold_pages=[],needles=[],type='跨公司全景比较/排名',metric=metric,reference='2024全年合并口径，人民币元。按独立参考值比较全部11家公司。',company_references=rr,expected_order=[r['company'] for r in rr])
write('questions.json',qs)

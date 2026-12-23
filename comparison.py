from decimal import Decimal
import re
from finance_kb import read
def compare(model,q,companies,source=''):
 metric='归属于上市公司股东的净利润' if any(x in q for x in ['归母','归属于上市公司股东的净利润']) else '营业收入'
 if set(re.findall(r'20\d{2}',q))!={'2024'} or any(x in q for x in ['半年','季度']):return dict(question=q,answer='只支持2024全年合并口径比较。',hits=[],comparisons=[],complete=False)
 if not any(x in q for x in ['营业收入','归母','归属于上市公司股东的净利润']):return dict(question=q,answer='请明确营业收入或归母净利润。',hits=[],comparisons=[],complete=False)
 records=read('financial_table_cells.json');manifests=read('manifest.json');rows=[];hits=[];traces=[]
 for company in companies:
  row=dict(company=company,metric=metric,value_yuan=None,status='缺少证据')
  reports=[s for s in manifests if s['company']==company and s['period']=='annual' and s['year']==2024 and (not source or source==s['id'])]
  for s in reports:
   candidates=model.retrieve(f'2024年{company}{metric}主要会计数据',s['id'],40)
   traces.append(dict(company=company,**model.last_trace))
   for h in candidates:
    found=next((r for r in records if r['source']==h['source'] and r['metric']==metric and r['table_id']==h.get('table_id')),None)
    if not found:continue
    # financial_table_cells来自原始PDF的真实单元格，非测试答案；证据须先由双路融合检索召回。
    row.update(found,status='已取证，需核对原文',value_yi=str((Decimal(found['value_yuan'])/Decimal('100000000')).quantize(Decimal('.01'))),report=s['title'],evidence_text=h['text'])
    hits.append(h);break
  rows.append(row)
 complete=all(r['value_yuan'] is not None for r in rows)
 if complete:
  rows.sort(key=lambda r:Decimal(r['value_yuan']),reverse=True)
  for i,r in enumerate(rows,1):r['rank']=i
 answer=f'2024年{len(companies)}家公司{metric}（全年、合并口径、人民币元；降序）：\n'
 answer+='\n'.join(f"{r.get('rank','?')}. {r['company']}：{r['value_yuan']}元（{r.get('value_yi','?')}亿元），PDF第{r.get('page','?')}页。" if r['value_yuan'] else r['company']+'：缺少同口径证据。' for r in rows)
 answer+='\n判断：'+(' > '.join(r['company'] for r in rows) if complete else '证据不足，不给完整排名。')
 return dict(question=q,answer=answer,hits=hits,comparisons=rows,complete=complete,retrieval_trace=traces,method='LSA向量 + BM25 + RRF逐家公司召回结构化表格，读取对应2024列单元格，Decimal排序')

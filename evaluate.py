"""记录运行结果；页码召回与参考字符串只作辅助，最终分析另行人工复核。"""
import csv
from decimal import Decimal
from finance_kb import BM25, read, write, ROOT
def run():
    model=BM25();results=[]
    for q in read('questions.json'):
        r=model.ask(q['q'],q['source']); hs=r['hits']; target=q.get('gold_source',q['source'])
        hit=any(h['source']==target and h['page'] in q['gold_pages'] for h in hs) if q['gold_pages'] else None
        answer_complete=all(x in r['answer'] for x in q['needles']) if q['needles'] else None
        checks=[]
        for ref in q.get('company_references',[]):
            actual=next((c for c in r.get('comparisons',[]) if c['company']==ref['company']),{})
            passed=bool(actual.get('value_yuan')) and Decimal(actual['value_yuan'])==Decimal(ref['value_yuan']) and actual.get('page')==ref['page'] and actual.get('source')==ref['source'] and actual.get('unit')==ref['unit'] and actual.get('scope')==ref['scope']
            checks.append(dict(reference=ref,actual=actual,judgment='正确' if passed else '失败',reason='金额、来源、证据页、年度合并口径及单位一致' if passed else '有字段缺失或与参考证据不一致'))
        order=[c['company'] for c in r.get('comparisons',[])]
        comparison_passed=bool(checks) and all(c['judgment']=='正确' for c in checks) and order==q.get('expected_order') and r.get('complete') is True
        results.append(dict(q,**{'result':r,'gold_page_in_top5':hit,'all_reference_strings_in_answer':answer_complete,'company_checks':checks,'comparison_passed':comparison_passed if checks else None}))
        print(q['id'],q['q'],'Top5',[(h['source'],h['page']) for h in hs], 'gold',hit, 'strings',answer_complete)
        print(r['answer'][:1800])
    write('evaluation.json',results)
    with (ROOT/'跨公司逐家记录.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['题号','问题','公司','指标','参考金额_元','实际回答_元','实际回答_亿元','年度与口径','单位','报告ID','证据PDF页','原文证据','来源链接','逐家判断','判断理由','完整排名判断'])
        for r in results:
            for check in r['company_checks']:
                ref=check['reference'];a=check['actual']
                w.writerow([r['id'],r['q'],ref['company'],r['metric'],ref['value_yuan'],a.get('value_yuan'),a.get('value_yi'),a.get('scope'),a.get('unit'),a.get('source'),a.get('page'),a.get('evidence_text'),a.get('url'),check['judgment'],check['reason'],'正确' if r['comparison_passed'] else '失败'])
if __name__=='__main__':run()

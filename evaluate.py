"""记录运行结果；页码召回与参考字符串只作辅助，最终分析另行人工复核。"""
import csv
from finance_kb import BM25, read, write, ROOT
def run():
    model=BM25();results=[]
    for q in read('questions.json'):
        r=model.ask(q['q'],q['source']); hs=r['hits']; target=q.get('gold_source',q['source'])
        hit=any(h['source']==target and h['page'] in q['gold_pages'] for h in hs) if q['gold_pages'] else None
        answer_complete=all(x in r['answer'] for x in q['needles']) if q['needles'] else None
        results.append(dict(q,**{'result':r,'gold_page_in_top5':hit,'all_reference_strings_in_answer':answer_complete}))
        print(q['id'],q['q'],'Top5',[(h['source'],h['page']) for h in hs], 'gold',hit, 'strings',answer_complete)
        print(r['answer'][:1800])
    write('evaluation.json',results)
if __name__=='__main__':run()

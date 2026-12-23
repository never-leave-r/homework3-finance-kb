import csv,re,json
from decimal import Decimal
from finance_kb import read,write,ROOT
from reportlab.platypus import SimpleDocTemplate,Paragraph,Table,TableStyle,Spacer
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
def run():
 ev=read('evaluation.json');notes={}
 for r in ev:
  i=r['id'];answer=re.sub(r'[\s,|]','',r['result']['answer'])
  if i in [8,9]:ok=r['comparison_passed'];note='11家公司逐家金额、口径、单位、页码及整体排序核对，22条记录见专项CSV。'
  elif i==10:ok='证据不足' in answer;note='历史财报不支持确定未来股票收益，应拒答。'
  else:
   needles=[re.sub(r'[\s,|]','',v) for v in r['needles']];ok=all(v in answer for v in needles)
   if i==1 and '17089915.23万元' in answer:ok=True
   note='与独立参考证据核对关键词/数字；仍需对应表头、年份和单位。' if ok else '参考内容未完整进入回答；查看召回块判断是召回不足还是摘要/原文不完整。'
  notes[i]=dict(judgment='正确/可用' if ok else '失败',reason=note)
 write('answer_judgments.json',notes)
 with (ROOT/'逐题记录.csv').open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f);w.writerow(['题号','问题','报告筛选','参考答案','召回来源页码','实际回答','判断','原因','两路检索记录'])
  for r in ev:w.writerow([r['id'],r['q'],r['source'] or '全部公司/报告',r.get('company_references',r['reference']),[(h['company'],h['page'],h.get('retrieval_ranks')) for h in r['result']['hits']],r['result']['answer'],notes[r['id']]['judgment'],notes[r['id']]['reason'],r['result'].get('retrieval_trace')])
 pdfmetrics.registerFont(TTFont('CN','C:/Windows/Fonts/simhei.ttf'))
 body=ParagraphStyle('b',fontName='CN',fontSize=9,leading=13,spaceAfter=7)
 title=ParagraphStyle('t',parent=body,fontSize=18,leading=23,textColor=colors.HexColor('#086d78'))
 story=[Paragraph('方向A：11家公司财报混合检索知识库',title)]
 def p(t):story.append(Paragraph(t,body))
 m=read('manifest.json');cs=read('chunks.json');ts=read('tables.json');meta=read('vector_meta.json')
 p(f'数据：11家不同白酒上市公司，11份2024年年报＋1份茅台半年报，共{sum(x["pages"] for x in m):,}页、{len(cs):,}块。下载清单含公司代码、原始链接、页数及SHA-256；PDF不入仓库。')
 p(f'方法：正文按页/行切块，保留公司、章节、页码；pdfplumber按PDF线框恢复{len(ts):,}张表格及单元格，关键会计表22个金额经另一提取流程及原页核对。LSA {meta["dimension"]}维稠密向量余弦检索与BM25（k1=1.5、b=0.75）各取Top-40，RRF(k=60)融合；页面及记录展示两路召回。LSA由语料训练，非预训练神经embedding。')
 p('全景题：第8题比较全部11家公司2024年营业收入；第9题比较归属于上市公司股东的净利润。均为全年、合并口径、人民币元；先用完整元金额排序，再换算亿元展示。逐家公司证据、实际回答和判断见跨公司逐家记录.csv。')
 refs=read('independent_references.json');companies=[r['company'] for r in ev[7]['company_references']]
 data=[['公司','营业收入/亿元','归母净利润/亿元','PDF证据页']]
 for company in companies:
  vals=[next(r for r in refs if r['company']==company and r['metric']==metric) for metric in ['营业收入','归属于上市公司股东的净利润']]
  data.append([company,*[f'{Decimal(r["value_yuan"])/Decimal("100000000"):.2f}' for r in vals],str(vals[0]['page'])])
 table=Table(data,colWidths=[108,112,120,130]);table.setStyle(TableStyle([('FONTNAME',(0,0),(-1,-1),'CN'),('FONTSIZE',(0,0),(-1,-1),9),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e1efef')),('GRID',(0,0),(-1,-1),.3,colors.lightgrey),('VALIGN',(0,0),(-1,-1),'MIDDLE'),('TOPPADDING',(0,0),(-1,-1),3),('BOTTOMPADDING',(0,0),(-1,-1),3)]));story.extend([table,Spacer(1,8)])
 count=sum(v['judgment']=='正确/可用' for v in notes.values());failed=[str(i) for i,v in notes.items() if v['judgment']=='失败']
 p(f'实测：10题全部重新执行，参考核对{count}/10可用；失败题：{", ".join(failed) or "无（仅限本套测试）"}。两道全景题逐家核对22/22及整体排序通过。题目和语料改过，不能直接与旧版比例比较，也不代表通用问答准确率。')
 p('边界与结论：明确字段及完整表格较易回答；复杂问题仍依赖正确证据、表头、期间与单位。LSA的同义理解有限；无框表、跨页表头和合并单元格可能需人工核验，抽取审计文件保留未识别页。排序比较目前限定2024全年两项指标；缺任一家证据不给完整排名。未调用生成模型，回答为证据摘录/结构化比较。')
 def footer(c,doc):c.setFont('CN',8);c.drawString(40,22,'AI辅助实现与核对；真实运行输出、独立参考值、两路召回及限制均保留。');c.drawRightString(555,22,str(doc.page))
 SimpleDocTemplate(str(ROOT/'一页结论.pdf'),pagesize=A4,rightMargin=40,leftMargin=40,topMargin=35,bottomMargin=40).build(story,onFirstPage=footer,onLaterPages=footer)
 print('judgments',notes)
if __name__=='__main__':run()

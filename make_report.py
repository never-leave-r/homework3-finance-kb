from finance_kb import read, ROOT
import csv
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle

notes={
1:('基本正确','参考第5页未进Top-5，但第56页审计报告给出17,089,915.23万元，换算与参考值一致（约数）。答案混入审计程序。'),
2:('正确','命中第5页财务指标，68.64元/股正确；摘录也列了历史列，使用时需对应表头。'),
3:('正确','Top-1为第41页聘任说明，支持天健会计师事务所；第5页也进入Top-5。'),
4:('失败','第16页已召回，但高频表头挤掉了直销数字行；证据块里有7,484,332.71万元，答案摘要漏掉。'),
5:('正确','国内行2,143与单位“个”同时进入摘录，能够回答问题。'),
6:('正确','第7页明确写广告宣传及市场费用增加，但摘录仍夹杂其他科目。'),
7:('失败','Top-5含第10页真正风险列表，Top-1却是第2页风险提示，摘要没有三类风险。'),
8:('失败','跨年问题召回2020年等旧报告，未计算232.06亿元；年份未作为硬约束。'),
9:('失败','召回渠道收入表，未同时拿到半年与全年营业收入，未计算47.94%。'),
10:('失败','无答案题应说明证据不足，却摘录公司释义；词项匹配无法判断是否可回答。')}
rows=read('evaluation.json')
with (ROOT/'逐题记录.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['题号','问题','报告筛选','参考答案及证据','召回Top5','参考页在Top5','实际答案','人工判读','错在哪/说明'])
 for r in rows:
  verdict,note=notes[r['id']]
  w.writerow([r['id'],r['q'],r['source'] or '无筛选',r['reference'],'; '.join(h['source']+':p'+str(h['page']) for h in r['result']['hits']),r['gold_page_in_top5'],r['result']['answer'],verdict,note])
pdfmetrics.registerFont(TTFont('CN','C:/Windows/Fonts/simhei.ttf'))
c=canvas.Canvas(str(ROOT/'一页结论.pdf'),pagesize=A4);W,H=A4
c.setTitle('第三次作业 A：贵州茅台财报知识库实验结论')
c.setFillColor(HexColor('#0b6e78'));c.rect(0,H-98,W,98,fill=1,stroke=0)
c.setFillColor(HexColor('#ffffff'));c.setFont('CN',21);c.drawString(35,H-43,'贵州茅台财报知识库')
c.setFont('CN',11);c.drawString(35,H-69,'第三次作业 · 方向 A / BM25 原文摘录问答 / 2026-12-10')
y=H-118
style=ParagraphStyle('body',fontName='CN',fontSize=10,leading=15,textColor=HexColor('#203b4a'),spaceAfter=8)
def para(text,heading=False):
 global y
 s=ParagraphStyle('h',parent=style,fontSize=12,leading=18,textColor=HexColor('#0b6e78')) if heading else style
 p=Paragraph(text,s);_,h=p.wrap(W-70,1000);p.drawOn(c,35,y-h);y-=h+9
para('01  数据与可复现方法',True)
para('使用巨潮资讯同一家公司10份完整年报/半年报，共1,150页、2,063个块。样本覆盖2019、2020、2021、2023、2024、2025年的部分报告，不是连续年度全集。下载清单保留网址、页数及SHA-256。')
para('采用pypdf布局抽取，以列间距恢复表格行列；页内约900字切块、重叠2行，附公司、报告、章节及PDF页码。中文单字与双字BM25（k1=1.5，b=0.75）返回Top-5，Top-1摘录作答；没有生成模型和自动算术。')
para('02  10题实测结果：5题可用，5题失败',True)
para('人工判读：第1题基本正确；第2、3、5、6题正确；第4、7、8、9、10题失败。5/10为这套小样本的可用答案比例，不是模型通用准确率。前7题手动筛选报告，后3题不筛选。')
para('9道有答案题中，指定参考来源/页码进入Top-5为6/9。第1题没有命中预设参考页，却在审计报告第56页找到等价的万元约数，因此不应只靠字符串或参考页判断正误。逐题原始输出见evaluation.json与逐题记录.csv。')
para('03  哪些题答得好，哪些题翻车',True)
para('字段明确的事实题较稳：每股收益68.64元、审计机构天健、国内经销商2,143个，以及销售费用变动原因，均找到支持证据。第1题找对收入，但同时夹杂审计说明，答案仍不够简洁。')
para('第4题召回正确表格，却只摘到表头、漏掉直销收入7,484,332.71万元；第7题找到风险提示而未摘出真正风险列表。说明“召回成功”仍可能“回答失败”。')
para('第8、9题跨年/跨报告计算失败，正确人工结果分别约232.06亿元和47.94%；当前系统不会计算且不强制年份匹配。第10题未来股票收益无确定证据，系统仍返回公司释义，暴露拒答能力不足。')
para('04  后续改进与本次边界',True)
para('优先增加年份与报告类型约束；表格整行连同单位、表头一起选取；跨报告问题拆解并用计算器核算；无证据时明确拒答。再考虑向量检索、重排与生成模型。跨页表头、合并单元格和章节识别仍需人工核对，未做OCR。')
para('结论：先把证据定位、期间与单位核对做好，比让回答更流畅更关键。后续做方向B时，可复用这套财报、参考证据与失败题，建立微调前后的对照。')
if y<30:raise RuntimeError('报告溢出：'+str(y))
c.setFont('CN',8);c.setFillColor(HexColor('#657982'));c.drawString(35,23,'AI辅助编写与执行；参考答案人工式逐项核对。提交者应复跑并理解结果。');c.drawRightString(W-35,23,'1 / 1');c.save()
print('report generated; bottom',y)

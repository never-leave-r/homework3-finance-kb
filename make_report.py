"""从本次真实运行记录生成CSV及一页结论。"""
from finance_kb import read, ROOT
import csv
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
notes={1:('基本正确','未命中预设第5页，但第56页审计报告17,089,915.23万元与参考值一致（约数），混入审计程序。'),2:('正确','68.64元/股正确，需核对历史列。'),3:('正确','第41页天健聘任说明支持答案。'),4:('失败','第16页召回正确，但摘要只提取表头，漏掉直销收入7,484,332.71万元。'),5:('正确','第16页国内经销商2,143个。'),6:('正确','第7页广告宣传及市场费用增加。'),7:('失败','第10页在Top-5，Top-1却是第2页风险提示，未摘出安全、市场、环保风险。'),10:('失败','应说明证据不足，却返回公司释义；保留失败。')}
rows=read('evaluation.json')
for r in rows:
 if r['id'] in [8,9]:notes[r['id']]=('正确' if r['comparison_passed'] else '失败','逐家核对金额、年度、合并口径、单位、来源、页码和完整排序；详见跨公司逐家记录.csv。')
with (ROOT/'逐题记录.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['题号','问题','报告筛选','参考答案及证据','实际召回来源及页码','实际完整回答','核对判断','说明'])
 for r in rows:
  w.writerow([r['id'],r['q'],('跨公司自动逐家检索' if r['id'] in [8,9] else r['source'] or '无筛选'),r.get('company_references',r['reference']),'; '.join(h['company']+'/'+h['source']+':p'+str(h['page']) for h in r['result']['hits']),r['result']['answer'],*notes[r['id']]])
pdfmetrics.registerFont(TTFont('CN','C:/Windows/Fonts/simhei.ttf'))
c=canvas.Canvas(str(ROOT/'一页结论.pdf'),pagesize=A4);W,H=A4
c.setTitle('第三次作业A修订：补齐两道跨公司全景题')
c.setFillColor(HexColor('#0b6e78'));c.rect(0,H-90,W,90,fill=1,stroke=0)
c.setFillColor(HexColor('#ffffff'));c.setFont('CN',20);c.drawString(35,H-38,'财报知识库：跨公司全景比较')
c.setFont('CN',10);c.drawString(35,H-63,'第三次作业 A / 根据12月15日评语修订 / 第8、9题专项补齐')
y=H-108
style=ParagraphStyle('body',fontName='CN',fontSize=10,leading=15,textColor=HexColor('#203b4a'))
def para(text,heading=False):
 global y
 s=ParagraphStyle('h',parent=style,fontSize=12,leading=18,textColor=HexColor('#0b6e78')) if heading else style
 p=Paragraph(text,s);_,h=p.wrap(W-70,1000);p.drawOn(c,35,y-h);y-=h+8
para('01  修订内容与方法',True)
para('原第8、9题为跨年/跨报告题，未满足“两道跨公司全景题”。现替换为贵州茅台、五粮液、泸州老窖2024年营业收入与归母净利润比较排名，逐家公司列金额、单位、证据页、实际回答与核对判断；其余8题保留并重新执行。')
para('原10份贵州茅台报告新增五粮液、泸州老窖2024年完整年报，共12份、1,492页、2,683块。保留BM25单公司检索；新增限定2024年全年合并口径的主要会计数据表规则抽取，处理指标名跨行、金额粘连，再用Decimal排序。金额从抽取原文动态读取，不调用模型、不读取测试答案。')
para('02  两道跨公司题：同年度、同指标、同单位',True)
para('均使用2024年全年合并数据，原始单位为人民币元，展示换算成亿元；营业收入不混用营业总收入，归母净利润不混用扣非净利润。先以完整元金额排序，后四舍五入展示。证据页为PDF实际页序。')
para('第8题 / 营业收入（亿元）：贵州茅台1,708.99 ＞ 五粮液891.75 ＞ 泸州老窖311.96。第9题 / 归属于上市公司股东的净利润（亿元）：贵州茅台862.28 ＞ 五粮液318.53 ＞ 泸州老窖134.73。两题均比较三家公司，无遗漏。')
para('证据：贵州茅台《2024年年度报告》第5页；五粮液《2024年度报告全文》第7页；泸州老窖《2024年年度报告全文》第8页。两题逐家金额、来源、页码、单位、口径共6条记录与独立参考值一致，两题排序正确。完整原文与链接见跨公司逐家记录.csv。')
para('03  十题重新执行与保留的失败',True)
para('第1题基本正确（万元约数等价）；第2、3、5、6、8、9题正确；第4、7、10题失败。本套题7/10可用，但第8、9题已替换，不能与旧版5/10作同题准确率提升比较。原始回答见evaluation.json，分析见逐题记录.csv。')
para('第4题找到直销表格却漏摘数字；第7题召回风险提示而未给出风险列表；第10题缺乏未来股价证据却未正确拒答。失败如实保留。')
para('04  结论与适用边界',True)
para('明确字段的事实题容易定位；跨公司全景题需要逐家公司取证，统一期间、指标与单位后比较。新增规则仅支持这三家公司2024年年报中的营业收入/归母净利润比较，不是通用财务推理系统；缺证据或年份不支持时不给完整排名。跨页表头、合并单元格和无答案拒答仍待完善。')
assert y>40,y
c.setFont('CN',8);c.setFillColor(HexColor('#657982'));c.drawString(35,23,'AI辅助编写与执行；对照原始PDF核对参考值。修订版截图包含两道跨公司题的实际结果。');c.drawRightString(W-35,23,'1 / 1');c.save();print('report bottom:',y)

from finance_kb import ROOT,read
import pypdfium2 as pdfium
from PIL import Image,ImageDraw,ImageFont
out=ROOT/'核对预览';out.mkdir(exist_ok=True);refs=[r for r in read('financial_table_cells.json') if r['metric']=='营业收入']
font=ImageFont.truetype('C:/Windows/Fonts/simhei.ttf',20);tiles=[]
for r in refs:
 doc=pdfium.PdfDocument(str(ROOT/'raw'/(r['source']+'.pdf')));im=doc[r['page']-1].render(scale=1.5).to_pil().convert('RGB');x0,y0,x1,y1=r['bbox'];crop=im.crop((int(x0*1.5),int(y0*1.5),int(x1*1.5),int(y1*1.5)));crop.thumbnail((850,700))
 tile=Image.new('RGB',(900,770),'white');ImageDraw.Draw(tile).text((10,10),r['company']+' PDF第'+str(r['page'])+'页',font=font,fill='black');tile.paste(crop,(15,50));tiles.append(tile);doc.close()
for i in range(0,len(tiles),4):
 sheet=Image.new('RGB',(1800,1540),'#dedede')
 for j,t in enumerate(tiles[i:i+4]):sheet.paste(t,((j%2)*900,(j//2)*770))
 sheet.save(out/f'关键表格核对_{i//4+1}.png')

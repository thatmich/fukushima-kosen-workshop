import json, math
from pathlib import Path
from PIL import Image, ImageDraw
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'private/source'
def main():
    out=ROOT/'private/review';out.mkdir(exist_ok=True)
    for path in SOURCE.glob('*.json'):
        if path.name=='manifest.json': continue
        rows=json.loads(path.read_text())
        if not rows: continue
        canvas=Image.new('RGB',(1000, math.ceil(len(rows)/5)*150),'white'); draw=ImageDraw.Draw(canvas)
        for i,r in enumerate(rows):
            im=Image.open(SOURCE/(r['key']+'.jpg')); im.thumbnail((192,120))
            x=(i%5)*200;y=(i//5)*150
            canvas.paste(im,(x,y));draw.text((x,y+122),str(i)+' '+r['key'].replace('commons_',''),fill='black')
        canvas.save(out/(path.stem+'.jpg'))
if __name__=='__main__':main()

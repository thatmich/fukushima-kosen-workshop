"""Produce instructor contact sheets and near-duplicate review candidates."""
import json, math
from PIL import Image,ImageDraw
import numpy as np
from evaluate import ROOT
def main():
    rows=json.loads((ROOT/'private/selected.json').read_text());hashes=[]
    for r in rows:
        im=Image.open(ROOT/'private/source'/(r['key']+'.jpg')).convert('L').resize((9,8))
        a=np.array(im);hashes.append((a[:,1:]>a[:,:-1]).ravel())
    pairs=[]
    for i in range(len(rows)):
        for j in range(i):
            distance=int(np.count_nonzero(hashes[i]!=hashes[j]))
            if distance<=5 and rows[i]['split']!=rows[j]['split']:
                pairs.append({'a':rows[i]['id'],'b':rows[j]['id'],'distance':distance,'keys':[rows[i]['key'],rows[j]['key']]})
    (ROOT/'private/near_duplicates.json').write_text(json.dumps(pairs,indent=2))
    for split in ['visible','hidden','pool']:
        chosen=[r for r in rows if r['split']==split]
        for page in range(math.ceil(len(chosen)/36)):
            chunk=chosen[page*36:(page+1)*36];canvas=Image.new('RGB',(1080,math.ceil(len(chunk)/6)*150),'white');d=ImageDraw.Draw(canvas)
            for i,r in enumerate(chunk):
                im=Image.open(ROOT/'private/source'/(r['key']+'.jpg'));im.thumbnail((174,120));x=i%6*180;y=i//6*150
                canvas.paste(im,(x,y));d.text((x,y+121),f"{r['id']}  actual={r['label']}",fill='black')
            canvas.save(ROOT/f'private/review/{split}-{page+1}.jpg')
    print(json.dumps(pairs,indent=2))
if __name__=='__main__':main()

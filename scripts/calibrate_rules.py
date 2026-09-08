"""Explore simple rule settings on the visible benchmark ONLY."""
import json
from itertools import product
import cv2, numpy as np
from evaluate import load, score, ROOT
def main():
    ns,selection=load();rows=[r for r in selection if r['split']=='visible']
    labels=np.array([r['label'] for r in rows]); hsvs=[cv2.cvtColor(ns['images'][r['id']],cv2.COLOR_RGB2HSV) for r in rows]
    best=[]
    for hi,sat,val in product([10,20,30,40,60],[0,10,25,50,100],[180,210,230,245,250]):
        features=[]
        for hsv in hsvs:
            mask=cv2.inRange(hsv,(0,sat,val),(hi,255,255)); count,components,stats,_=cv2.connectedComponentsWithStats(mask)
            regions=[]
            for x,y,w,h,area in stats[1:]:
                if area<10:continue
                roi=hsv[y:y+h,x:x+w]
                white=np.sum((roi[:,:,1]<90)&(roi[:,:,2]>230))/max(1,w*h)
                contrast=float(roi[:,:,2].mean()-hsv[:,:,2].mean())
                regions.append((area/mask.size,area/(w*h),w/h,white,contrast))
            features.append(regions)
        for area,fill,white,contrast in product([.0002,.0005,.001,.002,.004],[.4,.55,.7,.85],[0,.005,.05],[30,60,90,120]):
            p=np.array([any(a>=area and f<fill and ratio<=4 and core>=white and bright>=contrast for a,f,ratio,core,bright in regions) for regions in features])
            result=score(labels,p)
            best.append(dict(**result,hue_high=hi,sat_min=sat,value_min=val,min_area=area,max_fill=fill,white_core=white,contrast=contrast))
    best.sort(key=lambda r:(-r['score'],r['white_core']>0,-r['min_area']))
    print(json.dumps(best[:15],indent=2))
    (ROOT/'private/rule_search.json').write_text(json.dumps(best[:100],indent=2))
if __name__=='__main__':main()

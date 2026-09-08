"""Instructor-only reference: tune region rules on visible data, report hidden once.

This script is deliberately outside public/. Students discover their own combination.
"""
import json
from itertools import product
import cv2, numpy as np
from evaluate import load, score, ROOT

def main():
    ns,selected=load();pool=[r for r in selected if r['split']=='pool']
    positive=[r['id'] for r in pool if r['label']];negative=[r['id'] for r in pool if not r['label']]
    ns['fire_gallery']=positive;ns['not_fire_gallery']=negative
    gallery_ids=positive+negative
    gallery=np.stack([ns['embedding'](i) for i in gallery_ids])
    crop_votes={}
    for r in selected:
        if r['split']=='pool':continue
        features=ns['vectors'][ns['rows'][r['id']]]
        nearest=np.argsort(-(features @ gallery.T),axis=1,kind='stable')[:,:3]
        crop_votes[r['id']]=np.sum(nearest<len(positive),axis=1)>=2
    visible=[r for r in selected if r['split']=='visible'];y=np.array([r['label'] for r in visible])
    best=None; best_objective=None
    def candidates(row,hue,sat,value):
        image_id=row['id'];frame=ns['images'][image_id];hsv=cv2.cvtColor(frame,cv2.COLOR_RGB2HSV)
        mask=cv2.inRange(hsv,(0,sat,value),(hue,255,255))
        _,_,stats,_=cv2.connectedComponentsWithStats(mask)
        result=[];whole=hsv[:,:,2].mean()
        for x,y,w,h,area in stats[1:]:
            if area<5:continue
            def iou(b):
                x1,y1,x2,y2=b;inter=max(0,min(x+w,x2)-max(x,x1))*max(0,min(y+h,y2)-max(y,y1))
                return inter/max(1,w*h+(x2-x1)*(y2-y1)-inter)
            crop=max(range(10),key=lambda i:iou(ns['boxes'][image_id][i]))
            result.append((area/mask.size,area/(w*h),w/h,float(hsv[y:y+h,x:x+w,2].mean()-whole),bool(crop_votes[image_id][crop])))
        return result
    for hue,sat,value in product([30,60,140,179],[0,25,70],[120,180,230]):
        regions=[candidates(r,hue,sat,value) for r in visible]
        for area,fill,contrast in product([.0001,.0005,.001,.003],[.4,.7,1.01],[-40,0,40,80]):
            predictions=np.array([any(a>=area and f<fill and ratio<=4 and c>=contrast and verified for a,f,ratio,c,verified in items) for items in regions])
            metrics=score(y,predictions)
            # Choose on visible score only. Prefer greater recall, then fewer restrictive gates.
            objective=(metrics['score'],metrics['tp'],-contrast,hue,-area,fill)
            if best is None or objective>best_objective:
                best_objective=objective
                best=dict(HUE_HIGH=hue,SAT_MIN=sat,VALUE_MIN=value,MIN_AREA=area,MAX_FILL=fill,MIN_CONTRAST=contrast)
    ns.update(best)
    report={'parameters_selected_on':'visible only','parameters':best,'fire_gallery':positive,'not_fire_gallery':negative,'results':{}}
    for split in ['visible','hidden']:
        rows=[r for r in selected if r['split']==split];labels=np.array([r['label'] for r in rows])
        rule=np.array([bool(ns['fire_regions'](ns['images'][r['id']])) for r in rows])
        knn=np.array([ns['gallery_predict'](r['id']) for r in rows])
        ensemble=np.array([any(ns['gallery_predict'](r['id'],b) for b in ns['fire_regions'](ns['images'][r['id']])) for r in rows])
        report['results'][split]={'relaxed_rules_only':score(labels,rule),'gallery_only':score(labels,knn),'combined':score(labels,ensemble)}
    (ROOT/'private/reference.json').write_text(json.dumps(report,indent=2))
    print(json.dumps({k:v for k,v in report.items() if 'gallery' not in k},indent=2))
if __name__=='__main__':main()

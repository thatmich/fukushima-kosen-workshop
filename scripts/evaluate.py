"""Instructor evaluation. Visible data tunes examples; hidden data is report-only."""
import contextlib, io, json, os, sys, time
from pathlib import Path
import cv2, numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import make_notebooks
def score(labels,p):
    tp=int(np.sum((labels==1)&p));fp=int(np.sum((labels==0)&p))
    return {'score':max(0,100*(tp-3*fp)/sum(labels)),'tp':tp,'fp':fp,'positives':int(sum(labels))}
def load():
    os.environ['WORKSHOP_BUNDLE']=str(ROOT/'public/data/workshop.zip')
    import hashlib
    ns={}
    constants=make_notebooks.CONSTANTS.replace('REPLACE_WITH_BUNDLE_SHA256',hashlib.sha256((ROOT/'public/data/workshop.zip').read_bytes()).hexdigest())
    exec(constants,ns)
    with contextlib.redirect_stdout(io.StringIO()):exec(make_notebooks.SETUP,ns)
    exec(make_notebooks.RULES,ns)
    ns['show_images']=lambda *a,**kw:None
    exec(make_notebooks.ALTERNATIVE,ns)
    hidden,vectors,frames=ns['unpack_bundle']((ROOT/'private/hidden.zip').read_bytes())
    start=len(ns['vectors']);ns['vectors']=np.concatenate([ns['vectors'],vectors])
    for i,r in enumerate(hidden['images']):ns['rows'][r['id']]=start+i;ns['boxes'][r['id']]=r['boxes']
    ns['images'].update(frames)
    selected=json.loads((ROOT/'private/selected.json').read_text())
    return ns,selected
def main():
    ns,selected=load();report={}
    pool=[r for r in selected if r['split']=='pool']
    ns['fire_gallery']=[r['id'] for r in pool if r['label']]
    ns['not_fire_gallery']=[r['id'] for r in pool if not r['label']]
    for split in ['visible','hidden']:
        rows=[r for r in selected if r['split']==split];labels=np.array([r['label'] for r in rows]);ids=[r['id'] for r in rows]
        rules=np.array([ns['predict'](i,ns['images'][i]) for i in ids]);knn=np.array([ns['gallery_predict'](i) for i in ids])
        crop=np.array([any(ns['gallery_predict'](i,b) for b in ns['fire_regions'](ns['images'][i])) for i in ids])
        report[split]={'starter':score(labels,rules),'all_gallery':score(labels,knn),'and':score(labels,rules&knn),'region_verify':score(labels,crop)}
    print(json.dumps(report,indent=2));(ROOT/'private/evaluation.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':main()

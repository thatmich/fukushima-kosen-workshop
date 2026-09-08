"""Assign reviewed independent source images to stratified splits. Instructor only."""
import json, random
from pathlib import Path
from collections import Counter, defaultdict
ROOT=Path(__file__).resolve().parents[1]
def main():
    curation=json.loads((ROOT/'private/curation.json').read_text())
    rows={}
    categories={'fireplace_extra':'occluded_fire','burner_extra':'gas_flame','flames_extra':'large_fire','lamp_extra':'warm_light','indoor_extra':'warm_light','stove_extra':'stove','red_clothes':'clothing','orange_clothes':'clothing'}
    for source,choices in curation.items():
        records=json.loads((ROOT/'private/source'/(source+'.json')).read_text())
        for kind,indices in choices.items():
            for i in indices:
                r=dict(records[i]);r['label']=int(kind=='positive');r['category']=categories.get(source,source)
                if source=='flames_extra' and not r['label']:r['category']='clothing'
                if source in ('occluded_fire','fireplace_extra') and not r['label']:r['category']='unlit_fireplace'
                if source=='burner_extra' and not r['label']:r['category']='unlit_burner'
                if source=='dataset_fire' and not r['label']:r['category']='background'
                rows[r['key']]=r
    groups=defaultdict(list)
    for r in rows.values():groups[(r['label'],r['category'])].append(r)
    rng=random.Random(91)
    for values in groups.values():rng.shuffle(values)
    quotas={
      1: {'visible':{'large_fire':7,'small_flame':1,'candle':10,'occluded_fire':9,'gas_flame':4,'dataset_fire':5},
          'hidden':{'large_fire':3,'candle':4,'occluded_fire':4,'gas_flame':2,'dataset_fire':2}},
      0: {'visible':{'sunset':7,'cone':7,'leaves':6,'clothing':4,'warm_light':6,'stove':3,'background':3},
          'hidden':{'sunset':3,'cone':3,'leaves':2,'clothing':2,'warm_light':2,'stove':1,'background':2}}
    }
    selected=[]
    for label,splits in quotas.items():
        for split,counts in splits.items():
            for category,n in counts.items():
                values=groups[(label,category)];assert len(values)>=n,(category,n,len(values))
                for _ in range(n):r=values.pop();r['split']=split;selected.append(r)
    # Give students all remaining reviewed positives; fill the gallery with diverse negatives.
    pool=[]
    for (label,category),values in groups.items():
        if label:pool.extend(values);values.clear()
    while len(pool)<100:
        for (label,category),values in groups.items():
            if not label and values and len(pool)<100:pool.append(values.pop())
        assert any(values for values in groups.values()) or len(pool)==100
    for r in pool:r['split']='pool'
    selected.extend(pool)
    rng.shuffle(selected)
    assert len(selected)==202
    (ROOT/'private/selection.json').write_text(json.dumps(selected,indent=2))
    print(Counter((r['split'],r['label']) for r in selected))
    print(Counter((r['split'],r['category']) for r in selected))
if __name__=='__main__':main()

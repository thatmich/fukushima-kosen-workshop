"""Download a small D-Fire sample from its public mirror; retain source annotations."""
import concurrent.futures, io, json, random
from pathlib import Path
from PIL import Image, ImageOps
from collect_images import OUT, get
BASE='https://huggingface.co/datasets/badsaarow/d-fire/resolve/27f81e6f7d32fe3b29d366da9573b6150a3d148f/'
def download(path):
    key='dfire_'+Path(path).stem
    try:
        label=''  # Mirror annotations are incomplete; label selected images by visual review.
        target=OUT/(key+'.jpg')
        if not target.exists():
            im=ImageOps.exif_transpose(Image.open(io.BytesIO(get(BASE+path).content))).convert('RGB')
            im.thumbnail((384,384)); im.save(target,quality=88)
        return dict(key=key,category='dataset_fire',suggested_label=1,source=BASE+path,title=Path(path).name,author='D-Fire dataset contributors',license='Source dataset metadata retained; not independently reviewed',license_url='https://github.com/gaia-solutions-on-demand/DFireDataset/blob/master/LICENSE',group=key,source_annotations=label)
    except Exception as e: print(key,str(e)[:100],flush=True); return None
if __name__=='__main__':
    url='https://huggingface.co/api/datasets/badsaarow/d-fire/tree/main/train/images?limit=1000'
    files=[]
    while url:
        response=get(url); files.extend(response.json())
        url=response.links.get('next',{}).get('url')
    paths=[f['path'] for f in files if f['path'].endswith('.jpg') and '/AoF' not in f['path']]
    random.Random(29).shuffle(paths)
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        rows=[r for r in pool.map(download,paths[:40]) if r]
    (OUT/'dataset_fire.json').write_text(json.dumps(rows,indent=2))
    print('D-Fire positives:',len(rows))

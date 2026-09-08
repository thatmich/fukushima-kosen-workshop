"""Instructor-only source acquisition. No source metadata/labels enter public bundles."""
import concurrent.futures, hashlib, html, io, json, re, time
from pathlib import Path
import requests
from PIL import Image, ImageOps
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'private/source'
OUT.mkdir(parents=True, exist_ok=True)
HEAD = {'User-Agent': 'KosenVisionWorkshop/1.0 (educational image curation)'}
def get(url, **kwargs):
    for attempt in range(4):
        try:
            r = requests.get(url, headers=HEAD, timeout=45, **kwargs); r.raise_for_status(); return r
        except requests.RequestException:
            if attempt == 3: raise
            time.sleep(1 + attempt)
def clean(s): return html.unescape(re.sub('<[^>]+>', '', s)).strip()
QUERIES = {
 'large_fire': ('bonfire flames', 1), 'small_flame': ('small flame lighter', 1),
 'candle': ('burning candle flame', 1), 'occluded_fire': ('fire fireplace grate', 1),
 'sunset': ('orange sunset sky', 0), 'cone': ('orange traffic cones', 0),
 'leaves': ('orange autumn leaves', 0), 'clothing': ('orange jacket clothing', 0),
 'warm_light': ('incandescent tungsten lamp glowing', 0),
 'electric_stove': ('electric stove glowing hotplate', 0),
 'gas_flame': ('gas stove blue flame', 1),
 'lamp_extra': ('incandescent light bulb lit', 0),
 'indoor_extra': ('warm lighting interior', 0),
 'stove_extra': ('electric stove', 0),
 'burner_extra': ('gas burner flame', 1),
 'flames_extra': ('intitle:flames', 1),
 'fireplace_extra': ('intitle:fireplace fire', 1),
 'red_clothes': ('intitle:red coat', 0),
 'orange_clothes': ('intitle:orange vest', 0),
}
def commons(category, query, label):
    cache = OUT / (category + '.json')
    if cache.exists(): return json.loads(cache.read_text())
    data = get('https://commons.wikimedia.org/w/api.php', params=dict(action='query', generator='search', gsrsearch=query+' filetype:bitmap', gsrnamespace=6, gsrlimit=35, prop='imageinfo', iiprop='url|extmetadata', iiurlwidth=400, format='json')).json()
    rows=[]
    for page in sorted(data.get('query',{}).get('pages',{}).values(), key=lambda p:p.get('index',0)):
        info=page.get('imageinfo',[{}])[0]; meta=info.get('extmetadata',{})
        value=lambda k: clean(meta.get(k,{}).get('value',''))
        license=value('LicenseShortName')
        key='commons_'+str(page['pageid']); path=OUT/(key+'.jpg')
        try:
            if not path.exists():
                im=Image.open(io.BytesIO(get(info.get('thumburl',info['url'])).content))
                if min(im.size)<80: continue
                im=ImageOps.exif_transpose(im).convert('RGB'); im.thumbnail((384,384)); im.save(path,quality=88)
            rows.append(dict(key=key,category=category,suggested_label=label,source=info['descriptionurl'], title=page['title'], author=value('Artist'),license=license,license_url=value('LicenseUrl'),description=value('ImageDescription'),group=key))
        except Exception as e: print('skip',key,str(e)[:100],flush=True)
    cache.write_text(json.dumps(rows,ensure_ascii=False,indent=2)); print(category,len(rows),flush=True); return rows
if __name__=='__main__':
    rows=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        for chunk in pool.map(lambda item: commons(item[0],*item[1]),QUERIES.items()): rows.extend(chunk)
    unique={r['key']:r for r in rows}
    (OUT/'manifest.json').write_text(json.dumps(list(unique.values()),ensure_ascii=False,indent=2))
    print('total',len(unique),flush=True)

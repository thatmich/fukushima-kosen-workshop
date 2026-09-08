import argparse, hashlib, re
from pathlib import Path
import nbformat
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser();p.add_argument('--server-url',required=True);a=p.parse_args()
    import json
    from urllib.parse import urlparse
    a.server_url=a.server_url.rstrip('/')
    parsed=urlparse(a.server_url)
    if parsed.scheme not in ('http','https') or not parsed.netloc or parsed.path or parsed.query or parsed.fragment:
        p.error('--server-url must be an http(s) origin, e.g. https://fire.example.org')
    path=ROOT/'public/fire_challenge.ipynb';book=nbformat.read(path,as_version=4)
    values={'BUNDLE_URL':a.server_url+'/assets/workshop.zip','SERVER_URL':a.server_url,'BUNDLE_SHA256':hashlib.sha256((ROOT/'public/data/workshop.zip').read_bytes()).hexdigest()}
    for k,v in values.items():
        for cell in book.cells:
            if cell.cell_type=='code':cell.source=re.sub(r'^'+k+r' = .*$',lambda _:k+' = '+json.dumps(v),cell.source,flags=re.M)
    for cell in book.cells:
        if cell.cell_type=='code':cell.outputs=[];cell.execution_count=None
    nbformat.write(book,path)
    print('Configured',path)
if __name__=='__main__':main()

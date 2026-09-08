"""Build public images/embeddings and private hidden bundle from reviewed selection.

Input private/selection.json: list of {key, label, category, group, split}.
Never infer labels from file names. No model is needed in the student runtime.
"""
import argparse, hashlib, io, json, shutil, zipfile
from pathlib import Path
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
def crop_boxes(w,h):
    # Whole frame plus a 3×3 grid of overlapping half-width/half-height crops.
    cw,ch=round(w*0.5),round(h*0.5)
    return [[0,0,w,h]]+[[x,y,x+cw,y+ch] for y in [0,(h-ch)//2,h-ch] for x in [0,(w-cw)//2,w-cw]]
def pack(folder, target):
    with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(folder.rglob('*')):
            if p.is_file(): z.write(p,p.relative_to(folder))
def main():
    import torch
    parser=argparse.ArgumentParser();parser.add_argument('--version',default='kosen-fire-v1')
    parser.add_argument('--encoder',choices=['dinov3','mobilenet'],default='dinov3')
    parser.add_argument('--model',default='facebook/dinov3-vits16-pretrain-lvd1689m')
    parser.add_argument('--revision',default='114c1379950215c8b35dfcd4e90a5c251dde0d32')
    args=parser.parse_args()
    selection=json.loads((ROOT/'private/selection.json').read_text())
    assert len(selection)==202, 'Require 72 visible + 30 hidden + 100 pool.'
    assert len({r['key'] for r in selection})==len(selection)
    group_splits={}
    for r in selection:
        assert r['label'] in (0,1)
        previous=group_splits.setdefault(r['group'],r['split'])
        assert previous==r['split'], 'Related scene crosses splits: '+r['group']
    for split,n in [('visible',72),('hidden',30),('pool',100)]:
        assert sum(r['split']==split for r in selection)==n
    torch.set_num_threads(4)
    torch.hub.set_dir(str(ROOT/'private/model_cache'))
    if args.encoder=='dinov3':
        from transformers import AutoImageProcessor, AutoModel
        processor=AutoImageProcessor.from_pretrained(args.model,revision=args.revision,local_files_only=True)
        model=AutoModel.from_pretrained(args.model,revision=args.revision,local_files_only=True).eval()
        dimension=model.config.hidden_size
        encoder_description=f'{args.model}@{args.revision}: normalized CLS per crop'
        def encode(crops):
            return model(**processor(images=crops,return_tensors='pt')).last_hidden_state[:,0].numpy()
    else:
        from torchvision.models import mobilenet_v3_small, MobileNet_V3_Small_Weights
        weights=MobileNet_V3_Small_Weights.IMAGENET1K_V1
        model=mobilenet_v3_small(weights=weights).eval();model.classifier=torch.nn.Identity()
        transform=weights.transforms();dimension=576
        encoder_description='torchvision MobileNetV3 Small IMAGENET1K_V1 pooled features'
        def encode(crops): return model(torch.stack([transform(im) for im in crops])).numpy()
    encoder_key=hashlib.sha256(encoder_description.encode()).hexdigest()[:12]
    image_rows=[]; all_vectors=[]; seen_hashes=set(); prefix={'visible':'v','hidden':'h','pool':'p'}
    counters=dict.fromkeys(prefix,0)
    for r in selection:
        split=r['split']; counters[split]+=1; image_id=f'{prefix[split]}_{counters[split]:03}'
        im=Image.open(ROOT/'private/source'/(r['key']+'.jpg')).convert('RGB')
        im.thumbnail((320,320))
        digest=hashlib.sha256(im.tobytes()).hexdigest()
        assert digest not in seen_hashes,'Duplicate pixels: '+r['key']; seen_hashes.add(digest)
        boxes=crop_boxes(*im.size)
        cache=ROOT/'private/feature_cache'/(encoder_key+'_'+digest+'.npy'); cache.parent.mkdir(exist_ok=True)
        if cache.exists(): features=np.load(cache,allow_pickle=False)
        else:
            with torch.inference_mode(): features=encode([im.crop(box) for box in boxes])
            features=features/np.maximum(np.linalg.norm(features,axis=1,keepdims=True),1e-12)
            np.save(cache,features.astype(np.float32))
        assert features.shape==(10,dimension)
        all_vectors.append(features)
        image_rows.append({'id':image_id,'file':f'images/{image_id}.jpg','split':split,'boxes':boxes})
        r['id']=image_id
        folder=ROOT/('private/hidden' if split=='hidden' else 'public/data/assets')
        (folder/'images').mkdir(parents=True,exist_ok=True)
        im.save(folder/'images'/(image_id+'.jpg'),quality=88)
        print(image_id,flush=True)
    features=np.stack(all_vectors)
    for hidden in [False,True]:
        indices=[i for i,r in enumerate(image_rows) if (r['split']=='hidden')==hidden]
        folder=ROOT/('private/hidden' if hidden else 'public/data/assets')
        index={'version':args.version,'encoder':encoder_description,'embedding_shape':[len(indices),10,dimension],'images':[image_rows[i] for i in indices]}
        (folder/'index.json').write_text(json.dumps(index,separators=(',',':')))
        np.save(folder/'embeddings.npy',features[indices].astype(np.float32))
        target=ROOT/('private/hidden.zip' if hidden else 'public/data/workshop.zip')
        pack(folder,target)
    server_path=ROOT/'private/benchmark.json'
    server={'version':args.version,'hidden_sha256':hashlib.sha256((ROOT/'private/hidden.zip').read_bytes()).hexdigest()}
    for split in ['visible','hidden']:
        rows=[r for r in selection if r['split']==split]
        server[split]={'ids':[r['id'] for r in rows],'labels':[r['label'] for r in rows]}
    server_path.write_text(json.dumps(server,indent=2))
    (ROOT/'private/selected.json').write_text(json.dumps(selection,indent=2))
    print('Built',counters)
if __name__=='__main__':main()

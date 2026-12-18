"""Check a local orthographic plate and its sidecar using only Python's standard library."""
import argparse, hashlib, json, math, struct
from pathlib import Path

def check(image):
    image=Path(image)
    d=json.loads(image.with_suffix('.json').read_text(encoding='utf-8-sig'))
    data=image.read_bytes()
    if data[:8]!=b'\x89PNG\r\n\x1a\n' or hashlib.sha256(data).hexdigest()!=d['png_sha256']:
        raise ValueError('PNG or digest mismatch')
    w,h=d['pixels']
    if [w,h]!=list(struct.unpack('>II',data[16:24])) or min(w,h)<=0:raise ValueError('Plate size mismatch')
    if d.get('projection','ORTHO')!='ORTHO':raise ValueError('Use calibrated perspective projection for this plate')
    if d.get('costume_intersections'):raise ValueError('Inspect recorded costume contacts before submitting')
    M=d['camera'];scale=d['scale']
    if not math.isfinite(scale) or scale<=0:raise ValueError('Invalid horizontal ortho scale')
    samples=[]
    bones=d.get('bones') or d['actors']['Lead']
    for bone in bones.values():samples.extend([bone['head'],bone['tail']])
    samples.extend(x for x in d.get('markers',{}).values() if 'world' in x and 'pixels' in x)
    if not samples:raise ValueError('No projected bones')
    worst=0.
    for mark in samples:
        pos=mark['world']
        xy=[sum((pos[i]-M[i][3])*M[i][j] for i in range(3)) for j in range(2)]
        u,v=w/2+xy[0]*w/scale,h/2-xy[1]*w/scale
        if not (0<=u<w and 0<=v<h):raise ValueError('Off-frame point')
        e=math.dist([u,v],mark['pixels'])
        if not math.isfinite(e) or e>.01:raise ValueError('Projection does not match sidecar')
        if 'solve720' in mark:
            v2=math.dist([u*720/w,v*540/h],mark['solve720'])
            if not math.isfinite(v2) or v2>.01:raise ValueError('Wrong coordinate grid')
        worst=max(worst,e)
    return dict(plate=image.name,rig=d['rig'],points=len(samples),max_pixel_error=worst,contact_record='costume_intersections' in d)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('png',type=Path,nargs='+')
    for file in parser.parse_args().png:print(json.dumps(check(file)))

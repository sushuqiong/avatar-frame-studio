#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""独立检查完整方形透明边带；不依赖主题表或本地私有素材。

python scripts/check_square_ring.py /path/to/PNGs --count 100 \
    --json-report /path/to/square-ring-report.json
"""
from pathlib import Path
import argparse
import json
import sys
from PIL import Image, ImageDraw
import numpy as np


def inspect(path, size):
    im=Image.open(path)
    errors=[]
    if im.mode!='RGBA' or im.size!=(size,size):
        errors.append('尺寸或RGBA模式错误')
    a=np.asarray(im.convert('RGBA').getchannel('A'))
    scale=size/2048
    # 用最大合法圆角的内接矩形检查中央；不能把圆角外的透明区误判为残留。
    box=tuple(round(v*scale) for v in (440,500,1596,1548))
    core=Image.new('L',(size,size),0)
    ImageDraw.Draw(core).rectangle(box,fill=255)
    if float(np.max(a[np.asarray(core)>0]))!=0:
        errors.append('中央开窗不完全透明')
    edge=int(round(50*scale))
    outside=max(float(np.max(a[:edge,:])),float(np.max(a[-edge:,:])),
                float(np.max(a[:,:edge])),float(np.max(a[:,-edge:])))
    if outside!=0:
        errors.append('装饰超出完整方形')
    def boxmask(coords):
        return tuple(round(v*scale) for v in coords)
    # 四条取样线都位于边带实体区；底边不得从1740（仍在开窗内）开始。
    regions=[boxmask((700,56,1348,96)),boxmask((700,1940,1348,1980)),
             boxmask((56,700,96,1348)),boxmask((1940,700,1980,1348))]
    edges=[]
    for x0,y0,x1,y1 in regions:
        # 中央连续取样，避开合法的主题留白与侧边防摔角。
        if x1-x0>y1-y0:
            mid=(x0+x1)//2;span=(x1-x0)//6
            part=a[y0:y1,mid-span:mid+span]
        else:
            mid=(y0+y1)//2;span=(y1-y0)//6
            part=a[mid-span:mid+span,x0:x1]
        edges.append(float(np.mean(part>128)))
    if min(edges)<.985:
        errors.append('四边不连续')
    return {'file':path.name,'edge_min':round(min(edges),4),
            'square_exterior_alpha':outside,'errors':errors}


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('directory',type=Path)
    ap.add_argument('--count',type=int,default=0)
    ap.add_argument('--size',type=int,default=2048)
    ap.add_argument('--json-report',type=Path)
    args=ap.parse_args()
    files=sorted(args.directory.glob('*.png'))
    metrics=[inspect(p,args.size) for p in files]
    errors=[f"{m['file']}: {e}" for m in metrics for e in m['errors']]
    if args.count and len(files)!=args.count:
        errors.append(f'PNG数量为{len(files)}，应为{args.count}')
    report={'ok':not errors,'count':len(files),'expected':args.count,
            'size':args.size,'errors':errors,'metrics':metrics}
    if args.json_report:
        args.json_report.parent.mkdir(parents=True,exist_ok=True)
        args.json_report.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(f"square-ring: {'PASS' if not errors else 'FAIL'}; PNG={len(files)}; errors={len(errors)}")
    for error in errors:print(error)
    return 1 if errors else 0

if __name__=='__main__':
    sys.exit(main())

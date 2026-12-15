"""Re-export a fixed set of approved images from the pre-cleanup catalog."""
import hashlib, gzip, json, subprocess, re
from pathlib import Path
from PIL import Image

base = '0ecf9b475503a7987a13795c23a021d45a5dd313'
assert subprocess.check_output(['git','rev-parse','HEAD:data/catalog.json.gz'],text=True).strip() == '366f5259b81f3f52ed639bf8987b8205ea40bc57'
bio = [r for r in json.load(gzip.open('data/catalog.json.gz'))['assets'] if r['source']=='bioicons']
gear = [r for r in bio if r['subcategory'] in ['实验仪器','计算机硬件']]
animals = [a for a in bio if (('Animals/' in a['path'] and re.search('mouse|rabbit|mice',a['name'],re.I) and not re.search('embryo',a['name'])) or ('Procedures/DBCLS' in a['path'] and 'Mouse' in a['name']))]
assert len(gear)==179 and len(animals)==23
specs = """319 white-mouse 白色小鼠 实验动物
305 dark-gray-mouse 深灰小鼠 实验动物
311 light-mouse 浅色小鼠 实验动物
315 brown-rabbit 棕兔 实验动物
320 plus-closed 高架十字迷宫，闭臂 行为实验
321 plus-open 高架十字迷宫，开臂 行为实验
322 t-maze-food T形迷宫，食物臂 行为实验
323 t-maze-start T形迷宫，起始臂 行为实验
22 probe-sonicator 探头式超声仪 样品处理
24 water-bath 恒温水浴锅 样品处理
90 magnetic-stirrer 磁力搅拌器 样品处理
158 orbital-shaker 实验室摇床 样品处理
133 clean-bench 洁净工作台 实验室设备
130 autoclave 立式高压蒸汽灭菌器 实验室设备
152 ph-meter 台式pH计 成分分析
53 ftir 傅里叶变换红外光谱仪（FTIR） 成分分析
54 nmr 核磁共振波谱仪（NMR） 成分分析
55 gas-chromatograph 气相色谱仪（GC） 成分分析
57 protein-chromatography 蛋白纯化层析系统 分离纯化
115 lc-ms 液相色谱质谱联用仪（LC–MS） 成分分析
134 confocal 激光扫描共聚焦显微镜 显微成像
157 sem 扫描电子显微镜（SEM） 显微成像
161 tem 透射电子显微镜（TEM） 显微成像
154 pipette-tips 移液器吸头盒 实验耗材
4 hard-drive 机械硬盘（HDD） 计算机硬件
8 compute-cabinets 高性能计算机柜 计算机硬件
99 rack-server 机架式服务器组 计算机硬件
100 server-aisle 服务器机房 计算机硬件"""
records=[]
for line in specs.splitlines():
    i,slug,title,group=line.split()
    i=int(i)
    row=animals[i-301] if i>=301 else gear[i-1]
    src=Path(row['path'])
    assert src.is_relative_to('assets') and src.suffix=='.svg'
    assert hashlib.sha256(src.read_bytes()).hexdigest()==row['sha256']
    out=Path('illustrations') / ('animals' if i>=301 else 'equipment') / (slug+'.png')
    out.parent.mkdir(parents=True,exist_ok=True)
    edge=2304 if i>=301 else 2400
    if i!=319:
        x,y,w,h=map(float,subprocess.check_output(['inkscape','-X','-Y','-W','-H',str(src)],text=True).split())
        m=max(w,h)*.014
        box=f'{x-m:.7f}:{y-m:.7f}:{x+w+m:.7f}:{y+h+m:.7f}'
        dim='width' if w>=h else 'height'
        subprocess.run(['inkscape',str(src),'--export-area='+box,'--export-background-opacity=0',f'--export-{dim}={edge}','--export-filename='+str(out)],check=True)
    with Image.open(out) as im:
        alpha=im.getchannel('A')
        l,t,r,b=alpha.getbbox()
        assert im.mode=='RGBA' and alpha.getextrema()==(0,255) and max(im.size)==edge
        assert min(l,t,im.width-r,im.height-b)>12, out
        style='写实动物插画' if i==319 else '行为实验示意图' if i>=320 else '科研动物插画' if i>=301 else '科研插画' if i in (22,24,90,158,133,130,152,154) else '彩色技术插图'
        item=dict(path=str(out),title=title,group=group,style=style,size=im.size,alpha_range=alpha.getextrema(),source_id=row['id'],source_path=str(src),source_title=row['name'],source=row['source_url'],source_sha256=row['sha256'],author=row['author'],license=row['license'],license_url=row['license_url'],embedded_raster=i>=320,sha256=hashlib.sha256(out.read_bytes()).hexdigest(),git_blob=subprocess.check_output(['git','hash-object',str(out)],text=True).strip())
        records.append(item)
        print(title,im.size,flush=True)
assert len(set(x['sha256'] for x in records))==28
Path('illustrations/exports-phase-05.json').write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n')

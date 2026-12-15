"""Prepare phase 5 from the original pinned catalog."""
import csv, gzip, hashlib, io, json, re, subprocess, zipfile
from collections import Counter
from pathlib import Path
from urllib.parse import quote

def dump(name, value):
    Path(name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n', encoding='utf-8')
def load(name):
    return json.loads(Path(name).read_bytes())
def write(name, data):
    Path(name).write_text(data,encoding='utf-8')
def git(*args):
    return subprocess.check_output(['git', *args],text=True).strip()
def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def replace(s,a,b):
    assert s.count(a)==1, (a,s.count(a))
    return s.replace(a,b)

assert git('rev-parse','HEAD:data/catalog.json.gz')=='366f5259b81f3f52ed639bf8987b8205ea40bc57'
assert git('rev-parse','HEAD:data/manifest.csv.gz')=='b1030f99ffbfeeb47ea33d37a1a951d70a9df4b3'
cat=json.load(gzip.open('data/catalog.json.gz'))
A=cat['assets']
bio=[a for a in A if a['source']=='bioicons']
rows={}
sets=[
 (1,[a for a in bio if a['subcategory'] in ['实验仪器','计算机硬件']]),
 (301,[a for a in A if a['source']=='ebi-icons']),
 (501,sorted([a for a in bio if a['bytes']<2300 and a['subcategory'] not in ['实验仪器','计算机硬件']],key=lambda x:x['bytes'])),
 (1001,[a for a in A if a['category']=='general' and a['path'].endswith('.svg') and a['bytes']<1600]),
 (1501,[r for r in bio if r['bytes']>=2300 and re.search(r'^(arrow|fibrin\b|nucleotide [agctu] |[a-z]+ ribbon$|hexagon|antibody ligand|ions |emptycell|veins 32|CD4\b|inorganic phosp|protein [0-9]+$|adipocyte [0-9]+$|enzyme |.*backbone|.*[lL]igand)',r['name'],re.I)]),
 (1701,[a for a in A if a['category']=='general' and a['bytes']>=1600])]
assert [len(x) for n,x in sets]==[179,80,220,393,82,45]
for start,items in sets:
    rows.update(enumerate(items,start))
assert len(set(r['id'] for r in rows.values()))==len(rows)==999
choices={}
def group(reason,ids):
    for i in ids:
        assert i not in choices,i
        choices[i]=reason
def select(pattern):
    return [i for i,r in rows.items() if r['source']=='bioicons' and re.fullmatch(pattern,r['name'])]
group('方向箭头或连接符',[301,302,303,304]+select('arrow.*'))
group('只有英文标题，缺少解剖图形',[501])
group('单条波浪线或弧线',select('fibrin [0-9]+|nuclei[dc] acid backbone [123]'))
group('用三角形、六边形或圆点表示配体、离子等',select('(ions |hexagon |antibody ligand ).*'))
group('只有字母或积木形状，未包含化学结构或序列',select('nucleotide [atugc] (0|ul)|(cytosine|thymidine|uracile|adenosine) ribbon|inorganic phosphate'))
group('只有色块或扇形，缺少结构细节',[571,572,573,626,627,628,712,720,1504,1511,1515,1524,1525])
group('单独的运算符、斜线或符号徽章',[1163,1166,1168,1169,1170,1182,1197,1198,1209,1210,1211,1212,1287,1366,1373])
group('仅由基本几何图形拼接、堆叠或重复组成的装饰符号',[1286,1295,1319,1324,1325,1328,1329,1335,1336,1337,1338,1339,1340,1341,1347,1348,1353,1363,1378,1379,1380,1381,1383,1385,1386,1387,1727])
pending={'E':([505,660,1578,1579,1582],'受体和膜蛋白简图'),'F':([601,639,671,673,674,1543,1544,1545,1546,1547],'酶的缺口模型'),'G':(sorted(select('protein [0-9]+'),key=lambda i:int(rows[i]['name'].split()[-1])),'蛋白轮廓示意图')}
wait={i:f'{k}{idx:02d}' for k,(items,name) in pending.items() for idx,i in enumerate(items,1)}
assert not set(wait)&set(choices) and len(wait)==49
result=[]
for i,a in rows.items():
    assert sha(a['path'])==a['sha256']
    row={k:a[k]for k in ['id','name','source','path','sha256','original_path']}
    row['decision']='keep'
    if i in choices:
        assert not a.get('ppt_png_path') and a['format']=='svg'
        row.update(decision='remove',reason=choices[i])
    elif i in wait:
        row.update(decision='ask',review_id=wait[i])
    result.append(row)
cut=[r for r in result if r['decision']=='remove']
ids={r['id'] for r in cut}
assert len(cut)==len(ids)==156
assert Counter(r['source'] for r in cut)=={'bioicons':110,'iconpark':30,'lucide':12,'ebi-icons':4}
dump('docs/curation/phase-05-decisions.json',result)
lines=['# 第五阶段待选图','','以下 49 张仍保留在图库中。可按整组或单张编号决定去留。点击缩略图可查看原件。','',
       '[上轮待选图 A–D](phase-04-review.md) · [本轮完整清单](phase-05-decisions.json)','']
for code,(items,name) in pending.items():
    lines.extend([f'## {code} 组 · {name}（{len(items)} 张）','','| | | | | |','|---|---|---|---|---|'])
    for j in range(0,len(items),5):
        cols=[]
        for i in items[j:j+5]:
            path='../../'+quote(rows[i]['path'],safe='/')
            cols.append(f'<a href="{path}"><img src="{path}" height="68" alt="{wait[i]}"></a><br>**{wait[i]}** {rows[i]["name"]}')
        lines.append('| '+' | '.join(cols+['']*(5-len(cols)))+' |')
    lines.append('')
write('docs/curation/phase-05-review.md','\n'.join(lines))
omitted={};excluded=load('data/excluded.json')
for row in cut:
    omitted.setdefault(row['source'],{})[row['original_path']]={'sha256':row['sha256'],'reason':row['reason']}
    excluded.append(dict(source=row['source'],path=row['original_path'],reason=row['reason']))
dump('data/curation-phase-05.json',omitted)
dump('data/excluded.json',excluded)
cat['assets']=[a for a in A if a['id'] not in ids]
assert len(cat['assets'])==23217
for label,field in [('categories','category'),('sources','source')]:
    counts=Counter(a[field] for a in cat['assets'])
    for item in cat[label]:
        item['count']=counts[item['id']]
cat['format_counts']=dict(Counter(a['format'] for a in cat['assets']))
cat['generated_at']='2026-12-16'
with gzip.open('data/manifest.csv.gz','rt',encoding='utf-8-sig',newline='') as f:
    reader=csv.DictReader(f)
    records=[r for r in reader if r['id'] not in ids]
    fields=reader.fieldnames
assert [(r['id'],r['sha256'],r['path']) for r in records]==[(a['id'],a['sha256'],a['path']) for a in cat['assets']]
fp=io.StringIO(newline='')
writer=csv.DictWriter(fp,fieldnames=fields);writer.writeheader();writer.writerows(records)
for filename,raw in [('catalog.json',(json.dumps(cat,ensure_ascii=False,separators=(',',':'))+'\n').encode()),('manifest.csv',fp.getvalue().encode('utf-8-sig'))]:
    target=Path('data/'+filename+'.gz')
    target.write_bytes(gzip.compress(raw,compresslevel=6,mtime=0))
    assert gzip.decompress(target.read_bytes())==raw
for row in cut:
    p=Path(row['path'])
    assert p.is_relative_to('assets') and p.suffix=='.svg' and sha(p)==row['sha256']
    p.unlink()
phase4=load('docs/curation/2026-12-14-phase-04.json')
carry=[r for r in phase4['decisions'] if r.get('review_id')]
assert len(carry)==93 and all(sha(r['path'])==r['sha256'] for r in carry)
print('Verified',Counter(r['decision'] for r in result))

exports=load('illustrations/exports-phase-05.json')
assert len({x['sha256'] for x in exports})==len(exports)==28
assert all(sha(x['path'])==x['sha256'] and sha(x['source_path'])==x['source_sha256'] for x in exports)
assert len(list(Path('illustrations').rglob('*.png')))==58
assert sum(x['source']=='bioicons' and x['author']=='Servier' for x in cat['assets'])==1275
assert sum(x['source']=='bioicons' and x['author']=='DBCLS' for x in cat['assets'])==630
assert all(Path(x['source_path']).exists() for x in exports)
assert len({x['id'] for x in cat['assets'] if x['source']=='reactome' and not x['original_path'].startswith('icons/')})==255
archive='downloads/phase-05-png.zip'
credits=io.StringIO(newline='')
writer=csv.writer(credits)
writer.writerow(['文件','中文名','用途','画风','原作','作者','原作网址','许可','许可网址','转换说明','像素','PNG SHA-256'])
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED) as z:
    for row in exports:
        name=row['path'].split('/',1)[1]
        note='从 Bioicons 固定版本导出透明 PNG，保留透明边距'
        if row['embedded_raster']:note+='。原作包含位图'
        writer.writerow([name,row['title'],row['group'],row['style'],row['source_title'],row['author'],row['source'],row['license'],row['license_url'],note,' × '.join(map(str,row['size'])),row['sha256']])
        z.write(row['path'],name)
    z.writestr('credits.csv',credits.getvalue().encode('utf-8-sig'))
    z.write('illustrations/exports-phase-05.json','exports-phase-05.json')
    z.write('illustrations/phase-05.html','index.html')
    z.writestr('使用说明.txt','解压后双击 index.html 即可离线挑图，按中文名、英文名、画风或用途搜索。\n图片在 animals 和 equipment 文件夹。请按 credits.csv 对应行注明原作者、来源、许可及格式转换。迷宫原作含位图，放大时细节有限。\n')
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    assert len([f for f in z.namelist() if f.endswith('.png')])==28
    assert all(hashlib.sha256(z.read(r['path'].split('/',1)[1])).hexdigest()==r['sha256'] for r in exports)
    assert all(r['path'].split('/',1)[1] in z.read('index.html').decode() for r in exports)
print('ARCHIVE',sha(archive),Path(archive).stat().st_size)
handoff=dict(repository='winderflow/example-text',branch='main',phase=5,date='2026-12-16',
    base_commit='0ecf9b475503a7987a13795c23a021d45a5dd313',
    previous='docs/curation/2026-12-14-phase-04.json',
    scope='全部 438 张科研交流与通用素材，全部 80 张 EBI 科学图标，以及 481 张 Bioicons 仪器、硬件和候选简图。其他类别未全量检查。',
    before=23373,after=23217,reviewed=999,removed=156,cumulative_removed=1815,kept=794,kept_pending=49,
    removals_by_source=dict(Counter(r['source'] for r in cut)),removals_by_reason=dict(Counter(choices.values())),
    original_formats=cat['format_counts'],source_count=len(cat['sources']),ppt_png=418,
    decision_ledger='docs/curation/phase-05-decisions.json',reimport_exclusions='data/curation-phase-05.json',
    prior_pending={'A':25,'B':9,'C':44,'D':15},new_pending={'E':5,'F':10,'G':34},
    pending_total=142,review_pages=['docs/curation/phase-04-review.md','docs/curation/phase-05-review.md'],
    curated_png_before=31,curated_png_after=59,derivatives=28,new_upstream_originals=0,
    export_source='Bioicons',png_manifest='illustrations/exports-phase-05.json',archive=archive,archive_sha256=sha(archive),archive_bytes=Path(archive).stat().st_size,
    detail='动物与行为实验 8 张，实验仪器和耗材 16 张，计算机硬件 4 张。四张迷宫图原作含位图。另行展示的 AI 黑鼠和均质机不计入这 28 张。',
    render_commit='d5b35b347f6d419f6f7b695c85ca032c3c22f29f',
    validation=['逐图核对输入来源及输出校验值','28 张 PNG 的透明度均覆盖 0–255，导出时已检查边距','逐项核对两个索引中的 ID、路径及哈希','校验 ZIP 全部条目和 28 个图像文件','上轮 93 张待选图片原件及哈希均保留'],
    next=['先读取 main 最新版本与本记录，不要重复执行历史删除。','按用户给出的编号处理两批待选项。第四阶段为 A–D，第五阶段为 E–G。未明确裁定的图片仍保留。','继续分批审查其余 Bioicons 与通用图标，保留完整图示。补充写实黑鼠和食品设备工程线稿时，先核实透明 PNG 是否已入库。','每阶段提供中文摘要、待选预览和可下载交接记录后暂停。'])
dump('docs/curation/2026-12-16-phase-05.json',handoff)

from urllib.parse import unquote
for doc in ('illustrations/README.md', 'illustrations/animals/README.md', 'illustrations/equipment/README.md', 'docs/curation/phase-05-review.md', 'docs/curation/phase-04-review.md'):
    md=Path(doc)
    for dest in re.findall(r'(?:\]\(|(?:src|href)=")([^)"?#]+)',md.read_text()):
        if '://' not in dest:
            assert (md.parent/unquote(dest)).exists(), (doc,dest)
for page in Path('docs').rglob('*.md'):
    data=page.read_text()
    assert not any(r['path'] in data or quote(r['path']) in data for r in cut), page

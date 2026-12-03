"""建立逐色實拍／前後材質／上鞋對照；讀取已完成的審核及驗證產物。"""
from pathlib import Path
import html
import json

ROOT = Path(__file__).resolve().parent.parent
REVIEW = ROOT / 'research/materials/photo-review-20261203'
OUT = ROOT / 'test-results/photo-review-20261203'

def read(path):
    return json.loads(path.read_text())

def esc(value):
    return html.escape(str(value), quote=True)

def main():
    palette = read(ROOT / 'images/materials/colors.json')
    sources = {x['number']: x['file'] for x in read(ROOT / 'research/materials/line-20261203/source-map.json')}
    manifest = read(REVIEW / 'manifest.json')
    regenerated = set(manifest['regenerated'])
    settings = read(REVIEW / 'render-settings.json')
    scales = settings['materialTextureScales']
    offsets = settings.get('materialTextureOffsets', {})
    scaled_only = set(settings['newScaleOnly']) - regenerated
    audits = {}
    for filename, key in [('audit-00-24.json', 'results'), ('audit-27-51.json', 'entries'), ('audit-55-76.json', 'reviews')]:
        for entry in read(REVIEW / filename)[key]:
            assert entry['number'] not in audits
            audits[entry['number']] = entry
    assert len(audits) == len(palette) == 56
    final_reviews = {}
    for filename, key in [('final-low-review.json', 'entries'), ('final-middle-review.json', 'reviews'), ('final-high-review.json', 'reviews')]:
        for entry in read(REVIEW / filename)[key]:
            assert entry['number'] not in final_reviews
            assert entry['passed'], f"{entry['number']:02d} has not passed visual review"
            final_reviews[entry['number']] = entry
    assert len(final_reviews) == 56
    rows, summary = [], []
    for material in sorted(palette, key=lambda x: x['number']):
        n, name = material['number'], material['name']
        code = f'{n:02d}'
        missing = n not in sources
        status = '重製材質' if n in regenerated else '調整紋路比例' if n in scaled_only else '保留現況'
        if missing:
            status = '缺本批實拍・保留'
        audit = audits[n]
        if n in regenerated:
            metadata = read(REVIEW / f'generated/{code}.json')
            changes = metadata['changes']
            note = '；'.join(changes) if isinstance(changes, list) else str(changes)
        else:
            note = audit.get('recommendation', audit.get('suggestion', ''))
        scale = scales.get(str(n), 1)
        if n in scaled_only:
            note = f'紋路長寬調為基準的 {scale:.0%}；保留原始材質色調與表面細節。'
        if n == 0:
            note = '保留已修正的平滑亮白與反光帶。'
        if n == 11:
            note = '保留卡夢金及已確認的 50% 細紋比例。'
        review = final_reviews[n]
        reviewed_notes = review.get('notes', '')
        if isinstance(reviewed_notes, list):
            reviewed_notes = '；'.join(reviewed_notes)
        if 'reflection' in review:
            reviewed_notes = '；'.join(review.get(k, '') for k in ['color', 'reflection', 'scale', 'seams'])
        artifacts = {
            'beforeMaterial': f'../../research/materials/photo-review-20261203/before/materials/{code}.webp',
            'afterMaterial': f'../../images/materials/{code}.webp',
            'beforePreview': f'before-previews/{code}.webp',
            'afterPreview': f'previews/{code}.webp',
        }
        if not missing:
            artifacts['photo'] = f'../../research/materials/line-20261203/originals/{sources[n]}'
        for relative in artifacts.values():
            if not (OUT / relative).exists():
                raise FileNotFoundError(relative)
        def figure(key, caption, cls=''):
            src = esc(artifacts[key])
            return f'<figure class="{cls}"><a href="{src}" target="_blank"><img loading="lazy" src="{src}" alt="{code} {esc(caption)}"></a><figcaption>{esc(caption)}</figcaption></figure>'
        photo = figure('photo', 'LINE 實拍') if not missing else '<div class="missing">本批無新實拍<br>保留既有材質</div>'
        row = f'''<article id="color-{code}" data-search="{code} {esc(name)}" data-changed="{str(n in regenerated or n in scaled_only).lower()}" data-missing="{str(missing).lower()}">
<div class="label"><h2>{code}<small>{esc(name)}</small></h2><span class="badge">{status}</span><p>{esc(note)}</p><details><summary>上鞋複核紀錄</summary><p>{esc(reviewed_notes)}</p></details><a href="https://stormcustom.pages.dev/?a={code}&amp;b={code}&amp;c={code}" target="_blank">正式站同色預覽 ↗</a></div>
<div class="images"><div class="materials">{photo}{figure('beforeMaterial','修改前材質')}{figure('afterMaterial','目前材質')}</div><div class="shoes">{figure('beforePreview','修改前上鞋','shoe')}{figure('afterPreview','目前上鞋','shoe')}</div></div></article>'''
        rows.append(row)
        summary.append({'number':n,'name':name,'source':sources.get(n),'status':status,'regenerated':n in regenerated,'scale':scale,'offset':offsets.get(str(n),{'x':0,'y':0}),'note':note,'finalReview':reviewed_notes,'passed':True,'artifacts':artifacts})
    count = len(regenerated) + len(scaled_only)
    document = '''<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>STORM 逐色實拍與光感複核</title>
<style>*{box-sizing:border-box}body{margin:0;background:#f3f3ef;color:#1c3032;font:15px/1.7 system-ui,sans-serif}header{padding:36px max(24px,4vw);background:#153c40;color:#fff}h1{margin:0;font-size:30px}header p{max-width:1100px;margin:10px 0}.stats{display:flex;flex-wrap:wrap;gap:10px}.stats b{background:#ffffff19;padding:6px 14px;border-radius:30px}.controls{position:sticky;top:0;padding:12px max(24px,4vw);background:#e5edebef;backdrop-filter:blur(6px);display:flex;flex-wrap:wrap;align-items:center;gap:12px;z-index:1}input,select{font:inherit;padding:8px 12px;border:1px solid #a9bdb8;border-radius:6px;background:white}input{width:min(320px,48vw)}main{max-width:1500px;margin:auto;padding:20px}article{display:grid;grid-template-columns:200px 1fr;gap:24px;padding:22px;background:white;border:1px solid #d8dedb;border-radius:12px;margin-bottom:20px;scroll-margin-top:90px}h2{font-size:36px;margin:0}small{font-size:17px;display:block}.badge{display:inline-block;background:#e4eeeb;padding:3px 9px;border-radius:6px;font-size:12px}a{color:#226a73}.label p{font-size:14px}.materials{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}.shoes{display:grid;grid-template-columns:repeat(2,1fr);gap:10px;margin-top:12px}figure{margin:0}img{display:block;width:100%;height:220px;object-fit:contain;background:#fafaf7;border:1px solid #eee;border-radius:7px}.shoe img{height:auto;aspect-ratio:1115/760}figcaption{font-size:12px;text-align:center;color:#64736f;margin-top:3px}.missing{display:grid;place-content:center;text-align:center;background:#f1f1ed;border-radius:6px;color:#777;height:220px}article[hidden]{display:none}footer{padding:24px;text-align:center;color:#687872}@media(max-width:800px){article{grid-template-columns:1fr;padding:15px}.label p{margin:8px 0}h2 small{display:inline;margin-left:14px}.materials img,.missing{height:160px}.shoes{grid-template-columns:1fr}header{padding:24px}main{padding:12px}}@media print{.controls{display:none}article{break-inside:avoid;grid-template-columns:150px 1fr}header{background:white;color:black}.shoes{grid-template-columns:repeat(2,1fr)}}</style>
<header><h1>逐色實拍 × 真實光感</h1><p>以 2026-12-03 的 LINE 實拍為依據，依色號逐張檢查色調、表面反光、珠光／鏡面、紋路方向與上鞋尺度。</p>'''
    document += f'<div class="stats"><b>56 色逐一複核</b><b>{len(regenerated)} 色重製</b><b>{len(scaled_only)} 色調整紋路</b><b>{56-count} 色保留</b></div>'
    document += '<p>保留 00 亮白與 11 卡夢金的既有修正。27、28、29、72 缺本批新實拍，保留現況；48 僅參考，不新增供應色號。照片受光線及角度影響；此為固定視角的外觀模擬，非儀器校色。上鞋仍疊加工廠底圖陰影。</p></header><div class="controls"><input id="query" placeholder="搜尋編號／名稱，例如 12" aria-label="搜尋色號"><select id="status" aria-label="篩選"><option value="all">全部 56 色</option><option value="changed">只看本次修改</option><option value="missing">缺本批實拍</option></select><span id="count"></span></div><main>'
    document += '\n'.join(rows)
    document += '</main><footer>點選任一圖片可放大檢視。來源、完整 imagegen 提示、版本雜湊與測試記錄保存在專案 research／test-results。</footer><script>function filter(){let n=0;const q=document.querySelector("#query").value.trim().toLowerCase(),s=document.querySelector("#status").value;document.querySelectorAll("article").forEach(a=>{const ok=a.dataset.search.toLowerCase().includes(q)&&(s==="all"||s==="changed"&&a.dataset.changed==="true"||s==="missing"&&a.dataset.missing==="true");a.hidden=!ok;if(ok)n++});document.querySelector("#count").textContent=n+" 色"}document.querySelector("#query").addEventListener("input",filter);document.querySelector("#status").addEventListener("change",filter);filter();</script></html>'
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'index.html').write_text(document)
    (REVIEW / 'color-by-color.json').write_text(json.dumps({'date':'2026-12-03','count':56,'regenerated':len(regenerated),'scaledOnly':len(scaled_only),'preserved':56-count,'materials':summary},ensure_ascii=False,indent=2)+'\n')
    print(f'Report ready: 56 colors, {len(regenerated)} regenerated, {len(scaled_only)} scale-only, {56-count} preserved')

if __name__ == '__main__':
    main()

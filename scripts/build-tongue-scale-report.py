"""建立鞋舌尺度逐色對照；只接受完整且通過的最終目視複核。"""

from pathlib import Path
import hashlib
import html
import json
import sys


ROOT = Path(__file__).resolve().parent.parent
REVIEW = ROOT / "research/materials/tongue-scale-20261203"
OUT = ROOT / "test-results/tongue-scale-20261203"
ROW_KEYS = ("reviews", "entries", "results", "colors")
AUDITS = ("audit-00-24.json", "audit-27-51.json", "audit-55-76.json")


def read(path):
    if not path.is_file():
        raise ValueError(f"尚未就緒：{path.relative_to(ROOT)}")
    return json.loads(path.read_text(encoding="utf-8"))


def rows(document, label):
    if isinstance(document, list):
        return document
    for key in ROW_KEYS:
        if isinstance(document.get(key), list):
            return document[key]
    raise ValueError(f"{label} 缺少逐色陣列（reviews / entries / results / colors）")


def indexed(entries, label):
    result = {}
    for entry in entries:
        number = entry["number"]
        if not isinstance(number, int) or isinstance(number, bool):
            raise ValueError(f"{label} 的 number 必須是整數")
        if number in result:
            raise ValueError(f"{label} 重複色號 {number:02d}")
        result[number] = entry
    return result


def require_numbers(actual, expected, label):
    if set(actual) != set(expected):
        missing = sorted(set(expected) - set(actual))
        extra = sorted(set(actual) - set(expected))
        raise ValueError(f"{label} 色號不完整：缺少 {missing}；多出 {extra}")


def text(value):
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        return "；".join(filter(None, (text(item) for item in value)))
    if isinstance(value, dict):
        return "；".join(f"{key}：{text(item)}" for key, item in value.items() if item is not None)
    return str(value)


def esc(value):
    return html.escape(str(value), quote=True)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def density_reason(audit):
    if "density" in audit:
        density = audit["density"]
        parts = [density.get("reason", "")]
        count = density.get("sourceCountAcrossVisibleTongueWidth")
        if count:
            parts.append(f"原照可見舌片寬約 {count[0]}–{count[1]} 個紋理單位")
        multiplier = density.get("recommendedMultiplier")
        if multiplier and multiplier != [1, 1]:
            parts.append(f"初審建議密度約增為 {multiplier[0]}–{multiplier[1]} 倍；是試作範圍，非毫米校準")
        return "；".join(filter(None, parts))
    if "textureCount" in audit:
        return audit["textureCount"].get("notes", "")
    evidence = audit.get("repeatEvidence", {})
    count = evidence.get("photoVisibleAcrossWidth")
    if count:
        return f"原照可見寬約 {count[0]}–{count[1]} 個紋理單位；{evidence.get('quality', '')}"
    return evidence.get("quality", "無可靠的固定週期，不填猜測個數。")


def direction_reason(audit):
    direction = audit.get("direction", "")
    if isinstance(direction, dict):
        return text(direction.get("target", direction))
    return text(direction)


def final_notes(review):
    if review.get("notes"):
        return text(review["notes"])
    return "；".join(filter(None, (text(review.get(key)) for key in
                                  ("density", "direction", "color", "reflection", "scale", "seams", "observation"))))


def figure(src, code, caption, css=""):
    return (f'<figure class="{css}"><a href="{esc(src)}" target="_blank" rel="noopener">'
            f'<img loading="lazy" decoding="async" src="{esc(src)}" alt="{code} {esc(caption)}">'
            f'</a><figcaption>{esc(caption)}</figcaption></figure>')


STYLE = """
*{box-sizing:border-box}body{margin:0;background:#f4f4f0;color:#193337;font:15px/1.65 system-ui,sans-serif}
header{background:#153e43;color:#fff;padding:30px max(18px,4vw)}h1{margin:0;font-size:clamp(24px,4vw,34px)}
header p{max-width:1160px}.stats{display:flex;flex-wrap:wrap;gap:8px}.stats span{background:#ffffff19;border-radius:20px;padding:5px 12px}
.controls{position:sticky;top:0;z-index:2;background:#e5edebf5;padding:12px max(18px,4vw);display:flex;flex-wrap:wrap;align-items:center;gap:10px}
input,select{font:inherit;border:1px solid #9ab7b1;border-radius:6px;padding:8px 10px;max-width:100%;background:#fff;color:#193337}
input{width:300px;min-width:0}.controls label{display:flex;align-items:center;gap:8px;min-width:0}.controls output{white-space:nowrap}
main{max-width:1560px;margin:auto;padding:20px}article{background:#fff;border:1px solid #dbe2df;border-radius:12px;padding:20px;margin-bottom:22px;scroll-margin-top:100px;overflow-wrap:anywhere}
article[hidden]{display:none}.heading{display:flex;flex-wrap:wrap;align-items:center;gap:12px}h2{margin:0;font-size:28px}h2 small{font-size:18px;margin-left:12px}.badge{background:#e7f0ec;border-radius:6px;padding:4px 10px;font-size:13px}
.note{margin:8px 0 14px}.comparison{display:grid;grid-template-columns:minmax(0,.62fr) minmax(0,1fr) minmax(0,1fr);gap:12px;align-items:start}
figure{min-width:0;margin:0}figure a{display:block}img{display:block;max-width:100%;width:100%;background:#fafaf7;border:1px solid #e8ece9;border-radius:7px;object-fit:contain;aspect-ratio:1115/760}
.photo img{aspect-ratio:3/4;max-height:360px}figcaption{font-size:13px;color:#5b706a;text-align:center;margin-top:4px}.missing{display:grid;place-content:center;text-align:center;background:#f1f2ed;border:1px dashed #aabbaf;border-radius:7px;min-height:220px;padding:20px;color:#66776e}
.review{border-left:3px solid #4b8b78;padding-left:12px;margin:14px 0 8px}.reasons{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}details{min-width:0}summary{cursor:pointer;font-weight:600}dt{font-weight:600;margin-top:8px}dd{margin:2px 0 10px}a{color:#236b76}code{overflow-wrap:anywhere}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:12px;background:#f4f7f4;padding:10px;border-radius:6px}
.links{display:flex;flex-wrap:wrap;gap:12px;margin-top:12px;font-size:13px}footer{padding:24px;text-align:center;color:#60736d}
@media(max-width:800px){main{padding:12px}article{padding:14px}.comparison{grid-template-columns:repeat(2,minmax(0,1fr))}.comparison>.photo,.comparison>.missing{grid-column:1/-1}.photo img{height:280px;aspect-ratio:auto}.missing{min-height:140px}.reasons{grid-template-columns:1fr}.controls{position:static}.controls label{width:100%}.controls input,.controls select{flex:1;width:auto}}
@media(max-width:480px){.comparison{grid-template-columns:1fr}header{padding:22px 16px}h2{font-size:26px}.stats{font-size:13px}}
@media print{.controls,.links{display:none}header{background:#fff;color:#193337}article{break-inside:avoid}.comparison{grid-template-columns:minmax(0,.6fr) repeat(2,minmax(0,1fr))}.photo img{height:220px}details{display:none}}
"""


def main():
    # 最先檢查最終審核，避免把完整資料夾或初審建議當成完成證據。
    final_path = REVIEW / "final-review.json"
    if not final_path.is_file():
        raise ValueError("最終目視複核尚未就緒：缺 research/materials/tongue-scale-20261203/final-review.json；未產生完成報告。")
    final_document = read(final_path)
    if isinstance(final_document, dict) and final_document.get("passed") is False:
        raise ValueError("final-review.json 標記未通過；未產生完成報告。")
    finals = indexed(rows(final_document, final_path.name), final_path.name)
    palette = sorted(read(ROOT / "images/materials/colors.json"), key=lambda item: item["number"])
    numbers = set(indexed(palette, "palette"))
    if len(numbers) != 56:
        raise ValueError(f"預期56色，palette目前為{len(numbers)}色")
    require_numbers(finals, numbers, "最終複核")
    failed = [number for number, review in finals.items() if review.get("passed") is not True]
    if failed:
        raise ValueError(f"最終複核尚未全部通過：{sorted(failed)}；未產生完成報告。")
    audits, audit_sources = {}, {}
    for filename in AUDITS:
        part = indexed(rows(read(REVIEW / filename), filename), filename)
        if set(part) & set(audits):
            raise ValueError(f"初審色號重複：{filename}")
        audits.update(part)
        audit_sources.update({number: filename for number in part})
    require_numbers(audits, numbers, "三份初審")
    settings = read(REVIEW / "render-settings.json")
    for key in ("baseTextureScales", "baseTextureOffsets", "detailProfiles", "shoeAxisAngles"):
        if not isinstance(settings.get(key), dict):
            raise ValueError(f"render-settings.json 缺少 {key}")
    manifest = read(REVIEW / "manifest.json")
    material_records = indexed(manifest["materials"], "manifest")
    require_numbers(material_records, numbers, "manifest")
    regenerated = set(manifest["regenerated"])
    detail_numbers = {int(number) for number in settings["detailProfiles"]}
    rendered_only = detail_numbers - regenerated
    changed = regenerated | detail_numbers
    sources = {entry["number"]: entry["file"] for entry in read(ROOT / "research/materials/line-20261203/source-map.json")}
    missing = numbers - set(sources)
    if regenerated != {1, 73, 74} or len(rendered_only) != 27 or len(changed) != 30:
        raise ValueError("本批範圍不一致：預期01/73/74三張重製、27色僅渲染、共30色改動；請核對manifest與settings")
    if missing != {27, 28, 29, 72}:
        raise ValueError(f"缺本批照片的色號與本輪基準不一致：{sorted(missing)}")
    baseline = read(REVIEW / "baseline.json")
    if not str(baseline.get("baseCommit", "")).startswith("701a64b"):
        raise ValueError("baseline.json 不是本輪701a64b基準")
    cards, normalized = [], []
    for material in palette:
        number, name = material["number"], material["name"]
        code = f"{number:02d}"
        audit, final = audits[number], finals[number]
        record = material_records[number]
        runtime = ROOT / f"images/materials/{code}.webp"
        if sha256(runtime) != record["afterSha256"]:
            raise ValueError(f"{code} runtime材質與manifest不符，請重新確認封裝")
        profile = settings["detailProfiles"].get(str(number))
        source_missing = number in missing
        kind = "regenerated" if number in regenerated else "rendered" if number in rendered_only else "retained"
        status = {"regenerated": "重製材質", "rendered": "調整渲染", "retained": "保留現況"}[kind]
        metadata = None
        if kind == "regenerated":
            metadata = read(REVIEW / f"generated/{code}.json")
            if metadata.get("number") != number or metadata.get("mode") != "built-in-imagegen":
                raise ValueError(f"{code} 生成紀錄的色號或模式不符")
            implementation = text(metadata.get("changes", "內建 imagegen 重製紋理密度，保留亮面反光。"))
        elif profile:
            ratio = profile["scale"]
            implementation = f"細節線性尺寸調至基準的 {ratio:.0%}（密度約 {1 / ratio:.1f} 倍），保留原有大範圍色彩與反光。"
            if profile.get("axis"):
                implementation += " 依各鞋型的鞋身軸線調整紋理方向。"
            if profile.get("sample"):
                implementation += " 微紋取自均勻區域，避免將亮帶複製成重複細線。"
        else:
            implementation = "保留本輪基準的材質與紋理設定。"
        if number == 0:
            implementation = "保留已確認的平滑亮白及亮膜反光。"
        elif number == 11:
            implementation = "保留已確認的細卡夢金與 0.5 比例，沒有回粗。"
        if source_missing:
            status = "缺本批實拍・保留"
            implementation = "本批沒有實拍，保留現況；未宣稱完成鞋舌尺度校準。"
            if number == 28:
                implementation += " 28 沿用先前使用者照片已接受的卡夢藍模擬。"
        artifacts = {"beforePreview": f"before-previews/{code}.webp", "afterPreview": f"previews/{code}.webp"}
        if not source_missing:
            artifacts["photo"] = f"../../research/materials/line-20261203/originals/{sources[number]}"
        for relative in artifacts.values():
            if not (OUT / relative).is_file():
                raise ValueError(f"{code} 對照圖片尚未就緒：{relative}")
        preview_hash = sha256(OUT / artifacts["afterPreview"])
        expected_hash = final.get("previewSha256")
        if expected_hash:
            # 獨立目視可使用另一個截圖目錄／WebP品質；核對實際被審核的證據檔。
            reviewed_preview = ROOT / final["preview"] if final.get("preview") else OUT / artifacts["afterPreview"]
            if not reviewed_preview.is_file() or sha256(reviewed_preview) != expected_hash:
                raise ValueError(f"{code} 目視證據檔與其紀錄雜湊不同，請重新複核")
        note = final_notes(final)
        if not note:
            raise ValueError(f"{code} 最終複核缺少說明，不能只以passed完成")
        reason = text(audit.get("observation", audit.get("sourceSupport", "")))
        density, direction = density_reason(audit), direction_reason(audit)
        recommendation = text(audit.get("recommendation", audit.get("suggestion", "")))
        limits = text(audit.get("uncertainty", audit.get("limitation", audit.get("confidence", ""))))
        photo = figure(artifacts["photo"], code, "LINE 實拍・鞋舌大小參考", "photo") if not source_missing else '<div class="missing">缺本批新實拍<br>保留既有設定，未作實體尺度認證</div>'
        audit_link = audit_sources[number]
        links = f'<a href="../../research/materials/tongue-scale-20261203/{audit_link}" target="_blank" rel="noopener">初審原始紀錄</a>'
        if metadata:
            links += f'<a href="../../research/materials/tongue-scale-20261203/generated/{code}.json" target="_blank" rel="noopener">內建 imagegen 完整提示</a>'
        render_record = {"baseScale": settings["baseTextureScales"].get(str(number), 1), "baseOffset": settings["baseTextureOffsets"].get(str(number), {"x": 0, "y": 0}), "detailProfile": profile}
        cards.append(f'''<article id="color-{code}" data-search="{code} {esc(name)}" data-changed="{str(number in changed).lower()}" data-missing="{str(source_missing).lower()}" data-kind="{kind}">
<div class="heading"><h2>{code}<small>{esc(name)}</small></h2><span class="badge">{esc(status)}</span></div><p class="note">{esc(implementation)}</p>
<div class="comparison">{photo}{figure(artifacts['beforePreview'],code,'基準 701a64b 上鞋')}{figure(artifacts['afterPreview'],code,'本次最終上鞋')}</div>
<p class="review"><strong>最終目視複核：</strong>{esc(note)}</p>
<div class="reasons"><details><summary>尺度與方向依據</summary><dl><dt>實拍／基準觀察</dt><dd>{esc(reason)}</dd><dt>密度</dt><dd>{esc(density)}</dd><dt>方向</dt><dd>{esc(direction)}</dd><dt>初審建議</dt><dd>{esc(recommendation)}</dd><dt>不確定性</dt><dd>{esc(limits)}</dd></dl></details><details><summary>本次設定與來源</summary><p>{'內建 imagegen 重製素材；單層渲染。' if metadata else '原生 SVG 分離細紋與大範圍反光；未重製材質。' if profile else '本輪保留。'}</p><pre>{esc(json.dumps(render_record,ensure_ascii=False,indent=2))}</pre><div class="links">{links}</div></details></div></article>''')
        normalized.append({"number": number, "name": name, "status": status, "kind": kind, "changed": number in changed, "missingReference": source_missing, "source": sources.get(number), "implementation": implementation, "densityReason": density, "directionReason": direction, "initialObservation": reason, "initialRecommendation": recommendation, "uncertainty": limits, "renderSettings": render_record, "finalReview": final, "passed": True, "artifacts": artifacts, "artifactSha256": {"beforePreview": sha256(OUT / artifacts["beforePreview"]), "afterPreview": preview_hash, "runtimeMaterial": record["afterSha256"]}})
    summary = {"date": "2026-12-03", "baseCommit": baseline["baseCommit"], "count": len(palette), "regenerated": len(regenerated), "renderedOnly": len(rendered_only), "changed": len(changed), "preserved": len(numbers - changed), "missingReferences": sorted(missing), "shoeAxisAngles": settings["shoeAxisAngles"], "finalReviewSource": "final-review.json", "materials": normalized}
    document = f'''<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>STORM 鞋舌尺度與方向逐色複核</title><style>{STYLE}</style></head><body>
<header><h1>鞋舌尺度 × 紋理方向</h1><p>LINE 色卡是鞋舌大小與位置的參考。本輪比較原照、基準 701a64b 與最終上鞋，分別檢查密度、後跟往鞋頭的走向、亮膜反光及平鋪接縫。</p>
<div class="stats"><span>56 色逐一複核</span><span>3 色重製素材</span><span>27 色調整渲染</span><span>共 30 色改動</span><span>4 色缺本批照片</span></div>
<p>01／73／74 以內建 imagegen 重製；其餘 27 色透過原生 SVG 調整細節，讓大範圍反光維持原尺度。00 亮白與 11 細卡夢保留。27／28／29／72 缺本批實拍，沿用既有設定；28 保留先前照片已接受的模擬。照片沒有尺，比例是視覺校準範圍；鞋蓋 B 不是完整鞋舌，不能當成毫米標尺。</p></header>
<div class="controls"><label>搜尋<input id="query" type="search" placeholder="編號或名稱，例如 35" autocomplete="off"></label><label>顯示<select id="filter"><option value="all">全部 56 色</option><option value="changed">本次 30 色改動</option><option value="regenerated">3 色重製素材</option><option value="rendered">27 色調整渲染</option><option value="missing">4 色缺本批實拍</option></select></label><output id="count" aria-live="polite"></output></div>
<main>{''.join(cards)}</main><footer>點圖可放大。此頁為本機審核報告；原照、提示及驗證紀錄保留於 research／test-results，原照不隨正式網站部署。</footer>
<script>const articles=[...document.querySelectorAll('article')];function filterRows(){{const q=document.querySelector('#query').value.trim().toLowerCase(),s=document.querySelector('#filter').value;let count=0;for(const a of articles){{const match=a.dataset.search.toLowerCase().includes(q)&&(s==='all'||s==='changed'&&a.dataset.changed==='true'||s==='missing'&&a.dataset.missing==='true'||s===a.dataset.kind);a.hidden=!match;if(match)count++;}}document.querySelector('#count').textContent=count+' 色';}}document.querySelector('#query').addEventListener('input',filterRows);document.querySelector('#filter').addEventListener('change',filterRows);filterRows();</script></body></html>'''
    # 所有資料與圖片通過檢查才寫出，錯誤時不覆寫既有完成報告。
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "index.html").write_text(document, encoding="utf-8")
    (REVIEW / "color-by-color.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Report ready: {len(palette)} colors, {len(regenerated)} regenerated, {len(rendered_only)} render-only, {len(missing)} missing references")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError) as error:
        print(f"無法建立鞋舌尺度報告：{error}", file=sys.stderr)
        sys.exit(1)

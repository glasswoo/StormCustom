// 依核可舊款模板產生 2048×1448 工廠單與 A/B/C luminance masks。
// 不更動線稿：門檻 flood fill 取各塊表面、補封閉字樣／鞋眼，再限深度描邊。
const fs = require("node:fs/promises");
const path = require("node:path");
const crypto = require("node:crypto");
const sharp = require("sharp");

const ROOT = path.resolve(__dirname, "..");
const REVIEW = path.join(ROOT, "research/templates/speed-legacy-v1");
const SOURCE = path.join(REVIEW, "speed-legacy-template-v1.png");
const SOURCE_SHA256 = "543102ef4ba23fd4bd7517674566dc6d7971a7790a6ea814b2bb2c056c058fb0";
const TEMPLATE = path.join(ROOT, "images/競速鞋參考圖片/競速鞋舊款選色單.png");
const OUT = path.join(ROOT, "images/generated-masks");
const W = 2048;
const H = 1448;
const N = W * H;
const SRC_W = 1491;
const SRC_H = 1055;
const CLAIM_DEPTH = 2;

// 以下座標均以核可原稿 1491×1055 標記，再映射至工廠單座標。
const ZONES = {
  A: { seeds: [[450, 820], [375, 520], [310, 640], [650, 755]], accepts: v => v >= 215, expectedArea: [110000, 220000] },
  B: { seeds: [[455, 680]], accepts: v => v >= 215, expectedArea: [25000, 70000] },
  C: { seeds: [[300, 570]], accepts: v => v >= 135 && v <= 220, expectedArea: [35000, 100000] },
};
const PROBES = {
  A: { toe: [783, 863], eyeletStrip: [610, 790], vamp: [480, 820], tongue: [650, 755], collar: [375, 520], behindBuckle: [310, 640] },
  B: { cover: [455, 680] },
  C: { heel: [300, 570] },
  fixed: { buckle: [250, 720], carbonHeel: [185, 735], sole: [735, 940], background: [875, 900], form: [1150, 600] },
};
const scaled = ([x, y]) => [Math.round(x * W / SRC_W), Math.round(y * H / SRC_H)];
const hash = bytes => crypto.createHash("sha256").update(bytes).digest("hex");

function eachNeighbor(i, visit) {
  const x = i % W;
  if (x) visit(i - 1);
  if (x < W - 1) visit(i + 1);
  if (i >= W) visit(i - W);
  if (i < N - W) visit(i + W);
}

function flood(data, seeds, accepts) {
  const mask = new Uint8Array(N);
  const queue = new Int32Array(N);
  let tail = 0;
  for (const point of seeds) {
    const [x, y] = scaled(point);
    const i = y * W + x;
    if (!accepts(data[i])) throw new Error(`種子點 ${point} 亮度 ${data[i]} 不合門檻`);
    if (!mask[i]) { mask[i] = 1; queue[tail++] = i; }
  }
  for (let head = 0; head < tail; head++) {
    eachNeighbor(queue[head], i => {
      if (!mask[i] && accepts(data[i])) { mask[i] = 1; queue[tail++] = i; }
    });
  }
  return mask;
}

function fillHoles(mask) {
  const outside = new Uint8Array(N);
  const queue = new Int32Array(N);
  let tail = 0;
  const add = i => { if (!mask[i] && !outside[i]) { outside[i] = 1; queue[tail++] = i; } };
  for (let x = 0; x < W; x++) { add(x); add(N - W + x); }
  for (let y = 0; y < H; y++) { add(y * W); add(y * W + W - 1); }
  for (let head = 0; head < tail; head++) eachNeighbor(queue[head], add);
  let count = 0;
  for (let i = 0; i < N; i++) if (!mask[i] && !outside[i]) { mask[i] = 1; count++; }
  return count;
}

async function main() {
  const source = await fs.readFile(SOURCE);
  if (hash(source) !== SOURCE_SHA256) throw new Error("核可模板 SHA256 不符，停止產生遮罩");
  const template = await sharp(source).resize(W, H, { fit: "fill", kernel: "lanczos3" }).png({ compressionLevel: 9 }).toBuffer();
  const luma = await sharp(template).grayscale().raw().toBuffer();
  const fills = {};
  const report = { source: path.relative(ROOT, SOURCE), sourceSha256: SOURCE_SHA256, width: W, height: H, claimDepth: CLAIM_DEPTH, zones: {}, probes: {}, files: {} };
  for (const [zone, definition] of Object.entries(ZONES)) {
    const mask = flood(luma, definition.seeds, definition.accepts);
    const coreArea = mask.reduce((sum, value) => sum + value, 0);
    if (coreArea < definition.expectedArea[0] || coreArea > definition.expectedArea[1]) throw new Error(`${zone} 區面積異常 ${coreArea}`);
    const holes = fillHoles(mask);
    fills[zone] = mask;
    report.zones[zone] = { coreArea, holes, seeds: definition.seeds.map(scaled) };
  }

  // 共享輪廓採單一 owner，最多延伸兩像素；禁止讓兩個區域重疊。
  const keys = Object.keys(fills);
  const owner = new Int8Array(N).fill(-1);
  for (let z = 0; z < keys.length; z++) for (let i = 0; i < N; i++) if (fills[keys[z]][i]) {
    if (owner[i] !== -1) throw new Error(`分區核心重疊 ${i}`);
    owner[i] = z;
  }
  for (let depth = 0; depth < CLAIM_DEPTH; depth++) {
    const claimed = [];
    for (let i = 0; i < N; i++) if (owner[i] !== -1) eachNeighbor(i, n => {
      if (owner[n] === -1 && luma[n] < 215) claimed.push([n, owner[i]]);
    });
    for (const [i, z] of claimed) if (owner[i] === -1) owner[i] = z;
  }

  const outputs = {};
  for (let z = 0; z < keys.length; z++) {
    const pixels = Buffer.alloc(N);
    let area = 0;
    for (let i = 0; i < N; i++) if (owner[i] === z) { pixels[i] = 255; area++; }
    // 柔邊後再限於 owner 內，因此輸出的非零範圍仍完全互斥。
    const blurred = await sharp(pixels, { raw: { width: W, height: H, channels: 1 } }).blur(0.5).grayscale().raw().toBuffer();
    for (let i = 0; i < N; i++) if (owner[i] !== z) blurred[i] = 0;
    outputs[keys[z]] = blurred;
    report.zones[keys[z]].finalArea = area;
    let minX = W, minY = H, maxX = 0, maxY = 0;
    for (let i = 0; i < N; i++) if (blurred[i]) {
      const x = i % W, y = Math.floor(i / W);
      minX = Math.min(minX, x); minY = Math.min(minY, y);
      maxX = Math.max(maxX, x); maxY = Math.max(maxY, y);
    }
    report.zones[keys[z]].bounds = { minX, minY, maxX, maxY };
  }
  if (report.zones.C.bounds.maxX >= 750 || report.zones.C.bounds.maxY >= 1000) throw new Error("C 區外漏至後跟以外");
  for (const [zone, probes] of Object.entries(PROBES)) {
    report.probes[zone] = {};
    for (const [name, point] of Object.entries(probes)) {
      const [x, y] = scaled(point);
      const i = y * W + x;
      const values = Object.fromEntries(keys.map(key => [key, outputs[key][i]]));
      if (zone === "fixed" ? Object.values(values).some(v => v !== 0) : values[zone] !== 255) throw new Error(`驗證點失敗 ${zone}.${name}: ${JSON.stringify(values)}`);
      report.probes[zone][name] = { x, y, values };
    }
  }
  let overlaps = 0;
  for (let i = 0; i < N; i++) if (keys.filter(key => outputs[key][i] > 0).length > 1) overlaps++;
  if (overlaps) throw new Error(`遮罩非零像素重疊 ${overlaps}`);
  report.nonzeroOverlapPixels = overlaps;
  await fs.writeFile(TEMPLATE, template);
  report.files[path.relative(ROOT, TEMPLATE)] = hash(template);
  for (const zone of keys) {
    const bytes = await sharp(outputs[zone], { raw: { width: W, height: H, channels: 1 } }).png({ compressionLevel: 9 }).toBuffer();
    const target = path.join(OUT, `speed-legacy-${zone}.png`);
    await fs.writeFile(target, bytes);
    report.files[path.relative(ROOT, target)] = hash(bytes);
  }

  // 診斷圖用與 runtime 相同的底色×線稿乘色，供人工核對邊界與固定區。
  const { data: rgb } = await sharp(template).removeAlpha().raw().toBuffer({ resolveWithObject: true });
  const colors = [[30, 160, 255], [250, 75, 90], [75, 215, 105]];
  for (let i = 0; i < N; i++) {
    const z = owner[i];
    if (z < 0) continue;
    const alpha = outputs[keys[z]][i] / 255;
    for (let c = 0; c < 3; c++) rgb[i * 3 + c] = Math.round(rgb[i * 3 + c] * (1 - alpha + alpha * colors[z][c] / 255));
  }
  await sharp(rgb, { raw: { width: W, height: H, channels: 3 } }).png().toFile(path.join(REVIEW, "mask-diagnostic.png"));
  await fs.writeFile(path.join(REVIEW, "mask-qa.json"), JSON.stringify(report, null, 2) + "\n");
  console.log(JSON.stringify(report.zones, null, 2));
  console.log("舊款模板與遮罩產生完成，非零像素重疊：0");
}
main().catch(error => { console.error(error); process.exitCode = 1; });

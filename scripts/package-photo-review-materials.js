// 僅將已目視複核的 imagegen 原檔轉為 runtime 格式，不額外調色或添加反光。
const fs = require('node:fs/promises');
const path = require('node:path');
const crypto = require('node:crypto');
const {execFileSync} = require('node:child_process');
const sharp = require('sharp');
const root = path.resolve(__dirname, '..');
const review = path.join(root, 'research/materials/photo-review-20261203');
const canonical = path.join(root, 'research/materials/line-20261203');
const regenerated = [1,2,4,5,6,8,12,16,19,23,30,33,34,35,36,37,38,40,43,47,51,55,58,60,61,65,66,68,69,70,73,74,75];
const sha = b => crypto.createHash('sha256').update(b).digest('hex');

async function main() {
  try {
    await fs.access(path.join(root, 'research/materials/tongue-scale-20261203/manifest.json'));
    throw new Error('已有較新的鞋舌尺度版本，請改用 node scripts/package-tongue-scale-materials.js，避免覆蓋新版素材');
  } catch (error) {
    if (error.code !== 'ENOENT') throw error;
  }
  const inputs = [];
  // 整批驗證後才寫入，缺圖或來源不符時不留下半批更新。
  const sourceMap = JSON.parse(await fs.readFile(path.join(canonical, 'source-map.json')));
  for (const number of regenerated) {
    const code = String(number).padStart(2, '0');
    const image = path.join(review, 'generated', `${code}.png`);
    const metadata = JSON.parse(await fs.readFile(path.join(review, 'generated', `${code}.json`)));
    const dimensions = await sharp(image).metadata();
    if (dimensions.width !== dimensions.height || dimensions.width < 720) throw new Error(`${code}: 圖片需為至少720px的正方形`);
    if (metadata.number !== number || metadata.mode !== 'built-in-imagegen' || !metadata.prompt || !metadata.visualCheck) throw new Error(`${code}: 生成紀錄不完整`);
    if (path.basename(metadata.sourceFile) !== sourceMap.find(x => x.number === number).file) throw new Error(`${code}: 原照對照不符`);
    inputs.push({number, code, image, metadata});
  }
  await fs.mkdir(path.join(review, 'before', 'generated'), {recursive: true});
  for (const {code, image, metadata} of inputs) {
    const target = path.join(canonical, 'generated', `${code}.png`);
    const backup = path.join(review, 'before', 'generated', `${code}.png`);
    try {await fs.copyFile(target, backup, require('node:fs').constants.COPYFILE_EXCL);} catch (e) {if (e.code !== 'EEXIST') throw e;}
    await fs.copyFile(image, target);
    await fs.writeFile(path.join(canonical, 'generated', `${code}.json`), JSON.stringify(metadata, null, 2) + '\n');
  }
  execFileSync(process.execPath, [path.join(root, 'scripts/package-line-materials.js')], {cwd: root, stdio: 'inherit'});
  const palette = JSON.parse(await fs.readFile(path.join(root, 'images/materials/colors.json')));
  const beforePalette = JSON.parse(await fs.readFile(path.join(review, 'before/colors.json')));
  const materials = [];
  for (const item of palette) {
    const file = `${String(item.number).padStart(2, '0')}.webp`;
    const before = await fs.readFile(path.join(review, 'before/materials', file));
    const after = await fs.readFile(path.join(root, item.image));
    if (!regenerated.includes(item.number) && sha(before) !== sha(after)) throw new Error(`${file}: 非重製材質不應改變`);
    materials.push({number:item.number, name:item.name, regenerated:regenerated.includes(item.number), beforeSha256:sha(before), afterSha256:sha(after), beforeColor:beforePalette.find(x=>x.number===item.number).color, color:item.color, bytes:after.length});
  }
  await fs.writeFile(path.join(review, 'manifest.json'), JSON.stringify({date:'2026-12-03',mode:'built-in-imagegen',baseCommit:'7ed6fca',regenerated,size:[720,720],webpQuality:88,materials}, null, 2) + '\n');
  console.log(`已整合 ${regenerated.length} 張重製材質；其餘 ${materials.length-regenerated.length} 張檔案保持原樣`);
}
main().catch(e=>{console.error(e);process.exitCode=1;});

// 將已逐張檢查的 imagegen 輸出轉為站台材質；只做格式／尺寸轉換，不重新合成紋理。
const fs = require('node:fs/promises');
const path = require('node:path');
const crypto = require('node:crypto');
const sharp = require('sharp');

const root = path.resolve(__dirname, '..');
const sourceDir = path.join(root, 'research/materials/line-20261203');
const materialDir = path.join(root, 'images/materials');
const sha = (bytes) => crypto.createHash('sha256').update(bytes).digest('hex');

async function main() {
  const palette = JSON.parse(await fs.readFile(path.join(materialDir, 'colors.json'), 'utf8'));
  const sourceMap = JSON.parse(await fs.readFile(path.join(sourceDir, 'source-map.json'), 'utf8'));
  const supported = sourceMap.filter(({number}) => palette.some((entry) => entry.number === number));
  if (supported.length !== 52 || new Set(supported.map(({number}) => number)).size !== 52) {
    throw new Error('本批必須對應 52 個現有色號');
  }
  // 先驗證整批來源，避免少圖時只更新到一半。
  for (const {number, file} of supported) {
    const code = String(number).padStart(2, '0');
    await fs.access(path.join(sourceDir, 'originals', file));
    const metadata = await sharp(path.join(sourceDir, 'generated', `${code}.png`)).metadata();
    if (metadata.width !== metadata.height) throw new Error(`${code} 不是方形材質`);
  }
  const manifest = [];
  for (const {number, file} of supported) {
    const code = String(number).padStart(2, '0');
    const input = await fs.readFile(path.join(sourceDir, 'generated', `${code}.png`));
    const output = await sharp(input).rotate().resize(720, 720).toColourspace('srgb').webp({quality: 88}).toBuffer();
    const stats = await sharp(output).stats();
    const color = '#' + stats.channels.slice(0, 3).map(({mean}) => Math.round(mean).toString(16).padStart(2, '0')).join('');
    const entry = palette.find((entry) => entry.number === number);
    entry.color = color;
    await fs.writeFile(path.join(materialDir, `${code}.webp`), output);
    manifest.push({number, name: entry.name, original: file, originalSha256: sha(await fs.readFile(path.join(sourceDir, 'originals', file))), generatedSha256: sha(input), material: `${code}.webp`, materialSha256: sha(output), color, bytes: output.length});
  }
  await fs.writeFile(path.join(materialDir, 'colors.json'), JSON.stringify(palette, null, 2) + '\n');
  await fs.writeFile(path.join(sourceDir, 'manifest.json'), JSON.stringify({date: '2026-12-03', mode: 'built-in-imagegen', size: [720,720], webpQuality:88, preservedNumbers:[27,28,29,72], referenceOnlyNumbers:[48], materials:manifest}, null, 2) + '\n');
  console.log(`已更新 ${manifest.length} 張材質及代表色，共 ${manifest.reduce((sum,x)=>sum+x.bytes,0)} bytes`);
}
main().catch((error) => { console.error(error); process.exitCode = 1; });

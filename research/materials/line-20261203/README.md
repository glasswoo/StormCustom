# LINE 色卡材質校對（2026-12-03）

最新狀態：後續依使用者要求重新逐色檢查拍攝光感，33色再次重製、9色調整上鞋紋理比例。最新逐色紀錄、完整提示與驗證請見 `../photo-review-20261203/README.md`。本資料夾 `generated/NN.png`／JSON 與 `manifest.json` 已同步選用新版，確保原打包腳本不會覆蓋回舊圖；`visual-review.json` 為當時首版歷史記錄。

從使用者指定的 LINE 目前對話下載 53 張色卡原圖，依照片中的數字逐張建立 `source-map.json`。52 張對應現有供應色號；48 僅保存參考，不新增到 palette。27、28、29、72 沒有新參考圖，保留原有材質。

`source-audit.json` 記錄實拍與舊材質的差異。`generated/NN.json` 保存每張內建 imagegen 的完整提示、來源及產生結果位置。原照 `originals/`、修改前版本 `before/`、高解析生成圖 `generated/*.png` 均在本機保存，由此目錄 `.gitignore` 排除，不部署。

重製要求：保留實拍色調、卡夢織紋／髮絲／水滴／鱷魚／藤紋與表面光澤，移除編號貼紙、手寫字、手部、背景、樣品外緣與燈管倒影，產出滿版方形材質。每張先目視檢查，再以 `node scripts/package-line-materials.js` 轉成 `images/materials/NN.webp`。720×720、sRGB、WebP q88；`colors.json` 的代表色由成品平均 RGB 同步，`manifest.json` 記錄來源與輸出的 SHA256。

照片沒有色彩校正參考，拍攝光源、角度與螢幕會影響觀感；本次為外觀模擬，不宣稱儀器校色或真實物理材質參數。

本機比較頁與驗證結果：`test-results/line-materials-20261203/index.html`（原照／修改前／修改後／實際上鞋），測試資料不部署。

## 00 亮白後續修正

使用者指出首版 00 看起來偏霧面。依同張原照重新生成：減弱粗微紋與奶油色偏色，保留平滑白色亮膜及兩道清楚的帶狀反光。仍使用內建 imagegen，完整提示已更新於 `generated/00.json`，輸出為 `images/materials/00.webp`，其他 55 色材質不變。

首版備份與本次複核記錄位於 `revisions/00-gloss-v2/`；原 `visual-review.json` 保留為首版歷史記錄，00 最新結論以該修訂的 `review.json` 為準。上鞋／列印與匯出驗證位於 `test-results/white-gloss-20261203/`。

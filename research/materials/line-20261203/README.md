# LINE 色卡材質校對（2026-12-03）

從使用者指定的 LINE 目前對話下載 53 張色卡原圖，依照片中的數字逐張建立 `source-map.json`。52 張對應現有供應色號；48 僅保存參考，不新增到 palette。27、28、29、72 沒有新參考圖，保留原有材質。

`source-audit.json` 記錄實拍與舊材質的差異。`generated/NN.json` 保存每張內建 imagegen 的完整提示、來源及產生結果位置。原照 `originals/`、修改前版本 `before/`、高解析生成圖 `generated/*.png` 均在本機保存，由此目錄 `.gitignore` 排除，不部署。

重製要求：保留實拍色調、卡夢織紋／髮絲／水滴／鱷魚／藤紋與表面光澤，移除編號貼紙、手寫字、手部、背景、樣品外緣與燈管倒影，產出滿版方形材質。每張先目視檢查，再以 `node scripts/package-line-materials.js` 轉成 `images/materials/NN.webp`。720×720、sRGB、WebP q88；`colors.json` 的代表色由成品平均 RGB 同步，`manifest.json` 記錄來源與輸出的 SHA256。

照片沒有色彩校正參考，拍攝光源、角度與螢幕會影響觀感；本次為外觀模擬，不宣稱儀器校色或真實物理材質參數。

本機比較頁與驗證結果：`test-results/line-materials-20261203/index.html`（原照／修改前／修改後／實際上鞋），測試資料不部署。

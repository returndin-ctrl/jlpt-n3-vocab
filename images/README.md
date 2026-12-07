# N3 單字字卡圖片

每個單字一張 jpg，檔名為單字 id zero-padded 到 4 位（e.g. id=1 → `0001.jpg`）。

## 生成任務（給 Codex 等圖像生成工具）

- Prompt 清單：根目錄的 `image-prompts.json`
- 本次先做前 100 張（id 1 ~ 100）
- 輸出尺寸：512×512 jpg
- 放在這個資料夾 `images/` 底下
- 風格：見 prompts 檔的 `style_prefix`（flat minimalist illustration, soft pastel palette, Japanese textbook aesthetic）
- 禁止元素：見 `negative`（不要出現任何文字、商標、照片風）

## 命名規則

- `0001.jpg` ~ `0100.jpg`：前 100 字
- app 端若找不到對應檔案，自動 fallback 到 emoji（不會壞掉），所以可以分批交付

## 使用方式

請跑 `scripts/generate_images.py`（詳見 `scripts/README.md`）。該腳本會：

1. 讀根目錄的 `image-prompts.json`
2. 對每個 id 呼叫 OpenAI `gpt-image-1` 生圖
3. 存到 `images/{id:04d}.jpg`
4. 已存在的檔案跳過，可中斷重跑

```bash
pip install openai pillow
export OPENAI_API_KEY=sk-...
python scripts/generate_images.py                 # 預設 id 1~100
python scripts/generate_images.py --start 1 --end 50
```

app 在 `index.html` 內以下片段載入：

```js
const idStr = String(w.id).padStart(4, '0');
const imgPath = `images/${idStr}.jpg`;
```

image onload 成功 → 顯示圖片；onerror → 退回顯示該單字的 emoji。

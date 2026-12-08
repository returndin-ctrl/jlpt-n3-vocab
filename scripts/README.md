# scripts/

> ⚠️ **教訓（2026-12-08 事件）**
>
> 批次生圖**一定要用專用 API key**，絕對不要跟生產環境共用。
>
> 2026-12-07 用 `~/.claude/history.jsonl` 裡的 Gemini key 一口氣跑 98 張字卡，把那把 key 整天 free tier 的額度用光（圖片模型雖有自己的配額，但 output tokens / 請求數會算進全域 TPD/RPD）。結果 `food-safety-app` Cloudflare Worker 隔天用同一把 key 查食安 → 拿不到 free tier → 被迫觸發計費，使用者被迫去 AI Studio 加值。
>
> **規則**：
> 1. 要跑大批次前，先在 [AI Studio](https://aistudio.google.com/apikey) 開一把**獨立的 key**（甚至獨立 project / 帳號），只給這個 repo 用
> 2. Key 放在 `.env.local`（進 `.gitignore`），**不要**跟其他 app 的 key 共用
> 3. 跑之前先想一下：這把 key 還有誰在用？額度被吃光的話會波及哪些服務？
> 4. 大批次跑之前用 1-5 張試水溫，確認品質 + 計費行為才全速

## 兩個腳本

- `generate_images.py` — OpenAI `gpt-image-1`（付費）
- `generate_images_gemini.py` — Google Gemini `gemini-2.5-flash-image`（**有 free tier，但額度全家共用**，見上面警告）

---

## generate_images.py (OpenAI)

批次用 OpenAI `gpt-image-1` 幫 N3 單字卡產圖。

### 先裝

```bash
pip install openai pillow
export OPENAI_API_KEY=sk-...   # 你的 OpenAI key
```

### 跑

```bash
# 預設：id 1~100，medium 品質
python scripts/generate_images.py

# 自訂範圍
python scripts/generate_images.py --start 1 --end 50

# 高品質（貴 ~4 倍）
python scripts/generate_images.py --quality high

# 覆蓋已有檔案
python scripts/generate_images.py --overwrite
```

### 成本估計（gpt-image-1）

| 品質 | 每張約 | 100 張約 |
|------|--------|---------|
| low | $0.01 | $1 |
| medium | $0.04 | $4 |
| high | $0.17 | $17 |

### 特性

- **可中斷重跑**：已存在的 `images/{id:04d}.jpg` 預設跳過，用 `--overwrite` 才會重畫
- **自動重試**：遇到 rate limit / 連線問題會指數退避重試 3 次
- **一張一張輸出**：跑到哪就存到哪，不會卡在最後才寫檔
- **自動轉 jpg**：API 回 PNG，腳本會用 Pillow 轉 jpg quality=88

### 跑完別忘了

```bash
git add images/ && git commit -m "Add N3 vocab card images 1-100" && git push
```

---

## generate_images_gemini.py (Gemini)

批次用 Google `gemini-2.5-flash-image` 幫 N3 單字卡產圖。**看上面的教訓再跑**。

### 先裝

```bash
pip install google-genai pillow
export GEMINI_API_KEY=AIza...   # 專用 key，不要跟其他 app 共用
```

### 跑

```bash
python scripts/generate_images_gemini.py                # 預設 id 1~5
python scripts/generate_images_gemini.py --start 1 --end 100
```

### 特性

- 走 Developer API `generate_content` 路徑（AI Studio 免費 key 可用）
- 遇 429 / quota 自動 break
- 其餘同 OpenAI 版本（可中斷重跑、自動轉 jpg）

### 已知陷阱

- `generate_images` + Imagen 3 **只開放給 Vertex / Enterprise**，Developer API key 用不了
- 圖片生成走 `gemini-2.5-flash-image`，一次只能產 1 張
- **一把 key 跑 100 張會把當日 free tier 用光**，共用的 key 要小心


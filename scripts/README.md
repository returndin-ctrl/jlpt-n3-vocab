# scripts/

## generate_images.py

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

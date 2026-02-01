# Simple 3D Map Order Service / 簡易 3D 地圖訂購服務（繁體中文）

## English 🇺🇸

Provides a simple map-poster ordering web UI with location search and map preview, creates orders stored in Firestore, and initiates Stripe Checkout for payments. Contains a minimal entrypoint and dependency list so you can run locally or push to GitHub.

**Status:** Starter project

**Contents**
- `main.py` — service entrypoint
- `requirements.txt` — Python dependencies
- `.env` — environment variables (do not commit secrets)

**Prerequisites**
- Python 3.8+
- Git

**Setup**
1. Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Configure environment variables: copy or edit the `.env` file in the repository root. Keep secrets out of Git.

**Run**

```bash
python main.py
```

This will run the minimal example service. Adjust commands if your app uses a different runner (Flask, FastAPI, etc.).

**Files**
- [main.py](main.py) — main script to run the service
- [requirements.txt](requirements.txt) — dependency list
- [.env](.env) — environment variables for local runs

**Development**
- Make a feature branch: `git checkout -b feat/your-change`
- Commit small, focused changes and open a pull request for review.

---

## Deployment — Google Cloud Run / 部署至 Google Cloud Run

This project can be deployed to Google Cloud Run as a container. Below are minimal steps to build and deploy using `gcloud` and Cloud Build. Replace `PROJECT_ID`, `REGION`, `SERVICE_NAME`, and `IMAGE_NAME` with your values.

1. Build and push an image (Cloud Build):

```bash
gcloud builds submit --tag gcr.io/PROJECT_ID/IMAGE_NAME
```

2. Deploy to Cloud Run:

```bash
gcloud run deploy SERVICE_NAME \
  --image gcr.io/PROJECT_ID/IMAGE_NAME \
  --platform managed \
  --region REGION \
  --allow-unauthenticated
```

- To set environment variables during deploy use `--set-env-vars KEY=VALUE` or configure them in the Cloud Run console.
- For secrets, use Secret Manager and mount or inject them at deploy time.
- If you prefer building locally use `docker build -t gcr.io/PROJECT_ID/IMAGE_NAME .` then `docker push`.

If you don't have a `Dockerfile` yet, a minimal one is included in the repository to run `main.py`.

### Endpoints / URLs


- GET / — Web UI: map search, preview and order form.
- POST /order/create — Create an order. Accepts JSON payload with fields: `localisation`, `mapStyle`, `size`, `line1`, `line2`, `zoom`, `center` (lat/lng), and `bounds`. Saves order to Firestore and returns `{ "order_id": ..., "checkout_url": ... }` where `checkout_url` is a Stripe Checkout session URL.
- GET /success?order_id=... — Payment success callback. Updates the order status to `PAID` in Firestore and shows a confirmation page.
- GET /order_map?lat=&lng=&zoom= — (Admin only) Optional: display a map centered at the provided coordinates. Requires HTTP Basic auth using `ADMIN_USERNAME`/`ADMIN_PASSWORD`.
- GET /orders — (Admin) An orders listing endpoint (currently commented/out-of-the-box). When enabled it requires HTTP Basic auth using `ADMIN_USERNAME`/`ADMIN_PASSWORD`.








## 繁體中文 🇹🇼

此專案提供一個簡易的地圖海報訂購 Web 介面，支援地點搜尋與地圖預覽、建立訂單並儲存至 Firestore，且透過 Stripe Checkout 進行付款流程。包含最小啟動程式與相依套件清單，方便在本地執行或部署至 GitHub。

**狀態：** 初始專案

**內容**
- `main.py` — 服務進入點
- `requirements.txt` — Python 相依套件
- `.env` — 環境變數（請勿將機密資訊提交到版本控制）

**前置條件**
- Python 3.8 以上
- Git

**設定**
1. 建立並啟用虛擬環境：

```bash
python3 -m venv .venv
source .venv/bin/activate
```

2. 安裝相依套件：

```bash
pip install -r requirements.txt
```

3. 配置環境變數：在專案根目錄複製或編輯 `.env` 檔案，請勿將機密資訊推到 Git。

**執行**

```bash
python main.py
```

此命令會啟動示範服務。若您使用其他伺服器框架（如 Flask、FastAPI 等），請相應調整執行方式。

**檔案**
- [main.py](main.py) — 主程式
- [requirements.txt](requirements.txt) — 相依套件清單
- [.env](.env) — 本機測試用環境變數

**開發流程**
- 建立功能分支：`git checkout -b feat/your-change`
- 提交小而明確的變更，並開 PR 請同儕審查。

---


此專案可作為容器部署到 Google Cloud Run。以下是使用 `gcloud` 與 Cloud Build 的簡要建置與部署步驟，請將 `PROJECT_ID`、`REGION`、`SERVICE_NAME`、`IMAGE_NAME` 替換為您的值。

1. 使用 Cloud Build 建置並推送映像檔：

```bash
gcloud builds submit --tag gcr.io/PROJECT_ID/IMAGE_NAME
```

2. 部署到 Cloud Run：

```bash
gcloud run deploy SERVICE_NAME \
  --image gcr.io/PROJECT_ID/IMAGE_NAME \
  --platform managed \
  --region REGION \
  --allow-unauthenticated
```

- 部署時設定環境變數可使用 `--set-env-vars KEY=VALUE`，或在 Cloud Run 控制台中設定。
- 機密資訊建議使用 Secret Manager，並在部署時注入或掛載。
- 若要在本機建置，使用 `docker build -t gcr.io/PROJECT_ID/IMAGE_NAME .` 然後 `docker push`。

---

### Endpoints / URLs

- GET / — Web UI：地點搜尋、地圖預覽與訂單表單。
- POST /order/create — 建立訂單。接收 JSON（包含 `localisation`, `mapStyle`, `size`, `line1`, `line2`, `zoom`, `center`（lat/lng）, `bounds`），將訂單儲存至 Firestore，並回傳 `{ "order_id": ..., "checkout_url": ... }`（`checkout_url` 為 Stripe Checkout 連結）。
- GET /success?order_id=... — 付款成功回呼，會將訂單狀態更新為 `PAID` 並顯示確認頁面。
- GET /order_map?lat=&lng=&zoom= — （管理員限定）顯示以提供座標為中心的地圖。需使用 `ADMIN_USERNAME` / `ADMIN_PASSWORD` 的 HTTP Basic 驗證。
- GET /orders — （管理員用）訂單清單路由（目前為註解或未啟用）。啟用時需使用 `ADMIN_USERNAME` / `ADMIN_PASSWORD` 的 HTTP Basic 驗證。



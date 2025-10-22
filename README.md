# Mock Backend Server

## 專案說明

此專案是一個使用 FastAPI 建置的模擬後端伺服器，主要目的是為了提供給 `pytestDemo` 專案進行自動化測試。

它模擬了標準的後端服務功能，包括使用者認證、項目管理以及 WebSocket 通訊。

## 主要功能

-   **使用者認證**: 提供使用者註冊與登入 (JWT Token)。
-   **使用者管理**: 更新使用者資訊。
-   **項目 (Item) 管理**: 提供項目讀取 (Read) 功能。
-   **WebSocket**: 提供即時通訊的端點。
-   **Docker 化**: 支援透過 Docker 容器化部署。

## 技術棧

-   **後端框架**: [FastAPI](https://fastapi.tiangolo.com/)
-   **通訊協定**: HTTP, WebSocket
-   **非同步伺服器**: [Uvicorn](https://www.uvicorn.org/)
-   **依賴管理**: [uv](https://github.com/astral-sh/uv) & `pyproject.toml`
-   **容器化**: [Docker](https://www.docker.com/)
-   **資料庫**: SQLite

---

## 環境設定與執行

您可以選擇透過本地環境或 Docker 來執行此專案。

### 方法一：本地環境執行

**1. 前置需求**

-   Python 3.11+
-   安裝 `uv` (推薦使用官方指令):
    ```powershell
    powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
    ```

**2. 安裝依賴**

在專案根目錄下，執行以下指令安裝所有必要的套件。`uv` 會讀取 `pyproject.toml` 並利用 `uv.lock` (如果存在) 來快速安裝。

```bash
uv sync
```

**3. 執行伺服器**

執行以下指令來啟動本地開發伺服器：

```bash
uv run uvicorn app.main:app --reload
```

伺服器將會在 `http://localhost:8000` 上運行。

### 方法二：Docker 環境執行

**1. 前置需求**

-   Docker

**2. 建置 Docker 映像**

在專案根目錄下，執行以下指令來建置映像：

```bash
docker build -t mock-server .
```

**3. 執行 Docker 容器**

執行以下指令來啟動容器：

```bash
docker run -d -p 8000:8000 -e SECRET_KEY="秘密金鑰" mock-server
```

**重要提示：** 應用程式需要一個 `SECRET_KEY` 環境變數來運行。請將 `"秘密金鑰"` 替換為一個長且隨機的字串。為了安全起見，請勿將此金鑰硬編碼在 `Dockerfile` 或版本控制中。

伺服器將會在 `http://localhost:8000` 上運行。

---

## API 文件

當伺服器成功執行後，您可以透過以下路徑訪問自動產生的 API 文件：

-   **Swagger UI**: [http://localhost:8000/docs](http://localhost:8000/docs)
-   **ReDoc**: [http://localhost:8000/redoc](http://localhost:8000/redoc)

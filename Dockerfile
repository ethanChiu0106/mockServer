# --- 第一階段：建置器 (Builder) ---
# 使用官方的 uv 映像檔，其中已包含 uv 和 Python
FROM ghcr.io/astral-sh/uv:python3.11-trixie-slim AS builder

# 1. 建立虛擬環境並安裝依賴
#    - 設定 UV_CACHE_DIR 和 PIP_CACHE_DIR 可以讓 Docker 在建置時快取下載的套件
#    - --mount=type=cache... 會將這個快取目錄掛載到 Docker 的快取中
WORKDIR /app
COPY pyproject.toml uv.lock* ./
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=cache,target=/root/.cache/pip \
    uv sync --no-cache --verbose

# 2. 複製應用程式原始碼
COPY . .


# --- 第二階段：最終產品 (Final) ---
# 從一個乾淨的 Python 基礎映像檔開始
FROM python:3.11-slim

# 1. 建立一個低權限的應用程式使用者
#    --no-create-home: 不需要為此使用者建立 home 目錄
#    --shell /bin/false: 此使用者無法登入 shell，更安全
RUN useradd --no-create-home --shell /bin/false appuser

# 2. 設定工作目錄
WORKDIR /app

# 3. 從建置器階段複製虛擬環境和應用程式
COPY --from=builder /app/.venv ./.venv
COPY --from=builder /app/app ./app

# 4. 設定環境變數，讓系統能找到 venv 中的執行檔
ENV PATH="/app/.venv/bin:${PATH}"

# 5. 將工作目錄的所有權變更為 appuser
RUN chown -R appuser:appuser /app

# 6. 切換到 appuser
USER appuser

# 7. 開放埠號
EXPOSE 8000

# 8. 設定啟動指令
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

#!/usr/bin/env bash
# ==============================================================================
# HarukazeCockpit - 一键全栈启动脚本 (start.sh)
#
# 功能说明:
#   1. 检查必要环境依赖 (Docker, uv, Node/npm)
#   2. 启动 PostgreSQL 16 数据库容器并等待健康就绪
#   3. 执行 Alembic 数据库迁移 (补齐 change_runs 表与最新版本)
#   4. 后台启动 FastAPI 后端服务 (端口 8000，记录 PID 至 .backend.pid)
#   5. 启动/复用 Vite 前端开发服务器 (端口 5173，记录 PID 至 .frontend.pid)
#   6. 打印就绪横幅与快速访问链接
# ==============================================================================

set -euo pipefail

# 切换至项目根目录
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${PROJECT_ROOT}"

export PATH="${HOME}/.local/bin:${PATH}"

echo "============================================================"
echo "  🚀 HarukazeCockpit 全栈启动引导程序"
echo "============================================================"

# 1. 检查基础环境依赖
echo "==> [1/5] 检查系统环境与基础工具..."
MISSING_TOOLS=()
command -v docker >/dev/null 2>&1 || MISSING_TOOLS+=("docker")
command -v uv >/dev/null 2>&1 || MISSING_TOOLS+=("uv (请通过 curl -LsSf https://astral.sh/uv/install.sh | sh 安装)")
command -v node >/dev/null 2>&1 || MISSING_TOOLS+=("node")
command -v npm >/dev/null 2>&1 || MISSING_TOOLS+=("npm")

if [ ${#MISSING_TOOLS[@]} -ne 0 ]; then
  echo "❌ 缺少必要依赖工具: ${MISSING_TOOLS[*]}"
  exit 1
fi
echo "    ✔ Docker, uv, Node, npm 检查通过"

# 初始化存储与日志目录并确保权限
mkdir -p "${PROJECT_ROOT}/data/logs" "${PROJECT_ROOT}/data/storage/openbao" "${PROJECT_ROOT}/data/storage/postgres"
chmod 777 "${PROJECT_ROOT}/data/storage/openbao" 2>/dev/null || true

# 自动自愈: 检查并安装前端依赖 (全新设备初次克隆)
if [ ! -d "${PROJECT_ROOT}/src/frontend/node_modules" ]; then
  echo "    ⚠ 检测到全新设备尚未安装前端依赖 (src/frontend/node_modules 缺失)"
  echo "    正在自动执行 'npm install' 进行环境自愈安装..."
  (cd "${PROJECT_ROOT}/src/frontend" && npm install)
  echo "    ✔ 前端依赖环境自动安装完毕"
fi

# 自动自愈: 检查并初始化/修复后端虚拟环境与依赖 (全新设备或仓库迁移/重命名)
BACKEND_VENV_OK=true
if [ ! -d "${PROJECT_ROOT}/src/backend/.venv" ]; then
  BACKEND_VENV_OK=false
elif ! (cd "${PROJECT_ROOT}/src/backend" && uv run python -c "import alembic, uvicorn" >/dev/null 2>&1); then
  BACKEND_VENV_OK=false
fi

if [ "${BACKEND_VENV_OK}" != "true" ]; then
  echo "    ⚠ 检测到后端虚拟环境缺失或路径已失效 (src/backend/.venv)"
  echo "    正在自动执行 'uv sync' 进行环境自愈同步..."
  (cd "${PROJECT_ROOT}/src/backend" && rm -rf .venv && uv sync)
  echo "    ✔ 后端依赖环境自愈同步完毕"
fi

# 2. 启动 PostgreSQL 容器并等待就绪
echo "==> [2/5] 启动 PostgreSQL 16 核心数据库容器..."
docker compose -f src/docker-compose/postgres/compose.yaml up -d

echo "    正在等待数据库端口与健康检查就绪..."
MAX_RETRIES=30
RETRY_COUNT=0
DB_READY=false

while [ ${RETRY_COUNT} -lt ${MAX_RETRIES} ]; do
  if docker exec hzrukaze-postgres pg_isready -U postgres -d postgres >/dev/null 2>&1; then
    DB_READY=true
    break
  fi
  sleep 1
  RETRY_COUNT=$((RETRY_COUNT + 1))
done

if [ "${DB_READY}" != "true" ]; then
  echo "❌ PostgreSQL 容器启动超时，请检查 'docker logs hzrukaze-postgres'"
  exit 1
fi
echo "    ✔ PostgreSQL 数据库已就绪 (端口 5432)"
echo "    启动 OpenBao 凭据金库容器 (持久化文件存储)..."
mkdir -p "${PROJECT_ROOT}/data/storage/openbao" && chmod 777 "${PROJECT_ROOT}/data/storage/openbao" 2>/dev/null || true
docker compose -f src/docker-compose/openbao/compose.yaml up -d
(cd "${PROJECT_ROOT}/src/backend" && uv run python -m scripts.init_vault)
echo "    ✔ OpenBao 凭据金库已就绪 (端口 8200，持久化存储)"
echo "    启动 Temporal 工作流编排引擎容器 (端口 7233 与 Web UI 8088)..."
docker compose up -d temporal temporal-ui
for i in {1..30}; do
  if (echo > /dev/tcp/127.0.0.1/7233) >/dev/null 2>&1; then
    break
  fi
  sleep 1
done
echo "    ✔ Temporal 工作流引擎已就绪 (端口 7233, UI: 8088)"

# 3. 执行 Alembic 数据库版本迁移
echo "==> [3/5] 执行 Alembic 数据库表结构迁移..."
(cd "${PROJECT_ROOT}/src/backend" && uv run python -m alembic upgrade head)
echo "    ✔ 数据库迁移与表结构对齐完毕"

# 4. 后台启动 FastAPI 后端服务
echo "==> [4/5] 检查并启动 FastAPI 后端服务 (端口 8000)..."
if curl -s http://127.0.0.1:8000/api/v1/health | grep -q '"status":"ok"'; then
  echo "    ℹ FastAPI 后端已在端口 8000 运行中，复用现有进程"
else
  # 启动后台进程 (使用 setsid 创建全新会话，防止终端关闭时接收 SIGHUP)
  (cd "${PROJECT_ROOT}/src/backend" && export EMBEDDED_WORKER="${EMBEDDED_WORKER:-true}" && setsid nohup uv run python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 </dev/null > "${PROJECT_ROOT}/data/logs/backend.log" 2>&1 & echo $! > "${PROJECT_ROOT}/.backend.pid")
  BACKEND_PID=$(cat "${PROJECT_ROOT}/.backend.pid" 2>/dev/null || true)

  echo "    等待后端探针响应..."
  for i in {1..20}; do
    if curl -s http://127.0.0.1:8000/api/v1/health | grep -q '"status":"ok"'; then
      break
    fi
    sleep 0.5
  done
  echo "    ✔ FastAPI 后端服务已启动 (PID: ${BACKEND_PID}, 端口: 8000)"
fi

# 5. 检查并启动 Vite 前端开发服务器
echo "==> [5/5] 检查并启动 Vite 前端开发服务器 (端口 5173)..."
if curl -s http://127.0.0.1:5173 >/dev/null 2>&1; then
  echo "    ℹ Vite 前端服务器已在端口 5173 运行中，复用现有服务"
else
  (cd "${PROJECT_ROOT}/src/frontend" && setsid nohup npm run dev </dev/null > "${PROJECT_ROOT}/data/logs/frontend.log" 2>&1 & echo $! > "${PROJECT_ROOT}/.frontend.pid")
  FRONTEND_PID=$(cat "${PROJECT_ROOT}/.frontend.pid" 2>/dev/null || true)

  echo "    等待前端服务器就绪..."
  for i in {1..20}; do
    if curl -s http://127.0.0.1:5173 >/dev/null 2>&1; then
      break
    fi
    sleep 0.5
  done
  echo "    ✔ Vite 前端服务已启动 (PID: ${FRONTEND_PID}, 端口: 5173)"
fi

echo ""
echo "============================================================"
echo "  🎉 HarukazeCockpit 全栈系统已成功上线！"
echo "============================================================"
echo "  * 🌐 Web 驾驶舱界面 : http://localhost:5173"
echo "  * 📖 API 交互文档   : http://localhost:8000/docs"
echo "  * 🩺 系统健康探测   : http://localhost:8000/api/v1/health"
echo "  * ⏱️ Temporal 控制台: http://localhost:8088"
echo "  * 🚀 极速体检/冒烟  : ./doctor.sh --smoke"
echo "  * 📋 后端实时日志   : data/logs/backend.log"
echo "  * 📋 前端实时日志   : data/logs/frontend.log"
echo "============================================================"
echo "  停止所有服务请在根目录执行: ./stop.sh"
echo "============================================================"

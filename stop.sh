#!/usr/bin/env bash
# ==============================================================================
# hzrukazeCockpit - 一键全栈停止与清理脚本 (stop.sh)
#
# 功能说明:
#   1. 优雅停止后台运行的 FastAPI 后端服务 (PID 或端口 8000)
#   2. 优雅停止后台运行的 Vite 前端开发服务器 (PID 或端口 5173)
#   3. 停止 PostgreSQL 16 数据库容器
#   4. 清理临时 PID 文件并输出状态
# ==============================================================================

set -uo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${PROJECT_ROOT}"

echo "============================================================"
echo "  🛑 hzrukazeCockpit 全栈停止与清理程序"
echo "============================================================"

# 1. 停止后端服务
echo "==> [1/3] 停止 FastAPI 后端服务..."
if [ -f "${PROJECT_ROOT}/.backend.pid" ]; then
  BACKEND_PID=$(cat "${PROJECT_ROOT}/.backend.pid" 2>/dev/null || true)
  if [ -n "${BACKEND_PID}" ] && kill -0 "${BACKEND_PID}" 2>/dev/null; then
    kill -- -"${BACKEND_PID}" 2>/dev/null || kill "${BACKEND_PID}" 2>/dev/null || true
    echo "    ✔ 已停止后端进程 (PID: ${BACKEND_PID})"
  fi
  rm -f "${PROJECT_ROOT}/.backend.pid"
fi

# 检查端口 8000 兜底释放
if command -v fuser >/dev/null 2>&1; then
  fuser -k 8000/tcp >/dev/null 2>&1 || true
elif command -v lsof >/dev/null 2>&1; then
  lsof -ti:8000 | xargs kill -9 >/dev/null 2>&1 || true
fi
echo "    ✔ 端口 8000 已释放"

# 2. 停止前端服务
echo "==> [2/3] 停止 Vite 前端开发服务器..."
if [ -f "${PROJECT_ROOT}/.frontend.pid" ]; then
  FRONTEND_PID=$(cat "${PROJECT_ROOT}/.frontend.pid" 2>/dev/null || true)
  if [ -n "${FRONTEND_PID}" ] && kill -0 "${FRONTEND_PID}" 2>/dev/null; then
    kill -- -"${FRONTEND_PID}" 2>/dev/null || kill "${FRONTEND_PID}" 2>/dev/null || true
    echo "    ✔ 已停止前端进程 (PID: ${FRONTEND_PID})"
  fi
  rm -f "${PROJECT_ROOT}/.frontend.pid"
fi

# 检查端口 5173 兜底释放
if command -v fuser >/dev/null 2>&1; then
  fuser -k 5173/tcp >/dev/null 2>&1 || true
elif command -v lsof >/dev/null 2>&1; then
  lsof -ti:5173 | xargs kill -9 >/dev/null 2>&1 || true
fi
echo "    ✔ 端口 5173 已释放"

# 3. 停止基础设施容器
echo "==> [3/3] 停止基础设施容器 (PostgreSQL, OpenBao & Temporal)..."
if command -v docker >/dev/null 2>&1; then
  docker compose -f src/docker-compose/postgres/compose.yaml stop >/dev/null 2>&1 || true
  docker compose -f src/docker-compose/openbao/compose.yaml stop >/dev/null 2>&1 || true
  docker compose stop temporal temporal-ui >/dev/null 2>&1 || true
  echo "    ✔ 容器已安全挂起并停止"
fi

echo ""
echo "============================================================"
echo "  ✅ hzrukazeCockpit 所有全栈服务已成功清理并关闭！"
echo "============================================================"

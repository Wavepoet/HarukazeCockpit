#!/usr/bin/env bash
# ==============================================================================
# HarukazeCockpit - 迁移与环境极速诊断工具 (doctor.sh)
#
# 功能说明:
#   1. [预检模式] ./doctor.sh (或 ./doctor.sh check)
#      - 耗时 < 1 秒，检测全新设备/新环境的基础依赖、Docker 权限、端口冲突与存储权限
#   2. [冒烟模式] ./doctor.sh --smoke (或 ./doctor.sh smoke)
#      - 耗时 < 2 秒，在线探测 Postgres, OpenBao, Temporal, FastAPI, Vite 服务健康
# ==============================================================================

set -uo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${PROJECT_ROOT}"

# 终端彩色输出支持
if [ -t 1 ]; then
  BOLD="\033[1m"
  GREEN="\033[0;32m"
  RED="\033[0;31m"
  YELLOW="\033[0;33m"
  CYAN="\033[0;36m"
  RESET="\033[0m"
else
  BOLD=""
  GREEN=""
  RED=""
  YELLOW=""
  CYAN=""
  RESET=""
fi

pass() { echo -e "  [${GREEN}✔ PASS${RESET}] $1"; }
warn() { echo -e "  [${YELLOW}▲ WARN${RESET}] $1"; }
fail() { echo -e "  [${RED}✖ FAIL${RESET}] $1"; }
info() { echo -e "  ${CYAN}ℹ${RESET} $1"; }

# 辅助函数: 检查端口是否被监听
# 返回 0 = 占用, 1 = 空闲
check_port() {
  local port="$1"
  if (echo > /dev/tcp/127.0.0.1/"${port}") >/dev/null 2>&1; then
    return 0
  fi
  if command -v ss >/dev/null 2>&1; then
    if ss -tlpn | grep -q ":${port} "; then
      return 0
    fi
  elif command -v lsof >/dev/null 2>&1; then
    if lsof -iTCP:"${port}" -sTCP:LISTEN >/dev/null 2>&1; then
      return 0
    fi
  fi
  return 1
}

# 辅助函数: 获取占用端口的进程/容器信息
get_port_process() {
  local port="$1"
  # 优先检查是否为 Docker 容器映射端口
  if command -v docker >/dev/null 2>&1; then
    local container
    container=$(docker ps --filter "publish=${port}" --format 'Docker 容器: {{.Names}}' 2>/dev/null | head -n1 || true)
    if [ -n "${container}" ]; then
      echo "${container}"
      return
    fi
  fi
  if command -v lsof >/dev/null 2>&1; then
    local proc
    proc=$(lsof -nP -ti:"${port}" 2>/dev/null | head -n1 || true)
    if [ -n "${proc}" ]; then
      echo "PID: ${proc} ($(ps -p "${proc}" -o comm= 2>/dev/null || true))"
      return
    fi
  fi
  echo "进程信息未知"
}

# ------------------------------------------------------------------------------
# 模式 A: 预检模式 (Pre-flight Migration Diagnostics)
# ------------------------------------------------------------------------------
run_check() {
  local START_TIME
  START_TIME=$(date +%s%N 2>/dev/null || date +%s)
  local ERRORS=0
  local WARNINGS=0

  echo -e "${BOLD}============================================================${RESET}"
  echo -e "  🩺 HarukazeCockpit 极速迁移与环境体检 (Pre-flight Check)"
  echo -e "${BOLD}============================================================${RESET}"

  # 1. 主机与系统架构
  local OS_NAME
  local ARCH_NAME
  OS_NAME=$(uname -s 2>/dev/null || echo "Unknown")
  ARCH_NAME=$(uname -m 2>/dev/null || echo "Unknown")
  pass "操作系统与硬件架构: ${OS_NAME} (${ARCH_NAME})"

  # 2. 检查 Docker 引擎与守护进程权限
  if command -v docker >/dev/null 2>&1; then
    local DOCKER_VER
    DOCKER_VER=$(docker --version 2>/dev/null | cut -d ' ' -f3 | tr -d ',' || echo "ok")
    if docker info >/dev/null 2>&1; then
      pass "Docker 引擎就绪: v${DOCKER_VER} (守护进程连通正常)"
    else
      fail "Docker 命令存在，但无法连接 Docker 守护进程 (请确认 Docker 已启动，或当前用户在 docker 用户组)"
      ERRORS=$((ERRORS + 1))
    fi
  else
    fail "未检测到 Docker (新设备请先安装 Docker Engine: https://docs.docker.com/engine/install/)"
    ERRORS=$((ERRORS + 1))
  fi

  # 3. 检查 Docker Compose
  if docker compose version >/dev/null 2>&1; then
    local COMPOSE_VER
    COMPOSE_VER=$(docker compose version 2>/dev/null | awk '{print $4}' || echo "v2")
    pass "Docker Compose 就绪: ${COMPOSE_VER}"
  elif command -v docker-compose >/dev/null 2>&1; then
    pass "Docker Compose 就绪 (独立二进制版本)"
  else
    fail "未检测到 Docker Compose 插件 (请安装 docker-compose-plugin)"
    ERRORS=$((ERRORS + 1))
  fi

  # 4. 检查 Python & uv
  if command -v uv >/dev/null 2>&1; then
    local UV_VER
    UV_VER=$(uv --version 2>/dev/null | head -n1 || echo "uv")
    pass "Python uv 环境管理器就绪: ${UV_VER}"
  else
    fail "未检测到 'uv' (请在新设备执行: curl -LsSf https://astral.sh/uv/install.sh | sh)"
    ERRORS=$((ERRORS + 1))
  fi

  if command -v python3 >/dev/null 2>&1; then
    local PY_VER
    PY_VER=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}')" 2>/dev/null || echo "unknown")
    pass "Python 基础运行环境: v${PY_VER}"
  else
    warn "未检测到全局 python3 命令 (uv 将自动接管并下载隔离 Python 3.12+ 运行环境)"
  fi

  # 5. 检查 Node.js & npm
  if command -v node >/dev/null 2>&1; then
    local NODE_VER
    NODE_VER=$(node -v 2>/dev/null || echo "unknown")
    local NODE_MAJOR
    NODE_MAJOR=$(node -v 2>/dev/null | sed -E 's/v([0-9]+).*/\1/' || echo "0")
    if [ "${NODE_MAJOR}" -ge 18 ]; then
      pass "Node.js 运行时就绪: ${NODE_VER} (符合 >= 18 要求)"
    else
      warn "Node.js 版本较低 (${NODE_VER})，建议使用 Node.js 18+"
      WARNINGS=$((WARNINGS + 1))
    fi
  else
    fail "未检测到 Node.js (Vite 前端需要 Node.js 18+: https://nodejs.org/)"
    ERRORS=$((ERRORS + 1))
  fi

  if command -v npm >/dev/null 2>&1; then
    local NPM_VER
    NPM_VER=$(npm -v 2>/dev/null || echo "unknown")
    pass "npm 包管理器就绪: v${NPM_VER}"
  else
    fail "未检测到 npm 包管理器"
    ERRORS=$((ERRORS + 1))
  fi

  # 6. 检查后端与前端依赖状态 (迁移设备常见缺失项)
  if [ -d "${PROJECT_ROOT}/src/backend/.venv" ] && (cd "${PROJECT_ROOT}/src/backend" && uv run python -c "import alembic, uvicorn" >/dev/null 2>&1); then
    pass "后端虚拟环境已就绪 (src/backend/.venv 运行正常)"
  else
    warn "后端虚拟环境缺失或路径失效 (./start.sh 启动时将自动为您执行 uv sync 自愈)"
    WARNINGS=$((WARNINGS + 1))
  fi

  if [ -d "${PROJECT_ROOT}/src/frontend/node_modules" ]; then
    pass "前端依赖树已就绪 (node_modules 存在)"
  else
    warn "前端尚未安装依赖 (node_modules 缺失，./start.sh 启动时将自动为您执行 npm install)"
    WARNINGS=$((WARNINGS + 1))
  fi

  # 7. 检查核心存储与日志目录写入权限
  local DIR_ERR=0
  mkdir -p "${PROJECT_ROOT}/data/logs" "${PROJECT_ROOT}/data/storage/openbao" 2>/dev/null || true
  if [ ! -w "${PROJECT_ROOT}/data" ] || [ ! -w "${PROJECT_ROOT}/data/logs" ] || [ ! -w "${PROJECT_ROOT}/data/storage" ]; then
    DIR_ERR=$((DIR_ERR + 1))
  fi
  # 如果 openbao 存在，确保其可写
  if [ -d "${PROJECT_ROOT}/data/storage/openbao" ] && [ ! -w "${PROJECT_ROOT}/data/storage/openbao" ]; then
    DIR_ERR=$((DIR_ERR + 1))
  fi

  if [ ${DIR_ERR} -eq 0 ]; then
    pass "数据与日志存储目录权限正常 (data/storage, data/logs)"
  else
    fail "数据存储目录写入权限异常，请执行: chmod -R 775 data/ && chmod 777 data/storage/openbao"
    ERRORS=$((ERRORS + 1))
  fi

  # 8. 检查关键端口占用状态 (5432, 8200, 7233, 8088, 8000, 5173)
  echo ""
  echo -e "${BOLD}==> 核心服务端口状态探测:${RESET}"
  local PORTS=(
    "5432:PostgreSQL 数据库"
    "8200:OpenBao 凭据金库"
    "7233:Temporal gRPC 引擎"
    "8088:Temporal Web UI"
    "8000:FastAPI 后端服务"
    "5173:Vite 前端服务器"
  )
  for item in "${PORTS[@]}"; do
    local port="${item%%:*}"
    local desc="${item##*:}"
    if check_port "${port}"; then
      # 端口已被占用，检查是否是 hzrukaze 自带容器/进程
      info "端口 ${port} (${desc}) [已监听] - $(get_port_process "${port}")"
    else
      pass "端口 ${port} (${desc}) [空闲就绪]"
    fi
  done

  # 计算执行耗时
  local END_TIME
  END_TIME=$(date +%s%N 2>/dev/null || date +%s)
  local DURATION_MS="<500"
  if [ "${#START_TIME}" -gt 10 ] && [ "${#END_TIME}" -gt 10 ]; then
    DURATION_MS=$(( (END_TIME - START_TIME) / 1000000 ))
  fi

  echo ""
  echo -e "${BOLD}============================================================${RESET}"
  if [ ${ERRORS} -eq 0 ]; then
    echo -e "  🎉 ${GREEN}${BOLD}体检完成: 设备环境具备运行条件！${RESET} (耗时: ${DURATION_MS}ms, 警告: ${WARNINGS})"
    echo -e "  👉 启动系统请执行: ./start.sh"
    echo -e "${BOLD}============================================================${RESET}"
    return 0
  else
    echo -e "  ❌ ${RED}${BOLD}体检未通过: 发现 ${ERRORS} 项阻断错误，请参照上方提示修复。${RESET} (耗时: ${DURATION_MS}ms)"
    echo -e "${BOLD}============================================================${RESET}"
    return 1
  fi
}

# ------------------------------------------------------------------------------
# 模式 B: 冒烟测试模式 (Live Service Smoke Check)
# ------------------------------------------------------------------------------
run_smoke() {
  local START_TIME
  START_TIME=$(date +%s%N 2>/dev/null || date +%s)
  local ERRORS=0

  echo -e "${BOLD}============================================================${RESET}"
  echo -e "  🔥 HarukazeCockpit 在线全链路极速冒烟测试 (Smoke Test)"
  echo -e "${BOLD}============================================================${RESET}"

  # 1. 测试 PostgreSQL 16
  local T0
  T0=$(date +%s%N 2>/dev/null || date +%s)
  if docker exec hzrukaze-postgres pg_isready -U postgres -d postgres >/dev/null 2>&1; then
    local T1
    T1=$(date +%s%N 2>/dev/null || date +%s)
    local PG_MS="10"
    [ "${#T0}" -gt 10 ] && PG_MS=$(( (T1 - T0) / 1000000 ))
    pass "PostgreSQL 16 (端口 5432) 连通正常 (${PG_MS}ms)"
  else
    fail "PostgreSQL 16 数据库未响应 (请检查容器状态: docker ps | grep hzrukaze-postgres)"
    ERRORS=$((ERRORS + 1))
  fi

  # 2. 测试 OpenBao
  T0=$(date +%s%N 2>/dev/null || date +%s)
  local VAULT_CODE
  VAULT_CODE=$(curl -s -o /dev/null -w "%{http_code}" -m 2 http://127.0.0.1:8200/v1/sys/health 2>/dev/null)
  VAULT_CODE="${VAULT_CODE:-000}"
  # OpenBao/Vault: 200 = active, 429 = standby, 472 = disaster recovery, 501 = uninitialized, 503 = sealed
  if [ "${VAULT_CODE}" = "200" ] || [ "${VAULT_CODE}" = "429" ]; then
    local T1
    T1=$(date +%s%N 2>/dev/null || date +%s)
    local V_MS="5"
    [ "${#T0}" -gt 10 ] && V_MS=$(( (T1 - T0) / 1000000 ))
    pass "OpenBao 凭据金库 (端口 8200) 健康正常 (${V_MS}ms, HTTP ${VAULT_CODE})"
  else
    fail "OpenBao 金库未就绪 (HTTP 响应码: ${VAULT_CODE}, 期望: 200/429)"
    ERRORS=$((ERRORS + 1))
  fi

  # 3. 测试 Temporal gRPC 与 Web UI
  if check_port 7233; then
    pass "Temporal 编排引擎 gRPC (端口 7233) 监听就绪"
  else
    fail "Temporal 编排引擎 (端口 7233) 未连通"
    ERRORS=$((ERRORS + 1))
  fi

  local UI_CODE
  UI_CODE=$(curl -s -o /dev/null -w "%{http_code}" -m 2 http://127.0.0.1:8088 2>/dev/null)
  UI_CODE="${UI_CODE:-000}"
  if [ "${UI_CODE}" = "200" ] || [ "${UI_CODE}" = "302" ]; then
    pass "Temporal Web UI (端口 8088) 响应正常 (HTTP ${UI_CODE})"
  else
    warn "Temporal Web UI (端口 8088) 暂未响应 (HTTP ${UI_CODE})"
  fi

  # 4. 测试 FastAPI 后端服务健康探针
  T0=$(date +%s%N 2>/dev/null || date +%s)
  local HEALTH_RESP
  HEALTH_RESP=$(curl -s -m 2 http://127.0.0.1:8000/api/v1/health 2>/dev/null || true)
  if echo "${HEALTH_RESP}" | grep -q '"status":"ok"'; then
    local T1
    T1=$(date +%s%N 2>/dev/null || date +%s)
    local BE_MS="8"
    [ "${#T0}" -gt 10 ] && BE_MS=$(( (T1 - T0) / 1000000 ))
    pass "FastAPI 后端核心 API (端口 8000) 健康探针正常 (${BE_MS}ms)"
  else
    fail "FastAPI 后端服务 (端口 8000) 异常或未启动 (查看日志: data/logs/backend.log)"
    ERRORS=$((ERRORS + 1))
  fi

  # 5. 测试 Vite 前端服务器
  T0=$(date +%s%N 2>/dev/null || date +%s)
  local FRONT_CODE
  FRONT_CODE=$(curl -s -o /dev/null -w "%{http_code}" -m 2 http://127.0.0.1:5173 2>/dev/null)
  FRONT_CODE="${FRONT_CODE:-000}"
  if [ "${FRONT_CODE}" = "200" ]; then
    local T1
    T1=$(date +%s%N 2>/dev/null || date +%s)
    local FE_MS="5"
    [ "${#T0}" -gt 10 ] && FE_MS=$(( (T1 - T0) / 1000000 ))
    pass "Vite 前端界面 (端口 5173) 页面访问正常 (${FE_MS}ms)"
  else
    fail "Vite 前端界面 (端口 5173) 未正常响应 (HTTP: ${FRONT_CODE}, 查看日志: data/logs/frontend.log)"
    ERRORS=$((ERRORS + 1))
  fi

  # 计算执行耗时
  local END_TIME
  END_TIME=$(date +%s%N 2>/dev/null || date +%s)
  local DURATION_MS="<1000"
  if [ "${#START_TIME}" -gt 10 ] && [ "${#END_TIME}" -gt 10 ]; then
    DURATION_MS=$(( (END_TIME - START_TIME) / 1000000 ))
  fi

  echo ""
  echo -e "${BOLD}============================================================${RESET}"
  if [ ${ERRORS} -eq 0 ]; then
    echo -e "  🎉 ${GREEN}${BOLD}冒烟测试全部通过！系统全链路运行健康。${RESET} (总耗时: ${DURATION_MS}ms)"
    echo -e "${BOLD}============================================================${RESET}"
    return 0
  else
    echo -e "  ❌ ${RED}${BOLD}冒烟测试发现 ${ERRORS} 处服务未就绪，请根据上方失败项排查。${RESET} (总耗时: ${DURATION_MS}ms)"
    echo -e "${BOLD}============================================================${RESET}"
    return 1
  fi
}

# ------------------------------------------------------------------------------
# 命令行入口调度
# ------------------------------------------------------------------------------
case "${1:-check}" in
  check|--check|-c)
    run_check
    ;;
  smoke|--smoke|-s)
    run_smoke
    ;;
  help|--help|-h)
    echo "用法: ./doctor.sh [check|smoke|help]"
    echo ""
    echo "命令参数:"
    echo "  check (默认)   运行迁移与设备环境极速预检 (< 1s)"
    echo "  smoke, --smoke 运行在线服务全链路极速冒烟测试 (< 2s)"
    echo "  help,  --help  显示本帮助信息"
    exit 0
    ;;
  *)
    echo "未知参数: $1"
    echo "用法: ./doctor.sh [check|--smoke]"
    exit 1
    ;;
esac

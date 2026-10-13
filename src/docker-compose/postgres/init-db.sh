#!/usr/bin/env bash
set -e

# ==============================================================================
# hzrukazeCockpit - PostgreSQL 多逻辑库自动化初始化脚本
#
# 功能说明:
#   当 PostgreSQL 容器首次启动且数据目录为空时，PostgreSQL 官方 entrypoint 会自动
#   按序执行 /docker-entrypoint-initdb.d/ 目录下的 .sh 脚本。
#   本脚本负责为 hzrukazeCockpit 依赖的各项核心中间件与业务服务创建独立的逻辑库、
#   受限登录账户，并分配专属 schema 权限。
#
# 初始化目标:
#   1. hzrukaze_core:       平台业务核心元数据库 (资产、会话、规则双模存储等)
#   2. temporal:            Temporal Server 工作流状态持久化主库
#   3. temporal_visibility: Temporal 可见性与搜索索引库
#   4. keycloak:            Keycloak 统一身份与访问控制库
# ==============================================================================

echo "==> [hzrukazeCockpit DB Init] Starting multi-database initialization..."

# 辅助函数: 创建数据库用户与数据库，并分配基础权限
create_user_and_database() {
    local db_name="$1"
    local db_user="$2"
    local db_pass="$3"

    echo "--> [hzrukazeCockpit DB Init] Configuring database: '${db_name}' with owner: '${db_user}'..."

    # 1. 创建专用登录用户 (若不存在)
    psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-EOSQL
        DO \$\$
        BEGIN
            IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = '${db_user}') THEN
                CREATE ROLE ${db_user} WITH LOGIN PASSWORD '${db_pass}';
                RAISE NOTICE 'Role % created successfully.', '${db_user}';
            ELSE
                ALTER ROLE ${db_user} WITH PASSWORD '${db_pass}';
                RAISE NOTICE 'Role % already exists, password updated.', '${db_user}';
            END IF;
        END
        \$\$;
EOSQL

    # 2. 创建数据库并指定所有者为该用户 (若不存在)
    psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-EOSQL
        SELECT 'CREATE DATABASE ${db_name} OWNER ${db_user}'
        WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = '${db_name}')\gexec
        GRANT ALL PRIVILEGES ON DATABASE ${db_name} TO ${db_user};
EOSQL

    # 3. 授权公共 schema 权限 (PostgreSQL 15+ 默认收紧 public schema 权限)
    psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "${db_name}" <<-EOSQL
        GRANT ALL ON SCHEMA public TO ${db_user};
        ALTER SCHEMA public OWNER TO ${db_user};
EOSQL

    echo "--> [hzrukazeCockpit DB Init] Database '${db_name}' and owner '${db_user}' configured successfully."
}

# ------------------------------------------------------------------------------
# 1. 业务核心数据库
# ------------------------------------------------------------------------------
create_user_and_database \
    "${CORE_DB_NAME:-hzrukaze_core}" \
    "${CORE_DB_USER:-hzrukaze}" \
    "${CORE_DB_PASSWORD:-hzrukaze_secret_dev}"

# ------------------------------------------------------------------------------
# 2. Temporal 工作流主数据库与可见性数据库
# ------------------------------------------------------------------------------
create_user_and_database \
    "${TEMPORAL_DB_NAME:-temporal}" \
    "${TEMPORAL_DB_USER:-temporal}" \
    "${TEMPORAL_DB_PASSWORD:-temporal_secret_dev}"

create_user_and_database \
    "${TEMPORAL_VISIBILITY_DB_NAME:-temporal_visibility}" \
    "${TEMPORAL_DB_USER:-temporal}" \
    "${TEMPORAL_DB_PASSWORD:-temporal_secret_dev}"

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-EOSQL
    ALTER ROLE ${TEMPORAL_DB_USER:-temporal} CREATEDB;
EOSQL

# ------------------------------------------------------------------------------
# 3. Keycloak 认证中心数据库
# ------------------------------------------------------------------------------
create_user_and_database \
    "${KEYCLOAK_DB_NAME:-keycloak}" \
    "${KEYCLOAK_DB_USER:-keycloak}" \
    "${KEYCLOAK_DB_PASSWORD:-keycloak_secret_dev}"

echo "==> [hzrukazeCockpit DB Init] All databases and service accounts initialized successfully!"

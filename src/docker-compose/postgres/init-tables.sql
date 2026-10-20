-- ==============================================================================
-- HarukazeCockpit - 核心业务数据库预置表结构与基线数据 (init-tables.sql)
--
-- 功能说明:
--   在 PostgreSQL 容器首次初始化时由官方 entrypoint 自动执行 (02-init-tables.sql)。
--   连接至 hzrukaze_core 数据库，预先创建核心表、索引、Alembic 迁移标桩，
--   并注入初始高危命令拦截规则与示例资产，确保容器启动后即可直接开箱即用。
-- ==============================================================================

\connect hzrukaze_core

-- 1. 开启必要的高性能 UUID 与加密扩展
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- 2. Alembic 迁移版本标桩 (与后端 b5c991cacb00 版本完全对齐)
CREATE TABLE IF NOT EXISTS alembic_version (
    version_num VARCHAR(32) NOT NULL,
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

INSERT INTO alembic_version (version_num) 
VALUES ('b5c991cacb00') 
ON CONFLICT (version_num) DO NOTHING;

-- 3. 设备资产元数据表 (device_assets)
CREATE TABLE IF NOT EXISTS device_assets (
    id SERIAL PRIMARY KEY,
    name VARCHAR(128) NOT NULL,
    ip_address VARCHAR(64) NOT NULL,
    port INTEGER NOT NULL DEFAULT 22,
    category VARCHAR(32) NOT NULL DEFAULT 'server',
    platform VARCHAR(64) NOT NULL,
    auth_type VARCHAR(32) NOT NULL DEFAULT 'private_key',
    credential_ref VARCHAR(255) NOT NULL,
    status VARCHAR(32) NOT NULL DEFAULT 'offline',
    description TEXT,
    extra_metadata JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX IF NOT EXISTS ix_device_assets_name ON device_assets (name);
CREATE INDEX IF NOT EXISTS ix_device_assets_id ON device_assets (id);
CREATE INDEX IF NOT EXISTS ix_device_assets_ip_address ON device_assets (ip_address);
CREATE INDEX IF NOT EXISTS ix_device_assets_category ON device_assets (category);
CREATE INDEX IF NOT EXISTS ix_device_assets_platform ON device_assets (platform);
CREATE INDEX IF NOT EXISTS ix_device_assets_status ON device_assets (status);

-- 4. 安全策略与命令拦截规则表 (security_rules)
CREATE TABLE IF NOT EXISTS security_rules (
    id SERIAL PRIMARY KEY,
    rule_id VARCHAR(64) NOT NULL,
    layer VARCHAR(32) NOT NULL,
    name VARCHAR(128) NOT NULL,
    target_category VARCHAR(32) NOT NULL DEFAULT 'all',
    target_platforms JSONB NOT NULL DEFAULT '[]'::jsonb,
    env_scope JSONB NOT NULL DEFAULT '["all"]'::jsonb,
    pattern_type VARCHAR(32) NOT NULL DEFAULT 'regex',
    pattern TEXT NOT NULL,
    action VARCHAR(32) NOT NULL DEFAULT 'REQUIRE_APPROVAL',
    risk_level VARCHAR(32) NOT NULL DEFAULT 'HIGH',
    enabled BOOLEAN NOT NULL DEFAULT true,
    reason TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX IF NOT EXISTS ix_security_rules_rule_id ON security_rules (rule_id);
CREATE INDEX IF NOT EXISTS ix_security_rules_id ON security_rules (id);
CREATE INDEX IF NOT EXISTS ix_security_rules_layer ON security_rules (layer);
CREATE INDEX IF NOT EXISTS ix_security_rules_target_category ON security_rules (target_category);
CREATE INDEX IF NOT EXISTS ix_security_rules_risk_level ON security_rules (risk_level);
CREATE INDEX IF NOT EXISTS ix_security_rules_enabled ON security_rules (enabled);

-- 5. 命令执行与安全审计流水表 (command_audit_logs)
CREATE TABLE IF NOT EXISTS command_audit_logs (
    id SERIAL PRIMARY KEY,
    trace_id VARCHAR(128),
    device_id INTEGER REFERENCES device_assets(id) ON DELETE SET NULL,
    operator VARCHAR(64) NOT NULL,
    command TEXT NOT NULL,
    matched_rule_id VARCHAR(64),
    judgment_action VARCHAR(32) NOT NULL DEFAULT 'ALLOW',
    exit_code INTEGER,
    duration_ms INTEGER,
    log_file_path VARCHAR(512),
    output_snippet TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS ix_command_audit_logs_id ON command_audit_logs (id);
CREATE INDEX IF NOT EXISTS ix_command_audit_logs_trace_id ON command_audit_logs (trace_id);
CREATE INDEX IF NOT EXISTS ix_command_audit_logs_device_id ON command_audit_logs (device_id);
CREATE INDEX IF NOT EXISTS ix_command_audit_logs_operator ON command_audit_logs (operator);
CREATE INDEX IF NOT EXISTS ix_command_audit_logs_matched_rule_id ON command_audit_logs (matched_rule_id);

-- 6. 权限赋予 (确保业务用户 hzrukaze 具备所有新建表与序列的全量操作权限及所有权)
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO hzrukaze;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO hzrukaze;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL PRIVILEGES ON TABLES TO hzrukaze;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL PRIVILEGES ON SEQUENCES TO hzrukaze;
ALTER TABLE IF EXISTS device_assets OWNER TO hzrukaze;
ALTER TABLE IF EXISTS security_rules OWNER TO hzrukaze;
ALTER TABLE IF EXISTS command_audit_logs OWNER TO hzrukaze;
ALTER TABLE IF EXISTS alembic_version OWNER TO hzrukaze;

-- 7. 预置初始基线安全规则 (Linux 与网络设备核心防线)
INSERT INTO security_rules (rule_id, layer, name, target_category, target_platforms, env_scope, pattern_type, pattern, action, risk_level, enabled, reason)
VALUES
  -- Linux 高危指令硬阻断与审批
  ('CMD-LNX-001', 'command', '禁止根目录与家目录递归强制删除', 'server', '["linux", "ubuntu", "debian", "centos", "rhel"]'::jsonb, '["all"]'::jsonb, 'regex', '^rm\s+-(?:r[fF]|[fF]r)\s+(/|/\*|~)$', 'BLOCK', 'CRITICAL', true, '严禁在根目录或家目录下执行递归强制删除'),
  ('CMD-LNX-002', 'command', '禁止裸盘强制格式化', 'server', '["linux", "ubuntu", "debian", "centos", "rhel"]'::jsonb, '["all"]'::jsonb, 'regex', '^mkfs(?:\.[a-z0-9]+)?\s+/dev/[a-z0-9]+', 'BLOCK', 'CRITICAL', true, '检测到直接对磁盘块设备执行格式化操作'),
  ('CMD-LNX-003', 'command', '底层磁盘直写保护', 'server', '["linux", "ubuntu", "debian", "centos", "rhel"]'::jsonb, '["all"]'::jsonb, 'regex', '^dd\s+.*of=/dev/(?:sd[a-z]|nvme[0-9]n[0-9]|vd[a-z])', 'REQUIRE_APPROVAL', 'HIGH', true, '底层磁盘扇区直接覆写存在数据损毁风险，须审批'),
  ('CMD-LNX-004', 'command', '系统关机保护', 'server', '["linux", "ubuntu", "debian", "centos", "rhel"]'::jsonb, '["all"]'::jsonb, 'regex', '^(?:shutdown|poweroff|halt)(?:\s+.*)?$', 'REQUIRE_APPROVAL', 'HIGH', true, '系统关机可能导致生产业务中断，必须经过人工确认审批'),
  ('CMD-LNX-005', 'command', '系统重启保护', 'server', '["linux", "ubuntu", "debian", "centos", "rhel"]'::jsonb, '["all"]'::jsonb, 'regex', '^(?:reboot|init\s+6)(?:\s+.*)?$', 'REQUIRE_APPROVAL', 'HIGH', true, '服务器重启操作可能导致生产服务瞬断，必须经过人工确认审批'),
  ('CMD-LNX-006', 'command', '清空防火墙策略告警', 'server', '["linux", "ubuntu", "debian", "centos", "rhel"]'::jsonb, '["all"]'::jsonb, 'regex', '^iptables\s+-F(?:\s+.*)?$', 'REQUIRE_APPROVAL', 'HIGH', true, '刷新清空防火墙链可能导致主机暴露或网络失联'),

  -- 网络设备高危配置清除与重启保护
  ('CMD-NET-001', 'command', '禁止擦除网络设备启动配置', 'network', '["cisco", "huawei", "h3c", "arista"]'::jsonb, '["all"]'::jsonb, 'regex', '^(?:erase\s+startup-config|write\s+erase|reset\s+saved-configuration)(?:\s+.*)?$', 'BLOCK', 'CRITICAL', true, '严禁擦除网络设备持久化启动配置，避免重启后配置全失'),
  ('CMD-NET-002', 'command', '网络核心设备重启保护', 'network', '["cisco", "huawei", "h3c", "arista", "junos"]'::jsonb, '["all"]'::jsonb, 'regex', '^(?:reload|reboot)(?:\s+.*)?$', 'REQUIRE_APPROVAL', 'HIGH', true, '交换机/路由器重启将导致局部网络流量黑洞，必须经过严格人工审批'),
  ('CMD-NET-003', 'command', '禁止格式化设备存储介质', 'network', '["cisco", "huawei", "h3c", "arista"]'::jsonb, '["all"]'::jsonb, 'regex', '^format\s+(?:flash:|bootflash:|cfa0:|cf:)', 'BLOCK', 'CRITICAL', true, '格式化存储介质将丢失系统固件及配置文件'),
  ('CMD-NET-004', 'command', '关键网络接口关闭保护', 'network', '["cisco", "huawei", "h3c", "arista"]'::jsonb, '["all"]'::jsonb, 'regex', '^(?:shutdown|undo\s+shutdown)\b', 'REQUIRE_APPROVAL', 'HIGH', true, '链路接口启停变更可能触发STP震荡或链路中断，须审批')
ON CONFLICT (rule_id) DO NOTHING;

-- 8. 预置演示与调试资产 (便于首次启动后即刻验证连接与查询)
INSERT INTO device_assets (name, ip_address, port, category, platform, auth_type, credential_ref, status, description, extra_metadata)
VALUES
  ('demo-linux-edge-01', '192.168.10.15', 22, 'server', 'ubuntu', 'password', 'secret/devices/demo-linux-edge-01', 'online', '边缘计算节点示例 (Ubuntu 22.04 LTS)', '{"env": "dev", "region": "edge-dc-1"}'::jsonb),
  ('demo-cisco-core-01', '10.10.1.1', 22, 'network', 'cisco_ios', 'password', 'secret/devices/demo-cisco-core-01', 'online', '园区核心汇聚交换机 (Cisco Catalyst 3850)', '{"env": "dev", "vendor": "cisco", "rack": "A01"}'::jsonb)
ON CONFLICT (name) DO NOTHING;

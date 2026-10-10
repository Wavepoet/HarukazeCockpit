# Design: 设备标签智能筛选浮层与已连接设备配置修改能力

## Context

- **当前架构状态**：
  - 后端采用 FastAPI + SQLAlchemy 异步架构，受管资产由 `DeviceAsset` 模型持久化至 PostgreSQL。标签列表与采集模板存放在 `extra_metadata (JSON)` 中，凭据存放在 OpenBao Vault 中并仅保留 `credential_ref`。
  - 后端目前仅实现了 `POST /api/v1/devices`（新建）、`GET /api/v1/devices`（列表/详情）和 `DELETE /api/v1/devices/{device_id}`（删除），缺少增量配置更新接口。
  - 前端 `ConnectionConfigView.vue` 目前使用一组静态硬编码的预置按钮（如 `+ prod`, `+ dev` 等），无法基于全局已登记标签提供动态联想与键入过滤；台账操作列仅有“打开终端”与“测试连接”，无法修改已登记设备。

## Goals / Non-Goals

**Goals:**
- 在后端提供安全的 `PATCH /api/v1/devices/{device_id}` 接口与业务服务层，支持增量更新设备属性、元数据（tags, collector_template）以及安全凭据。
- 在前端移除写死的推荐标签按钮，替换为在输入框点击/聚焦时展开的动态标签候选浮层（Filterable Tag Dropdown），支持实时键入过滤、点击选择及 Enter 快速创建。
- 在设备台账中增加“编辑”操作，复用弹窗并完整回显已有参数，提供平滑的配置修改与持久化体验。

**Non-Goals:**
- 在 PostgreSQL 中新增独立的 `tags` 物理表或多对多中间表（沿用轻量无侵入的 `extra_metadata.tags` 规范）。
- 全局物理删除标签（标签为受管资产的动态从属属性，无资产引用的标签在刷新后自然淡出）。

## Decisions

### 1. 后端 PATCH 增量更新与 OpenBao 凭据安全覆写
- **设计**：定义 `DeviceUpdateRequest`，所有字段（`name`, `ip_address`, `port`, `category`, `platform`, `description`, `extra_metadata`, `credentials`）均为 `Optional`。
- **凭据处理**：若更新请求中未提供 `credentials`，系统严格保留原有的 `credential_ref`，不触碰 OpenBao；若提供了新凭据，则调用 `vault_client.write_credentials` 写入新密钥并更新引用。
- **替代方案考虑**：强制要求 `PUT` 全量更新。缺点是操作员每次修改设备名称或标签都必须重新输入密码，体验极差且有安全隐患。

### 2. 动态标签池聚合与键入过滤浮层
- **设计**：
  - 标签池由前端从当前设备集合（`deviceStore.devices`）中响应式动态提取，去重排序。
  - 输入框绑定 `@focus="isTagDropdownOpen = true"` 与 `@blur`（带 150ms 延时以允许点击选项）。
  - 下拉候选列表动态排除当前设备已选中的标签；用户打字时进行不区分大小写的包含匹配过滤。
  - 点击浮层项目或按下 Enter 键均可添加标签，添加后清空输入框并自动触发下一次过滤。
- **替代方案考虑**：后端新增 `/api/v1/tags` 接口。缺点是增加了额外的网络往返，而前端已有全部设备数据，在客户端聚合性能更高、响应零延迟。

### 3. 复用弹窗与表单模式切换
- **设计**：弹窗复用相同的表单结构，通过 `modalMode: 'create' | 'edit'` 控制标题、动作文本及凭据说明。在编辑模式下，密码输入框提示“留空表示保持原有认证凭据不变”。
- **替代方案考虑**：拆分两个独立弹窗。缺点是表单字段与校验逻辑高度重复，双份维护容易产生字段遗漏。

## Risks / Trade-offs

- **[Risk] 密码覆写误操作** → **Mitigation**: 编辑模式下密码框默认留空；仅当操作员显式输入了非空字符时才触发 OpenBao 凭据更新；更新保存后提供 Toast 反馈，并可在台账一键点击“测试连接”验证。
- **[Risk] 标签大小写重复输入** → **Mitigation**: 录入时对 tag 字符串做首尾空格清除与前后 `#` 字符清洗，并在添加前做去重校验。

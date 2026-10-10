# Proposal: 设备标签智能筛选浮层与已连接设备配置修改能力

## Why

在当前设备管理体系中，设备标签（Tags）仅支持文本输入与静态预置按钮，缺少基于系统已有标签池的动态联想与即时过滤能力，容易导致标签命名分散不一致；同时，系统目前仅支持设备的登记注册与删除，缺少对已连接设备的配置修改（PATCH）能力，当设备管理 IP、端口、采集模板或标签发生变更时，操作员只能删除后重新创建，影响业务连续性与运维效率。

## What Changes

- **后端设备更新接口与业务层支持**：
  - 在 `src/backend/app/schemas/device.py` 中新增 `DeviceUpdateRequest` 数据模式，支持对名称、IP、端口、分类、平台类型、采集模板、标签数组及凭据的可选增量更新。
  - 在 `src/backend/app/services/device_service.py` 中实现 `update_device()` 业务逻辑，支持元数据合并以及 OpenBao Vault 凭据安全覆写。
  - 在 `src/backend/app/api/v1/devices.py` 中提供 `PATCH /api/v1/devices/{device_id}` 控制器端点，支持安全审计与即时响应。
- **前端设备标签动态下拉交互升级**：
  - 移除新建与编辑弹窗中固化的静态推荐预置标签按钮。
  - 点击或聚焦 Tags 输入框时，展开系统已有标签池的可选浮层（Filterable Tag Dropdown）。
  - 用户在输入框中打字时，浮层列表依据输入内容进行实时模糊过滤匹配，点击候选标签即可快速加入；按 Enter 键可将当前输入值作为全新标签加入。
- **已配置设备配置修改（编辑）全流程**：
  - 在设备台账表格的操作列新增“编辑”按钮。
  - 唤起设备配置编辑弹窗，完整回显现有配置项（设备名称、类型、采集模板、已绑定 Tags、IP、Port、用户名，密码凭据提示留空保持不变）。
  - 保存时调用前端 `updateDevice()` 接口提交 PATCH 请求，完成后即时刷新台账列表并更新系统标签池。

## Capabilities

### New Capabilities

*(None)*

### Modified Capabilities

- `api-and-credential-service`: 增加 `PATCH /api/v1/devices/{device_id}` 接口，支持受管设备资产元数据、采集模板、标签以及 OpenBao 凭据的原子性更新。
- `web-cockpit-frontend`: 在设备链接配置工作台（`ConnectionConfigView`）中升级标签录入为键入过滤的下拉选择器，并提供已连接设备台账的在线编辑与配置保存工作流。

## Impact

- **API 接口**：新增 `PATCH /api/v1/devices/{device_id}` 接口，保持向后兼容，不破坏现有 `POST`/`GET`/`DELETE` 契约。
- **持久化层**：继续沿用 `device_assets.extra_metadata` 存储 tags 与 collector_template，不引入额外的关系数据表，零数据库迁移风险。
- **前端组件**：涉及 `ConnectionConfigView.vue`、`deviceStore.ts`、`client.ts` 与 `i18n` 字典的更新。

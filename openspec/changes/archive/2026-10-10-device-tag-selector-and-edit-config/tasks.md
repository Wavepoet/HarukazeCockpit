# Tasks: 设备标签智能筛选浮层与已连接设备配置修改能力

## 1. Backend: Device Update API and Business Layer

- [x] 1.1 在 `src/backend/app/schemas/device.py` 中定义 `DeviceUpdateRequest` 数据结构（包含 name, ip_address, port, category, platform, description, extra_metadata, credentials 的 Optional 字段），并通过 Python import 验证
- [x] 1.2 在 `src/backend/app/services/device_service.py` 中实现 `update_device()` 方法，支持更新资产字段、合并 extra_metadata 元数据，并在提供新凭据时安全写入 OpenBao Vault，通过单元测试验证
- [x] 1.3 在 `src/backend/app/api/v1/devices.py` 中实现 `PATCH /devices/{device_id}` 控制器端点，支持安全审计并返回更新后的 `DeviceResponse`

## 2. Frontend: API Client & Store Actions

- [x] 2.1 在 `src/frontend/src/api/client.ts` 中新增 `updateDevice(deviceId, payload)` 方法，支持向后端发送 PATCH 请求并序列化元数据
- [x] 2.2 在 `src/frontend/src/stores/deviceStore.ts` 中实现 `updateDevice()` Action，更新完成后自动刷新台账列表
- [x] 2.3 在 `src/frontend/src/i18n/index.ts` 中补充中英文多语言词条（`conn.editDevice`、`conn.editAction`、`conn.tagDropdownPrompt`、`conn.tagCreateNew`、`conn.passwordKeepHint`）

## 3. Frontend: Dynamic Tag Dropdown and Edit Modal Workflow

- [x] 3.1 在 `src/frontend/src/views/ConnectionConfigView.vue` 中删除静态预置标签按钮，重构 Tag 输入框并实现响应式筛选浮层（点击展开已有标签池、键入实时模糊匹配、点击选中或 Enter 创建新标签）
- [x] 3.2 在 `src/frontend/src/views/ConnectionConfigView.vue` 的台账表格操作列中添加“编辑”按钮，并支持以编辑模式打开弹窗并完整回显已有参数（名称、类别、IP:Port、模板、Tags）
- [x] 3.3 在 `src/frontend/src/views/ConnectionConfigView.vue` 中接入编辑保存提交逻辑（调用 `deviceStore.updateDevice`，密码留空时保持原凭据），并优化 Toast 交互反馈

## 4. Verification

- [x] 4.1 在 `src/frontend` 运行 `npm run build`，确保 TypeScript 类型检查与 Vite 生产打包零报错
- [x] 4.2 运行后端测试验证 `PATCH /api/v1/devices/{device_id}` 接口功能正确且不泄露凭据

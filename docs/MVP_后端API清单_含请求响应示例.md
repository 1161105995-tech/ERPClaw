# 浏览器自动采集与智能数据加工任务平台（MVP）
# 后端 API 清单（含请求/响应示例）

> 本文为《PRD_功能模块清单_页面结构设计》下一步落地产物，聚焦 MVP 阶段 API 设计草案。

## 1. 约定与规范

## 1.1 基础约定
- Base URL: `/api/v1`
- 认证：`Authorization: Bearer <token>`
- 时间格式：ISO8601（UTC）
- 分页参数：`page`（>=1）, `page_size`（1~200）
- 软删除：默认查询过滤 `deleted_at != null`

## 1.2 通用响应结构
```json
{
  "code": "OK",
  "message": "success",
  "request_id": "req_01J...",
  "data": {}
}
```

## 1.3 通用错误码
- `TASK_NOT_FOUND`
- `VERSION_NOT_FOUND`
- `RUN_NOT_FOUND`
- `NODE_NOT_FOUND`
- `INVALID_ARGUMENT`
- `PERMISSION_DENIED`
- `CONFLICT`
- `INTERNAL_ERROR`

---

## 2. 任务中心 API（M1）

## 2.1 创建任务
- **POST** `/tasks`

### Request
```json
{
  "task_code": "recon_sales_daily",
  "task_name": "销售对账日报",
  "category": "finance_recon",
  "description": "采集两站点销售数据并对账",
  "owner": "u_1001",
  "enabled": true,
  "trigger_type": "MANUAL",
  "cron_expr": null,
  "work_dir": "/data/tasks/recon_sales_daily",
  "default_params": {
    "biz_date": "2026-04-01"
  },
  "ai_enabled": true,
  "ai_scenario_template_id": "tmpl_recon_v1"
}
```

### Response
```json
{
  "code": "OK",
  "message": "success",
  "request_id": "req_01",
  "data": {
    "task_id": "task_001",
    "status": "DRAFT",
    "created_at": "2026-04-02T08:00:00Z"
  }
}
```

## 2.2 任务列表
- **GET** `/tasks?page=1&page_size=20&status=PUBLISHED&keyword=销售`

## 2.3 任务详情
- **GET** `/tasks/{task_id}`

## 2.4 更新任务（草稿态）
- **PATCH** `/tasks/{task_id}`

## 2.5 停用/启用任务
- **POST** `/tasks/{task_id}:enable`
- **POST** `/tasks/{task_id}:disable`

## 2.6 手工触发任务
- **POST** `/tasks/{task_id}:run`

### Request
```json
{
  "version_id": "ver_20260402_01",
  "run_type": "FORMAL",
  "params": {
    "biz_date": "2026-04-02"
  }
}
```

---

## 3. 版本与发布 API（M2）

## 3.1 基于发布版创建草稿
- **POST** `/tasks/{task_id}/versions:draft-from-published`

## 3.2 查询版本列表
- **GET** `/tasks/{task_id}/versions`

## 3.3 获取版本详情（含快照）
- **GET** `/tasks/{task_id}/versions/{version_id}`

## 3.4 标记版本已验证
- **POST** `/tasks/{task_id}/versions/{version_id}:verify`

## 3.5 发布版本
- **POST** `/tasks/{task_id}/versions/{version_id}:publish`

## 3.6 回滚版本
- **POST** `/tasks/{task_id}/versions/{version_id}:rollback`

### Request
```json
{
  "target_version_id": "ver_20260330_01",
  "reason": "线上差异率异常升高"
}
```

---

## 4. 节点编排 API（M3/M4/M5）

## 4.1 新增节点
- **POST** `/tasks/{task_id}/versions/{version_id}/nodes`

### Request（网站采集节点）
```json
{
  "node_type": "WEB_SOURCE",
  "node_code": "src_erp_a",
  "node_name": "ERP A 订单导出",
  "config": {
    "source_system": "ERP_A",
    "start_url": "https://erp-a.example.com/login",
    "login_credential_id": "cred_erp_a",
    "steps": [
      {"action": "OPEN", "value": "https://erp-a.example.com/login"},
      {"action": "LOGIN", "value": "form_login"},
      {"action": "CLICK", "value": "#menu-order"},
      {"action": "INPUT", "target": "#biz_date", "value": "${params.biz_date}"},
      {"action": "CLICK", "value": "#btn-query"},
      {"action": "CLICK", "value": "#btn-export"},
      {"action": "WAIT_DOWNLOAD", "timeout_sec": 120}
    ],
    "retry": {"max_attempts": 2, "interval_sec": 30},
    "timeout_sec": 300
  }
}
```

## 4.2 更新节点
- **PATCH** `/tasks/{task_id}/versions/{version_id}/nodes/{node_id}`

## 4.3 删除节点
- **DELETE** `/tasks/{task_id}/versions/{version_id}/nodes/{node_id}`

## 4.4 配置节点依赖
- **PUT** `/tasks/{task_id}/versions/{version_id}/graph`

### Request
```json
{
  "edges": [
    {"from": "node_src_a", "to": "node_proc_recon"},
    {"from": "node_src_b", "to": "node_proc_recon"},
    {"from": "node_upload_fix", "to": "node_proc_recon"},
    {"from": "node_proc_recon", "to": "node_output_report"}
  ]
}
```

## 4.5 节点调试
- **POST** `/tasks/{task_id}/versions/{version_id}/nodes/{node_id}:debug-run`

---

## 5. 文件上传与治理 API（M4/M6）

## 5.1 上传本机文件（到指定运行实例）
- **POST** `/runs/{run_id}/inputs:upload`（`multipart/form-data`）

### Form Fields
- `file`: 二进制文件
- `source_node_id`: 上传节点 ID
- `label`: 文件标签（可选）

## 5.2 查询运行实例文件清单
- **GET** `/runs/{run_id}/files?category=input`

## 5.3 文件血缘查询
- **GET** `/runs/{run_id}/lineage?output_file_id=file_9001`

### Response
```json
{
  "code": "OK",
  "message": "success",
  "request_id": "req_02",
  "data": {
    "output_file_id": "file_9001",
    "inputs": ["file_src_a_01", "file_src_b_02", "file_upload_03"],
    "rule_set_version": "rule_v17",
    "task_version": "ver_20260402_01",
    "model_scenario_version": "ms_qa_v3"
  }
}
```

---

## 6. 数据加工与规则 API（M5/M8）

## 6.1 生成规则草稿（AI）
- **POST** `/tasks/{task_id}/versions/{version_id}/rules:draft-by-ai`

### Request
```json
{
  "input_files": ["file_src_a_01", "file_src_b_02"],
  "prompt": "按订单号+金额匹配，对状态不一致记录输出差异清单",
  "constraints": {
    "output_format": "JSON_SCHEMA",
    "language": "zh-CN"
  }
}
```

## 6.2 获取规则集
- **GET** `/tasks/{task_id}/versions/{version_id}/rules`

## 6.3 保存规则集
- **PUT** `/tasks/{task_id}/versions/{version_id}/rules`

## 6.4 模拟运行
- **POST** `/tasks/{task_id}/versions/{version_id}:simulate`

### Response
```json
{
  "code": "OK",
  "message": "success",
  "request_id": "req_03",
  "data": {
    "run_id": "run_sim_1001",
    "status": "RUNNING"
  }
}
```

## 6.5 获取模拟结果摘要
- **GET** `/runs/{run_id}/summary`

---

## 7. 运行中心 API（M6/M7/M10）

## 7.1 运行列表
- **GET** `/runs?task_id=task_001&status=FAILED&page=1&page_size=20`

## 7.2 运行详情
- **GET** `/runs/{run_id}`

## 7.3 节点明细
- **GET** `/runs/{run_id}/nodes`

## 7.4 失败重试（节点级）
- **POST** `/runs/{run_id}/nodes/{run_node_id}:retry`

## 7.5 从节点恢复执行
- **POST** `/runs/{run_id}:resume-from-node`

### Request
```json
{
  "node_id": "node_proc_recon",
  "mode": "REUSE_EXISTING_INPUTS"
}
```

## 7.6 受控跳过节点
- **POST** `/runs/{run_id}/nodes/{run_node_id}:skip`

## 7.7 人工介入（替换输入文件）
- **POST** `/runs/{run_id}:manual-intervene`

### Request
```json
{
  "action": "REPLACE_INPUT_FILE",
  "target_node_id": "node_upload_fix",
  "remark": "供应商导出文件损坏，人工替换"
}
```

---

## 8. AI 能力中心 API（M8）

## 8.1 模型场景配置列表
- **GET** `/ai/scenarios`

## 8.2 新建/更新模型场景配置
- **POST** `/ai/scenarios`
- **PATCH** `/ai/scenarios/{scenario_id}`

## 8.3 Prompt 模板列表
- **GET** `/ai/prompts?scene=RULE_DEBUG`

## 8.4 新建 Prompt 模板
- **POST** `/ai/prompts`

## 8.5 启停 Prompt 模板
- **POST** `/ai/prompts/{prompt_id}:enable`
- **POST** `/ai/prompts/{prompt_id}:disable`

## 8.6 模型调用日志
- **GET** `/ai/calls?task_id=task_001&run_id=run_123`

---

## 9. 安全与审计 API（M9）

## 9.1 凭证管理
- **POST** `/security/credentials`
- **GET** `/security/credentials`
- **PATCH** `/security/credentials/{credential_id}`
- **POST** `/security/credentials/{credential_id}:rotate`

## 9.2 域名白名单
- **GET** `/security/domain-whitelist`
- **PUT** `/security/domain-whitelist`

## 9.3 审计日志检索
- **GET** `/audit/logs?actor=u_1001&action=PUBLISH_VERSION&page=1&page_size=20`

---

## 10. 通知与调度 API（M10）

## 10.1 调度策略查询
- **GET** `/scheduler/policies?task_id=task_001`

## 10.2 更新调度策略
- **PUT** `/scheduler/policies/{policy_id}`

## 10.3 通知配置
- **GET** `/notifications/channels`
- **PUT** `/notifications/channels/{channel_id}`

## 10.4 发送测试通知
- **POST** `/notifications:test-send`

---

## 11. 状态枚举建议

- 任务状态：`DRAFT`, `DEBUGGING`, `PENDING_VERIFY`, `VERIFIED`, `PUBLISHED`, `DISABLED`
- 版本状态：`DRAFT`, `VERIFIED`, `PUBLISHED`, `ROLLED_BACK`
- 运行类型：`DEBUG`, `SIMULATION`, `FORMAL`
- 运行状态：`QUEUED`, `RUNNING`, `SUCCESS`, `FAILED`, `WAITING_MANUAL`
- 节点类型：`WEB_SOURCE`, `FILE_UPLOAD`, `PROCESSING`, `OUTPUT`

---

## 12. 最小落地优先级（实现顺序）

### P0（必须）
1. 任务 CRUD + 手工触发
2. 版本草稿/发布/回滚
3. 节点编排 + 节点调试
4. 模拟运行 + 运行详情
5. 审计日志 + 基础凭证管理

### P1（增强）
1. 文件血缘接口
2. AI 调用审计过滤能力
3. 从节点恢复 + 受控跳过
4. 通知渠道配置

### P2（后续）
1. Prompt 灰度发布
2. 调度冲突高级策略
3. 成本配额与自动熔断


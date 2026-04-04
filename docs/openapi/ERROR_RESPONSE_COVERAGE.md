# OpenAPI 错误响应覆盖清单（Monolithic）

> 文件：`docs/openapi.mvp.yaml`

## 说明
- 本清单用于快速确认各关键 endpoint 已声明的错误响应。
- 错误响应组件来源：`#/components/responses/{BadRequest|Forbidden|NotFound|Conflict|InternalError}`。

## 覆盖摘要

| Endpoint | Method | 400 | 403 | 404 | 409 | 500 |
|---|---|---:|---:|---:|---:|---:|
| /tasks | POST | ✅ | ✅ | - | ✅ | ✅ |
| /tasks | GET | ✅ | ✅ | - | - | ✅ |
| /tasks/{task_id} | GET | - | - | ✅ | - | - |
| /tasks/{task_id} | PATCH | ✅ | - | ✅ | ✅ | - |
| /tasks/{task_id}:run | POST | ✅ | - | ✅ | ✅ | - |
| /tasks/{task_id}/versions | GET | ✅ | ✅ | ✅ | - | - |
| /tasks/{task_id}/versions:draft-from-published | POST | - | - | ✅ | ✅ | - |
| /tasks/{task_id}/versions/{version_id}:verify | POST | - | - | ✅ | ✅ | - |
| /tasks/{task_id}/versions/{version_id}:publish | POST | - | - | ✅ | ✅ | - |
| /tasks/{task_id}/versions/{version_id}:rollback | POST | ✅ | - | ✅ | ✅ | - |
| /tasks/{task_id}/versions/{version_id}/nodes | POST | ✅ | - | ✅ | - | - |
| /tasks/{task_id}/versions/{version_id}/nodes/{node_id} | PATCH | ✅ | - | ✅ | - | - |
| /tasks/{task_id}/versions/{version_id}/nodes/{node_id} | DELETE | - | - | ✅ | - | - |
| /tasks/{task_id}/versions/{version_id}/graph | PUT | ✅ | - | ✅ | - | - |
| /tasks/{task_id}/versions/{version_id}/rules:draft-by-ai | POST | ✅ | - | ✅ | - | - |
| /tasks/{task_id}/versions/{version_id}:simulate | POST | ✅ | - | ✅ | ✅ | - |
| /runs | GET | ✅ | ✅ | - | - | - |
| /runs/{run_id} | GET | - | - | ✅ | - | - |
| /runs/{run_id}/nodes | GET | - | - | ✅ | - | - |
| /runs/{run_id}/inputs:upload | POST | ✅ | - | ✅ | - | - |
| /runs/{run_id}/lineage | GET | ✅ | - | ✅ | - | - |
| /runs/{run_id}/nodes/{run_node_id}:retry | POST | - | - | ✅ | ✅ | - |
| /runs/{run_id}:resume-from-node | POST | ✅ | - | ✅ | ✅ | - |
| /ai/scenarios | GET | - | ✅ | - | - | - |
| /ai/scenarios | POST | ✅ | ✅ | - | - | - |
| /ai/prompts | GET | - | ✅ | - | - | - |
| /ai/prompts | POST | ✅ | ✅ | - | - | - |
| /security/credentials | GET | - | ✅ | - | - | - |
| /security/credentials | POST | ✅ | ✅ | - | - | - |
| /security/domain-whitelist | GET | - | ✅ | - | - | - |
| /security/domain-whitelist | PUT | ✅ | ✅ | - | - | - |
| /audit/logs | GET | - | ✅ | - | - | - |
| /scheduler/policies | GET | - | ✅ | - | - | - |
| /notifications/channels | GET | - | ✅ | - | - | - |

## 备注
- 本覆盖清单为文档层约定，建议配合 OpenAPI lint 规则做 CI 强校验（例如要求所有写操作至少具备 `400` + `404/409` 的组合）。

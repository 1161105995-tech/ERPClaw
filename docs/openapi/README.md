# OpenAPI 模块化说明

本目录提供 MVP OpenAPI 的模块化拆分版本，方便多人并行维护：

- `openapi.modular.yaml`：入口文件
- `components/`：公共 schema / parameter / response
- `paths/`：按领域拆分接口定义

与 `docs/openapi.mvp.yaml` 保持同一套认证与错误响应约定（`bearerAuth`、`ErrorResponse`、通用 4xx/5xx 响应组件）。

## 建议校验命令

```bash
# 使用 Redocly（如环境已安装）
redocly lint docs/openapi/openapi.modular.yaml

# 使用 OpenAPI Generator validate（如环境已安装）
openapi-generator-cli validate -i docs/openapi/openapi.modular.yaml
```

> 注：当前仓库为文档草案，具体 lint 命令以团队 CI 工具链为准。

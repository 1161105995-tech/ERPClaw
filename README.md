# ERPClaw MVP (Runnable)

一个可运行的最小后端版本（纯 Python 标准库 HTTP Server，无第三方 Web 框架依赖）。

## 启动

```bash
python app/main.py
```

服务默认启动在 `http://127.0.0.1:8000`。

## 关键接口

- `GET /health`
- `POST /api/v1/tasks`
- `GET /api/v1/tasks`
- `GET /api/v1/tasks/{task_id}`
- `GET /api/v1/tasks/{task_id}/versions`
- `POST /api/v1/tasks/{task_id}/versions:draft-from-published`
- `POST /api/v1/tasks/{task_id}/versions/{version_id}:publish`
- `POST /api/v1/tasks/{task_id}/versions/{version_id}:rollback`
- `POST /api/v1/tasks/{task_id}/params`（默认运行参数）
- `POST /api/v1/tasks/{task_id}/schedule`（简易调度配置）
- `POST /api/v1/tasks/{task_id}:run`
- `GET /api/v1/runs`
- `GET /api/v1/runs/{run_id}`
- `GET /api/v1/runs/{run_id}/nodes`
- `POST /api/v1/runs/{run_id}/inputs:upload`（JSON + base64）
- `POST /api/v1/runs/{run_id}/nodes/{run_node_id}:retry`
- `POST /api/v1/runs/{run_id}:resume-from-node`
- `POST /api/v1/scheduler:tick`（手工触发一次调度轮询）

## 运行产物

每次运行会在 `work_dir/runs/{run_id}/` 下生成：
- `input/`（支持手工上传写入）
- `temp/`
- `output/`
- `logs/run.log`
- `meta/snapshot.json`

## 测试

```bash
pytest -q
```

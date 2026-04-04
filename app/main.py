import json
import base64
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any, Dict, Optional, Tuple
from urllib.parse import parse_qs, urlparse
from uuid import uuid4


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def ok(data: Any = None) -> Dict[str, Any]:
    return {
        "code": "OK",
        "message": "success",
        "request_id": f"req_{uuid4().hex[:10]}",
        "data": data,
    }


class ERPClawApp:
    def __init__(self, base_runtime_dir: str = "/tmp/erpclaw_runtime") -> None:
        self.tasks: Dict[str, Dict[str, Any]] = {}
        self.tasks_by_code: Dict[str, str] = {}
        self.runs: Dict[str, Dict[str, Any]] = {}
        self.base_runtime_dir = Path(base_runtime_dir)
        self.base_runtime_dir.mkdir(parents=True, exist_ok=True)
        self.schedules: Dict[str, Dict[str, Any]] = {}

    def _create_task(self, body: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
        required = ["task_code", "task_name", "category", "owner", "work_dir"]
        missing = [k for k in required if not body.get(k)]
        if missing:
            return 400, {"error": f"missing fields: {', '.join(missing)}"}
        if body["task_code"] in self.tasks_by_code:
            return 409, {"error": "task_code already exists"}

        task_id = f"task_{uuid4().hex[:8]}"
        version_id = "v1"
        task = {
            "task_id": task_id,
            "task_code": body["task_code"],
            "task_name": body["task_name"],
            "category": body["category"],
            "description": body.get("description"),
            "owner": body["owner"],
            "enabled": body.get("enabled", True),
            "trigger_type": body.get("trigger_type", "MANUAL"),
            "work_dir": body["work_dir"],
            "status": "DRAFT",
            "default_params": body.get("default_params", {}),
            "created_at": now_iso(),
            "updated_at": now_iso(),
            "published_version_id": None,
            "versions": [
                {
                    "version_id": version_id,
                    "status": "DRAFT",
                    "based_on": None,
                    "created_at": now_iso(),
                }
            ],
        }
        self.tasks[task_id] = task
        self.tasks_by_code[task["task_code"]] = task_id
        return 200, ok({"task_id": task_id, "status": "DRAFT", "created_at": task["created_at"]})

    def _list_tasks(self, query: Dict[str, list]) -> Tuple[int, Dict[str, Any]]:
        status = (query.get("status") or [None])[0]
        keyword = (query.get("keyword") or [None])[0]
        items = list(self.tasks.values())
        if status:
            items = [t for t in items if t["status"] == status]
        if keyword:
            items = [t for t in items if keyword in t["task_name"] or keyword in t["task_code"]]
        return 200, ok({"items": items, "total": len(items)})

    def _task_versions(self, task_id: str) -> Tuple[int, Dict[str, Any]]:
        task = self.tasks.get(task_id)
        if not task:
            return 404, {"error": "task not found"}
        return 200, ok({"items": task["versions"], "total": len(task["versions"])})

    def _new_draft_version(self, task_id: str) -> Tuple[int, Dict[str, Any]]:
        task = self.tasks.get(task_id)
        if not task:
            return 404, {"error": "task not found"}
        version_no = len(task["versions"]) + 1
        vid = f"v{version_no}"
        task["versions"].append(
            {
                "version_id": vid,
                "status": "DRAFT",
                "based_on": task.get("published_version_id"),
                "created_at": now_iso(),
            }
        )
        return 200, ok({"version_id": vid, "status": "DRAFT"})

    def _publish_version(self, task_id: str, version_id: str) -> Tuple[int, Dict[str, Any]]:
        task = self.tasks.get(task_id)
        if not task:
            return 404, {"error": "task not found"}
        target = next((v for v in task["versions"] if v["version_id"] == version_id), None)
        if not target:
            return 404, {"error": "version not found"}

        for v in task["versions"]:
            if v["status"] == "PUBLISHED":
                v["status"] = "HISTORY"
        target["status"] = "PUBLISHED"
        target["published_at"] = now_iso()
        task["published_version_id"] = version_id
        task["status"] = "PUBLISHED"
        return 200, ok({"version_id": version_id, "status": "PUBLISHED"})

    def _rollback_version(self, task_id: str, version_id: str, body: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
        task = self.tasks.get(task_id)
        if not task:
            return 404, {"error": "task not found"}
        target_version_id = body.get("target_version_id")
        if not target_version_id:
            return 400, {"error": "target_version_id is required"}
        target = next((v for v in task["versions"] if v["version_id"] == target_version_id), None)
        if not target:
            return 404, {"error": "target version not found"}

        for v in task["versions"]:
            if v["status"] == "PUBLISHED":
                v["status"] = "HISTORY"
        target["status"] = "PUBLISHED"
        task["published_version_id"] = target_version_id
        return 200, ok({"rolled_back_from": version_id, "current_version": target_version_id})

    def _create_run_dirs(self, task: Dict[str, Any], run_id: str) -> str:
        run_dir = Path(task["work_dir"]) / "runs" / run_id
        for d in ["input", "temp", "output", "logs", "meta"]:
            (run_dir / d).mkdir(parents=True, exist_ok=True)
        return str(run_dir)

    def _append_run_log(self, run: Dict[str, Any], message: str) -> None:
        logs_dir = Path(run["run_dir"]) / "logs"
        logs_dir.mkdir(parents=True, exist_ok=True)
        with open(logs_dir / "run.log", "a", encoding="utf-8") as f:
            f.write(f"[{now_iso()}] {message}\n")

    def _write_run_snapshot(self, run: Dict[str, Any]) -> None:
        meta_dir = Path(run["run_dir"]) / "meta"
        meta_dir.mkdir(parents=True, exist_ok=True)
        snapshot = {
            "run_id": run["run_id"],
            "task_id": run["task_id"],
            "version_id": run["version_id"],
            "run_type": run["run_type"],
            "status": run["status"],
            "generated_at": now_iso(),
        }
        with open(meta_dir / "snapshot.json", "w", encoding="utf-8") as f:
            json.dump(snapshot, f, ensure_ascii=False, indent=2)

    def _run_task(self, task_id: str, body: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
        task = self.tasks.get(task_id)
        if not task:
            return 404, {"error": "task not found"}
        if not body.get("run_type"):
            return 400, {"error": "run_type is required"}

        version_id = body.get("version_id") or task.get("published_version_id")
        if not version_id:
            return 409, {"error": "no published version, please publish first"}

        run_id = f"run_{uuid4().hex[:8]}"
        run_dir = self._create_run_dirs(task, run_id)
        run = {
            "run_id": run_id,
            "task_id": task_id,
            "task_name": task["task_name"],
            "version_id": version_id,
            "run_type": body["run_type"],
            "params": {**task.get("default_params", {}), **body.get("params", {})},
            "status": "SUCCESS",
            "run_dir": run_dir,
            "started_at": now_iso(),
            "ended_at": now_iso(),
            "nodes": [
                {"run_node_id": f"rn_{uuid4().hex[:6]}", "name": "input", "status": "SUCCESS"},
                {"run_node_id": f"rn_{uuid4().hex[:6]}", "name": "process", "status": "SUCCESS"},
            ],
        }
        self.runs[run_id] = run
        self._append_run_log(run, "run created")
        self._write_run_snapshot(run)
        return 200, ok({"run_id": run_id, "status": "SUCCESS", "run_dir": run_dir})

    def _update_default_params(self, task_id: str, body: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
        task = self.tasks.get(task_id)
        if not task:
            return 404, {"error": "task not found"}
        params = body.get("default_params")
        if not isinstance(params, dict):
            return 400, {"error": "default_params must be object"}
        task["default_params"] = params
        task["updated_at"] = now_iso()
        return 200, ok({"task_id": task_id, "default_params": params})

    def _set_schedule(self, task_id: str, body: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
        task = self.tasks.get(task_id)
        if not task:
            return 404, {"error": "task not found"}
        interval_sec = body.get("interval_sec")
        if not isinstance(interval_sec, int) or interval_sec <= 0:
            return 400, {"error": "interval_sec must be positive integer"}
        self.schedules[task_id] = {"interval_sec": interval_sec, "enabled": body.get("enabled", True), "last_tick": None}
        return 200, ok({"task_id": task_id, **self.schedules[task_id]})

    def _scheduler_tick(self) -> Tuple[int, Dict[str, Any]]:
        triggered = []
        for task_id, sch in self.schedules.items():
            if not sch.get("enabled"):
                continue
            task = self.tasks.get(task_id)
            if not task or not task.get("published_version_id"):
                continue
            status, data = self._run_task(task_id, {"run_type": "FORMAL", "params": {}, "version_id": task["published_version_id"]})
            if status == 200:
                sch["last_tick"] = now_iso()
                triggered.append({"task_id": task_id, "run_id": data["data"]["run_id"]})
        return 200, ok({"triggered": triggered, "total": len(triggered)})

    def handle(self, method: str, path: str, body: Optional[Dict[str, Any]] = None) -> Tuple[int, Dict[str, Any]]:
        body = body or {}
        parsed = urlparse(path)
        route = parsed.path
        query = parse_qs(parsed.query)

        if method == "GET" and route == "/health":
            return 200, {"status": "ok", "time": now_iso()}

        if method == "POST" and route == "/api/v1/tasks":
            return self._create_task(body)

        if method == "GET" and route == "/api/v1/tasks":
            return self._list_tasks(query)

        if method == "GET" and route.startswith("/api/v1/tasks/") and route.endswith("/versions"):
            task_id = route.split("/")[4]
            return self._task_versions(task_id)

        if method == "POST" and route.startswith("/api/v1/tasks/") and route.endswith("/versions:draft-from-published"):
            task_id = route.split("/")[4]
            return self._new_draft_version(task_id)

        if method == "POST" and route.startswith("/api/v1/tasks/") and route.endswith(":publish"):
            parts = route.split("/")
            task_id = parts[4]
            version_id = parts[6].split(":")[0]
            return self._publish_version(task_id, version_id)

        if method == "POST" and route.startswith("/api/v1/tasks/") and route.endswith(":rollback"):
            parts = route.split("/")
            task_id = parts[4]
            version_id = parts[6].split(":")[0]
            return self._rollback_version(task_id, version_id, body)

        if method == "POST" and route.startswith("/api/v1/tasks/") and route.endswith("/params"):
            task_id = route.split("/")[4]
            return self._update_default_params(task_id, body)

        if method == "POST" and route.startswith("/api/v1/tasks/") and route.endswith("/schedule"):
            task_id = route.split("/")[4]
            return self._set_schedule(task_id, body)

        if route.startswith("/api/v1/tasks/") and route.endswith(":run") and method == "POST":
            task_id = route.split("/")[4].split(":")[0]
            return self._run_task(task_id, body)

        if route.startswith("/api/v1/tasks/") and method == "GET":
            task_id = route.split("/")[4]
            task = self.tasks.get(task_id)
            if not task:
                return 404, {"error": "task not found"}
            return 200, ok(task)

        if method == "GET" and route == "/api/v1/runs":
            items = list(self.runs.values())
            return 200, ok({"items": items, "total": len(items)})

        if method == "POST" and route == "/api/v1/scheduler:tick":
            return self._scheduler_tick()

        if method == "GET" and route.startswith("/api/v1/runs/") and route.endswith("/nodes"):
            run_id = route.split("/")[4]
            run = self.runs.get(run_id)
            if not run:
                return 404, {"error": "run not found"}
            return 200, ok({"items": run["nodes"], "total": len(run["nodes"])})

        if method == "POST" and route.startswith("/api/v1/runs/") and route.endswith("/inputs:upload"):
            run_id = route.split("/")[4]
            run = self.runs.get(run_id)
            if not run:
                return 404, {"error": "run not found"}
            filename = body.get("filename")
            content_base64 = body.get("content_base64")
            if not filename or not content_base64:
                return 400, {"error": "filename and content_base64 are required"}
            try:
                content = base64.b64decode(content_base64)
            except Exception:
                return 400, {"error": "invalid base64 content"}
            input_path = Path(run["run_dir"]) / "input" / filename
            input_path.parent.mkdir(parents=True, exist_ok=True)
            input_path.write_bytes(content)
            self._append_run_log(run, f"input uploaded: {filename}")
            return 200, ok({"file_path": str(input_path), "size": len(content)})

        if method == "POST" and route.startswith("/api/v1/runs/") and route.endswith(":retry"):
            parts = route.split("/")
            run_id = parts[4]
            run_node_id = parts[6].split(":")[0]
            run = self.runs.get(run_id)
            if not run:
                return 404, {"error": "run not found"}
            node = next((n for n in run["nodes"] if n["run_node_id"] == run_node_id), None)
            if not node:
                return 404, {"error": "run node not found"}
            node["status"] = "SUCCESS"
            self._append_run_log(run, f"node retried: {run_node_id}")
            self._write_run_snapshot(run)
            return 200, ok({"run_node_id": run_node_id, "status": "SUCCESS"})

        if method == "POST" and route.startswith("/api/v1/runs/") and route.endswith(":resume-from-node"):
            run_id = route.split("/")[4].split(":")[0]
            run = self.runs.get(run_id)
            if not run:
                return 404, {"error": "run not found"}
            if not body.get("node_id") or not body.get("mode"):
                return 400, {"error": "node_id and mode are required"}
            run["status"] = "RUNNING"
            self._append_run_log(run, f"resume from node: {body['node_id']} mode={body['mode']}")
            self._write_run_snapshot(run)
            return 200, ok({"run_id": run_id, "resumed_from": body["node_id"], "mode": body["mode"], "status": "RUNNING"})

        if route.startswith("/api/v1/runs/") and route.count("/") == 4 and method == "GET":
            run_id = route.split("/")[4]
            run = self.runs.get(run_id)
            if not run:
                return 404, {"error": "run not found"}
            return 200, ok(run)

        return 404, {"error": "not found"}


app = ERPClawApp()


class Handler(BaseHTTPRequestHandler):
    def _send(self, status: int, data: Dict[str, Any]) -> None:
        payload = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def _read_json(self) -> Dict[str, Any]:
        length = int(self.headers.get("Content-Length", 0))
        if length == 0:
            return {}
        raw = self.rfile.read(length).decode("utf-8")
        return json.loads(raw)

    def do_GET(self) -> None:  # noqa: N802
        status, data = app.handle("GET", self.path)
        self._send(status, data)

    def do_POST(self) -> None:  # noqa: N802
        status, data = app.handle("POST", self.path, self._read_json())
        self._send(status, data)


def run(host: str = "127.0.0.1", port: int = 8000) -> None:
    server = HTTPServer((host, port), Handler)
    print(f"ERPClaw API running on http://{host}:{port}")
    server.serve_forever()


if __name__ == "__main__":
    run()

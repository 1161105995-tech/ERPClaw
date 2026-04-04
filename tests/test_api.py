import os
import shutil
import sys
import tempfile
import base64

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.main import ERPClawApp


def test_health():
    app = ERPClawApp()
    status, data = app.handle("GET", "/health")
    assert status == 200
    assert data["status"] == "ok"


def test_task_create_publish_run_and_resume_flow():
    runtime = tempfile.mkdtemp(prefix="erpclaw_test_")
    try:
        app = ERPClawApp(base_runtime_dir=runtime)

        status, create = app.handle(
            "POST",
            "/api/v1/tasks",
            {
                "task_code": "t001",
                "task_name": "demo task",
                "category": "demo",
                "owner": "u1",
                "work_dir": runtime,
            },
        )
        assert status == 200
        task_id = create["data"]["task_id"]

        status, versions = app.handle("GET", f"/api/v1/tasks/{task_id}/versions")
        assert status == 200
        assert versions["data"]["total"] == 1

        status, publish = app.handle("POST", f"/api/v1/tasks/{task_id}/versions/v1:publish", {})
        assert status == 200
        assert publish["data"]["status"] == "PUBLISHED"

        status, set_params = app.handle(
            "POST",
            f"/api/v1/tasks/{task_id}/params",
            {"default_params": {"biz_date": "2026-04-02", "region": "CN"}},
        )
        assert status == 200
        assert set_params["data"]["default_params"]["region"] == "CN"

        status, run = app.handle(
            "POST",
            f"/api/v1/tasks/{task_id}:run",
            {"run_type": "FORMAL"},
        )
        assert status == 200
        run_id = run["data"]["run_id"]
        run_dir = run["data"]["run_dir"]
        run_detail_status, run_detail = app.handle("GET", f"/api/v1/runs/{run_id}")
        assert run_detail_status == 200
        assert run_detail["data"]["params"]["biz_date"] == "2026-04-02"
        for d in ["input", "temp", "output", "logs", "meta"]:
            assert os.path.isdir(os.path.join(run_dir, d))

        payload = base64.b64encode("hello".encode("utf-8")).decode("utf-8")
        status, upload = app.handle(
            "POST",
            f"/api/v1/runs/{run_id}/inputs:upload",
            {"filename": "manual.txt", "content_base64": payload},
        )
        assert status == 200
        assert os.path.isfile(os.path.join(run_dir, "input", "manual.txt"))

        status, nodes = app.handle("GET", f"/api/v1/runs/{run_id}/nodes")
        assert status == 200
        first_node = nodes["data"]["items"][0]["run_node_id"]

        status, retry = app.handle("POST", f"/api/v1/runs/{run_id}/nodes/{first_node}:retry", {})
        assert status == 200
        assert retry["data"]["status"] == "SUCCESS"

        status, resume = app.handle(
            "POST",
            f"/api/v1/runs/{run_id}:resume-from-node",
            {"node_id": first_node, "mode": "REUSE_EXISTING_INPUTS"},
        )
        assert status == 200
        assert resume["data"]["status"] == "RUNNING"
        assert os.path.isfile(os.path.join(run_dir, "logs", "run.log"))
        assert os.path.isfile(os.path.join(run_dir, "meta", "snapshot.json"))

        status, schedule = app.handle("POST", f"/api/v1/tasks/{task_id}/schedule", {"interval_sec": 60, "enabled": True})
        assert status == 200
        assert schedule["data"]["enabled"] is True

        status, tick = app.handle("POST", "/api/v1/scheduler:tick", {})
        assert status == 200
        assert tick["data"]["total"] >= 1
    finally:
        shutil.rmtree(runtime, ignore_errors=True)

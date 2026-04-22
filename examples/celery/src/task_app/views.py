from celery.result import AsyncResult
from flask import Blueprint
from flask import jsonify
from flask import request

from . import tasks

bp = Blueprint("tasks", __name__, url_prefix="/tasks")


def _task_response(result: AsyncResult) -> dict[str, object]:
    """Build a standardized response dict for a task result query."""
    ready = result.ready()
    response: dict[str, object] = {
        "ready": ready,
        "successful": result.successful() if ready else None,
        "value": result.get() if ready else result.result,
        "task_id": result.id,
        "state": result.state,
    }
    return response


@bp.get("/result/<id>")
def result(id: str) -> dict[str, object]:
    result = AsyncResult(id)
    return _task_response(result)


@bp.post("/add")
def add() -> dict[str, object]:
    a = request.form.get("a", type=int)
    b = request.form.get("b", type=int)
    result = tasks.add.delay(a, b)
    return {"result_id": result.id}


@bp.post("/multiply")
def multiply() -> dict[str, object]:
    a = request.form.get("a", type=int)
    b = request.form.get("b", type=int)
    result = tasks.multiply.delay(a, b)
    return {"result_id": result.id}


@bp.post("/block")
def block() -> dict[str, object]:
    result = tasks.block.delay()
    return {"result_id": result.id}


@bp.post("/process")
def process() -> dict[str, object]:
    result = tasks.process.delay(total=request.form.get("total", type=int))
    return {"result_id": result.id}


@bp.post("/batch")
def batch():
    """Submit multiple add tasks at once from JSON body.

    Uses compact JSON output for efficiency since batch responses
    can be large.
    """
    data = request.get_json(silent=True) or {}
    operations = data.get("operations", [])
    results = []
    for op in operations:
        a = op.get("a", 0)
        b = op.get("b", 0)
        task_type = op.get("type", "add")
        if task_type == "multiply":
            r = tasks.multiply.delay(a, b)
        else:
            r = tasks.add.delay(a, b)
        results.append({"result_id": r.id, "type": task_type})
    return jsonify(submitted=len(results), tasks=results, _compact=True)

import asyncio
import json

from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.entities import EvalResult, EvalRun, Run, ToolCall
from app.observability.metrics import BAD_CASES, EVAL_RUNS


async def enqueue_eval(redis: Redis, eval_run: EvalRun) -> None:
    await redis.lpush("eval_jobs", json.dumps({"eval_run_id": eval_run.id, "run_id": eval_run.run_id}))
    EVAL_RUNS.labels("queued").inc()


async def process_eval_job(session: AsyncSession, eval_run_id: str, run_id: str) -> EvalResult | None:
    eval_run = await session.get(EvalRun, eval_run_id)
    run = await session.get(Run, run_id)
    if eval_run is None or run is None:
        return None
    tool_calls = list((await session.execute(ToolCall.__table__.select().where(ToolCall.run_id == run_id))).mappings())
    failure_count = sum(1 for item in tool_calls if item["status"] in {"failed", "denied"})
    score = max(0.0, 1.0 - (failure_count * 0.2) - (run.total_cost / 100))
    verdict = "pass" if score >= 0.7 else "review"
    summary = f"Run {run.external_run_id} evaluated with score {score:.2f} and {failure_count} tool-call issues."
    eval_run.status = "completed"
    result = EvalResult(
        eval_run_id=eval_run.id,
        run_id=run.id,
        score=score,
        verdict=verdict,
        summary=summary,
        result_metadata={"failure_count": failure_count, "total_cost": run.total_cost},
    )
    session.add(result)
    EVAL_RUNS.labels("completed").inc()
    if verdict != "pass":
        BAD_CASES.labels("high").inc()
    return result


async def worker_loop(redis: Redis, session_factory) -> None:
    while True:
        job = await redis.brpop("eval_jobs", timeout=5)
        if not job:
            await asyncio.sleep(1)
            continue
        _, payload = job
        data = json.loads(payload)
        async with session_factory() as session:
            await process_eval_job(session, data["eval_run_id"], data["run_id"])
            await session.commit()

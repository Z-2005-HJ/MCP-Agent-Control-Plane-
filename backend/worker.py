import asyncio

from app.db.session import SessionLocal, redis_client
from app.services.evals import worker_loop


async def main() -> None:
    await worker_loop(redis_client, SessionLocal)


if __name__ == "__main__":
    asyncio.run(main())


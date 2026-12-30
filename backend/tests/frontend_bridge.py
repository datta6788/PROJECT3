"""Test-only bridge: send JSON requests to a fresh real FastAPI ASGI app.
No listening network socket and no connection to the owner's database.
"""
import asyncio
import json
import sys
from datetime import UTC, datetime

import httpx

from app.core.config import AppConfig
from app.main import create_app


async def main():
    app = create_app(config=AppConfig(storage="memory"),
                     clock=lambda: datetime(2026, 12, 27, 12, tzinfo=UTC))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://localhost") as client:
        for line in sys.stdin:
            event = json.loads(line)
            response = await client.request(event["method"], event["path"],
                                            content=event.get("body"), headers=event.get("headers", {}))
            print(json.dumps({"id": event["id"], "status": response.status_code, "body": response.text}), flush=True)


if __name__ == "__main__":
    asyncio.run(main())

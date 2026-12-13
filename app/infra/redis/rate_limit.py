"""Fixed-window login limiting. Redis keys expire; no topics or pub/sub."""

import asyncio
import hashlib
import time
from typing import cast

from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.core.exceptions import RateLimited, Unavailable

SCRIPT = """
local n = redis.call('INCR', KEYS[1])
if n == 1 then redis.call('EXPIRE', KEYS[1], ARGV[1]) end
return n
"""


class LoginLimiter:
    def __init__(
        self, limit: int, window: int, redis: Redis | None = None
    ) -> None:
        self.limit: int = limit
        self.window: int = window
        self.redis: Redis | None = redis
        self.entries: dict[str, tuple[int, float]] = {}
        self.lock: asyncio.Lock = asyncio.Lock()

    async def check(self, identity: str) -> None:
        key = "library:login:" + hashlib.sha256(identity.encode()).hexdigest()
        if self.redis is not None:
            try:
                count = cast(
                    int, await self.redis.eval(SCRIPT, 1, key, self.window)
                )
            except RedisError as exc:
                raise Unavailable("Login limiter unavailable") from exc
        else:
            # Local single-process development only. Compose uses Redis.
            async with self.lock:
                now = time.monotonic()
                self.entries = {
                    k: v for k, v in self.entries.items() if v[1] > now
                }
                count, deadline = self.entries.get(key, (0, now + self.window))
                count += 1
                self.entries[key] = (count, deadline)
        if count > self.limit:
            raise RateLimited("Too many login attempts", self.window)

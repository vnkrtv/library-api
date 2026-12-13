"""Fixed-window login limiting. Redis keys expire; no topics or pub/sub."""

import asyncio
import hashlib
import time

from fastapi import HTTPException
from redis.exceptions import RedisError

SCRIPT = """
local n = redis.call('INCR', KEYS[1])
if n == 1 then redis.call('EXPIRE', KEYS[1], ARGV[1]) end
return n
"""


class LoginLimiter:
    def __init__(self, limit, window, redis=None):
        self.limit = limit
        self.window = window
        self.redis = redis
        self.entries = {}
        self.lock = asyncio.Lock()

    async def check(self, identity: str):
        key = "library:login:" + hashlib.sha256(identity.encode()).hexdigest()
        if self.redis is not None:
            try:
                count = await self.redis.eval(SCRIPT, 1, key, self.window)
            except RedisError as exc:
                raise HTTPException(503, "Login limiter unavailable") from exc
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
            raise HTTPException(
                429,
                "Too many login attempts",
                headers={"Retry-After": str(self.window)},
            )

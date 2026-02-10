import logging
import asyncpg

logger = logging.getLogger(__name__)

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS warnings (
    id           SERIAL PRIMARY KEY,
    guild_id     BIGINT NOT NULL,
    user_id      BIGINT NOT NULL,
    moderator_id BIGINT NOT NULL,
    reason       TEXT NOT NULL DEFAULT 'No reason provided',
    created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS server_config (
    guild_id       BIGINT PRIMARY KEY,
    log_channel_id BIGINT,
    mute_role_id   BIGINT,
    anti_spam      BOOLEAN NOT NULL DEFAULT FALSE,
    spam_threshold INT NOT NULL DEFAULT 5,
    spam_interval  INT NOT NULL DEFAULT 5
);

CREATE TABLE IF NOT EXISTS reminders (
    id         SERIAL PRIMARY KEY,
    user_id    BIGINT NOT NULL,
    channel_id BIGINT NOT NULL,
    guild_id   BIGINT NOT NULL,
    message    TEXT NOT NULL,
    remind_at  TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS polls (
    id         SERIAL PRIMARY KEY,
    guild_id   BIGINT NOT NULL,
    channel_id BIGINT NOT NULL,
    message_id BIGINT,
    author_id  BIGINT NOT NULL,
    question   TEXT NOT NULL,
    options    TEXT[] NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    ends_at    TIMESTAMPTZ,
    active     BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS poll_votes (
    id         SERIAL PRIMARY KEY,
    poll_id    INT NOT NULL REFERENCES polls(id) ON DELETE CASCADE,
    user_id    BIGINT NOT NULL,
    option_idx INT NOT NULL,
    UNIQUE(poll_id, user_id)
);

CREATE TABLE IF NOT EXISTS mod_actions (
    id           SERIAL PRIMARY KEY,
    guild_id     BIGINT NOT NULL,
    action       TEXT NOT NULL,
    target_id    BIGINT NOT NULL,
    moderator_id BIGINT NOT NULL,
    reason       TEXT,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS command_logs (
    id         SERIAL PRIMARY KEY,
    guild_id   BIGINT,
    user_id    BIGINT NOT NULL,
    command    TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
"""


class Database:
    def __init__(self):
        self.pool = None

    async def connect(self, config):
        logger.info("Connecting to PostgreSQL at %s:%s", config.db_host, config.db_port)
        self.pool = await asyncpg.create_pool(
            host=config.db_host,
            port=config.db_port,
            user=config.db_user,
            password=config.db_password,
            database=config.db_name,
            min_size=2,
            max_size=10,
        )
        await self._init_tables()
        logger.info("Database connected")

    async def close(self):
        if self.pool:
            await self.pool.close()
            logger.info("Database pool closed")

    async def _init_tables(self):
        async with self.pool.acquire() as conn:
            await conn.execute(SCHEMA_SQL)

    async def execute(self, query, *args):
        async with self.pool.acquire() as conn:
            return await conn.execute(query, *args)

    async def fetch(self, query, *args):
        async with self.pool.acquire() as conn:
            return await conn.fetch(query, *args)

    async def fetchrow(self, query, *args):
        async with self.pool.acquire() as conn:
            return await conn.fetchrow(query, *args)

    async def fetchval(self, query, *args):
        async with self.pool.acquire() as conn:
            return await conn.fetchval(query, *args)

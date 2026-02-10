# discord bot

moderation + utility bot for discord. python, discord.py, postgresql.

## setup

you need python 3.11+, postgresql, and a discord bot token.

1. install deps
```
pip install -r requirements.txt
```

2. make a `.env` file (theres an example in `.env.example`) and put your bot token in it

3. create a postgres database called `discord_bot` (tables get made automatically)

4. run it
```
python run.py
```

theres also docker support if you want, just do `docker compose up -d --build`

## commands

all slash commands btw

**moderation**
- `/kick` - kick a member
- `/ban` - ban a member
- `/unban` - unban someone by id
- `/warn` - warn a member
- `/warnings` - check someones warnings
- `/clearwarnings` - clear all warnings for a member
- `/purge` - delete messages in bulk (up to 100)

**utility**
- `/help` - shows all the commands
- `/serverinfo` - server info/stats
- `/userinfo` - info about a user
- `/avatar` - get someones avatar
- `/ping` - bot latency

**polls**
- `/poll create` - make a poll (up to 10 options)
- `/poll vote` - vote on a poll
- `/poll results` - see poll results
- `/poll end` - end a poll

**reminders**
- `/remind` - set a reminder (like 1h30m, 2d, etc)
- `/reminders` - list your reminders
- `/cancelreminder` - cancel a reminder

**roles**
- `/role add` - give someone a role
- `/role remove` - remove a role from someone
- `/role info` - info about a role

**config**
- `/config logchannel` - set the log channel for mod actions
- `/config antispam` - turn on/off antispam + set thresholds

## antispam

tracks how fast people send messages. if someone spams they get timed out for 60s. you can configure the threshold and interval per server with `/config antispam`.

## logging

command usage, mod actions, joins/leaves all get logged to the database. if you set a log channel with `/config logchannel` it'll post there too. also logs to console and `bot.log`.

## env vars

- `DISCORD_TOKEN` - your bot token (required)
- `BOT_PREFIX` - command prefix, default `!` (Slash commands work as well)
- `DB_HOST` - postgres host, default `localhost`
- `DB_PORT` - postgres port, default `5432`
- `DB_USER` - postgres user, default `postgres`
- `DB_PASSWORD` - postgres password, default `postgres`
- `DB_NAME` - database name, default `discord_bot`

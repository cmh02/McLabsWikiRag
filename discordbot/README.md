# MCLabs Discord Bot

Run `/ping` to get `Pong!`. The bot registers its slash command globally at startup and connects only to Discord.

From the repository root, run the bot with `DISCORD_BOT_TOKEN` set in the
environment. uv installs the dependencies in the bot's own environment.

```sh
cd discordbot
uv run bot.py
```

To build its container from the repository root, run
`docker build -f discordbot/bot.DockerFile -t mclabs-discord-bot .`.
Pass `DISCORD_BOT_TOKEN` to the container at runtime.

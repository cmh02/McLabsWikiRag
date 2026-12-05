# MCLabs Discord Bot

Run `/ping` to get `Pong!`. The bot registers its slash command globally at startup and connects only to Discord.

From the repository root, install the bot's dependencies and run it with
`DISCORD_BOT_TOKEN` set in the environment.

```sh
python -m pip install -r discordbot/requirements.txt
python discordbot/bot.py
```

To build its container from the repository root, run
`docker build -f discordbot/bot.DockerFile -t mclabs-discord-bot .`.
Pass `DISCORD_BOT_TOKEN` to the container at runtime.

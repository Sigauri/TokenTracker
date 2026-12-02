# TokenTracker

A Telegram bot that watches crypto exchanges for newly listed trading pairs and announces them as soon as they appear.

TokenTracker polls the public market-info APIs of **Binance**, **BingX** and **Bitget** (spot and USDT-margined futures), detects USDT pairs that weren't there before, and sends a notification to every subscribed user and to a dedicated Telegram group per exchange.

## How it works

```
 ┌──────────────┐   every 10s    ┌──────────┐   every 10s   ┌──────────────┐
 │    poller    │ ─────────────▶ │  Redis   │ ◀──────────── │     bot      │
 │ Binance/BingX│  push new      │ <exch>:  │  diff against │  (aiogram)   │
 │ /Bitget APIs │  symbols       │ <market>:│  local cache  │              │
 └──────────────┘                │ symbols  │               └──────┬───────┘
                                 └──────────┘                      │
                                                     ┌─────────────┴────────────┐
                                                     ▼                          ▼
                                             subscribed users           per-exchange group
                                             (from PostgreSQL)          (BINANCE/BINGX/BITGET_GROUP_ID)
```

The project is split into two services that share code from `common/`:

- **poller** (`poller/`) fetches the symbol list from each exchange.
  - On startup it clears and re-seeds the Redis lists, so pairs that already exist are never announced.
  - It then polls every `POLLING_INTERVAL` seconds (default 10).
  - Any symbol not yet in Redis is appended to `<exchange>:<spot|futures>:symbols`.
  - Failed requests are retried (`MAX_RETRIES`, `RETRY_DELAY` in `poller/constants.py`).
- **bot** (`bot/`) is the Telegram bot.
  - It keeps an in-memory copy of each Redis list and checks it every 10 seconds.
  - When new symbols show up, it messages every user registered in PostgreSQL and the Telegram group for that exchange.

### Tracked markets

| Exchange | Spot                                  | Futures                                   |
|----------|---------------------------------------|-------------------------------------------|
| Binance  | `TRADING` status, quote asset USDT    | USDⓈ-M, `TRADING` status, quote asset USDT |
| BingX    | status `1`, symbol ending in `USDT`   | perpetual swaps, status `1`, ending in `USDT` |
| Bitget   | `online` status, quote coin USDT      | `USDT-FUTURES` contracts                  |

The endpoints are defined in `poller/constants.py`.

## Bot commands

| Command  | Description |
|----------|-------------|
| `/start` | Subscribes you to new-listing notifications. |
| `/last`  | In a private chat, shows the 15 most recent pairs for every exchange and market. In an exchange group, shows only that exchange's pairs. |

Bot messages are in Russian.

## Project structure

```
.
├── bot/
│   ├── bot.py            # entry point: DB init, Redis watcher, aiogram dispatcher
│   ├── handlers/         # /start and /last command handlers
│   ├── services.py       # broadcasting to users and groups
│   ├── models.py         # SQLAlchemy models (users)
│   └── db.py             # async engine / session
├── poller/
│   ├── runner.py         # entry point: seed Redis, poll loop, diffing
│   ├── BaseFetcher.py    # HTTP fetching with retries
│   ├── BinanceFetcher.py
│   ├── BingxFetcher.py
│   ├── BitGetFetcher.py
│   └── constants.py      # API URLs, retry and polling settings
├── common/
│   ├── settings.py       # configuration via pydantic-settings
│   └── redis_client.py   # shared async Redis client
├── docker-compose.yaml
└── requirements.txt
```

## Getting started

### Prerequisites

- Docker and Docker Compose, **or** Python 3.12 with PostgreSQL and Redis running locally
- A Telegram bot token from [@BotFather](https://t.me/BotFather)
- Three Telegram groups (one per exchange) with the bot added as a member, plus their chat IDs

### Configuration

Copy the example env file and fill it in:

```bash
cp .env.example .env
```

| Variable            | Required | Default     | Description |
|---------------------|----------|-------------|-------------|
| `BOT_TOKEN`         | yes      | —           | Telegram bot token |
| `BINANCE_GROUP_ID`  | yes      | —           | Chat ID of the Binance notifications group |
| `BINGX_GROUP_ID`    | yes      | —           | Chat ID of the BingX notifications group |
| `BITGET_GROUP_ID`   | yes      | —           | Chat ID of the Bitget notifications group |
| `POSTGRES_DB`       | no       | `postgres`  | Database name (also used to create the Postgres container's database) |
| `POSTGRES_USER`     | no       | `postgres`  | Database user (also used to create the Postgres container's user) |
| `POSTGRES_PASSWORD` | no       | `admin`     | Database password (also used by the Postgres container) |
| `POSTGRES_HOST`     | no       | `localhost` | Database host |
| `POSTGRES_PORT`     | no       | `5432`      | Database port |
| `REDIS_HOST`        | no       | `localhost` | Redis host |
| `REDIS_PORT`        | no       | `6379`      | Redis port |

> Both the bot and the poller read `.env`, so all three `*_GROUP_ID` variables must be set even for the poller.
>
> Under Docker Compose, `POSTGRES_HOST`, `POSTGRES_PORT`, `REDIS_HOST` and `REDIS_PORT` are set to the container addresses automatically, so the same `.env` works both locally and in Docker.

### Run with Docker Compose

```bash
docker compose up --build
```

This starts four containers:

- PostgreSQL on host port `5432`
- Redis on host port `6380`
- the poller
- the bot

The bot and poller wait for PostgreSQL to pass its health check before starting. The database schema is created automatically when the bot starts.

The project directory is mounted into the containers, so code changes only need a container restart, not a rebuild.

### Run locally

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# in one terminal
python -m poller.runner

# in another terminal
python -m bot.bot
```

Run both commands from the repository root so that the `bot`, `poller` and `common` packages can be imported.

## Tests

```bash
python -m unittest discover -s poller -t .
```

The tests mock the HTTP layer, so they don't need network access, Redis, PostgreSQL or a `.env` file.

## Debugging

Both containers start under [debugpy](https://github.com/microsoft/debugpy) and listen for a debugger:

| Service | Port   |
|---------|--------|
| bot     | `5678` |
| poller  | `5679` |

With VS Code, use an "attach" configuration pointing at `localhost` and the port above, mapping the local workspace to `/app`.

Logs are printed to stdout and also appended to `bot.log` in the working directory.

## Adding an exchange

1. Add the spot/futures API URLs to `poller/constants.py`.
2. Create a fetcher that subclasses `BaseSymbolFetcher`. Its `fetch()` must return `(spot_symbols, futures_symbols)` as lists of strings, oldest listing first.
3. Register the fetcher in the `fetchers` list in `poller/runner.py`. Its `name`, lowercased, becomes the Redis key prefix.
4. Add a `<EXCHANGE>_GROUP_ID` setting to `common/settings.py` and to the group mappings in `bot/services.py` and `bot/handlers/last.py`.

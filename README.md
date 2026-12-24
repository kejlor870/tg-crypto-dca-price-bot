# tg-crypto-dca-price-bot

Telegram bot that records crypto buys and sells and keeps a per-user portfolio. It is a ledger, not a trading client: it never talks to an exchange, never places orders, and never fetches a market price. Every quantity and price is entered by the user. Displayed prices are labeled USDC because that is the unit the interface assumes, not because a quote was downloaded.

Positions are rebuilt from the stored history. The cost basis is a moving average: a buy adds `quantity * price` to the total cost, and a sell removes `quantity * average_buy_price`. The sale price is stored on the transaction, but it does not change the remaining cost basis.

## Stack

| Piece | Role |
|---|---|
| Python 3.9+ | Runtime. Annotations use `from __future__ import annotations`, so 3.9 is enough. |
| [python-telegram-bot](https://github.com/python-telegram-bot/python-telegram-bot) 22.5 | Long polling, commands, inline keyboards. Transitive HTTP stack is `httpx`. |
| `python-dotenv` | Loads `.env` from the project root. |
| `sqlite3` (stdlib) | One connection, created in `Database`, shared by the repository. |
| `decimal.Decimal` | Quantities, prices, and costs. Floats are not used. |

`requirements.txt` is a pinned set of direct and transitive packages. The application code imports `python-dotenv` and `python-telegram-bot` only.

## Layout

```text
app/config.py                      env parsing and path resolution
app/main.py                        process entrypoint, handler registration
app/handlers.py                    commands, callbacks, HTML replies
app/keyboards.py                   inline keyboards
app/translations.py                pl / en strings, str.format interpolation
database/database.py               schema, language setting
database/transaction_repository.py parameterized SQL
models/transaction.py              immutable buy/sell record
models/portfolio.py                quantity and total cost for one symbol
services/transaction_service.py    writes, deletes, in-memory portfolios
services/export_service.py         CSV export
tests/                             unittest, in-memory SQLite
```

There is no web server. The process blocks in `Application.run_polling()`.

## Configuration

Copy the example file and edit it. `.env` is gitignored.

```bash
cp .env.example .env
```

```env
BOT_TOKEN=123456:telegram-bot-token
ALLOWED_USER_ID=123456789
DATABASE_PATH=data/crypto_tracker.db
```

`load_config()` in `app/config.py` refuses to start unless all three values are present. `ALLOWED_USER_ID` must be an integer greater than zero. A relative `DATABASE_PATH` is resolved against the project root (the parent of `app/`), not against the shell's current directory.

The token is passed only to `Application.builder().token(...)`. It is not printed.

### Access control

Two checks are active:

- `update.effective_chat.type` must be `"private"`. Group and supergroup updates are rejected.
- Every read and write is filtered by `update.effective_user.id`. A user cannot load, delete, export, or reset another user's rows. `tests/test_user_isolation.py` covers portfolio, history, delete, and reset.

`ALLOWED_USER_ID` is loaded and stored on `application.bot_data["telegram_user_id"]`, and that id is included when portfolios are rebuilt at startup. The comparison that would reject every other Telegram user is present in `app/handlers.py` but commented out. As shipped, anyone who can open a private chat with the bot can use it. Their data stays separate. Treat the bot token as a secret anyway: anyone who has it can receive the same updates.

## Run

From the repository root, so that `app`, `database`, `models`, and `services` are importable:

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m app.main
```

On startup `main()` does the following:

1. Creates the parent directory of the database file.
2. Opens SQLite and runs `Database.initialize()` (`CREATE TABLE IF NOT EXISTS`, plus an index).
3. Loads every distinct `user_id` from `transactions`, adds `ALLOWED_USER_ID`, and rebuilds each portfolio in memory.
4. Registers command and callback handlers, then polls Telegram.
5. Closes the SQLite connection when polling stops.

`post_init` publishes the command list shown by the Telegram client: `/start`, `/buy`, `/sell`, `/portfolio`, `/history`, `/settings`.

## Commands

| Command | Arguments | Effect |
|---|---|---|
| `/start` | none | Welcome text and the main menu. |
| `/buy` | `SYMBOL QTY PRICE` | Insert a `BUY` and update that symbol's portfolio. |
| `/sell` | `SYMBOL QTY PRICE` | Insert a `SELL` if the portfolio holds enough. |
| `/portfolio` | none | Open positions (`quantity > 0`) and the sum of their cost. |
| `/history` | none | Menu: last 10 transactions, or the full history of one symbol. |
| `/settings` | none | Language, CSV export, factory reset. |

```text
/buy BTC 0.05 92000
/sell BTC 0.02 98000
```

The same two commands are accepted as a normal message when the text starts with `@<bot_username>`, for example `@my_bot /buy BTC 0.05 92000`. Other free text is ignored.

Parsing rules in `_handle_transaction_command`:

- Exactly three arguments. Otherwise the handler replies with the expected format and does not write.
- A decimal comma is replaced with a dot (`0,05` becomes `0.05`). Thousands separators are not stripped.
- Both numbers must be finite `Decimal` values strictly greater than zero. `NaN` and `Infinity` are rejected.
- The symbol is stripped and uppercased. It is not matched against a coin list.
- Domain errors (`ValueError`, `TypeError`) are returned as text. `sqlite3.Error` is logged with a traceback and the user gets a generic database message.

Replies that include a symbol use `parse_mode="HTML"`. Symbols pass through `html.escape` before they are interpolated.

## Portfolio math

State for one user and one symbol lives in `Portfolio`: `quantity` and `total_cost`, both `Decimal` and both `>= 0`.

```text
average_buy_price = total_cost / quantity     # 0 when quantity is 0

buy(q, p):
    quantity   += q
    total_cost += q * p

sell(q, p):
    reject if q > quantity
    quantity   -= q
    total_cost -= q * average_buy_price
    if quantity == 0:
        total_cost = 0
```

The sale price `p` is required to be `> 0` and is stored on the `SELL` row. It is not applied to `total_cost`. Selling the last unit zeroes the cost so a later buy does not inherit a rounding remainder.

`TransactionService` keeps `dict[user_id, dict[symbol, Portfolio]]`. The database is the source of truth:

- `add_buy` inserts the row, then updates memory. On failure it rebuilds that user from SQL and re-raises.
- `add_sell` checks the in-memory quantity, inserts the row, then updates memory, with the same rebuild-on-failure path.
- `rebuild_portfolios` clears that user and replays their rows from oldest to newest (`get_all` returns newest first; rebuild iterates `reversed`).
- A `SELL` with no preceding `BUY`, or a `SELL` larger than the running quantity, raises during rebuild. Startup will abort if stored history is already inconsistent.

`delete_transaction` does not delete first. It replays every other row of that user on throwaway `Portfolio` objects. Only when that replay succeeds does it `DELETE` the row and rebuild. A delete that would leave a `SELL` without a matching `BUY` is refused and the table is left unchanged.

`reset_user_data` deletes every transaction for that `user_id` and drops the in-memory dict entry. Language settings in `user_settings` are not removed.

## Persistence

```sql
CREATE TABLE transactions (
    id TEXT PRIMARY KEY,                  -- UUID4, stored canonical text
    user_id INTEGER NOT NULL,             -- Telegram user id
    transaction_type TEXT NOT NULL        -- CHECK IN ('BUY', 'SELL')
        CHECK (transaction_type IN ('BUY', 'SELL')),
    symbol TEXT NOT NULL,
    quantity TEXT NOT NULL,               -- Decimal as text, not REAL
    price TEXT NOT NULL,
    created_at TEXT NOT NULL              -- timezone-aware UTC, datetime.isoformat()
);

CREATE INDEX idx_transactions_user_created
    ON transactions (user_id, created_at);

CREATE TABLE user_settings (
    user_id INTEGER PRIMARY KEY,
    language TEXT NOT NULL DEFAULT 'en'   -- CHECK IN ('pl', 'en')
        CHECK (language IN ('pl', 'en'))
);
```

All repository statements use `?` parameters. `user_id` is taken from the Telegram update, never from callback data. Callback payloads carry a symbol (`history_symbol:<SYMBOL>`) or a transaction UUID (`delete_tx:<uuid>`, `confirm_delete:<uuid>`), and the handler binds them to the caller id.

`created_at` is set in `Transaction.__init__` with `datetime.now(timezone.utc)`. `Transaction.from_db` restores the original id and timestamp after the constructor runs.

The file under `data/` is a normal SQLite database. `.gitignore` excludes `data/*.db` and the `-journal`, `-wal`, and `-shm` sidecars. There is no encryption at rest. The connection is opened with the library default: no `timeout`, no `WAL`, and `check_same_thread=True`. Handlers run on the polling thread because `concurrent_updates` is left at the library default (`False`). Do not enable concurrent updates without giving each thread its own connection.

## Settings and export

Language is `pl` or `en`, stored in `user_settings`. A user with no row gets `en`. Strings live in `app/translations.py` and are rendered with `str.format`.

CSV export (`services/export_service.py`):

- semicolon separator
- UTF-8 with BOM, so Excel recognizes the encoding
- columns: Date, Type, Symbol, Quantity, Price, Transaction Value, Transaction ID
- rows from oldest to newest
- the handler refuses to send a file when the user has zero transactions
- a 10-second cooldown is kept in `context.user_data["last_csv_export"]` (memory only, cleared on restart)

The file name is always `transaction_history.csv`.

Factory reset asks for a second button press (`settings_reset` then `confirm_reset`) and deletes only the caller's transaction rows.

## Callback data

Inline buttons do not trust a user id inside `callback_data`. The routed values are fixed tokens (`portfolio`, `history`, `buy`, `sell`, `settings`, `start`, language codes, reset confirmations) or one of:

```text
history_symbol:<SYMBOL>
delete_tx:<UUID>
confirm_delete:<UUID>
cancel_delete:<UUID>
```

Telegram limits `callback_data` to 64 bytes. A very long symbol can make the history button fail to send. UUID buttons fit.

## Tests

`unittest`, no third-party test runner. Database tests use `Database(":memory:")`.

```bash
python -m unittest discover -s tests -v
```

| Module | What it locks in |
|---|---|
| `test_config.py` | Required env vars, integer user id, relative database path. |
| `test_transaction.py` | Type, symbol, and `Decimal` guards on `Transaction`. |
| `test_portfolio.py` | Average-cost buy and sell, including oversell. |
| `test_transaction_repository.py` | Insert, list, get, delete. |
| `test_transaction_service.py` | Service rules and rebuild. |
| `test_database.py` | Schema and language setting. |
| `test_user_isolation.py` | One user cannot see, delete, or reset another user's rows. |
| `test_export_service.py` | CSV shape. |
| `test_factory_reset.py` | Reset scope. |
| `test_restart_rebuild.py` | Portfolios reconstructed after a new service instance. |

## What this process does not do

- No exchange API, no API keys, no price feed, no DCA scheduler.
- No profit against a live quote. `total_cost` is the remaining average-cost basis of recorded buys.
- No authentication beyond Telegram's user id and the private-chat check described above.
- No migration framework. `initialize()` only creates missing tables. A changed column will not alter an existing file.

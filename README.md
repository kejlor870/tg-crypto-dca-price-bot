# tg-crypto-dca-price-bot

Telegram bot that records crypto buys and sells and keeps a per-user portfolio. It is a ledger, not a trading client: it never places orders and never marks a position to a live quote. Every quantity and price is supplied by the user, either typed or read from a screenshot of an exchange screen. Displayed prices are labeled USDC because that is the unit the interface assumes, not because a quote was downloaded.

A photo in a private chat is OCR'd locally with Tesseract. `TransactionParser` pulls the side, symbol, quantity, and unit price out of the text. A recognized fill is shown back and written only after the user taps confirm. Partial reads are not saved; the bot suggests a `/buy` or `/sell` line instead.

Positions are rebuilt from the stored history. The cost basis is a moving average: a buy adds `quantity * price` to the total cost, and a sell removes `quantity * average_buy_price`. The sale price is stored on the transaction, but it does not change the remaining cost basis.

The only outbound HTTP besides Telegram is the admin activity chart, which posts a Chart.js config to QuickChart and caches the PNG for five minutes.

## Stack

| Piece | Role |
|---|---|
| Python 3.9+ | Runtime. Annotations use `from __future__ import annotations`, so 3.9 is enough. |
| [python-telegram-bot](https://github.com/python-telegram-bot/python-telegram-bot) 22.5 | Long polling, commands, photos, inline keyboards. |
| `python-dotenv` | Loads `.env` from the project root. |
| `sqlite3` (stdlib) | One connection, created in `Database`, shared by the repository. A second short-lived connection is opened only while building an admin backup. |
| `decimal.Decimal` | Quantities, prices, and costs. Floats are not used. |
| Pillow + `pytesseract` | Decode the Telegram photo and run Tesseract. |
| Tesseract OCR | System binary. Languages `eng` and `pol`, page mode `--psm 6`. Required at process start. |
| `httpx` | `ActivityChartService` calls QuickChart. |

`requirements.txt` pins direct and transitive packages. Application code imports `python-dotenv`, `python-telegram-bot`, `PIL`, `pytesseract`, and `httpx`.

## Layout

```text
app/config.py                         env parsing and path resolution
app/main.py                           process entrypoint, handler registration
app/handlers.py                       commands, photos, callbacks, HTML replies
app/keyboards.py                      inline keyboards, including admin and OCR confirm
app/translations.py                   pl / en strings, str.format interpolation
database/database.py                  schema, language, activity, diagnostics
database/transaction_repository.py    parameterized SQL
models/transaction.py                 immutable buy/sell record
models/portfolio.py                   quantity and total cost for one symbol
services/transaction_service.py       writes, deletes, in-memory portfolios
services/transaction_parser.py        OCR text -> side, symbol, quantity, unit price
services/ocr_service.py               Tesseract wrapper
services/export_service.py            CSV export
services/backup_service.py            SQLite online backup to a temp file
services/activity_chart_service.py    7-day activity PNG via QuickChart
services/logging_service.py           rotating file log and the admin error pager
tests/                                unittest, in-memory SQLite; parser fixtures as text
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

`ALLOWED_USER_ID` is the administrator. It is stored on `application.bot_data["telegram_user_id"]` and is the only id accepted by `/admin` and by `admin:*` callbacks. It is also included when portfolios are rebuilt at startup, and it is excluded from the admin statistics queries.

### Access control

Two checks are active for everyone:

- `update.effective_chat.type` must be `"private"`. Group and supergroup updates are rejected, including photos.
- Every portfolio read and write is filtered by `update.effective_user.id`. A user cannot load, delete, export, or reset another user's rows. `tests/test_user_isolation.py` covers portfolio, history, delete, and reset.

The comparison that would reject every Telegram user other than `ALLOWED_USER_ID` is present in `app/handlers.py` but commented out. As shipped, anyone who can open a private chat with the bot can record transactions. Their data stays separate. Treat the bot token as a secret anyway: anyone who has it can receive the same updates.

## Run

Tesseract must be installed before the process starts. `main()` constructs `OCRService()` with no path, and that constructor raises `FileNotFoundError` when the binary is missing. Resolution order:

1. `tesseract` on `PATH` (`shutil.which`).
2. Otherwise `C:\Program Files\Tesseract-OCR\tesseract.exe`.

Traineddata for both `eng` and `pol` is required. `extract_text` calls Tesseract with `lang="eng+pol"`.

```bash
# Debian / Ubuntu
sudo apt-get install tesseract-ocr tesseract-ocr-eng tesseract-ocr-pol
```

From the repository root, so that `app`, `database`, `models`, and `services` are importable:

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m app.main
```

On startup `main()` does the following:

1. Configures logging (`logs/bot.log` plus stderr).
2. Creates the parent directory of the database file.
3. Opens SQLite and runs `Database.initialize()` (`CREATE TABLE IF NOT EXISTS`, plus indexes).
4. Loads every distinct `user_id` from `transactions`, adds `ALLOWED_USER_ID`, and rebuilds each portfolio in memory.
5. Builds `TransactionService`, `ActivityChartService`, `BackupService`, `OCRService`, and `TransactionParser`, and stores them on `bot_data`.
6. Registers command, photo, text, and callback handlers, then polls Telegram.
7. Closes the SQLite connection when polling stops.

`post_init` publishes the command list shown by the Telegram client: `/start`, `/buy`, `/sell`, `/portfolio`, `/history`, `/settings`. `/admin` is handled but not published.

Unhandled exceptions from handlers are logged by `error_handler`. They are not sent back to the chat.

## Commands

| Command | Arguments | Effect |
|---|---|---|
| `/start` | none | Welcome text and the main menu. Counted as a start, not as feature use. |
| `/buy` | `SYMBOL QTY PRICE` | Insert a `BUY` and update that symbol's portfolio. |
| `/sell` | `SYMBOL QTY PRICE` | Insert a `SELL` if the portfolio holds enough. |
| `/portfolio` | none | Open positions (`quantity > 0`) and the sum of their cost. |
| `/history` | none | Menu: last 10 transactions, or the full history of one symbol. |
| `/settings` | none | Language, CSV export, factory reset. |
| `/admin` | none | Admin panel. Rejected unless the caller is `ALLOWED_USER_ID`. |
| photo | a screenshot | OCR, then confirm or a suggested command. See below. |

```text
/buy BTC 0.05 92000
/sell BTC 0.02 98000
```

The same two commands are accepted as a normal message when the text starts with `@<bot_username>`, for example `@my_bot /buy BTC 0.05 92000`. Other free text is ignored. Photos are not.

Parsing rules in `_handle_transaction_command`:

- Exactly three arguments. Otherwise the handler replies with the expected format and does not write.
- A decimal comma is replaced with a dot (`0,05` becomes `0.05`). Thousands separators are not stripped. Screenshot parsing is stricter about separators; see below.
- Both numbers must be finite `Decimal` values strictly greater than zero. `NaN` and `Infinity` are rejected.
- The symbol is stripped and uppercased. It is not matched against a coin list.
- Domain errors (`ValueError`, `TypeError`) are returned as text. `sqlite3.Error` is logged with a traceback and the user gets a generic database message.

Replies that include a symbol use `parse_mode="HTML"`. Symbols pass through `html.escape` before they are interpolated.

## Screenshots

`handle_screenshot` accepts `filters.PHOTO` in a private chat. It downloads the largest size, then runs OCR on a worker thread (`asyncio.to_thread`) because Tesseract is synchronous.

`OCRService.extract_text`:

- rejects empty bytes and data Pillow cannot identify
- converts the image to grayscale (`L`)
- runs `image_to_string(..., lang="eng+pol", config="--psm 6")`
- returns the stripped text

The raw OCR string is logged at INFO (`OCR raw text`). `logs/` is gitignored, but the file is plaintext on disk.

`TransactionParser.parse` always searches both the Polish and English pattern sets. It does not follow the user's UI language for matching. The UI language is only used for warning strings.

What it extracts:

| Field | How |
|---|---|
| Side | `buy` / `kup` / `kupno` / `zakup` and `sell` / `sprzedaż` / `sprzedano`, plus word boundaries. A Bybit chip that OCR reads as `BASE/QUOTE ®uy` is treated as `BUY`. |
| Symbol | First `BASE/QUOTE` pair (`BASE` is 2–12 letters or digits). Fallback: a ticker after a quantity, such as `0.001 BTC`. |
| Quantity | Banner columns (order amount, filled amount, fill price), then a filled-quantity line (`filled`, `traded qty`, `wypełnione`, `kwota zlecenia`, …), then a receiving or generic amount. A same-line notification fallback covers `Buy 0.3175`. |
| Unit price | Prefers an executed price: Bybit `Avg. Filled Price` (also `Avg. Filled Price/Order Price`), then `fill price`, `average filled price`, `execution price`, `quoted price`, `cena wypełnienia`, `w cenie`. Falls back to the order price or a notification tail such as `for 48,220 USDT`. |

Quote tickers recognized next to a price are `USDC`, `USDT`, `USD`, `EUR`, `CAD`, and `PLN`. Nothing is converted. The value stored on the row is the unit price.

Layouts locked in by `tests/test_transaction_parser.py`:

- Bybit fill notifications (`Buy order fully filled. (Filled … at …)`)
- Bybit order banner (`Filled/Order Quantity`, `Avg. Filled Price/Order Price`), including the `®uy` misread
- Bybit order details (`Traded Qty` and `Avg. Filled Price` win over `Order Qty` and `Order Price`)
- OKX dark theme, where the headers `Kwota zlecenia`, `Wypełnione`, and `Cena wypełnienia` sit on one line and the three numbers on the next
- Polish and English filled banners and detail screens

Detail screens (labels such as `order price`, `order number`, `cena zlec.`, `numer zlecenia`) are not read as a banner. Quantity and price come from the labeled fields so a repeated number in a table is not mistaken for the fill.

`parse_ocr_number` strips spaces, NBSP, and narrow NBSP. If both `,` and `.` appear, the later one is the decimal separator and the other is dropped. A lone comma is a decimal separator unless the fractional part is exactly three digits and the integer part is not `0` (`48,220` becomes `48220`, `0,00100331` stays a decimal, `18,7951` stays a decimal).

Fees and commissions are not written. A fee line on a Bybit details screen does not change quantity or price.

After parsing:

- Empty OCR text, or text with no side, symbol, quantity, price, or total, gets a short failure reply and no keyboard of values.
- A partial read (any warning, or any required field missing or not strictly positive) is not saved. The reply lists the fields, the warnings, and a `<pre>` block with a `/buy` or `/sell` draft the user can edit. Unknown pieces stay as placeholders.
- A complete read with no warnings is stored only in `context.user_data["pending_screenshot_transaction"]`, keyed by an 8-character token (`uuid4().hex[:8]`). The reply shows side, symbol, quantity, unit price, value, and the command that would be recorded, plus Accept / Reject.

Accept (`screenshot:accept:<token>`) drops the pending record before `add_buy` / `add_sell`. If the insert fails, the pending record is put back and the button can be used again. Reject drops it and does not write. A token that does not match the pending record (restart, a newer screenshot, or a second tap after success) is answered as expired. Only one pending screenshot is kept per user.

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

`reset_user_data` deletes every transaction for that `user_id` and drops the in-memory dict entry. Language settings in `user_settings` are not removed. Rows in `users` and `user_activity_daily` are not removed either.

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

CREATE TABLE users (
    user_id INTEGER PRIMARY KEY,
    first_seen_at TEXT NOT NULL,
    last_seen_at TEXT NOT NULL,
    started_at TEXT,                      -- set on /start, kept after later updates
    used_feature INTEGER NOT NULL DEFAULT 0
        CHECK (used_feature IN (0, 1))
);

CREATE TABLE user_activity_daily (
    user_id INTEGER NOT NULL,
    activity_date TEXT NOT NULL,          -- UTC date, YYYY-MM-DD
    started INTEGER NOT NULL DEFAULT 0
        CHECK (started IN (0, 1)),
    used_feature INTEGER NOT NULL DEFAULT 0
        CHECK (used_feature IN (0, 1)),
    PRIMARY KEY (user_id, activity_date)
);

CREATE INDEX idx_user_activity_date
    ON user_activity_daily (activity_date);
```

`/start` calls `register_user_activity(..., is_start=True)`. Other commands and callbacks, except the `start` callback itself, call it with feature use. A later start does not clear `used_feature`. Daily flags only ever go from 0 to 1.

All repository statements use `?` parameters. `user_id` is taken from the Telegram update, never from callback data. Callback payloads carry a symbol (`history_symbol:<SYMBOL>`), a transaction UUID (`delete_tx:<uuid>`, `confirm_delete:<uuid>`), an admin action, or a screenshot token. The handler binds them to the caller id.

`created_at` is set in `Transaction.__init__` with `datetime.now(timezone.utc)`. `Transaction.from_db` restores the original id and timestamp after the constructor runs.

The file under `data/` is a normal SQLite database. `.gitignore` excludes `data/*.db` and the `-journal`, `-wal`, and `-shm` sidecars. There is no encryption at rest. The main connection is opened with the library default: no `timeout`, no `WAL`, and `check_same_thread=True`. Handlers run on the polling thread because `concurrent_updates` is left at the library default (`False`). Do not enable concurrent updates without giving each thread its own connection. The admin backup opens a second connection with `timeout=10` and uses `Connection.backup`.

## Settings and export

Language is `pl` or `en`, stored in `user_settings`. A user with no row gets `en`. Strings live in `app/translations.py` and are rendered with `str.format`.

CSV export (`services/export_service.py`):

- semicolon separator
- UTF-8 with BOM, so Excel recognizes the encoding
- columns: Date, Type, Symbol, Quantity, Price, Transaction Value, Transaction ID
- rows from oldest to newest
- the handler refuses to send a file when the user has zero transactions
- a 10-second cooldown is kept in `context.user_data["last_csv_export"]` (memory only, cleared on restart)

The file name is always `transaction_history.csv`. This is the user's own history, not a copy of the SQLite file. The full database file is an admin action.

Factory reset asks for a second button press (`settings_reset` then `confirm_reset`) and deletes only the caller's transaction rows.

## Admin

`/admin` and every callback whose data starts with `admin:` require the caller id to equal `ALLOWED_USER_ID`. Anyone else gets `Access denied.` The check runs before the normal button router.

| Callback | Effect |
|---|---|
| `admin:stats` | Totals from `users` and `user_activity_daily`, with the admin id removed: all users, users who have used a feature, users active today (UTC), users whose `first_seen_at` is today. |
| `admin:activity` | Last 7 UTC days. Three series: new users (`started_at`), users who used a feature that day, users who only sent `/start`. PNG is 800×450 from `POST https://quickchart.io/chart`. A chart younger than 300 seconds is reused and the new counts are not redrawn. The image replaces the panel message. |
| `admin:backup_db` | Online backup to a temp file named `crypto_tg_bot_backup_<UTC-stamp>.db`, sent as a document, then deleted. Failure is logged and a translated error is sent. |
| `admin:diagnostics` | `PRAGMA quick_check`, user count, transaction count, database file size, and the latest `last_seen_at` rendered in UTC. |
| `admin:errors:<page>` | One log entry per page from `logs/bot.log`, newest first, cut at 2500 characters. `LoggingService` keeps `ERROR` and `CRITICAL`, plus a few lifecycle `INFO` lines (startup, database init, shutdown, loaded-user counts). Lines from the `httpx` logger are dropped. |
| `admin:panel` | The panel text again. If the current message is the chart photo, it is deleted and a new text message is sent. |

## Logging

`LoggingService.configure()` runs before config is loaded. It creates `logs/` next to the project root and attaches:

- a `RotatingFileHandler` on `logs/bot.log`, 1_000_000 bytes, 3 backups, UTF-8, level INFO
- a stderr `StreamHandler` at INFO

The format is `%(asctime)s | %(levelname)s | %(name)s | %(message)s`. `basicConfig(..., force=True)` replaces any earlier configuration.

## Callback data

Inline buttons do not trust a user id inside `callback_data`. The routed values are fixed tokens (`portfolio`, `history`, `buy`, `sell`, `settings`, `start`, language codes, reset confirmations) or one of:

```text
history_symbol:<SYMBOL>
delete_tx:<UUID>
confirm_delete:<UUID>
cancel_delete:<UUID>
admin:stats
admin:activity
admin:backup_db
admin:diagnostics
admin:errors:<page>
admin:panel
screenshot:accept:<8 hex chars>
screenshot:reject:<8 hex chars>
```

Telegram limits `callback_data` to 64 bytes. A very long symbol can make the history button fail to send. UUID buttons and screenshot tokens fit.

## Tests

`unittest`, no third-party test runner. Database tests use `Database(":memory:")`. Parser tests feed OCR-like strings; they do not call Tesseract.

```bash
python -m unittest discover -s tests -p "test_*.py" -v
```

`tests/test_ocr_manual.py` is not a `TestCase`. Importing it looks for `test_image.webp` in the current directory and runs Tesseract. `unittest discover` imports every `test_*.py`, so a run from the repository root raises `FileNotFoundError` on that module. Run the suite with an explicit module list, or run the manual script on purpose from `tests/` after placing an image at `tests/test_image.webp`:

```bash
python -m unittest \
  tests.test_config \
  tests.test_transaction \
  tests.test_portfolio \
  tests.test_transaction_repository \
  tests.test_transaction_service \
  tests.test_database \
  tests.test_user_isolation \
  tests.test_export_service \
  tests.test_factory_reset \
  tests.test_restart_rebuild \
  tests.test_transaction_parser \
  -v
```

| Module | What it locks in |
|---|---|
| `test_config.py` | Required env vars, integer user id, relative database path. |
| `test_transaction.py` | Type, symbol, and `Decimal` guards on `Transaction`. |
| `test_portfolio.py` | Average-cost buy and sell, including oversell. |
| `test_transaction_repository.py` | Insert, list, get, delete. |
| `test_transaction_service.py` | Service rules, rebuild, and per-user isolation. |
| `test_database.py` | Schema, language setting, user statistics. |
| `test_user_isolation.py` | One user cannot see, delete, or reset another user's rows. |
| `test_export_service.py` | CSV shape and isolation. |
| `test_factory_reset.py` | Reset scope. |
| `test_restart_rebuild.py` | Portfolios reconstructed after a new service instance. |
| `test_transaction_parser.py` | Polish, English, Bybit, and OKX OCR text, including the `®uy` misread and number formats. |
| `test_ocr_manual.py` | Manual Tesseract smoke script. Not a unit test. |

## What this process does not do

- No exchange API, no API keys, no order placement, no price feed, no DCA scheduler.
- No profit against a live quote. `total_cost` is the remaining average-cost basis of recorded buys.
- No automatic save of a screenshot. A partial OCR result is never inserted.
- No fee, funding, or transfer rows. A fee printed on the screenshot is ignored.
- No conversion between USDT, USDC, USD, EUR, CAD, and PLN. The unit price is stored as read.
- No authentication beyond Telegram's user id, the private-chat check, and the admin id check described above.
- No migration framework. `initialize()` only creates missing tables. A changed column will not alter an existing file.
- No offline chart. Activity art fails when QuickChart is unreachable. The cached PNG is process memory and is discarded on restart.

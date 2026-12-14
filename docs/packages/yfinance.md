# `yfinance` (>=1.7.0)

> Yahoo Finance market data, ticker quotes, and historical OHLCV retrieval.

## Package Metadata

| Property | Details |
| :--- | :--- |
| **Category** | Third-Party Runtime |
| **Version Constraint** | `>=1.7.0` |
| **Installed Version** | `1.8.0` |
| **Declared / Referenced In** | `requirements.txt`, `pyproject.toml` |
| **Repo Imports (1)** | `stock_monitor.py` |

## Symbols Used Directly in `raphael`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `yfinance.Ticker` | `symbol` · Used directly in `raphael`.<br>**Used in:** `stock_monitor.py` |

## Public Functions, Classes & Variables

### `yfinance`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| **`class AsyncWebSocket`** | `class` · Init: `(url: str = 'wss://streamer.finance.yahoo.com/?version=2', verbose=True)` · Attrs: `close`, `listen`, `subscribe`, `unsubscribe` · Methods: `close(self)`, `listen(self, message_handler=None)`, `subscribe(self, symbols: str \| List[str])`, `unsubscribe(self, symbols: str \| List[str])`<br>Asynchronous WebSocket client for streaming real time pricing data. |
| **`class Auth`** | `class` · Init: `(session=None)` · Attrs: `check_login`, `set_login_cookies`, `subscription_tier`, `user` · Methods: `check_login(self) -> bool`, `set_login_cookies(self, cookie_t: str, cookie_y: str) -> bool`, `subscription_tier(self) -> str \| None`<br>Public class. |
| **`class Calendars`** | `class` · Init: `(start: 'Optional[Union[str, datetime, date]]' = None, end: 'Optional[Union[str, datetime, date]]' = None, session: 'Optional[Session]' = None)` · Attrs: `earnings_calendar`, `economic_events_calendar`, `get_earnings_calendar`, `get_economic_events_calendar`, `get_ipo_info_calendar`, `get_splits_calendar`, `ipo_info_calendar`, `splits_calendar` · Methods: `get_earnings_calendar(self, market_cap: 'Optional[float]' = None, filter_most_active: 'bool' = True, start=None, end=None, limit=12, offset=0, force=False) -> 'pd.DataFrame'`, `get_economic_events_calendar(self, start=None, end=None, limit=12, offset=0, force=False) -> 'pd.DataFrame'`, `get_ipo_info_calendar(self, start=None, end=None, limit=12, offset=0, force=False) -> 'pd.DataFrame'`, `get_splits_calendar(self, start=None, end=None, limit=12, offset=0, force=False) -> 'pd.DataFrame'`<br>Get economic calendars, for example, Earnings, IPO, Economic Events, Splits |
| **`class ETFQuery`** | `class` · Init: `(operator: Literal['eq', 'is-in', 'btwn', 'gt', 'lt', 'gte', 'lte', 'and', 'or'], operand: List[ForwardRef('QueryBase')] \| List[str] \| List[numbers.Real])` · Attrs: `to_dict`, `valid_fields`, `valid_values` · Methods: `to_dict(self) -> Dict`<br>The `ETFQuery` class constructs filters for ETFs based on specific criteria such as category, fund family, exchange, and performance ratings. |
| **`class EquityQuery`** | `class` · Init: `(operator: Literal['eq', 'is-in', 'btwn', 'gt', 'lt', 'gte', 'lte', 'and', 'or'], operand: List[ForwardRef('QueryBase')] \| List[str] \| List[numbers.Real])` · Attrs: `to_dict`, `valid_fields`, `valid_values` · Methods: `to_dict(self) -> Dict`<br>The `EquityQuery` class constructs filters for stocks based on specific criteria such as region, sector, exchange, and peer group. |
| **`class FundQuery`** | `class` · Init: `(operator: Literal['eq', 'is-in', 'btwn', 'gt', 'lt', 'gte', 'lte', 'and', 'or'], operand: List[ForwardRef('QueryBase')] \| List[str] \| List[numbers.Real])` · Attrs: `to_dict`, `valid_fields`, `valid_values` · Methods: `to_dict(self) -> Dict`<br>The `FundQuery` class constructs filters for mutual funds based on specific criteria such as region, sector, exchange, and peer group. |
| **`class Industry`** | `class` · Init: `(key, session=None, region: str = 'US')` · Attrs: `key`, `name`, `overview`, `research_reports`, `sector_key`, `sector_name`, `symbol`, `ticker`, `top_companies`, `top_growth_companies`<br>Represents an industry within a sector. |
| **`class Lookup`** | `class` · Init: `(query: str, session=None, timeout=30, raise_errors=True)` · Attrs: `all`, `cryptocurrency`, `currency`, `etf`, `future`, `get_all`, `get_cryptocurrency`, `get_currency`, `get_etf`, `get_future` · Methods: `get_all(self, count=25) -> pandas.DataFrame`, `get_cryptocurrency(self, count=25) -> pandas.DataFrame`, `get_currency(self, count=25) -> pandas.DataFrame`, `get_etf(self, count=25) -> pandas.DataFrame`, `get_future(self, count=25) -> pandas.DataFrame`<br>Fetches quote (ticker) lookups from Yahoo Finance. |
| **`class Market`** | `class` · Init: `(market, session=None, timeout=30)` · Attrs: `status`, `summary`<br>Public class. |
| **`class MarketRegion`** | `class` · Init: `(*values)` · Attrs: `ASIA`, `COMMODITIES`, `CRYPTOCURRENCIES`, `CURRENCIES`, `EUROPE`, `GB`, `RATES`, `US`, `capitalize`, `casefold` · Methods: `capitalize(self, /)`, `casefold(self, /)`<br>Market regions accepted by Yahoo's ``quote/marketSummary`` endpoint. |
| `PREDEFINED_SCREENER_QUERIES` | `variable` · Type: `dict` · Value: `{'aggressive_small_caps': {'sortField': 'eodvolume', 'sortType': 'desc', 'query': Equit...` |
| **`class Search`** | `class` · Init: `(query, max_results=8, news_count=8, lists_count=8, include_cb=True, include_nav_links=False, include_research=False, include_cultural_assets=False, enable_fuzzy_query=False, recommended=8, session=None, timeout=30, r...` · Attrs: `all`, `lists`, `nav`, `news`, `quotes`, `research`, `response`, `search` · Methods: `search(self) -> 'Search'`<br>Public class. |
| **`class Sector`** | `class` · Init: `(key, session=None, region: str = 'US')` · Attrs: `industries`, `key`, `name`, `overview`, `research_reports`, `symbol`, `ticker`, `top_companies`, `top_etfs`, `top_mutual_funds`<br>Represents a financial market sector and allows retrieval of sector-related data such as top ETFs, top mutual funds, and industry data. |
| **`class Ticker`** | `class` · Init: `(ticker, session=None)` · Attrs: `actions`, `analyst_price_targets`, `balance_sheet`, `balancesheet`, `calendar`, `capital_gains`, `cash_flow`, `cashflow`, `dividends`, `earnings`<br>Public class. |
| **`class Tickers`** | `class` · Init: `(tickers, session=None)` · Attrs: `calendar`, `download`, `get_calendar`, `get_info`, `history`, `info`, `live`, `news` · Methods: `download(self, period='1mo if start & end None', interval='1d', start=None, end=None, prepost=False, actions=True, auto_adjust=True, repair=False, threads=True, group_by='column', progress=True, timeout=10, **kwargs)`, `get_calendar(self, threads=True, progress=False) -> pandas.DataFrame`, `get_info(self, threads=True, progress=False) -> dict`, `history(self, period='1mo if start & end None', interval='1d', start=None, end=None, prepost=False, actions=True, auto_adjust=True, repair=False, threads=True, group_by='column', progress=True, timeout=10, **kwargs)`, `live(self, message_handler=None, verbose=True)`, `news(self)`<br>Public class. |
| **`class WebSocket`** | `class` · Init: `(url: str = 'wss://streamer.finance.yahoo.com/?version=2', verbose=True)` · Attrs: `close`, `listen`, `subscribe`, `unsubscribe` · Methods: `close(self)`, `listen(self, message_handler: Callable[[dict], NoneType] \| None = None)`, `subscribe(self, symbols: str \| List[str])`, `unsubscribe(self, symbols: str \| List[str])`<br>Synchronous WebSocket client for streaming real time pricing data. |
| `config` | `variable` · Type: `ConfigMgr` · Value: `{     "network": {         "proxy": null,         "retries": 0     },     "debug": {   ...` |
| `download()` | `function` · Signature: `(tickers, start=None, end=None, actions=False, threads=True, ignore_tz=None, group_by='column', auto_adjust=True, back_adjust=False, repair=False, keepna=False, progress=True, period='1mo if start & end None', interva...`<br>Download yahoo tickers :Parameters: tickers : str, list List of tickers to download period : str Valid periods: 1d,5d,1mo,3mo,6mo,1y,2y,5y,10y,ytd,max Default: '1mo' if start & end None Either Use period parameter or use start and end in... |
| `enable_debug_mode()` | `function` · Signature: `()`<br>Public function/callable. |
| `screen()` | `function` · Signature: `(query: str \| yfinance.screener.query.EquityQuery \| yfinance.screener.query.FundQuery \| yfinance.screener.query.ETFQuery, offset: int = None, size: int = None, count: int = None, sortField: str = None, sortAsc: boo...`<br>Run a screen: predefined query, or custom query. |
| `set_config()` | `function` · Signature: `(proxy=<object object at 0x0000020A4C8B30D0>, retries=<object object at 0x0000020A4C8B30D0>)`<br>Public function/callable. |
| `set_tz_cache_location()` | `function` · Signature: `(cache_dir: str)`<br>Public function/callable. |

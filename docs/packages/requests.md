# `requests` (>=2.32.0)

> Synchronous HTTP client for web requests, model/update checks, and external API integrations.

## Package Metadata

| Property | Details |
| :--- | :--- |
| **Category** | Third-Party Runtime |
| **Version Constraint** | `>=2.32.0` |
| **Installed Version** | `2.34.2` |
| **Declared / Referenced In** | `requirements.txt`, `pyproject.toml` |
| **Repo Imports (4)** | `actions/web_fetch.py`; `market_profile_analyzer.py`; `modules/stt_backends/cloud.py`; `test_stt.py` |

## Symbols Used Directly in `raphael`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `requests.HTTPError` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/stt_backends/cloud.py` |
| `requests.Session` | `symbol` · Used directly in `raphael`.<br>**Used in:** `market_profile_analyzer.py` |
| `requests.get` | `symbol` · Used directly in `raphael`.<br>**Used in:** `actions/web_fetch.py` |
| `requests.post` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/stt_backends/cloud.py`, `test_stt.py` |

## Public Functions, Classes & Variables

### `requests`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| **`class ConnectTimeout`** | `class` · Init: `(*args: 'Any', **kwargs: 'Any') -> 'None'` · Attrs: `add_note`, `args`, `characters_written`, `errno`, `filename`, `filename2`, `strerror`, `winerror`, `with_traceback` · Methods: `add_note(self, note, /)`, `with_traceback(self, tb, /)`<br>The request timed out while trying to connect to the remote server. |
| **`class ConnectionError`** | `class` · Init: `(*args: 'Any', **kwargs: 'Any') -> 'None'` · Attrs: `add_note`, `args`, `characters_written`, `errno`, `filename`, `filename2`, `strerror`, `winerror`, `with_traceback` · Methods: `add_note(self, note, /)`, `with_traceback(self, tb, /)`<br>A Connection error occurred. |
| **`class HTTPError`** | `class` · Init: `(*args: 'Any', **kwargs: 'Any') -> 'None'` · Attrs: `add_note`, `args`, `characters_written`, `errno`, `filename`, `filename2`, `strerror`, `winerror`, `with_traceback` · Methods: `add_note(self, note, /)`, `with_traceback(self, tb, /)`<br>An HTTP error occurred. |
| **`class JSONDecodeError`** | `class` · Init: `(*args: 'Any', **kwargs: 'Any') -> 'None'` · Attrs: `add_note`, `args`, `characters_written`, `errno`, `filename`, `filename2`, `strerror`, `winerror`, `with_traceback` · Methods: `add_note(self, note, /)`, `with_traceback(self, tb, /)`<br>Couldn't decode the text into json |
| **`class PreparedRequest`** | `class` · Init: `() -> 'None'` · Attrs: `copy`, `deregister_hook`, `path_url`, `prepare`, `prepare_auth`, `prepare_body`, `prepare_content_length`, `prepare_cookies`, `prepare_headers`, `prepare_hooks` · Methods: `copy(self) -> 'PreparedRequest'`, `deregister_hook(self, event: 'str', hook: '_t.HookType') -> 'bool'`, `prepare(self, method: 'str \| None' = None, url: '_t.UriType \| None' = None, headers: 'Mapping[str, str \| bytes] \| None' = None, files: '_t.FilesType' = None, data: '_t.DataType' = None, params: '_t.ParamsType' = None, au...`, `prepare_auth(self, auth: '_t.AuthType', url: '_t.UriType' = '') -> 'None'`, `prepare_body(self, data: '_t.DataType', files: '_t.FilesType', json: '_t.JsonType' = None) -> 'None'`, `prepare_content_length(self, body: '_t.BodyType') -> 'None'`<br>The fully mutable :class:`PreparedRequest <PreparedRequest>` object, containing the exact bytes that will be sent to the server. |
| **`class ReadTimeout`** | `class` · Init: `(*args: 'Any', **kwargs: 'Any') -> 'None'` · Attrs: `add_note`, `args`, `characters_written`, `errno`, `filename`, `filename2`, `strerror`, `winerror`, `with_traceback` · Methods: `add_note(self, note, /)`, `with_traceback(self, tb, /)`<br>The server did not send any data in the allotted amount of time. |
| **`class Request`** | `class` · Init: `(method: 'str \| None' = None, url: '_t.UriType \| None' = None, headers: '_t.HeadersType' = None, files: '_t.FilesType' = None, data: '_t.DataType' = None, params: '_t.ParamsType' = None, auth: '_t.AuthType' = None, ...` · Attrs: `deregister_hook`, `prepare`, `register_hook` · Methods: `deregister_hook(self, event: 'str', hook: '_t.HookType') -> 'bool'`, `prepare(self) -> 'PreparedRequest'`, `register_hook(self, event: 'str', hook: 'Iterable[_t.HookType] \| _t.HookType') -> 'None'`<br>A user-created :class:`Request <Request>` object. |
| **`class RequestException`** | `class` · Init: `(*args: 'Any', **kwargs: 'Any') -> 'None'` · Attrs: `add_note`, `args`, `characters_written`, `errno`, `filename`, `filename2`, `strerror`, `winerror`, `with_traceback` · Methods: `add_note(self, note, /)`, `with_traceback(self, tb, /)`<br>There was an ambiguous exception that occurred while handling your request. |
| **`class Response`** | `class` · Init: `() -> 'None'` · Attrs: `apparent_encoding`, `close`, `content`, `is_permanent_redirect`, `is_redirect`, `iter_content`, `iter_lines`, `json`, `links`, `next` · Methods: `close(self) -> 'None'`, `iter_content(self, chunk_size: 'int \| None' = 1, decode_unicode: 'bool' = False) -> 'Iterator[str \| bytes]'`, `iter_lines(self, chunk_size: 'int' = 512, decode_unicode: 'bool' = False, delimiter: 'str \| bytes \| None' = None) -> 'Iterator[str \| bytes]'`, `json(self, **kwargs: 'Any') -> 'Any'`<br>The :class:`Response <Response>` object, which contains a server's response to an HTTP request. |
| **`class Session`** | `class` · Init: `() -> 'None'` · Attrs: `close`, `delete`, `get`, `get_adapter`, `get_redirect_target`, `head`, `merge_environment_settings`, `mount`, `options`, `patch` · Methods: `close(self) -> 'None'`, `delete(self, url: '_t.UriType', **kwargs: 'Unpack[_t.RequestKwargs]') -> 'Response'`, `get(self, url: '_t.UriType', params: '_t.ParamsType' = None, **kwargs: 'Unpack[_t.GetKwargs]') -> 'Response'`, `get_adapter(self, url: 'str') -> 'BaseAdapter'`, `get_redirect_target(self, resp: 'Response') -> 'str \| None'`, `head(self, url: '_t.UriType', **kwargs: 'Unpack[_t.RequestKwargs]') -> 'Response'`<br>A Requests session. |
| **`class Timeout`** | `class` · Init: `(*args: 'Any', **kwargs: 'Any') -> 'None'` · Attrs: `add_note`, `args`, `characters_written`, `errno`, `filename`, `filename2`, `strerror`, `winerror`, `with_traceback` · Methods: `add_note(self, note, /)`, `with_traceback(self, tb, /)`<br>The request timed out. |
| **`class TooManyRedirects`** | `class` · Init: `(*args: 'Any', **kwargs: 'Any') -> 'None'` · Attrs: `add_note`, `args`, `characters_written`, `errno`, `filename`, `filename2`, `strerror`, `winerror`, `with_traceback` · Methods: `add_note(self, note, /)`, `with_traceback(self, tb, /)`<br>Too many redirects. |
| **`class URLRequired`** | `class` · Init: `(*args: 'Any', **kwargs: 'Any') -> 'None'` · Attrs: `add_note`, `args`, `characters_written`, `errno`, `filename`, `filename2`, `strerror`, `winerror`, `with_traceback` · Methods: `add_note(self, note, /)`, `with_traceback(self, tb, /)`<br>A valid URL is required to make a request. |
| `codes` | `variable` · Type: `LookupDict` · Value: `<lookup 'status_codes'>` |
| `delete()` | `function` · Signature: `(url: '_t.UriType', **kwargs: 'Unpack[_t.RequestKwargs]') -> 'Response'`<br>Sends a DELETE request. |
| `get()` | `function` · Signature: `(url: '_t.UriType', params: '_t.ParamsType' = None, **kwargs: 'Unpack[_t.GetKwargs]') -> 'Response'`<br>Sends a GET request. |
| `head()` | `function` · Signature: `(url: '_t.UriType', **kwargs: 'Unpack[_t.RequestKwargs]') -> 'Response'`<br>Sends a HEAD request. |
| `options()` | `function` · Signature: `(url: '_t.UriType', **kwargs: 'Unpack[_t.RequestKwargs]') -> 'Response'`<br>Sends an OPTIONS request. |
| `patch()` | `function` · Signature: `(url: '_t.UriType', data: '_t.DataType' = None, **kwargs: 'Unpack[_t.DataKwargs]') -> 'Response'`<br>Sends a PATCH request. |
| `post()` | `function` · Signature: `(url: '_t.UriType', data: '_t.DataType' = None, json: '_t.JsonType' = None, **kwargs: 'Unpack[_t.PostKwargs]') -> 'Response'`<br>Sends a POST request. |
| `put()` | `function` · Signature: `(url: '_t.UriType', data: '_t.DataType' = None, **kwargs: 'Unpack[_t.DataKwargs]') -> 'Response'`<br>Sends a PUT request. |
| `request()` | `function` · Signature: `(method: 'str', url: '_t.UriType', **kwargs: 'Unpack[_t.RequestKwargs]') -> 'Response'`<br>Constructs and sends a :class:`Request <Request>`. |
| `session()` | `function` · Signature: `() -> 'Session'`<br>Returns a :class:`Session` for context-management. |

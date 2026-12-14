# `comtypes` (>=1.4.0 (Windows only))

> Pure-Python COM client/server package used alongside `pycaw` for Windows Core Audio interfaces.

## Package Metadata

| Property | Details |
| :--- | :--- |
| **Category** | Third-Party Runtime |
| **Version Constraint** | `>=1.4.0 (Windows only)` |
| **Installed Version** | `1.5.0` |
| **Declared / Referenced In** | `requirements.txt`, `pyproject.toml` |
| **Repo Imports (2)** | `hybrid/bridge.py`; `ui/system_metrics.py` |

## Symbols Used Directly in `raphael`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `comtypes.CLSCTX_ALL` | `symbol` · Used directly in `raphael`.<br>**Used in:** `hybrid/bridge.py` |
| `comtypes.CoInitialize` | `symbol` · Used directly in `raphael`.<br>**Used in:** `ui/system_metrics.py` |
| `comtypes.POINTER` | `symbol` · Used directly in `raphael`.<br>**Used in:** `hybrid/bridge.py` |
| `comtypes.cast` | `symbol` · Used directly in `raphael`.<br>**Used in:** `hybrid/bridge.py` |

## Public Functions, Classes & Variables

### `comtypes`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `ACTIVEOBJECT_STRONG` | `variable` · Type: `int` · Value: `0` |
| `ACTIVEOBJECT_WEAK` | `variable` · Type: `int` · Value: `1` |
| `ARRAY()` | `function` · Signature: `(typ, len)`<br>Public function/callable. |
| **`class ArgumentError`** | `class` · Init: `(...)` · Attrs: `add_note`, `args`, `with_traceback` · Methods: `add_note(self, note, /)`, `with_traceback(self, tb, /)`<br>Common base class for all non-exit exceptions. |
| **`class Array`** | `class` · Init: `(...)`<br>Abstract base class for arrays. |
| **`class BINDOPTS2`** | `class` · Init: `(...)` · Attrs: `cbStruct`, `dwClassContext`, `dwTickCountDeadline`, `dwTrackFlags`, `grfFlags`, `grfMode`, `locale`, `pServerInfo`<br>Structure base class |
| **`class BIND_OPTS`** | `class` · Init: `(...)` · Attrs: `cbStruct`, `dwTickCountDeadline`, `grfFlags`, `grfMode`<br>Structure base class |
| **`class BSTR`** | `class` · Init: `(...)` · Attrs: `from_param`, `value` · Methods: `from_param(value: Any) -> 'hints.Self'`<br>The windows BSTR data type |
| **`class BigEndianStructure`** | `class` · Init: `(...)`<br>Structure with big endian byte order |
| **`class BigEndianUnion`** | `class` · Init: `(...)`<br>Union with big endian byte order |
| **`class CDLL`** | `class` · Init: `(name, mode=0, handle=None, use_errno=False, use_last_error=False, winmode=None)`<br>An instance of this class represents a loaded dll/shared library, exporting functions using the standard C calling convention (named 'cdecl' on Windows). |
| `CFUNCTYPE()` | `function` · Signature: `(restype, *argtypes, **kw)`<br>CFUNCTYPE(restype, *argtypes, use_errno=False, use_last_error=False) -> function prototype. |
| **`class CField`** | `class` · Init: `(...)` · Attrs: `bit_offset`, `bit_size`, `byte_offset`, `byte_size`, `is_anonymous`, `is_bitfield`, `name`, `offset`, `size`, `type`<br>Structure/Union member |
| **`class CLSCTX`** | `class` · Init: `(...)` · Attrs: `value`<br>XXX to be provided |
| `CLSCTX_ALL` | `variable` · Type: `int` · Value: `7` |
| `CLSCTX_DISABLE_AAA` | `variable` · Type: `int` · Value: `32768` |
| `CLSCTX_ENABLE_AAA` | `variable` · Type: `int` · Value: `65536` |
| `CLSCTX_ENABLE_CODE_DOWNLOAD` | `variable` · Type: `int` · Value: `8192` |
| `CLSCTX_FROM_DEFAULT_CONTEXT` | `variable` · Type: `int` · Value: `131072` |
| `CLSCTX_INPROC` | `variable` · Type: `int` · Value: `3` |
| `CLSCTX_INPROC_HANDLER` | `variable` · Type: `int` · Value: `2` |
| `CLSCTX_INPROC_HANDLER16` | `variable` · Type: `int` · Value: `32` |
| `CLSCTX_INPROC_SERVER` | `variable` · Type: `int` · Value: `1` |
| `CLSCTX_INPROC_SERVER16` | `variable` · Type: `int` · Value: `8` |
| `CLSCTX_LOCAL_SERVER` | `variable` · Type: `int` · Value: `4` |
| `CLSCTX_NO_CODE_DOWNLOAD` | `variable` · Type: `int` · Value: `1024` |
| `CLSCTX_NO_CUSTOM_MARSHAL` | `variable` · Type: `int` · Value: `4096` |
| `CLSCTX_NO_FAILURE_LOG` | `variable` · Type: `int` · Value: `16384` |
| `CLSCTX_REMOTE_SERVER` | `variable` · Type: `int` · Value: `16` |
| `CLSCTX_RESERVED1` | `variable` · Type: `int` · Value: `64` |
| `CLSCTX_RESERVED2` | `variable` · Type: `int` · Value: `128` |
| `CLSCTX_RESERVED3` | `variable` · Type: `int` · Value: `256` |
| `CLSCTX_RESERVED4` | `variable` · Type: `int` · Value: `512` |
| `CLSCTX_RESERVED5` | `variable` · Type: `int` · Value: `2048` |
| `CLSCTX_SERVER` | `variable` · Type: `int` · Value: `5` |
| **`class COAUTHIDENTITY`** | `class` · Init: `(...)` · Attrs: `Domain`, `DomainLength`, `Flags`, `Password`, `PasswordLength`, `User`, `UserLength`<br>Structure base class |
| **`class COAUTHINFO`** | `class` · Init: `(...)` · Attrs: `dwAuthnLevel`, `dwAuthnSvc`, `dwAuthzSvc`, `dwCapabilities`, `dwImpersonationLevel`, `pAuthIdentityData`, `pwszServerPrincName`<br>Structure base class |
| `COINIT_APARTMENTTHREADED` | `variable` · Type: `int` · Value: `2` |
| `COINIT_DISABLE_OLE1DDE` | `variable` · Type: `int` · Value: `4` |
| `COINIT_MULTITHREADED` | `variable` · Type: `int` · Value: `0` |
| `COINIT_SPEED_OVER_MEMORY` | `variable` · Type: `int` · Value: `8` |
| **`class COMError`** | `class` · Init: `(...)` · Attrs: `add_note`, `args`, `with_traceback` · Methods: `add_note(self, note, /)`, `with_traceback(self, tb, /)`<br>Raised when a COM method call failed. |
| `COMMETHOD()` | `function` · Signature: `(idlflags: collections.abc.Sequence[int \| str], restype: type['_CDataType'] \| None, methodname: str, *argspec: 'hints.ArgSpecElmType') -> comtypes._memberspec._ComMemberSpec`<br>Specifies a COM method slot with idlflags. |
| **`class COMObject`** | `class` · Init: `(*args: Any, **kw: Any) -> 'hints.Self'` · Attrs: `IDispatch_GetIDsOfNames`, `IDispatch_GetTypeInfo`, `IDispatch_GetTypeInfoCount`, `IDispatch_Invoke`, `IPersist_GetClassID`, `IProvideClassInfo2_GetGUID`, `IProvideClassInfo_GetClassInfo`, `ISupportErrorInfo_InterfaceSupportsErrorInfo`, `IUnknown_AddRef`, `IUnknown_QueryInterface` · Methods: `IDispatch_GetIDsOfNames(self, this, riid, rgszNames, cNames, lcid, rgDispId)`, `IDispatch_GetTypeInfo(self, this, itinfo, lcid, ptinfo)`, `IDispatch_GetTypeInfoCount(self)`, `IDispatch_Invoke(self, this, dispIdMember, riid, lcid, wFlags, pDispParams, pVarResult, pExcepInfo, puArgErr)`, `IPersist_GetClassID(self) -> comtypes.GUID.GUID`, `IProvideClassInfo2_GetGUID(self, dwGuidKind: int) -> comtypes.GUID.GUID`<br>Public class. |
| **`class COSERVERINFO`** | `class` · Init: `(...)` · Attrs: `dwReserved1`, `dwReserved2`, `pAuthInfo`, `pwszName`<br>Structure base class |
| **`class CoClass`** | `class` · Init: `(*args: Any, **kw: Any) -> 'hints.Self'` · Attrs: `IDispatch_GetIDsOfNames`, `IDispatch_GetTypeInfo`, `IDispatch_GetTypeInfoCount`, `IDispatch_Invoke`, `IPersist_GetClassID`, `IProvideClassInfo2_GetGUID`, `IProvideClassInfo_GetClassInfo`, `ISupportErrorInfo_InterfaceSupportsErrorInfo`, `IUnknown_AddRef`, `IUnknown_QueryInterface` · Methods: `IDispatch_GetIDsOfNames(self, this, riid, rgszNames, cNames, lcid, rgDispId)`, `IDispatch_GetTypeInfo(self, this, itinfo, lcid, ptinfo)`, `IDispatch_GetTypeInfoCount(self)`, `IDispatch_Invoke(self, this, dispIdMember, riid, lcid, wFlags, pDispParams, pVarResult, pExcepInfo, puArgErr)`, `IPersist_GetClassID(self) -> comtypes.GUID.GUID`, `IProvideClassInfo2_GetGUID(self, dwGuidKind: int) -> comtypes.GUID.GUID`<br>Public class. |
| `CoCreateInstance()` | `function` · Signature: `(clsid: comtypes.GUID.GUID, interface: type[comtypes._post_coinit.unknwn.IUnknown] \| None = None, clsctx: int \| None = None, punkouter: type['_Pointer[IUnknown]'] \| None = None) -> comtypes._post_coinit.unknwn.IUnk...`<br>The basic windows api to create a COM class object and return a pointer to an interface. |
| `CoCreateInstanceEx()` | `function` · Signature: `(clsid: comtypes.GUID.GUID, interface: type[comtypes._post_coinit.unknwn.IUnknown] \| None = None, clsctx: int \| None = None, machine: str \| None = None, pServerInfo: '_UnionT[None, _CArgObject, COSERVERINFO]' = Non...`<br>The basic windows api to create a COM class object and return a pointer to an interface, possibly on another machine. |
| `CoGetClassObject()` | `function` · Signature: `(clsid: comtypes.GUID.GUID, clsctx: int \| None = None, pServerInfo: '_UnionT[None, _CArgObject, COSERVERINFO]' = None, interface: type[comtypes._post_coinit.unknwn.IUnknown] \| None = None) -> comtypes._post_coinit.u...`<br>Public function/callable. |
| `CoGetObject()` | `function` · Signature: `(displayname: str, interface: type[comtypes._post_coinit.unknwn.IUnknown] \| None) -> comtypes._post_coinit.unknwn.IUnknown`<br>Convert a displayname to a moniker, then bind and return the object identified by the moniker. |
| `CoInitialize()` | `function` · Signature: `()`<br>Public function/callable. |
| `CoInitializeEx()` | `function` · Signature: `(flags=None)`<br>Public function/callable. |
| `CoUninitialize()` | `function` · Signature: `()`<br>Public function/callable. |
| `CopyComPointer()` | `function` · Signature: `(...)`<br>CopyComPointer(src, dst) -> HRESULT value |
| `DEFAULT_MODE` | `variable` · Type: `int` · Value: `0` |
| `DISPMETHOD()` | `function` · Signature: `(idlflags: collections.abc.Sequence[int \| str], restype: type['_CDataType'] \| None, name: str, *argspec: 'hints.ArgSpecElmType') -> comtypes._memberspec._DispMemberSpec`<br>Specifies a method of a dispinterface. |
| `DISPPROPERTY()` | `function` · Signature: `(idlflags: collections.abc.Sequence[int \| str], proptype: type['_CDataType'], name: str) -> comtypes._memberspec._DispMemberSpec`<br>Specifies a property of a dispinterface. |
| **`class DWORD`** | `class` · Init: `(...)` · Attrs: `value`<br>XXX to be provided |
| `DllCanUnloadNow()` | `function` · Signature: `()`<br>Public function/callable. |
| `DllGetClassObject()` | `function` · Signature: `(rclsid, riid, ppv)`<br>Public function/callable. |
| `EOAC_NONE` | `variable` · Type: `int` · Value: `0` |
| `FormatError()` | `function` · Signature: `(...)`<br>FormatError([integer]) -> string |
| **`class GUID`** | `class` · Init: `(name=None)` · Attrs: `Data1`, `Data2`, `Data3`, `Data4`, `as_progid`, `copy`, `create_new`, `from_progid` · Methods: `as_progid(self) -> str`, `copy(self) -> 'GUID'`, `create_new() -> 'hints.Self'`, `from_progid(progid: Any) -> 'hints.Self'`<br>Globally unique identifier structure. |
| `GetActiveObject()` | `function` · Signature: `(clsid: comtypes.GUID.GUID, interface: type[comtypes._post_coinit.unknwn.IUnknown] \| None = None) -> comtypes._post_coinit.unknwn.IUnknown`<br>Retrieves a pointer to a running object |
| `GetLastError()` | `function` · Signature: `(*args, **kwargs)`<br>Public function/callable. |
| **`class HRESULT`** | `class` · Init: `(...)` · Attrs: `value`<br>XXX to be provided |
| **`class IID`** | `class` · Init: `(name=None)` · Attrs: `Data1`, `Data2`, `Data3`, `Data4`, `as_progid`, `copy`, `create_new`, `from_progid` · Methods: `as_progid(self) -> str`, `copy(self) -> 'GUID'`, `create_new() -> 'hints.Self'`, `from_progid(progid: Any) -> 'hints.Self'`<br>Globally unique identifier structure. |
| **`class IPersist`** | `class` · Init: `()` · Attrs: `AddRef`, `GetClassID`, `QueryInterface`, `Release` · Methods: `AddRef(self) -> int`, `GetClassID(*args, **kwargs)`, `QueryInterface(self, interface: type[~_T_IUnknown], iid: comtypes.GUID.GUID \| None = None) -> ~_T_IUnknown`, `Release(self) -> int`<br>The most basic COM interface. |
| **`class IServiceProvider`** | `class` · Init: `()` · Attrs: `AddRef`, `QueryInterface`, `QueryService`, `Release` · Methods: `AddRef(self) -> int`, `QueryInterface(self, interface: type[~_T_IUnknown], iid: comtypes.GUID.GUID \| None = None) -> ~_T_IUnknown`, `QueryService(self, serviceIID: comtypes.GUID.GUID, interface: type[~_T_IUnknown]) -> ~_T_IUnknown`, `Release(self) -> int`<br>The most basic COM interface. |
| **`class IUnknown`** | `class` · Init: `()` · Attrs: `AddRef`, `QueryInterface`, `Release` · Methods: `AddRef(self) -> int`, `QueryInterface(self, interface: type[~_T_IUnknown], iid: comtypes.GUID.GUID \| None = None) -> ~_T_IUnknown`, `Release(self) -> int`<br>The most basic COM interface. |
| **`class LPVOID`** | `class` · Init: `(...)` · Attrs: `from_param`, `value` · Methods: `from_param(value, /)`<br>XXX to be provided |
| **`class LibraryLoader`** | `class` · Init: `(dlltype)` · Attrs: `LoadLibrary` · Methods: `LoadLibrary(self, name)`<br>Public class. |
| **`class LittleEndianStructure`** | `class` · Init: `(...)`<br>Structure base class |
| **`class LittleEndianUnion`** | `class` · Init: `(...)`<br>Union base class |
| **`class MULTI_QI`** | `class` · Init: `(...)` · Attrs: `hr`, `pIID`, `pItf`<br>Structure base class |
| **`class NullHandler`** | `class` · Init: `(level=0)` · Attrs: `acquire`, `addFilter`, `close`, `createLock`, `emit`, `filter`, `flush`, `format`, `get_name`, `handle` · Methods: `acquire(self)`, `addFilter(self, filter)`, `close(self)`, `createLock(self)`, `emit(self, record)`, `filter(self, record)`<br>A Handler that does nothing. |
| **`class OleDLL`** | `class` · Init: `(name, mode=0, handle=None, use_errno=False, use_last_error=False, winmode=None)`<br>This class represents a dll exporting functions using the Windows stdcall calling convention, and returning HRESULT. HRESULT error values are automatically raised as OSError exceptions. |
| `POINTER()` | `function` · Signature: `(cls)`<br>Create and return a new ctypes pointer type. |
| `PYFUNCTYPE()` | `function` · Signature: `(restype, *argtypes)`<br>Public function/callable. |
| **`class PyDLL`** | `class` · Init: `(name, mode=0, handle=None, use_errno=False, use_last_error=False, winmode=None)`<br>This class represents the Python library itself. It allows accessing Python API functions. The GIL is not released, and Python exceptions are handled correctly. |
| `RPC_C_AUTHN_LEVEL_CONNECT` | `variable` · Type: `int` · Value: `2` |
| `RPC_C_AUTHN_WINNT` | `variable` · Type: `int` · Value: `10` |
| `RPC_C_AUTHZ_NONE` | `variable` · Type: `int` · Value: `0` |
| `RPC_C_IMP_LEVEL_IMPERSONATE` | `variable` · Type: `int` · Value: `3` |
| `RTLD_GLOBAL` | `variable` · Type: `int` · Value: `0` |
| `RTLD_LOCAL` | `variable` · Type: `int` · Value: `0` |
| `RegisterActiveObject()` | `function` · Signature: `(punk: '_UnionT[IUnknown, hints.LP_LP_Vtbl]', clsid: comtypes.GUID.GUID, flags: int) -> int`<br>Registers a pointer as the active object for its class and returns the handle. |
| **`class ReturnHRESULT`** | `class` · Init: `(...)` · Attrs: `add_note`, `args`, `with_traceback` · Methods: `add_note(self, note, /)`, `with_traceback(self, tb, /)`<br>ReturnHRESULT(hresult, text) |
| `RevokeActiveObject()` | `function` · Signature: `(handle: int) -> None`<br>Ends a pointer's status as active. |
| **`class SEC_WINNT_AUTH_IDENTITY`** | `class` · Init: `(...)` · Attrs: `Domain`, `DomainLength`, `Flags`, `Password`, `PasswordLength`, `User`, `UserLength`<br>Structure base class |

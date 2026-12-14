# `pycaw` (>=20260921 (Windows only))

> Python Core Audio Windows library for system volume, mute control, and audio session management.

## Package Metadata

| Property | Details |
| :--- | :--- |
| **Category** | Third-Party Runtime |
| **Version Constraint** | `>=20260921 (Windows only)` |
| **Installed Version** | `20260927` |
| **Declared / Referenced In** | `requirements.txt`, `pyproject.toml` |
| **Repo Imports (4)** | `controller/raphael_controller.py`; `hybrid/bridge.py`; `orchestrator/tools/native/system.py`; `ui/system_metrics.py` |

## Symbols Used Directly in `raphael`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `pycaw.constants.DEVICE_STATE` | `symbol` · Used directly in `raphael`.<br>**Used in:** `controller/raphael_controller.py` |
| `pycaw.constants.DEVICE_STATE.ACTIVE` | `symbol` · Used directly in `raphael`.<br>**Used in:** `controller/raphael_controller.py` |
| `pycaw.constants.EDataFlow` | `symbol` · Used directly in `raphael`.<br>**Used in:** `controller/raphael_controller.py` |
| `pycaw.constants.EDataFlow.eRender` | `symbol` · Used directly in `raphael`.<br>**Used in:** `controller/raphael_controller.py` |
| `pycaw.pycaw.AudioUtilities` | `symbol` · Used directly in `raphael`.<br>**Used in:** `controller/raphael_controller.py`, `hybrid/bridge.py`, `orchestrator/tools/native/system.py`, `ui/system_metrics.py` |
| `pycaw.pycaw.AudioUtilities.GetAllDevices` | `symbol` · Used directly in `raphael`.<br>**Used in:** `controller/raphael_controller.py` |
| `pycaw.pycaw.AudioUtilities.GetMicrophone` | `symbol` · Used directly in `raphael`.<br>**Used in:** `hybrid/bridge.py` |
| `pycaw.pycaw.AudioUtilities.GetSpeakers` | `symbol` · Used directly in `raphael`.<br>**Used in:** `hybrid/bridge.py`, `orchestrator/tools/native/system.py`, `ui/system_metrics.py` |
| `pycaw.pycaw.IAudioEndpointVolume` | `symbol` · Used directly in `raphael`.<br>**Used in:** `hybrid/bridge.py` |
| `pycaw.pycaw.IAudioEndpointVolume._iid_` | `symbol` · Used directly in `raphael`.<br>**Used in:** `hybrid/bridge.py` |

## Public Functions, Classes & Variables

### `pycaw.pycaw`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| **`class AUDCLNT_SHAREMODE`** | `class` · Init: `(*values)` · Attrs: `AUDCLNT_SHAREMODE_EXCLUSIVE`, `AUDCLNT_SHAREMODE_SHARED`<br>Create a collection of name/value pairs. |
| **`class AUDIO_VOLUME_NOTIFICATION_DATA`** | `class` · Init: `(...)` · Attrs: `afChannelVolumes`, `bMuted`, `fMasterVolume`, `guidEventContext`, `nChannels`<br>Structure base class |
| **`class AudioDevice`** | `class` · Init: `(id, state, properties, dev)` · Attrs: `AudioSessionManager`, `EndpointVolume`, `FriendlyName`, `volume_percent`<br>https://stackoverflow.com/a/20982715/185510 |
| **`class AudioDeviceState`** | `class` · Init: `(*values)` · Attrs: `Active`, `Disabled`, `NotPresent`, `Unplugged`<br>Create a collection of name/value pairs. |
| **`class AudioSession`** | `class` · Init: `(audio_session_control2)` · Attrs: `DisplayName`, `GroupingParam`, `IconPath`, `Identifier`, `InstanceIdentifier`, `Process`, `ProcessId`, `SimpleAudioVolume`, `State`, `channelAudioVolume` · Methods: `channelAudioVolume(self)`<br>https://stackoverflow.com/a/20982715/185510 |
| **`class AudioUtilities`** | `class` · Init: `()` · Attrs: `CreateDevice`, `GetAllDevices`, `GetAllSessions`, `GetAudioSessionManager`, `GetDeviceEnumerator`, `GetEndpointDataFlow`, `GetMicrophone`, `GetProcessSession`, `GetSpeakers`, `SetDefaultDevice` · Methods: `CreateDevice(dev)`, `GetAllDevices(data_flow=2, device_state=15)`, `GetAllSessions()`, `GetAudioSessionManager()`, `GetDeviceEnumerator()`, `GetEndpointDataFlow(devId, outputType=0)`<br>https://stackoverflow.com/a/20982715/185510 |
| **`class DEVICE_STATE`** | `class` · Init: `(*values)` · Attrs: `ACTIVE`, `DISABLED`, `MASK_ALL`, `NOTPRESENT`, `UNPLUGGED`<br>Create a collection of name/value pairs. |
| **`class EDataFlow`** | `class` · Init: `(*values)` · Attrs: `EDataFlow_enum_count`, `eAll`, `eCapture`, `eRender`<br>Create a collection of name/value pairs. |
| **`class ERole`** | `class` · Init: `(*values)` · Attrs: `ERole_enum_count`, `eCommunications`, `eConsole`, `eMultimedia`<br>Create a collection of name/value pairs. |
| **`class IAudioClient`** | `class` · Init: `()` · Attrs: `AddRef`, `GetBufferSize`, `GetCurrentPadding`, `GetDevicePeriod`, `GetMixFormat`, `GetService`, `GetStreamLatency`, `Initialize`, `IsFormatSupported`, `QueryInterface` · Methods: `AddRef(self) -> int`, `GetBufferSize(*args, **kwargs)`, `GetCurrentPadding(*args, **kwargs)`, `GetDevicePeriod(*args, **kwargs)`, `GetMixFormat(*args, **kwargs)`, `GetService(*args, **kwargs)`<br>The most basic COM interface. |
| **`class IAudioEndpointVolume`** | `class` · Init: `()` · Attrs: `AddRef`, `GetChannelCount`, `GetChannelVolumeLevel`, `GetChannelVolumeLevelScalar`, `GetMasterVolumeLevel`, `GetMasterVolumeLevelScalar`, `GetMute`, `GetVolumeRange`, `GetVolumeStepInfo`, `QueryHardwareSupport` · Methods: `AddRef(self) -> int`, `GetChannelCount(*args, **kwargs)`, `GetChannelVolumeLevel(*args, **kwargs)`, `GetChannelVolumeLevelScalar(*args, **kwargs)`, `GetMasterVolumeLevel(*args, **kwargs)`, `GetMasterVolumeLevelScalar(*args, **kwargs)`<br>The most basic COM interface. |
| **`class IAudioEndpointVolumeCallback`** | `class` · Init: `()` · Attrs: `AddRef`, `OnNotify`, `QueryInterface`, `Release` · Methods: `AddRef(self) -> int`, `OnNotify(*args, **kwargs)`, `QueryInterface(self, interface: type[~_T_IUnknown], iid: comtypes.GUID.GUID \| None = None) -> ~_T_IUnknown`, `Release(self) -> int`<br>The most basic COM interface. |
| **`class IAudioMeterInformation`** | `class` · Init: `()` · Attrs: `AddRef`, `GetPeakValue`, `QueryInterface`, `Release` · Methods: `AddRef(self) -> int`, `GetPeakValue(*args, **kwargs)`, `QueryInterface(self, interface: type[~_T_IUnknown], iid: comtypes.GUID.GUID \| None = None) -> ~_T_IUnknown`, `Release(self) -> int`<br>The most basic COM interface. |
| **`class IAudioSessionControl`** | `class` · Init: `()` · Attrs: `AddRef`, `GetDisplayName`, `GetGroupingParam`, `GetIconPath`, `GetState`, `QueryInterface`, `RegisterAudioSessionNotification`, `Release`, `SetDisplayName`, `SetGroupingParam` · Methods: `AddRef(self) -> int`, `GetDisplayName(*args, **kwargs)`, `GetGroupingParam(*args, **kwargs)`, `GetIconPath(*args, **kwargs)`, `GetState(*args, **kwargs)`, `QueryInterface(self, interface: type[~_T_IUnknown], iid: comtypes.GUID.GUID \| None = None) -> ~_T_IUnknown`<br>The most basic COM interface. |
| **`class IAudioSessionControl2`** | `class` · Init: `()` · Attrs: `AddRef`, `GetDisplayName`, `GetGroupingParam`, `GetIconPath`, `GetProcessId`, `GetSessionIdentifier`, `GetSessionInstanceIdentifier`, `GetState`, `IsSystemSoundsSession`, `QueryInterface` · Methods: `AddRef(self) -> int`, `GetDisplayName(*args, **kwargs)`, `GetGroupingParam(*args, **kwargs)`, `GetIconPath(*args, **kwargs)`, `GetProcessId(*args, **kwargs)`, `GetSessionIdentifier(*args, **kwargs)`<br>The most basic COM interface. |
| **`class IAudioSessionEnumerator`** | `class` · Init: `()` · Attrs: `AddRef`, `GetCount`, `GetSession`, `QueryInterface`, `Release` · Methods: `AddRef(self) -> int`, `GetCount(*args, **kwargs)`, `GetSession(*args, **kwargs)`, `QueryInterface(self, interface: type[~_T_IUnknown], iid: comtypes.GUID.GUID \| None = None) -> ~_T_IUnknown`, `Release(self) -> int`<br>The most basic COM interface. |
| **`class IAudioSessionEvents`** | `class` · Init: `()` · Attrs: `AddRef`, `OnChannelVolumeChanged`, `OnDisplayNameChanged`, `OnGroupingParamChanged`, `OnIconPathChanged`, `OnSessionDisconnected`, `OnSimpleVolumeChanged`, `OnStateChanged`, `QueryInterface`, `Release` · Methods: `AddRef(self) -> int`, `OnChannelVolumeChanged(*args, **kwargs)`, `OnDisplayNameChanged(*args, **kwargs)`, `OnGroupingParamChanged(*args, **kwargs)`, `OnIconPathChanged(*args, **kwargs)`, `OnSessionDisconnected(*args, **kwargs)`<br>The most basic COM interface. |
| **`class IAudioSessionManager`** | `class` · Init: `()` · Attrs: `AddRef`, `GetAudioSessionControl`, `GetSimpleAudioVolume`, `QueryInterface`, `Release` · Methods: `AddRef(self) -> int`, `GetAudioSessionControl(*args, **kwargs)`, `GetSimpleAudioVolume(*args, **kwargs)`, `QueryInterface(self, interface: type[~_T_IUnknown], iid: comtypes.GUID.GUID \| None = None) -> ~_T_IUnknown`, `Release(self) -> int`<br>The most basic COM interface. |
| **`class IAudioSessionManager2`** | `class` · Init: `()` · Attrs: `AddRef`, `GetAudioSessionControl`, `GetSessionEnumerator`, `GetSimpleAudioVolume`, `QueryInterface`, `RegisterDuckNotification`, `RegisterSessionNotification`, `Release`, `UnregisterDuckNotification`, `UnregisterSessionNotification` · Methods: `AddRef(self) -> int`, `GetAudioSessionControl(*args, **kwargs)`, `GetSessionEnumerator(*args, **kwargs)`, `GetSimpleAudioVolume(*args, **kwargs)`, `QueryInterface(self, interface: type[~_T_IUnknown], iid: comtypes.GUID.GUID \| None = None) -> ~_T_IUnknown`, `RegisterDuckNotification(*args, **kwargs)`<br>The most basic COM interface. |
| **`class IAudioSessionNotification`** | `class` · Init: `()` · Attrs: `AddRef`, `OnSessionCreated`, `QueryInterface`, `Release` · Methods: `AddRef(self) -> int`, `OnSessionCreated(*args, **kwargs)`, `QueryInterface(self, interface: type[~_T_IUnknown], iid: comtypes.GUID.GUID \| None = None) -> ~_T_IUnknown`, `Release(self) -> int`<br>The most basic COM interface. |
| **`class IAudioVolumeDuckNotification`** | `class` · Init: `()` · Attrs: `AddRef`, `OnVolumeDuckNotification`, `OnVolumeUnduckNotification`, `QueryInterface`, `Release` · Methods: `AddRef(self) -> int`, `OnVolumeDuckNotification(*args, **kwargs)`, `OnVolumeUnduckNotification(*args, **kwargs)`, `QueryInterface(self, interface: type[~_T_IUnknown], iid: comtypes.GUID.GUID \| None = None) -> ~_T_IUnknown`, `Release(self) -> int`<br>The most basic COM interface. |
| **`class IMMDevice`** | `class` · Init: `()` · Attrs: `Activate`, `AddRef`, `GetId`, `GetState`, `OpenPropertyStore`, `QueryInterface`, `Release` · Methods: `Activate(*args, **kwargs)`, `AddRef(self) -> int`, `GetId(*args, **kwargs)`, `GetState(*args, **kwargs)`, `OpenPropertyStore(*args, **kwargs)`, `QueryInterface(self, interface: type[~_T_IUnknown], iid: comtypes.GUID.GUID \| None = None) -> ~_T_IUnknown`<br>The most basic COM interface. |
| **`class IMMDeviceCollection`** | `class` · Init: `()` · Attrs: `AddRef`, `GetCount`, `Item`, `QueryInterface`, `Release` · Methods: `AddRef(self) -> int`, `GetCount(*args, **kwargs)`, `Item(*args, **kwargs)`, `QueryInterface(self, interface: type[~_T_IUnknown], iid: comtypes.GUID.GUID \| None = None) -> ~_T_IUnknown`, `Release(self) -> int`<br>The most basic COM interface. |
| **`class IMMDeviceEnumerator`** | `class` · Init: `()` · Attrs: `AddRef`, `EnumAudioEndpoints`, `GetDefaultAudioEndpoint`, `GetDevice`, `QueryInterface`, `RegisterEndpointNotificationCallback`, `Release`, `UnregisterEndpointNotificationCallback` · Methods: `AddRef(self) -> int`, `EnumAudioEndpoints(*args, **kwargs)`, `GetDefaultAudioEndpoint(*args, **kwargs)`, `GetDevice(*args, **kwargs)`, `QueryInterface(self, interface: type[~_T_IUnknown], iid: comtypes.GUID.GUID \| None = None) -> ~_T_IUnknown`, `RegisterEndpointNotificationCallback(*args, **kwargs)`<br>The most basic COM interface. |
| **`class IMMEndpoint`** | `class` · Init: `()` · Attrs: `AddRef`, `GetDataFlow`, `QueryInterface`, `Release` · Methods: `AddRef(self) -> int`, `GetDataFlow(*args, **kwargs)`, `QueryInterface(self, interface: type[~_T_IUnknown], iid: comtypes.GUID.GUID \| None = None) -> ~_T_IUnknown`, `Release(self) -> int`<br>The most basic COM interface. |
| **`class IMMNotificationClient`** | `class` · Init: `()` · Attrs: `AddRef`, `OnDefaultDeviceChanged`, `OnDeviceAdded`, `OnDeviceRemoved`, `OnDeviceStateChanged`, `OnPropertyValueChanged`, `QueryInterface`, `Release` · Methods: `AddRef(self) -> int`, `OnDefaultDeviceChanged(*args, **kwargs)`, `OnDeviceAdded(*args, **kwargs)`, `OnDeviceRemoved(*args, **kwargs)`, `OnDeviceStateChanged(*args, **kwargs)`, `OnPropertyValueChanged(*args, **kwargs)`<br>The most basic COM interface. |
| **`class IPropertyStore`** | `class` · Init: `()` · Attrs: `AddRef`, `Commit`, `GetAt`, `GetCount`, `GetValue`, `QueryInterface`, `Release`, `SetValue` · Methods: `AddRef(self) -> int`, `Commit(*args, **kwargs)`, `GetAt(*args, **kwargs)`, `GetCount(*args, **kwargs)`, `GetValue(*args, **kwargs)`, `QueryInterface(self, interface: type[~_T_IUnknown], iid: comtypes.GUID.GUID \| None = None) -> ~_T_IUnknown`<br>The most basic COM interface. |
| **`class ISimpleAudioVolume`** | `class` · Init: `()` · Attrs: `AddRef`, `GetMasterVolume`, `GetMute`, `QueryInterface`, `Release`, `SetMasterVolume`, `SetMute` · Methods: `AddRef(self) -> int`, `GetMasterVolume(*args, **kwargs)`, `GetMute(*args, **kwargs)`, `QueryInterface(self, interface: type[~_T_IUnknown], iid: comtypes.GUID.GUID \| None = None) -> ~_T_IUnknown`, `Release(self) -> int`, `SetMasterVolume(*args, **kwargs)`<br>The most basic COM interface. |
| **`class PAUDIO_VOLUME_NOTIFICATION_DATA`** | `class` · Init: `(...)` · Attrs: `contents`<br>XXX to be provided |
| **`class PROPERTYKEY`** | `class` · Init: `(...)` · Attrs: `fmtid`, `pid`<br>Structure base class |
| **`class PROPVARIANT`** | `class` · Init: `(...)` · Attrs: `GetValue`, `clear`, `reserved1`, `reserved2`, `reserved3`, `union`, `vt` · Methods: `GetValue(self)`, `clear(self)`<br>Structure base class |
| **`class PROPVARIANT_UNION`** | `class` · Init: `(...)` · Attrs: `boolVal`, `lVal`, `puuid`, `pwszVal`, `uhVal`<br>Union base class |
| **`class STGM`** | `class` · Init: `(*values)` · Attrs: `STGM_READ`<br>Create a collection of name/value pairs. |
| **`class WAVEFORMATEX`** | `class` · Init: `(...)` · Attrs: `cbSize`, `nAvgBytesPerSec`, `nBlockAlign`, `nChannels`, `nSamplesPerSec`, `wBitsPerSample`, `wFormatTag`<br>Structure base class |

### `pycaw.constants`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| **`class AUDCLNT_SHAREMODE`** | `class` · Init: `(*values)` · Attrs: `AUDCLNT_SHAREMODE_EXCLUSIVE`, `AUDCLNT_SHAREMODE_SHARED`<br>Create a collection of name/value pairs. |
| **`class AudioDeviceState`** | `class` · Init: `(*values)` · Attrs: `Active`, `Disabled`, `NotPresent`, `Unplugged`<br>Create a collection of name/value pairs. |
| **`class AudioSessionState`** | `class` · Init: `(*values)` · Attrs: `Active`, `Expired`, `Inactive`, `as_integer_ratio`, `bit_count`, `bit_length`, `conjugate`, `denominator`, `from_bytes`, `imag` · Methods: `as_integer_ratio(self, /)`, `bit_count(self, /)`, `bit_length(self, /)`, `conjugate(self, /)`, `from_bytes(bytes, byteorder='big', *, signed=False)`<br>Enum where members are also (and must be) ints |
| `CLSID_CPolicyConfigClient` | `variable` · Type: `GUID` · Value: `GUID("{870AF99C-171D-4F9E-AF0D-E63DF40C2BC9}")` |
| `CLSID_MMDeviceEnumerator` | `variable` · Type: `GUID` · Value: `GUID("{BCDE0395-E52F-467C-8E3D-C4579291692E}")` |
| **`class DEVICE_STATE`** | `class` · Init: `(*values)` · Attrs: `ACTIVE`, `DISABLED`, `MASK_ALL`, `NOTPRESENT`, `UNPLUGGED`<br>Create a collection of name/value pairs. |
| **`class EDataFlow`** | `class` · Init: `(*values)` · Attrs: `EDataFlow_enum_count`, `eAll`, `eCapture`, `eRender`<br>Create a collection of name/value pairs. |
| **`class ERole`** | `class` · Init: `(*values)` · Attrs: `ERole_enum_count`, `eCommunications`, `eConsole`, `eMultimedia`<br>Create a collection of name/value pairs. |
| **`class Enum`** | `class` · Init: `(new_class_name, /, names, *, module=None, qualname=None, type=None, start=1, boundary=None)`<br>Create a collection of name/value pairs. |
| **`class GUID`** | `class` · Init: `(name=None)` · Attrs: `Data1`, `Data2`, `Data3`, `Data4`, `as_progid`, `copy`, `create_new`, `from_progid` · Methods: `as_progid(self) -> str`, `copy(self) -> 'GUID'`, `create_new() -> 'hints.Self'`, `from_progid(progid: Any) -> 'hints.Self'`<br>Globally unique identifier structure. |
| `IID_Empty` | `variable` · Type: `GUID` · Value: `GUID("{00000000-0000-0000-0000-000000000000}")` |
| **`class IntEnum`** | `class` · Init: `(new_class_name, /, names, *, module=None, qualname=None, type=None, start=1, boundary=None)` · Attrs: `as_integer_ratio`, `bit_count`, `bit_length`, `conjugate`, `denominator`, `from_bytes`, `imag`, `is_integer`, `numerator`, `real` · Methods: `as_integer_ratio(self, /)`, `bit_count(self, /)`, `bit_length(self, /)`, `conjugate(self, /)`, `from_bytes(bytes, byteorder='big', *, signed=False)`, `is_integer(self, /)`<br>Enum where members are also (and must be) ints |
| **`class STGM`** | `class` · Init: `(*values)` · Attrs: `STGM_READ`<br>Create a collection of name/value pairs. |

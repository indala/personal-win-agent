# `onnxruntime` (>=1.30.0)

> ONNX Runtime inference engine for local Silero VAD and speech-to-text models.

## Package Metadata

| Property | Details |
| :--- | :--- |
| **Category** | Third-Party Runtime |
| **Version Constraint** | `>=1.30.0` |
| **Installed Version** | `1.32.0` |
| **Declared / Referenced In** | `requirements.txt`, `pyproject.toml` |
| **Repo Imports (1)** | `modules/voice_pipeline.py` |

## Symbols Used Directly in `raphael`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `onnxruntime.InferenceSession` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/voice_pipeline.py` |

## Public Functions, Classes & Variables

### `onnxruntime`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| **`class AdapterFormat`** | `class` · Init: `(adapter=None) -> 'None'` · Attrs: `export_adapter`, `get_adapter_version`, `get_format_version`, `get_model_version`, `get_parameters`, `read_adapter`, `set_adapter_version`, `set_model_version`, `set_parameters` · Methods: `export_adapter(self, file_path: 'os.PathLike')`, `get_adapter_version(self) -> 'int'`, `get_format_version(self) -> 'int'`, `get_model_version(self) -> 'int'`, `get_parameters(self) -> 'dict[str, OrtValue]'`, `read_adapter(file_path: 'os.PathLike') -> 'AdapterFormat'`<br>This class is used to create adapter files from python structures |
| **`class ExecutionMode`** | `class` · Init: `(...)` · Attrs: `ORT_PARALLEL`, `ORT_SEQUENTIAL`, `name`, `value`<br>Members: |
| **`class ExecutionOrder`** | `class` · Init: `(...)` · Attrs: `DEFAULT`, `MEMORY_EFFICIENT`, `PRIORITY_BASED`, `name`, `value`<br>Members: |
| **`class GraphOptimizationLevel`** | `class` · Init: `(...)` · Attrs: `ORT_DISABLE_ALL`, `ORT_ENABLE_ALL`, `ORT_ENABLE_BASIC`, `ORT_ENABLE_EXTENDED`, `ORT_ENABLE_LAYOUT`, `name`, `value`<br>Members: |
| **`class IOBinding`** | `class` · Init: `(session: 'Session')` · Attrs: `bind_cpu_input`, `bind_input`, `bind_ortvalue_input`, `bind_ortvalue_output`, `bind_output`, `clear_binding_inputs`, `clear_binding_outputs`, `copy_outputs_to_cpu`, `get_outputs`, `get_outputs_as_ortvaluevector` · Methods: `bind_cpu_input(self, name, arr_on_cpu)`, `bind_input(self, name, device_type, device_id, element_type, shape, buffer_ptr)`, `bind_ortvalue_input(self, name, ortvalue)`, `bind_ortvalue_output(self, name, ortvalue)`, `bind_output(self, name, device_type='cpu', device_id=0, element_type=None, shape=None, buffer_ptr=None)`, `clear_binding_inputs(self)`<br>This class provides API to bind input/output to a specified device, e.g. GPU. |
| **`class InferenceSession`** | `class` · Init: `(path_or_bytes: 'str \| bytes \| os.PathLike', sess_options: 'C.SessionOptions \| None' = None, providers: 'Sequence[str \| tuple[str, dict[Any, Any]]] \| None' = None, provider_options: 'Sequence[dict[Any, Any]] \| N...` · Attrs: `create_ortvalue_from_shape_and_type`, `disable_fallback`, `enable_fallback`, `end_profiling`, `get_input_epdevices`, `get_input_memory_infos`, `get_inputs`, `get_modelmeta`, `get_output_memory_infos`, `get_outputs` · Methods: `create_ortvalue_from_shape_and_type(self, shape: 'Sequence[int]', element_type, device_type: 'str', device_id: 'int' = 0, vendor_id: 'int \| OrtDeviceVendorId' = -1) -> 'OrtValue'`, `disable_fallback(self) -> 'None'`, `enable_fallback(self) -> 'None'`, `end_profiling(self)`, `get_input_epdevices(self) -> 'Sequence[C.OrtEpDevice]'`, `get_input_memory_infos(self) -> 'Sequence[C.OrtMemoryInfo]'`<br>This is the main class used to run a model. |
| **`class LoraAdapter`** | `class` · Init: `(...)` · Attrs: `Load` · Methods: `Load(...)`<br>Public class. |
| **`class ModelCompiler`** | `class` · Init: `(sess_options: 'C.SessionOptions', input_model_path_or_bytes: 'str \| os.PathLike \| bytes', embed_compiled_data_into_model: 'bool' = False, external_initializers_file_path: 'str \| os.PathLike \| None' = None, extern...` · Attrs: `clear_ep_context_data_write_func`, `compile_to_bytes`, `compile_to_file`, `compile_to_stream`, `set_ep_context_binary_information`, `set_ep_context_data_write_func` · Methods: `clear_ep_context_data_write_func(self) -> 'None'`, `compile_to_bytes(self) -> 'bytes'`, `compile_to_file(self, output_model_path: 'str \| None' = None)`, `compile_to_stream(self, write_function: 'Callable[[bytes], None]')`, `set_ep_context_binary_information(self, output_directory: 'str \| os.PathLike', model_name: 'str') -> 'None'`, `set_ep_context_data_write_func(self, write_func: 'Callable[[str, C.OrtEpContextData], None]') -> 'None'`<br>This class is used to compile an ONNX model. A compiled ONNX model has EPContext nodes that each encapsulates a subgraph compiled/optimized for a specific execution provider. |
| **`class ModelMetadata`** | `class` · Init: `(...)` · Attrs: `custom_metadata_map`, `description`, `domain`, `graph_description`, `graph_name`, `producer_name`, `version`<br>Pre-defined and custom metadata about the model. It is usually used to identify the model used to run the prediction and facilitate the comparison. |
| **`class ModelPackage`** | `class` · Init: `(...)` · Attrs: `add_shared_asset`, `close`, `commit`, `compute_directory_hash`, `get_component_json`, `get_info`, `get_variant_json`, `open`, `prune`, `remove_component` · Methods: `add_shared_asset(...)`, `close(...)`, `commit(...)`, `compute_directory_hash(...)`, `get_component_json(...)`, `get_info(...)`<br>Author model packages using the native model package library. JSON arguments are strings. |
| **`class ModelPackageComponentContext`** | `class` · Init: `(...)` · Attrs: `create_session`, `get_selected_variant_folder_path`, `get_selected_variant_name` · Methods: `create_session(self, sess_options=None) -> 'InferenceSession'`, `get_selected_variant_folder_path(...)`, `get_selected_variant_name(...)`<br>A selected component variant from an existing model package. |
| **`class ModelPackageContext`** | `class` · Init: `(...)` · Attrs: `get_component_count`, `get_component_names`, `get_schema_version`, `get_variant_count`, `get_variant_ep_name`, `get_variant_names`, `resolve_string_ref`, `select_component` · Methods: `get_component_count(...)`, `get_component_names(...)`, `get_schema_version(...)`, `get_variant_count(...)`, `get_variant_ep_name(...)`, `get_variant_names(...)`<br>Open and inspect an existing model package. |
| **`class ModelPackageOptions`** | `class` · Init: `(...)`<br>Execution provider configuration used for package variant selection. |
| **`class ModelPackageWriteMode`** | `class` · Init: `(...)` · Attrs: `DENSE`, `PRESERVE`, `name`, `value`<br>Members: |
| **`class NodeArg`** | `class` · Init: `(...)` · Attrs: `name`, `shape`, `type`<br>Node argument definition, for both input and output, including arg name, arg type (contains both type and shape). |
| **`class OrtAllocatorType`** | `class` · Init: `(...)` · Attrs: `INVALID`, `ORT_ARENA_ALLOCATOR`, `ORT_DEVICE_ALLOCATOR`, `name`, `value`<br>Members: |
| **`class OrtArenaCfg`** | `class` · Init: `(...)` · Attrs: `arena_extend_strategy`, `initial_chunk_size_bytes`, `initial_growth_chunk_size_bytes`, `max_dead_bytes_per_chunk`, `max_mem`, `max_power_of_two_extend_bytes`<br>Public class. |
| **`class OrtCompileApiFlags`** | `class` · Init: `(...)` · Attrs: `ERROR_IF_NO_NODES_COMPILED`, `ERROR_IF_OUTPUT_FILE_EXISTS`, `NONE`, `name`, `value`<br>Members: |
| **`class OrtDevice`** | `class` · Init: `(c_ort_device)` · Attrs: `device_id`, `device_mem_type`, `device_type`, `device_vendor_id`, `make` · Methods: `device_id(self)`, `device_mem_type(self)`, `device_type(self)`, `device_vendor_id(self)`, `make(ort_device_name, device_id, vendor_id: 'int \| OrtDeviceVendorId' = -1)`<br>A data structure that exposes the underlying C++ OrtDevice |
| **`class OrtDeviceMemoryType`** | `class` · Init: `(...)` · Attrs: `DEFAULT`, `HOST_ACCESSIBLE`, `name`, `value`<br>Members: |
| **`class OrtDeviceVendorId`** | `class` · Init: `(*values)` · Attrs: `AMD`, `ARM`, `HUAWEI`, `INTEL`, `MICROSOFT`, `NONE`, `NVIDIA`, `QUALCOMM`, `as_integer_ratio`, `bit_count` · Methods: `as_integer_ratio(self, /)`, `bit_count(self, /)`<br>Vendor IDs aligned with OrtDevice::VendorIds in ortdevice.h. |
| **`class OrtEpAssignedNode`** | `class` · Init: `(...)` · Attrs: `domain`, `name`, `op_type`<br>Contains information about a node assigned to an execution provider |
| **`class OrtEpAssignedSubgraph`** | `class` · Init: `(...)` · Attrs: `ep_name`, `get_nodes` · Methods: `get_nodes(...)`<br>Contains information about a subgraph assigned to an execution provider |
| **`class OrtEpContextData`** | `class` · Init: `(...)` · Attrs: `read`, `size` · Methods: `read(...)`<br>Non-owning view of named EPContext data, valid only during its write callback. |
| **`class OrtEpContextDataBuffer`** | `class` · Init: `(...)` · Attrs: `allocate`, `is_allocated`, `max_size`, `size`, `write` · Methods: `allocate(...)`, `write(...)`<br>Allocator-backed output valid only during its EPContext data read callback. |
| **`class OrtEpDevice`** | `class` · Init: `(...)` · Attrs: `create_sync_stream`, `device`, `ep_metadata`, `ep_name`, `ep_options`, `ep_vendor`, `memory_info` · Methods: `create_sync_stream(...)`, `memory_info(...)`<br>Represents a hardware device that an execution provider supports for model inference. |
| **`class OrtExecutionProviderDevicePolicy`** | `class` · Init: `(...)` · Attrs: `DEFAULT`, `MAX_EFFICIENCY`, `MAX_PERFORMANCE`, `MIN_OVERALL_POWER`, `PREFER_CPU`, `PREFER_GPU`, `PREFER_NPU`, `name`, `value`<br>Members: |
| **`class OrtExternalInitializerInfo`** | `class` · Init: `(...)` · Attrs: `byte_size`, `file_offset`, `filepath`<br>Location information for initializer data stored in an external file |
| **`class OrtHardwareDevice`** | `class` · Init: `(...)` · Attrs: `device_id`, `metadata`, `type`, `vendor`, `vendor_id`<br>ONNX Runtime hardware device information. |
| **`class OrtHardwareDeviceType`** | `class` · Init: `(...)` · Attrs: `CPU`, `GPU`, `NPU`, `name`, `value`<br>Members: |
| **`class OrtMemType`** | `class` · Init: `(...)` · Attrs: `CPU`, `CPU_INPUT`, `CPU_OUTPUT`, `DEFAULT`, `name`, `value`<br>Members: |
| **`class OrtMemoryInfo`** | `class` · Init: `(...)` · Attrs: `allocator_type`, `create_v2`, `device_id`, `device_mem_type`, `device_vendor_id`, `mem_type`, `name` · Methods: `create_v2(...)`<br>Public class. |
| **`class OrtMemoryInfoDeviceType`** | `class` · Init: `(...)` · Attrs: `CPU`, `FPGA`, `GPU`, `NPU`, `name`, `value`<br>Members: |
| **`class OrtSparseFormat`** | `class` · Init: `(...)` · Attrs: `ORT_SPARSE_BLOCK_SPARSE`, `ORT_SPARSE_COO`, `ORT_SPARSE_CSRC`, `ORT_SPARSE_UNDEFINED`, `name`, `value`<br>Members: |
| **`class OrtSyncStream`** | `class` · Init: `(...)` · Attrs: `get_handle` · Methods: `get_handle(...)`<br>Represents a synchronization stream for model inference. |
| **`class OrtValue`** | `class` · Init: `(ortvalue: 'C.OrtValue', numpy_obj: 'np.ndarray \| None' = None, session: 'C.InferenceSession \| None' = None)` · Attrs: `as_sparse_tensor`, `data_ptr`, `data_type`, `device_name`, `element_type`, `from_dlpack`, `has_value`, `is_sparse_tensor`, `is_tensor`, `is_tensor_sequence` · Methods: `as_sparse_tensor(self) -> 'SparseTensor'`, `data_ptr(self) -> 'int'`, `data_type(self) -> 'str'`, `device_name(self) -> 'str'`, `element_type(self) -> 'int'`, `from_dlpack(data, /) -> 'OrtValue'`<br>A data structure that supports all ONNX data formats (tensors and non-tensors) that allows users to place the data backing these on a device, for example, on a CUDA supported device. This class provides APIs to construct and deal with Or... |
| **`class RunOptions`** | `class` · Init: `(...)` · Attrs: `add_active_adapter`, `add_run_config_entry`, `get_run_config_entry`, `log_severity_level`, `log_verbosity_level`, `logid`, `only_execute_path_to_fetches`, `terminate` · Methods: `add_active_adapter(...)`, `add_run_config_entry(...)`, `get_run_config_entry(...)`<br>Configuration information for a single Run. |
| **`class SessionIOBinding`** | `class` · Init: `(...)` · Attrs: `bind_input`, `bind_ortvalue_input`, `bind_ortvalue_output`, `bind_output`, `clear_binding_inputs`, `clear_binding_outputs`, `copy_outputs_to_cpu`, `get_outputs`, `synchronize_inputs`, `synchronize_outputs` · Methods: `bind_input(...)`, `bind_ortvalue_input(...)`, `bind_ortvalue_output(...)`, `bind_output(...)`, `clear_binding_inputs(...)`, `clear_binding_outputs(...)`<br>Public class. |
| **`class SessionOptions`** | `class` · Init: `(...)` · Attrs: `add_external_initializers`, `add_external_initializers_from_files_in_memory`, `add_free_dimension_override_by_denotation`, `add_free_dimension_override_by_name`, `add_initializer`, `add_provider`, `add_provider_for_devices`, `add_session_config_entry`, `clear_ep_context_data_read_func`, `enable_cpu_mem_arena` · Methods: `add_external_initializers(...)`, `add_external_initializers_from_files_in_memory(...)`, `add_free_dimension_override_by_denotation(...)`, `add_free_dimension_override_by_name(...)`, `add_initializer(...)`, `add_provider(...)`<br>Configuration information for a session. |
| **`class SparseTensor`** | `class` · Init: `(sparse_tensor: 'C.SparseTensor')` · Attrs: `as_blocksparse_view`, `as_coo_view`, `as_csrc_view`, `data_type`, `dense_shape`, `device_name`, `format`, `sparse_coo_from_numpy`, `sparse_csr_from_numpy`, `to_cuda` · Methods: `as_blocksparse_view(self)`, `as_coo_view(self)`, `as_csrc_view(self)`, `data_type(self) -> 'str'`, `dense_shape(self) -> 'npt.NDArray[np.int64]'`, `device_name(self) -> 'str'`<br>A data structure that project the C++ SparseTensor object The class provides API to work with the object. Depending on the format, the class will hold more than one buffer depending on the format |
| `copy_tensors()` | `function` · Signature: `(src: 'Sequence[OrtValue]', dst: 'Sequence[OrtValue]', stream=None) -> 'None'`<br>Copy tensor data from source OrtValue sequence to destination OrtValue sequence. |
| `create_and_register_allocator()` | `function` · Signature: `(...)`<br>create_and_register_allocator(arg0: OrtMemoryInfo, arg1: OrtArenaCfg) -> None |
| `create_and_register_allocator_v2()` | `function` · Signature: `(...)`<br>create_and_register_allocator_v2(arg0: str, arg1: OrtMemoryInfo, arg2: collections.abc.Mapping[str, str], arg3: OrtArenaCfg) -> None |
| `cuda_version` | `variable` · Type: `str` · Value: `''` |
| `disable_telemetry_events()` | `function` · Signature: `(...)`<br>disable_telemetry_events() -> None |
| `enable_telemetry_events()` | `function` · Signature: `(...)`<br>enable_telemetry_events() -> None |
| `get_all_providers()` | `function` · Signature: `(...)`<br>get_all_providers() -> list[str] |
| `get_available_providers()` | `function` · Signature: `(...)`<br>get_available_providers() -> list[str] |
| `get_build_info()` | `function` · Signature: `(...)`<br>get_build_info() -> str |
| `get_device()` | `function` · Signature: `(...)`<br>get_device() -> str |
| `get_ep_devices()` | `function` · Signature: `(...)`<br>get_ep_devices() -> list[OrtEpDevice] |
| `get_version_string()` | `function` · Signature: `(...)`<br>get_version_string() -> str |
| `has_collective_ops()` | `function` · Signature: `(...)`<br>has_collective_ops() -> bool |
| `import_capi_exception` | `variable` · Type: `NoneType` · Value: `None` |
| `package_name` | `variable` · Type: `str` · Value: `'onnxruntime'` |
| `preload_dlls()` | `function` · Signature: `(cuda: bool = True, cudnn: bool = True, msvc: bool = True, directory=None)`<br>Preload CUDA 12.x+ and optional cuDNN 9.x DLLs in Windows or Linux, and MSVC runtime DLLs in Windows. |
| `print_debug_info()` | `function` · Signature: `()`<br>Print information to help debugging. |
| `register_execution_provider_library()` | `function` · Signature: `(...)`<br>register_execution_provider_library(arg0: str, arg1: str) -> None |
| `set_default_logger_callback()` | `function` · Signature: `(...)`<br>set_default_logger_callback(callback: object, severity: typing.SupportsInt \| typing.SupportsIndex = 2) -> None |
| `set_default_logger_severity()` | `function` · Signature: `(...)`<br>set_default_logger_severity(arg0: typing.SupportsInt \| typing.SupportsIndex) -> None |
| `set_default_logger_verbosity()` | `function` · Signature: `(...)`<br>set_default_logger_verbosity(arg0: typing.SupportsInt \| typing.SupportsIndex) -> None |
| `set_global_thread_pool_sizes()` | `function` · Signature: `(...)`<br>set_global_thread_pool_sizes(intra_op_num_threads: typing.SupportsInt \| typing.SupportsIndex = 0, inter_op_num_threads: typing.SupportsInt \| typing.SupportsIndex = 0) -> None |
| `set_seed()` | `function` · Signature: `(...)`<br>set_seed(arg0: typing.SupportsInt \| typing.SupportsIndex) -> None |
| `unregister_execution_provider_library()` | `function` · Signature: `(...)`<br>unregister_execution_provider_library(arg0: str) -> None |
| `version` | `variable` · Type: `str` · Value: `'1.32.0'` |

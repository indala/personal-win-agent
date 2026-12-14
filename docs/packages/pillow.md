# `Pillow` (>=12.0.0)

> Python Imaging Library (`PIL`) for screenshot processing, icon/image manipulation, and format conversion.

## Package Metadata

| Property | Details |
| :--- | :--- |
| **Category** | Third-Party Runtime |
| **Version Constraint** | `>=12.0.0` |
| **Installed Version** | `13.0.0` |
| **Declared / Referenced In** | `requirements.txt`, `pyproject.toml` |
| **Repo Imports (4)** | `actions/file_processor.py`; `modules/clipboard.py`; `modules/screen.py`; `tests/test_screen_buffer.py` |

## Symbols Used Directly in `raphael`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `PIL.Image` | `symbol` · Used directly in `raphael`.<br>**Used in:** `actions/file_processor.py`, `modules/clipboard.py`, `modules/screen.py`, `tests/test_screen_buffer.py` |
| `PIL.Image.Image` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/screen.py` |
| `PIL.Image.LANCZOS` | `symbol` · Used directly in `raphael`.<br>**Used in:** `actions/file_processor.py` |
| `PIL.Image.Resampling` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/screen.py` |
| `PIL.Image.frombytes` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/screen.py` |
| `PIL.Image.new` | `symbol` · Used directly in `raphael`.<br>**Used in:** `tests/test_screen_buffer.py` |
| `PIL.Image.open` | `symbol` · Used directly in `raphael`.<br>**Used in:** `actions/file_processor.py`, `modules/clipboard.py`, `modules/screen.py`, `tests/test_screen_buffer.py` |
| `PIL.ImageGrab` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/screen.py` |
| `PIL.ImageGrab.grab` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/screen.py` |

## Public Functions, Classes & Variables

### `PIL.Image`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `ADAPTIVE` | `variable` · Type: `int` · Value: `1` |
| `AFFINE` | `variable` · Type: `int` · Value: `0` |
| `BICUBIC` | `variable` · Type: `int` · Value: `3` |
| `BILINEAR` | `variable` · Type: `int` · Value: `2` |
| `BOX` | `variable` · Type: `int` · Value: `4` |
| `DECODERS` | `variable` · Type: `dict` · Value: `{}` |
| `DEFAULT_STRATEGY` | `variable` · Type: `int` · Value: `0` |
| `DecoderInput` | `variable` · Type: `Union` · Value: `bytes \| bytearray \| memoryview \| PIL.Image.SupportsArrayInterface` |
| **`class DecompressionBombError`** | `class` · Init: `(...)` · Attrs: `add_note`, `args`, `with_traceback` · Methods: `add_note(self, note, /)`, `with_traceback(self, tb, /)`<br>Common base class for all non-exit exceptions. |
| **`class DecompressionBombWarning`** | `class` · Init: `(...)` · Attrs: `add_note`, `args`, `with_traceback` · Methods: `add_note(self, note, /)`, `with_traceback(self, tb, /)`<br>Base class for warnings about dubious runtime behavior. |
| **`class DeferredError`** | `class` · Init: `(ex: 'BaseException')` · Attrs: `new` · Methods: `new(ex: 'BaseException') -> 'Any'`<br>Public class. |
| **`class Dither`** | `class` · Init: `(*values)` · Attrs: `FLOYDSTEINBERG`, `NONE`, `ORDERED`, `RASTERIZE`, `as_integer_ratio`, `bit_count`, `bit_length`, `conjugate`, `denominator`, `from_bytes` · Methods: `as_integer_ratio(self, /)`, `bit_count(self, /)`, `bit_length(self, /)`, `conjugate(self, /)`, `from_bytes(bytes, byteorder='big', *, signed=False)`<br>Enum where members are also (and must be) ints |
| `ENCODERS` | `variable` · Type: `dict` · Value: `{}` |
| `EXTENSION` | `variable` · Type: `dict` · Value: `{}` |
| `EXTENT` | `variable` · Type: `int` · Value: `1` |
| **`class Exif`** | `class` · Init: `() -> 'None'` · Attrs: `bigtiff`, `clear`, `endian`, `get`, `get_ifd`, `hide_offsets`, `items`, `keys`, `load`, `load_from_fp` · Methods: `clear(self)`, `get(self, key, default=None)`, `get_ifd(self, tag: 'int') -> 'dict[int, Any]'`, `hide_offsets(self) -> 'None'`, `items(self)`, `keys(self)`<br>This class provides read and write access to EXIF image data:: |
| `FASTOCTREE` | `variable` · Type: `int` · Value: `2` |
| `FILTERED` | `variable` · Type: `int` · Value: `1` |
| `FIXED` | `variable` · Type: `int` · Value: `4` |
| `FLIP_LEFT_RIGHT` | `variable` · Type: `int` · Value: `0` |
| `FLIP_TOP_BOTTOM` | `variable` · Type: `int` · Value: `1` |
| `FLOYDSTEINBERG` | `variable` · Type: `int` · Value: `3` |
| `HAMMING` | `variable` · Type: `int` · Value: `5` |
| `HUFFMAN_ONLY` | `variable` · Type: `int` · Value: `2` |
| `ID` | `variable` · Type: `list` · Value: `[]` |
| **`class IO`** | `class` · Init: `()` · Attrs: `close`, `closed`, `fileno`, `flush`, `isatty`, `mode`, `name`, `read`, `readable`, `readline` · Methods: `close(self) -> None`, `fileno(self) -> int`, `flush(self) -> None`, `isatty(self) -> bool`, `read(self, n: int = -1) -> ~AnyStr`, `readable(self) -> bool`<br>Generic base class for TextIO and BinaryIO. |
| **`class Image`** | `class` · Init: `() -> 'None'` · Attrs: `alpha_composite`, `apply_transparency`, `close`, `convert`, `copy`, `crop`, `draft`, `effect_spread`, `entropy`, `filter` · Methods: `alpha_composite(self, im: 'Image', dest: 'Sequence[int]' = (0, 0), source: 'Sequence[int]' = (0, 0)) -> 'None'`, `apply_transparency(self) -> 'None'`, `close(self) -> 'None'`, `convert(self, mode: 'str \| None' = None, matrix: 'list[float] \| tuple[float, ...] \| None' = None, dither: 'Dither \| None' = None, palette: 'Palette' = <Palette.WEB: 0>, colors: 'int' = 256) -> 'Image'`, `copy(self) -> 'Image'`, `crop(self, box: 'tuple[float, float, float, float] \| None' = None) -> 'Image'`<br>This class represents an image object. To create :py:class:`~PIL.Image.Image` objects, use the appropriate factory functions. There's hardly ever any reason to call the Image constructor directly. |
| **`class ImagePointHandler`** | `class` · Init: `()` · Attrs: `point` · Methods: `point(self, im: 'Image') -> 'Image'`<br>Used as a mixin by point transforms (for use with :py:meth:`~PIL.Image.Image.point`) |
| **`class ImagePointTransform`** | `class` · Init: `(scale: 'float', offset: 'float') -> 'None'`<br>Used with :py:meth:`~PIL.Image.Image.point` for single band images with more than 8 bits, this represents an affine transformation, where the value is multiplied by ``scale`` and ``offset`` is added. |
| **`class ImageTransformHandler`** | `class` · Init: `()` · Attrs: `transform` · Methods: `transform(self, size: 'tuple[int, int]', image: 'Image', **options: 'Any') -> 'Image'`<br>Used as a mixin by geometry transforms (for use with :py:meth:`~PIL.Image.Image.transform`) |
| **`class IntEnum`** | `class` · Init: `(new_class_name, /, names, *, module=None, qualname=None, type=None, start=1, boundary=None)` · Attrs: `as_integer_ratio`, `bit_count`, `bit_length`, `conjugate`, `denominator`, `from_bytes`, `imag`, `is_integer`, `numerator`, `real` · Methods: `as_integer_ratio(self, /)`, `bit_count(self, /)`, `bit_length(self, /)`, `conjugate(self, /)`, `from_bytes(bytes, byteorder='big', *, signed=False)`, `is_integer(self, /)`<br>Enum where members are also (and must be) ints |
| `LANCZOS` | `variable` · Type: `int` · Value: `1` |
| `LIBIMAGEQUANT` | `variable` · Type: `int` · Value: `3` |
| `MAXCOVERAGE` | `variable` · Type: `int` · Value: `1` |
| `MAX_IMAGE_PIXELS` | `variable` · Type: `int` · Value: `89478485` |
| `MEDIANCUT` | `variable` · Type: `int` · Value: `0` |
| `MESH` | `variable` · Type: `int` · Value: `4` |
| `MIME` | `variable` · Type: `dict` · Value: `{}` |
| `MKS2013` | `variable` · Type: `int` · Value: `6` |
| `MKS2021` | `variable` · Type: `int` · Value: `7` |
| `MODES` | `variable` · Type: `list` · Value: `['1', 'CMYK', 'F', 'HSV', 'I', 'I;16', 'I;16B', 'I;16L', 'I;16N', 'L', 'LA', 'La', 'LAB...` |
| **`class MutableMapping`** | `class` · Init: `()` · Attrs: `clear`, `get`, `items`, `keys`, `pop`, `popitem`, `setdefault`, `update`, `values` · Methods: `clear(self)`, `get(self, key, default=None)`, `items(self)`, `keys(self)`, `pop(self, key, default=<object object at 0x0000020A20B101F0>)`, `popitem(self)`<br>A MutableMapping is a generic container for associating key/value pairs. |
| `NEAREST` | `variable` · Type: `int` · Value: `0` |
| `NONE` | `variable` · Type: `int` · Value: `0` |
| `OPEN` | `variable` · Type: `dict` · Value: `{}` |
| `ORDERED` | `variable` · Type: `int` · Value: `1` |
| `PERSPECTIVE` | `variable` · Type: `int` · Value: `2` |
| **`class Palette`** | `class` · Init: `(*values)` · Attrs: `ADAPTIVE`, `WEB`, `as_integer_ratio`, `bit_count`, `bit_length`, `conjugate`, `denominator`, `from_bytes`, `imag`, `is_integer` · Methods: `as_integer_ratio(self, /)`, `bit_count(self, /)`, `bit_length(self, /)`, `conjugate(self, /)`, `from_bytes(bytes, byteorder='big', *, signed=False)`, `is_integer(self, /)`<br>Enum where members are also (and must be) ints |
| **`class Protocol`** | `class` · Init: `()`<br>Base class for protocol classes. |
| `QUAD` | `variable` · Type: `int` · Value: `3` |
| **`class Quantize`** | `class` · Init: `(*values)` · Attrs: `FASTOCTREE`, `LIBIMAGEQUANT`, `MAXCOVERAGE`, `MEDIANCUT`, `as_integer_ratio`, `bit_count`, `bit_length`, `conjugate`, `denominator`, `from_bytes` · Methods: `as_integer_ratio(self, /)`, `bit_count(self, /)`, `bit_length(self, /)`, `conjugate(self, /)`, `from_bytes(bytes, byteorder='big', *, signed=False)`<br>Enum where members are also (and must be) ints |
| `RASTERIZE` | `variable` · Type: `int` · Value: `2` |
| `RLE` | `variable` · Type: `int` · Value: `3` |
| `ROTATE_180` | `variable` · Type: `int` · Value: `3` |
| `ROTATE_270` | `variable` · Type: `int` · Value: `4` |
| `ROTATE_90` | `variable` · Type: `int` · Value: `2` |
| **`class Resampling`** | `class` · Init: `(*values)` · Attrs: `BICUBIC`, `BILINEAR`, `BOX`, `HAMMING`, `LANCZOS`, `MKS2013`, `MKS2021`, `NEAREST`, `as_integer_ratio`, `bit_count` · Methods: `as_integer_ratio(self, /)`, `bit_count(self, /)`<br>Enum where members are also (and must be) ints |
| `SAVE` | `variable` · Type: `dict` · Value: `{}` |
| `SAVE_ALL` | `variable` · Type: `dict` · Value: `{}` |
| **`class SupportsArrayInterface`** | `class` · Init: `(*args, **kwargs)`<br>An object that has an ``__array_interface__`` dictionary. |
| **`class SupportsArrowArrayInterface`** | `class` · Init: `(*args, **kwargs)`<br>An object that has an ``__arrow_c_array__`` method corresponding to the arrow c data interface. |
| **`class SupportsGetData`** | `class` · Init: `(*args, **kwargs)` · Attrs: `getdata` · Methods: `getdata(self) -> 'tuple[Transform, Sequence[int]]'`<br>Base class for protocol classes. |
| `TRANSPOSE` | `variable` · Type: `int` · Value: `5` |
| `TRANSVERSE` | `variable` · Type: `int` · Value: `6` |
| `TYPE_CHECKING` | `variable` · Type: `bool` · Value: `False` |
| **`class Transform`** | `class` · Init: `(*values)` · Attrs: `AFFINE`, `EXTENT`, `MESH`, `PERSPECTIVE`, `QUAD`, `as_integer_ratio`, `bit_count`, `bit_length`, `conjugate`, `denominator` · Methods: `as_integer_ratio(self, /)`, `bit_count(self, /)`, `bit_length(self, /)`, `conjugate(self, /)`<br>Enum where members are also (and must be) ints |
| **`class Transpose`** | `class` · Init: `(*values)` · Attrs: `FLIP_LEFT_RIGHT`, `FLIP_TOP_BOTTOM`, `ROTATE_180`, `ROTATE_270`, `ROTATE_90`, `TRANSPOSE`, `TRANSVERSE`, `as_integer_ratio`, `bit_count`, `bit_length` · Methods: `as_integer_ratio(self, /)`, `bit_count(self, /)`, `bit_length(self, /)`<br>Enum where members are also (and must be) ints |
| **`class UnidentifiedImageError`** | `class` · Init: `(...)` · Attrs: `add_note`, `args`, `characters_written`, `errno`, `filename`, `filename2`, `strerror`, `winerror`, `with_traceback` · Methods: `add_note(self, note, /)`, `with_traceback(self, tb, /)`<br>Raised in :py:meth:`PIL.Image.open` if an image cannot be opened and identified. |
| `WARN_POSSIBLE_FORMATS` | `variable` · Type: `bool` · Value: `False` |
| `WEB` | `variable` · Type: `int` · Value: `0` |
| `alpha_composite()` | `function` · Signature: `(im1: 'Image', im2: 'Image') -> 'Image'`<br>Alpha composite im2 over im1. |
| `annotations` | `variable` · Type: `_Feature` · Value: `_Feature((3, 7, 0, 'beta', 1), None, 16777216)` |
| `blend()` | `function` · Signature: `(im1: 'Image', im2: 'Image', alpha: 'float') -> 'Image'`<br>Creates a new image by interpolating between two input images, using a constant alpha:: |
| `cast()` | `function` · Signature: `(typ, val)`<br>Cast a value to a type. |
| `composite()` | `function` · Signature: `(image1: 'Image', image2: 'Image', mask: 'Image') -> 'Image'`<br>Create composite image by blending images using a transparency mask. |
| `deprecate()` | `function` · Signature: `(deprecated: 'str', when: 'int \| None', replacement: 'str \| None' = None, *, action: 'str \| None' = None, plural: 'bool' = False, stacklevel: 'int' = 3) -> 'None'`<br>Deprecations helper. |
| `effect_mandelbrot()` | `function` · Signature: `(size: 'tuple[int, int]', extent: 'tuple[float, float, float, float]', quality: 'int') -> 'Image'`<br>Generate a Mandelbrot set covering the given extent. |
| `effect_noise()` | `function` · Signature: `(size: 'tuple[int, int]', sigma: 'float') -> 'Image'`<br>Generate Gaussian noise centered around 128. |
| **`class enum`** | `class` · Init: `(*values)` · Attrs: `FASTOCTREE`, `LIBIMAGEQUANT`, `MAXCOVERAGE`, `MEDIANCUT`, `as_integer_ratio`, `bit_count`, `bit_length`, `conjugate`, `denominator`, `from_bytes` · Methods: `as_integer_ratio(self, /)`, `bit_count(self, /)`, `bit_length(self, /)`, `conjugate(self, /)`, `from_bytes(bytes, byteorder='big', *, signed=False)`<br>Enum where members are also (and must be) ints |
| `eval()` | `function` · Signature: `(image: 'Image', *args: 'Callable[[int], float]') -> 'Image'`<br>Applies the function (which should take one argument) to each pixel in the given image. If the image has more than one band, the same function is applied to each band. Note that the function is evaluated once for each possible pixel valu... |
| `fromarray()` | `function` · Signature: `(obj: 'SupportsArrayInterface', mode: 'str \| None' = None) -> 'Image'`<br>Creates an image memory from an object exporting the array interface (using the buffer protocol):: |
| `fromarrow()` | `function` · Signature: `(obj: 'SupportsArrowArrayInterface', mode: 'str', size: 'tuple[int, int]') -> 'Image'`<br>Creates an image with zero-copy shared memory from an object exporting the arrow_c_array interface protocol:: |
| `frombuffer()` | `function` · Signature: `(mode: 'str', size: 'tuple[int, int]', data: 'bytes \| bytearray \| SupportsArrayInterface', decoder_name: 'str' = 'raw', *args: 'Any') -> 'Image'`<br>Creates an image memory referencing pixel data in a byte buffer. |
| `frombytes()` | `function` · Signature: `(mode: 'str', size: 'tuple[int, int]', data: 'DecoderInput', decoder_name: 'str' = 'raw', *args: 'Any') -> 'Image'`<br>Creates a copy of an image memory from pixel data in a buffer. |
| `fromqimage()` | `function` · Signature: `(im: 'ImageQt.QImage') -> 'ImageFile.ImageFile'`<br>Creates an image instance from a QImage image |
| `fromqpixmap()` | `function` · Signature: `(im: 'ImageQt.QPixmap') -> 'ImageFile.ImageFile'`<br>Creates an image instance from a QPixmap image |
| `getmodebandnames()` | `function` · Signature: `(mode: 'str') -> 'tuple[str, ...]'`<br>Gets a list of individual band names. Given a mode, this function returns a tuple containing the names of individual bands (use :py:method:`~PIL.Image.getmodetype` to get the mode used to store each individual band. |
| `getmodebands()` | `function` · Signature: `(mode: 'str') -> 'int'`<br>Gets the number of individual bands for this mode. |
| `getmodebase()` | `function` · Signature: `(mode: 'str') -> 'str'`<br>Gets the "base" mode for given mode. This function returns "L" for images that contain grayscale data, and "RGB" for images that contain color data. |
| `getmodetype()` | `function` · Signature: `(mode: 'str') -> 'str'`<br>Gets the storage type mode. Given a mode, this function returns a single-layer mode suitable for storing individual bands. |

### `PIL.ImageDraw`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `Draw()` | `function` · Signature: `(im: 'Image.Image', mode: 'str \| None' = None) -> 'ImageDraw'`<br>A simple 2D drawing interface for PIL images. |
| **`class ImageDraw`** | `class` · Init: `(im: 'Image.Image', mode: 'str \| None' = None) -> 'None'` · Attrs: `arc`, `bitmap`, `chord`, `circle`, `ellipse`, `font`, `getfont`, `line`, `multiline_text`, `multiline_textbbox` · Methods: `arc(self, xy: 'Coords', start: 'float', end: 'float', fill: '_Ink \| None' = None, width: 'int' = 1) -> 'None'`, `bitmap(self, xy: 'Sequence[int]', bitmap: 'Image.Image', fill: '_Ink \| None' = None) -> 'None'`, `chord(self, xy: 'Coords', start: 'float', end: 'float', fill: '_Ink \| None' = None, outline: '_Ink \| None' = None, width: 'int' = 1) -> 'None'`, `circle(self, xy: 'Sequence[float]', radius: 'float', fill: '_Ink \| None' = None, outline: '_Ink \| None' = None, width: 'int' = 1) -> 'None'`, `ellipse(self, xy: 'Coords', fill: '_Ink \| None' = None, outline: '_Ink \| None' = None, width: 'int' = 1) -> 'None'`, `getfont(self) -> 'ImageFont.BaseImageFont'`<br>Public class. |
| `Outline()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `TYPE_CHECKING` | `variable` · Type: `bool` · Value: `False` |
| `annotations` | `variable` · Type: `_Feature` · Value: `_Feature((3, 7, 0, 'beta', 1), None, 16777216)` |
| `cast()` | `function` · Signature: `(typ, val)`<br>Cast a value to a type. |
| `floodfill()` | `function` · Signature: `(image: 'Image.Image', xy: 'tuple[int, int]', value: 'float \| tuple[int, ...]', border: 'float \| tuple[int, ...] \| None' = None, thresh: 'float' = 0) -> 'None'`<br>.. warning:: This method is experimental. |
| `getdraw()` | `function` · Signature: `(im: 'Image.Image \| None' = None) -> 'tuple[ImageDraw2.Draw \| None, ModuleType]'`<br>:param im: The image to draw in. :returns: A (drawing context, drawing resource factory) tuple. |

### `PIL.ImageGrab`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `TYPE_CHECKING` | `variable` · Type: `bool` · Value: `False` |
| `annotations` | `variable` · Type: `_Feature` · Value: `_Feature((3, 7, 0, 'beta', 1), None, 16777216)` |
| `grab()` | `function` · Signature: `(bbox: 'tuple[int, int, int, int] \| None' = None, include_layered_windows: 'bool' = False, all_screens: 'bool' = False, xdisplay: 'str \| None' = None, window: 'int \| ImageWin.HWND \| None' = None, *, scale_down: 'b...`<br>Public function/callable. |
| `grabclipboard()` | `function` · Signature: `() -> 'Image.Image \| list[str] \| None'`<br>Public function/callable. |

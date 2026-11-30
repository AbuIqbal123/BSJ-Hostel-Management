"""Shared hall upload sniff and multipart size cap.

The server stores the bytes it was given. It does not convert them.
The type comes from the file header, not from the client's Content-Type.
Callers pass the field name and the sentences their screen shows.
"""

from __future__ import annotations

from typing import Any

from python_multipart.exceptions import FormParserError
from python_multipart.multipart import MultipartParser, parse_options_header
from starlette.requests import Request
from starlette.responses import Response

from app.shared.errors import ApiError

MAX_UPLOAD_BYTES = 2 * 1024 * 1024
# The request is the file plus one multipart wrapper. The file itself stays at 2 MiB.
MULTIPART_ALLOWANCE = 8 * 1024

_JPEG = b"\xff\xd8\xff"
_PNG = b"\x89PNG\r\n\x1a\n"
_PDF = b"%PDF-"

ALLOWED_UPLOAD_TYPES = (
    (_JPEG, "image/jpeg", "jpg"),
    (_PNG, "image/png", "png"),
    (_PDF, "application/pdf", "pdf"),
)


_TEXT_CAP = 1024


class _FileCapture:
    """One named file part, stopped once it passes the size limit.

    Text parts are kept too, up to `_TEXT_CAP` bytes each, so a caller can
    read a label beside the file. The file is still the only part that can
    grow to the upload cap.
    """

    def __init__(self, field_name: str) -> None:
        self._name = field_name.encode()
        self.filename: str | None = None
        self.chunks: list[bytes] = []
        self.texts: dict[str, str] = {}
        self.size = 0
        self.too_big = False
        self.saw_file = False
        self._field = bytearray()
        self._value = bytearray()
        self._capturing = False
        self._text_name: str | None = None
        self._text = bytearray()
        self._text_capturing = False

    def on_part_begin(self) -> None:
        self._capturing = False
        self._text_capturing = False
        self._text_name = None
        self._text.clear()
        self._field.clear()
        self._value.clear()

    def on_header_field(self, data: bytes, start: int, end: int) -> None:
        self._field.extend(data[start:end])

    def on_header_value(self, data: bytes, start: int, end: int) -> None:
        self._value.extend(data[start:end])

    def on_header_end(self) -> None:
        if bytes(self._field).lower() == b"content-disposition":
            _, options = parse_options_header(bytes(self._value))
            name = options.get(b"name")
            if name == self._name and b"filename" in options:
                self.saw_file = True
                self._capturing = True
                self.filename = options[b"filename"].decode("utf-8", "replace")
            elif name is not None and b"filename" not in options:
                self._text_name = name.decode("utf-8", "replace")
                self._text_capturing = True
        self._field.clear()
        self._value.clear()

    def on_headers_finished(self) -> None:
        return None

    def on_part_data(self, data: bytes, start: int, end: int) -> None:
        piece = bytes(data[start:end])
        if self._capturing and not self.too_big:
            self.size += len(piece)
            if self.size > MAX_UPLOAD_BYTES:
                self.too_big = True
                self.chunks.clear()
            else:
                self.chunks.append(piece)
        if self._text_capturing and len(self._text) < _TEXT_CAP:
            room = _TEXT_CAP - len(self._text)
            self._text.extend(piece[:room])

    def on_part_end(self) -> None:
        if self._text_name is not None:
            self.texts[self._text_name] = bytes(self._text).decode("utf-8", "replace")
        self._capturing = False
        self._text_capturing = False
        self._text_name = None
        self._text.clear()

    def on_end(self) -> None:
        return None

    def callbacks(self) -> dict[str, Any]:
        return {
            "on_part_begin": self.on_part_begin,
            "on_part_data": self.on_part_data,
            "on_part_end": self.on_part_end,
            "on_header_field": self.on_header_field,
            "on_header_value": self.on_header_value,
            "on_header_end": self.on_header_end,
            "on_headers_finished": self.on_headers_finished,
            "on_end": self.on_end,
        }


def _declared_length(request: Request) -> int | None:
    raw = request.headers.get("content-length")
    if raw is None:
        return None
    try:
        return int(raw)
    except ValueError:
        return None


async def read_limited_multipart(
    request: Request,
    *,
    field_name: str,
    empty: str,
    too_large: str,
) -> tuple[bytes, str | None, dict[str, str]]:
    """File bytes, filename, and text parts. 413 as soon as the body passes the limit."""

    def oversized() -> ApiError:
        return ApiError(413, "payload_too_large", too_large, field=field_name)

    def missing() -> ApiError:
        return ApiError(422, "validation_error", empty, field=field_name)

    declared = _declared_length(request)
    if declared is not None and declared > MAX_UPLOAD_BYTES + MULTIPART_ALLOWANCE:
        raise oversized()
    _, params = parse_options_header(request.headers.get("content-type"))
    boundary = params.get(b"boundary")
    if boundary is None:
        raise missing()
    capture = _FileCapture(field_name)
    parser = MultipartParser(boundary, capture.callbacks())
    cap = MAX_UPLOAD_BYTES + MULTIPART_ALLOWANCE
    received = 0
    try:
        async for chunk in request.stream():
            received += len(chunk)
            if received > cap or capture.too_big:
                raise oversized()
            parser.write(chunk)
            if capture.too_big:
                raise oversized()
        parser.finalize()
    except FormParserError as exc:
        raise missing() from exc
    if capture.too_big:
        raise oversized()
    if not capture.saw_file:
        raise missing()
    return b"".join(capture.chunks), capture.filename, dict(capture.texts)


async def read_limited_multipart_file(
    request: Request,
    *,
    field_name: str,
    empty: str,
    too_large: str,
) -> tuple[bytes, str | None]:
    """File bytes and filename. 413 as soon as the body passes the limit."""
    content, filename, _texts = await read_limited_multipart(
        request,
        field_name=field_name,
        empty=empty,
        too_large=too_large,
    )
    return content, filename


def sniff_content_type(
    content: bytes,
    *,
    field: str,
    empty: str,
    truncated: str,
    unsupported: str,
    too_large: str,
) -> str:
    """Return the stored type, or raise 413, 415, or 422 on `field`."""
    if len(content) > MAX_UPLOAD_BYTES:
        raise ApiError(413, "payload_too_large", too_large, field=field)
    if not content:
        raise ApiError(422, "validation_error", empty, field=field)
    for magic, content_type, _ext in ALLOWED_UPLOAD_TYPES:
        if content.startswith(magic):
            return content_type
    for magic, _content_type, _ext in ALLOWED_UPLOAD_TYPES:
        if magic.startswith(content):
            raise ApiError(422, "validation_error", truncated, field=field)
    raise ApiError(415, "unsupported_media_type", unsupported, field=field)


def display_filename(filename: str | None, *, fallback: str = "upload") -> str:
    """A name for the screen. Path characters are removed. At most 255 characters."""
    raw = (filename or "").replace("\\", "/").split("/")[-1]
    raw = raw.replace("\x00", "").strip()
    if not raw:
        raw = fallback
    return raw[:255]


def extension_for(content_type: str) -> str:
    for _magic, stored, ext in ALLOWED_UPLOAD_TYPES:
        if stored == content_type:
            return ext
    return "bin"


def stored_bytes(content: bytes | bytearray | memoryview) -> bytes:
    """A stored blob as bytes. Turso and SQLite may hand back a memoryview."""
    if isinstance(content, memoryview):
        return content.tobytes()
    return bytes(content)


def attachment_response(content: bytes, content_type: str, filename: str) -> Response:
    """A stored upload as a private download that no cache keeps."""
    return Response(
        content=content,
        media_type=content_type,
        headers={
            "Cache-Control": "private, no-store",
            "Content-Disposition": f'attachment; filename="{filename}"',
        },
    )

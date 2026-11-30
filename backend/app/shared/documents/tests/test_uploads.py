"""Shared upload sniff and multipart size cap. No guest stay is stored."""

from __future__ import annotations

import anyio
import pytest
from starlette.requests import Request

from app.shared.documents import (
    MAX_UPLOAD_BYTES,
    MULTIPART_ALLOWANCE,
    attachment_response,
    display_filename,
    extension_for,
    read_limited_multipart,
    read_limited_multipart_file,
    sniff_content_type,
    stored_bytes,
)
from app.shared.errors import ApiError

_FIELD = "document"
_EMPTY = "File is empty."
_TRUNCATED = "File is incomplete."
_UNSUPPORTED = "File must be a JPEG, PNG, or PDF."
_TOO_LARGE = "File must be at most 2 MiB."


def _sniff(content: bytes) -> str:
    return sniff_content_type(
        content,
        field=_FIELD,
        empty=_EMPTY,
        truncated=_TRUNCATED,
        unsupported=_UNSUPPORTED,
        too_large=_TOO_LARGE,
    )


def _refused(content: bytes) -> ApiError:
    with pytest.raises(ApiError) as caught:
        _sniff(content)
    return caught.value


def test_sniff_accepts_jpeg_png_and_pdf() -> None:
    assert _sniff(b"\xff\xd8\xff\xe0rest") == "image/jpeg"
    assert _sniff(b"\x89PNG\r\n\x1a\nrest") == "image/png"
    assert _sniff(b"%PDF-1.4\n") == "application/pdf"
    assert extension_for("image/jpeg") == "jpg"
    assert extension_for("image/png") == "png"
    assert extension_for("application/pdf") == "pdf"
    exact = b"\xff\xd8\xff" + b"x" * (MAX_UPLOAD_BYTES - 3)
    assert len(exact) == MAX_UPLOAD_BYTES
    assert _sniff(exact) == "image/jpeg"


def test_sniff_refuses_empty_truncated_unsupported_and_oversize() -> None:
    empty = _refused(b"")
    assert empty.status_code == 422
    assert empty.code == "validation_error"
    assert empty.message == _EMPTY
    assert empty.field == _FIELD

    truncated = _refused(b"\xff\xd8")
    assert truncated.status_code == 422
    assert truncated.code == "validation_error"
    assert truncated.message == _TRUNCATED
    assert truncated.field == _FIELD
    assert _refused(b"\x89PNG").message == _TRUNCATED
    assert _refused(b"%PDF").message == _TRUNCATED

    unsupported = _refused(b"GIF89a")
    assert unsupported.status_code == 415
    assert unsupported.code == "unsupported_media_type"
    assert unsupported.message == _UNSUPPORTED
    assert unsupported.field == _FIELD

    over = _refused(b"\xff\xd8\xff" + b"x" * MAX_UPLOAD_BYTES)
    assert over.status_code == 413
    assert over.code == "payload_too_large"
    assert over.message == _TOO_LARGE
    assert over.field == _FIELD


def test_display_filename_strips_a_path() -> None:
    assert display_filename("../../receipt.png") == "receipt.png"
    assert display_filename("C:\\receipts\\desk.pdf") == "desk.pdf"
    assert display_filename("a\x00b.jpg") == "ab.jpg"
    assert display_filename(None) == "upload"
    assert display_filename("   ") == "upload"
    assert display_filename("", fallback="evidence") == "evidence"
    assert len(display_filename("n" * 300)) == 255
    assert display_filename("n" * 300).startswith("n")


def _scope(headers: list[tuple[bytes, bytes]]) -> dict:
    return {
        "type": "http",
        "asgi": {"version": "3.0", "spec_version": "2.3"},
        "http_version": "1.1",
        "method": "POST",
        "scheme": "http",
        "path": "/upload",
        "raw_path": b"/upload",
        "query_string": b"",
        "headers": headers,
        "client": ("127.0.0.1", 12345),
        "server": ("testserver", 80),
    }


def _request(
    body: bytes,
    headers: list[tuple[bytes, bytes]],
    *,
    reads: dict[str, int] | None = None,
) -> Request:
    sent = {"done": False}

    async def receive() -> dict:
        if reads is not None:
            reads["n"] = reads.get("n", 0) + 1
        if sent["done"]:
            return {"type": "http.request", "body": b"", "more_body": False}
        sent["done"] = True
        return {"type": "http.request", "body": body, "more_body": False}

    return Request(_scope(headers), receive)


def _part(field_name: str, filename: str, payload: bytes) -> bytes:
    header = (
        f'--bound\r\nContent-Disposition: form-data; name="{field_name}"; filename="{filename}"\r\n'
        "Content-Type: application/octet-stream\r\n\r\n"
    ).encode()
    return header + payload + b"\r\n--bound--\r\n"


def _read(request: Request) -> tuple[bytes, str | None]:
    async def call() -> tuple[bytes, str | None]:
        return await read_limited_multipart_file(
            request,
            field_name=_FIELD,
            empty=_EMPTY,
            too_large=_TOO_LARGE,
        )

    return anyio.run(call)


def _read_error(request: Request) -> ApiError:
    with pytest.raises(ApiError) as caught:
        _read(request)
    return caught.value


def test_multipart_reads_the_named_file_and_ignores_another_field() -> None:
    jpeg = b"\xff\xd8\xff\xe0tiny"
    other = (
        b"--bound\r\n"
        b'Content-Disposition: form-data; name="evidence"; filename="other.jpg"\r\n'
        b"Content-Type: image/jpeg\r\n\r\n"
        + jpeg
        + b"\r\n"
    )
    body = other + _part("document", "rooms/id.jpg", jpeg)
    content, filename = _read(
        _request(body, [(b"content-type", b"multipart/form-data; boundary=bound")])
    )
    assert content == jpeg
    assert filename == "rooms/id.jpg"

    exact = b"\xff\xd8\xff" + b"x" * (MAX_UPLOAD_BYTES - 3)
    kept, name = _read(
        _request(
            _part("document", "full.jpg", exact),
            [(b"content-type", b"multipart/form-data; boundary=bound")],
        )
    )
    assert kept == exact
    assert name == "full.jpg"
    assert MULTIPART_ALLOWANCE == 8 * 1024


def test_multipart_keeps_text_parts_beside_the_file() -> None:
    jpeg = b"\xff\xd8\xff\xe0tiny"
    body = (
        b"--bound\r\n"
        b'Content-Disposition: form-data; name="kind"\r\n\r\n'
        b"aadhaar\r\n"
        b"--bound\r\n"
        b'Content-Disposition: form-data; name="note"\r\n\r\n'
        b"Front\r\n"
        + _part("document", "id.jpg", jpeg)
    )

    async def call():
        return await read_limited_multipart(
            _request(body, [(b"content-type", b"multipart/form-data; boundary=bound")]),
            field_name=_FIELD,
            empty=_EMPTY,
            too_large=_TOO_LARGE,
        )

    content, filename, texts = anyio.run(call)
    assert content == jpeg
    assert filename == "id.jpg"
    assert texts == {"kind": "aadhaar", "note": "Front"}


def test_multipart_refuses_a_missing_file_and_an_overstated_length() -> None:
    note = (
        b"--bound\r\n"
        b'Content-Disposition: form-data; name="note"\r\n\r\n'
        b"hello\r\n"
        b"--bound--\r\n"
    )
    missing = _read_error(
        _request(note, [(b"content-type", b"multipart/form-data; boundary=bound")])
    )
    assert missing.status_code == 422
    assert missing.code == "validation_error"
    assert missing.message == _EMPTY
    assert missing.field == _FIELD

    plain = _read_error(_request(b"nope", [(b"content-type", b"text/plain")]))
    assert plain.status_code == 422
    assert plain.message == _EMPTY
    assert plain.field == _FIELD

    reads = {"n": 0}
    declared = _read_error(
        _request(
            b"should-not-be-read",
            [
                (b"content-type", b"multipart/form-data; boundary=bound"),
                (b"content-length", str(MAX_UPLOAD_BYTES + MULTIPART_ALLOWANCE + 1).encode()),
            ],
            reads=reads,
        )
    )
    assert declared.status_code == 413
    assert declared.code == "payload_too_large"
    assert declared.message == _TOO_LARGE
    assert declared.field == _FIELD
    assert reads["n"] == 0

    at_allowance, allowance_name = _read(
        _request(
            _part("document", "id.jpg", b"\xff\xd8\xffok"),
            [
                (b"content-type", b"multipart/form-data; boundary=bound"),
                (b"content-length", str(MAX_UPLOAD_BYTES + MULTIPART_ALLOWANCE).encode()),
            ],
        )
    )
    assert at_allowance == b"\xff\xd8\xffok"
    assert allowance_name == "id.jpg"


def test_chunked_multipart_stops_once_the_file_passes_the_cap() -> None:
    head = (
        b"--bound\r\n"
        b'Content-Disposition: form-data; name="document"; filename="big.jpg"\r\n'
        b"Content-Type: image/jpeg\r\n\r\n"
    )
    chunk_size = 256 * 1024
    payload = head + (b"\xff\xd8\xff" + (b"x" * (MAX_UPLOAD_BYTES + chunk_size))) + b"\r\n--bound--\r\n"
    pieces = [payload[index : index + chunk_size] for index in range(0, len(payload), chunk_size)]
    assert len(pieces) > 3
    cursor = {"i": 0}

    async def receive() -> dict:
        index = cursor["i"]
        cursor["i"] += 1
        if index >= len(pieces):
            return {"type": "http.request", "body": b"", "more_body": False}
        return {
            "type": "http.request",
            "body": pieces[index],
            "more_body": index + 1 < len(pieces),
        }

    request = Request(
        _scope([(b"content-type", b"multipart/form-data; boundary=bound")]),
        receive,
    )
    refused = _read_error(request)
    assert refused.status_code == 413
    assert refused.code == "payload_too_large"
    assert refused.message == _TOO_LARGE
    assert refused.field == _FIELD
    assert cursor["i"] < len(pieces)


def test_stored_bytes_and_attachment_response() -> None:
    assert stored_bytes(memoryview(b"%PDF-1")) == b"%PDF-1"
    assert stored_bytes(b"\xff\xd8\xff") == b"\xff\xd8\xff"
    response = attachment_response(b"%PDF-1", "application/pdf", "identity-document-u1.pdf")
    assert response.body == b"%PDF-1"
    assert response.media_type == "application/pdf"
    assert response.headers["cache-control"] == "private, no-store"
    assert (
        response.headers["content-disposition"]
        == 'attachment; filename="identity-document-u1.pdf"'
    )

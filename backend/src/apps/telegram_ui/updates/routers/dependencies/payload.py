from fastapi import HTTPException, Request


async def read_update_body(request: Request) -> bytes:
    """Read at most 256 KiB from a Telegram delivery after authentication."""
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > 256 * 1024:
            raise HTTPException(413, "Update exceeds 256 KiB")
        body.extend(chunk)
    return bytes(body)

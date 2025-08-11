import pytest
import asyncio
import json
from tests.test_handler import FakeWebSocket, connected_clients, handler

@pytest.mark.asyncio
async def test_handling_json_messages():
    ws1 = FakeWebSocket()
    ws2 = FakeWebSocket()

    connected_clients.add(ws1)
    connected_clients.add(ws2)

    async def run_handler(ws):
        try:
            await handler(ws, "/")
        except asyncio.CancelledError:
            pass

    tasks = [asyncio.create_task(run_handler(ws)) for ws in (ws1, ws2)]

    msg = json.dumps({"user": "ws1", "text": "hello"})
    ws1.put_message(msg)
    await asyncio.sleep(0.1)

    await ws1.close()
    await ws2.close()
    await asyncio.gather(*tasks)

    msgs_ws2 = []
    while not ws2.outgoing.empty():
        msgs_ws2.append(await ws2.outgoing.get())

    assert msg in msgs_ws2

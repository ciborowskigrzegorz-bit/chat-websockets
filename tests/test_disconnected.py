import pytest
import asyncio
from tests.test_handler import FakeWebSocket, connected_clients, handler

@pytest.mark.asyncio
async def test_disconnect_client_handling():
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

    # Wysyłamy wiadomość z ws1
    ws1.put_message("hello from ws1")
    await asyncio.sleep(0.1)

    # Zamykamy ws2 i usuwamy go
    await ws2.close()
    await asyncio.sleep(0.1)

    # Wysyłamy kolejną wiadomość z ws1
    ws1.put_message("another message from ws1")
    await asyncio.sleep(0.1)

    # Zamykamy ws1
    await ws1.close()
    await asyncio.gather(*tasks)

    # Sprawdzamy, że ws1 nie otrzymuje własnych wiadomości
    msgs_ws1 = []
    while not ws1.outgoing.empty():
        msgs_ws1.append(await ws1.outgoing.get())

    assert "hello from ws1" not in msgs_ws1

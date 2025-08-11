import pytest
import asyncio
from tests.test_handler import FakeWebSocket, connected_clients, handler

class FaultyWebSocket(FakeWebSocket):
    async def send(self, message):
        raise RuntimeError("Simulated send error")

@pytest.mark.asyncio
async def test_error_handling_in_send():
    ws1 = FaultyWebSocket()
    ws2 = FakeWebSocket()

    connected_clients.add(ws1)
    connected_clients.add(ws2)

    async def run_handler(ws):
        try:
            await handler(ws, "/")
        except Exception:
            pass  # ignorujemy błędy dla testu

    task1 = asyncio.create_task(run_handler(ws1))
    task2 = asyncio.create_task(run_handler(ws2))

    ws1.put_message("msg from faulty ws1")
    await asyncio.sleep(0.1)

    await ws1.close()
    await ws2.close()
    await asyncio.gather(task1, task2)

    msgs_ws2 = []
    while not ws2.outgoing.empty():
        msgs_ws2.append(await ws2.outgoing.get())

    assert "msg from faulty ws1" in msgs_ws2

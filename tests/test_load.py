import pytest
import asyncio
from tests.test_handler import FakeWebSocket, connected_clients, handler

@pytest.mark.asyncio
async def test_load_many_clients_and_messages():
    clients = [FakeWebSocket() for _ in range(10)]
    for ws in clients:
        connected_clients.add(ws)

    async def run_handler(ws):
        try:
            await handler(ws, "/")
        except asyncio.CancelledError:
            pass

    tasks = [asyncio.create_task(run_handler(ws)) for ws in clients]

    for i, ws in enumerate(clients):
        for j in range(5):
            ws.put_message(f"msg {j} from client {i}")
    await asyncio.sleep(0.5)

    for ws in clients:
        await ws.close()

    await asyncio.gather(*tasks)

    for i, ws in enumerate(clients):
        msgs = []
        while not ws.outgoing.empty():
            msgs.append(await ws.outgoing.get())
        for k in range(len(clients)):
            if k == i:
                continue
            for j in range(5):
                assert f"msg {j} from client {k}" in msgs

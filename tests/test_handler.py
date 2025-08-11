import asyncio
import pytest

# Zakładam, że masz gdzieś w importach:
from myapp.server import handler, connected_clients

class FakeWebSocket:
    def __init__(self):
        self.incoming = asyncio.Queue()
        self.outgoing = asyncio.Queue()
        self.closed = False

    def put_message(self, msg):
        self.incoming.put_nowait(msg)

    def __aiter__(self):
        return self

    async def __anext__(self):
        if self.closed:
            raise StopAsyncIteration
        msg = await self.incoming.get()
        if msg is None:  # sygnał do zakończenia iteracji
            self.closed = True
            raise StopAsyncIteration
        return msg

    async def send(self, message):
        await self.outgoing.put(message)

    async def close(self):
        self.closed = True
        await self.incoming.put(None)


@pytest.mark.asyncio
async def test_handler_broadcast_multiple_messages_and_disconnect():
    ws1 = FakeWebSocket()
    ws2 = FakeWebSocket()
    ws3 = FakeWebSocket()

    connected_clients.add(ws1)
    connected_clients.add(ws2)
    connected_clients.add(ws3)

    async def run_handler(ws):
        try:
            await handler(ws, "/")
        except asyncio.CancelledError:
            pass

    tasks = [asyncio.create_task(run_handler(ws)) for ws in (ws1, ws2, ws3)]

    # Wysyłamy wiadomości do każdego klienta
    ws1.put_message("msg1 from ws1")
    ws2.put_message("msg2 from ws2")
    ws3.put_message("msg3 from ws3")

    # Pozwól handlerom przetworzyć wiadomości
    await asyncio.sleep(0.1)

    # Zamykamy "górę" każdemu klientowi, aby przerwać async for w handlerze
    await ws1.close()
    await ws2.close()
    await ws3.close()

    # Czekamy na zakończenie handlerów
    await asyncio.gather(*tasks)

    # Odczytujemy wiadomości, które każdy klient otrzymał
    msg_ws1 = []
    while not ws1.outgoing.empty():
        msg_ws1.append(await ws1.outgoing.get())

    msg_ws2 = []
    while not ws2.outgoing.empty():
        msg_ws2.append(await ws2.outgoing.get())

    msg_ws3 = []
    while not ws3.outgoing.empty():
        msg_ws3.append(await ws3.outgoing.get())

    # Sprawdzamy czy klient 1 otrzymał wiadomości od klientów 2 i 3
    assert "msg2 from ws2" in msg_ws1
    assert "msg3 from ws3" in msg_ws1

    # Sprawdzamy czy klient 2 otrzymał wiadomości od klientów 1 i 3
    assert "msg1 from ws1" in msg_ws2
    assert "msg3 from ws3" in msg_ws2

    # Sprawdzamy czy klient 3 otrzymał wiadomości od klientów 1 i 2
    assert "msg1 from ws1" in msg_ws3
    assert "msg2 from ws2" in msg_ws3

    # Usuwamy klientów ze zbioru po teście
    #connected_clients.remove(ws1)
    #connected_clients.remove(ws2)
    #connected_clients.remove(ws3)

import asyncio
import websockets
import sys
import threading
from concurrent.futures import ThreadPoolExecutor

async def chat():
    # Update to match your server port
    uri = "ws://localhost:8765"  # Changed from 6789 to 8765
    
    try:
        async with websockets.connect(uri) as websocket:
            username = input("Podaj swoją nazwę użytkownika: ").strip()
            room = input("Podaj nazwę pokoju: ").strip()

            # Send join message
            join_message = f"{username}:{room}"
            await websocket.send(join_message)
            
            # Wait for join confirmation
            try:
                confirmation = await asyncio.wait_for(websocket.recv(), timeout=5.0)
                print(f"Server response: {confirmation}")
            except asyncio.TimeoutError:
                print("No response from server, but continuing...")

            # Flag to control the input loop
            running = True
            
            def input_thread():
                """Thread for handling user input"""
                nonlocal running
                while running:
                    try:
                        msg = input()
                        if msg == "/quit":
                            running = False
                            print("Opuszczasz czat...")
                            break
                        # Send message in a thread-safe way
                        asyncio.run_coroutine_threadsafe(
                            websocket.send(msg), 
                            asyncio.get_event_loop()
                        )
                    except (EOFError, KeyboardInterrupt):
                        running = False
                        break
                    except Exception as e:
                        print(f"Error in input: {e}")

            async def recv_msgs():
                """Handle receiving messages"""
                try:
                    async for message in websocket:
                        print(f"📨 {message}")
                except websockets.exceptions.ConnectionClosed:
                    print("Połączenie zostało zamknięte.")
                    nonlocal running
                    running = False

            # Start input thread
            executor = ThreadPoolExecutor(max_workers=1)
            input_future = executor.submit(input_thread)
            
            # Start receiving messages
            try:
                await recv_msgs()
            except KeyboardInterrupt:
                running = False
                print("\nWychodzę z czatu...")
            
            # Wait for input thread to finish
            running = False
            executor.shutdown(wait=True)

    except websockets.exceptions.ConnectionRefused:
        print(f"Nie można połączyć się z serwerem {uri}")
        print("Upewnij się, że serwer jest uruchomiony.")
    except Exception as e:
        print(f"Błąd połączenia: {e}")

if __name__ == "__main__":
    try:
        asyncio.run(chat())
    except KeyboardInterrupt:
        print("\nProgram zakończony.")
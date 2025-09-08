# -------------------------
# Web Socket
# -------------------------
import asyncio
import websockets
from main import scrape_multiple_pages

async def WShandler(websocket, path):
    print('Client Connected')
    try:
        # Keep the connection alive and listen for messages
        async for message in websocket:
            # command = message.split(":")[0]
            # id = message.split(":")[1]
            command, id = message.split(":", 1)
            print(command, id)

            if command == "scrape":
                print("Started scraping")
                # Start scraping
                try:
                    data = await asyncio.to_thread(scrape_multiple_pages)
                except Exception as e:
                    print(f"❌ Scraper error: {e}")
                    await websocket.send(f"scrape-error:{id}")
                    continue

                # After scrape finishes, notify client
                await websocket.send(f"scrape-finished:{id}")

                # 🔑 DO NOT break — keep connection alive
    except websockets.exceptions.ConnectionClosed:
        print("Client disconnected")

# Start the server
async def startWS():
    async with websockets.serve(WShandler, "localhost", 8080):
        print("WebSocket server started on ws://localhost:8080")
        await asyncio.Future()  # keep the server running forever

if __name__ == "__main__":
    asyncio.run(startWS())
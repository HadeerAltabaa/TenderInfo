import asyncio
import websockets
import uuid
import aiohttp  # async HTTP client

tenders = []

async def fetch_tenders():
    """Fetch tenders from the API endpoint."""
    url = "http://localhost:8000/tenders"
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as response:
            if response.status == 200:
                data = await response.json()
                return data
            else:
                print(f"⚠️ Failed to fetch tenders: {response.status}")
                return []

async def test_client():
    uri = "ws://localhost:8080"
    connection_id = str(uuid.uuid4())
    print(f"Connection ID: {connection_id}")

    async with websockets.connect(uri) as websocket:
        # Send a message to the server
        message = f"scrape:{connection_id}"
        await websocket.send(message)
        print(f"Sent: {message}")

        # Keep the connection open and listen for messages
        while True:
            try:
                response = await websocket.recv()
                command = response.split(":")[0]

                if command == "scrape-finished":
                    print("✅ Scrape finished, fetching tenders...")

                    # Fetch tenders from API
                    global tenders
                    tenders = await fetch_tenders()
                    print(f"📌 Retrieved {len(tenders)} tenders")
                    

            except websockets.exceptions.ConnectionClosed:
                print("❌ Connection closed by server")
                break

if __name__ == "__main__":
    asyncio.run(test_client())
    print("\nFinal tenders list:")
    print(tenders)
# Tender Scraper

A Python-based tender scraping system that collects Saudi Arabian tender information from TendersInfo, stores the results in JSON, exposes the data through a FastAPI REST API, and uses WebSockets to trigger scraping and notify clients when the process is complete.

## Project Overview

The project consists of three main components:

* **`main.py`** — Handles web scraping, data cleaning, JSON storage, PostgreSQL integration, and FastAPI endpoints.
* **`wsServer.py`** — Runs a WebSocket server that receives scraping requests and executes the scraper.
* **`wsClient.py`** — Connects to the WebSocket server, requests a scraping operation, waits for completion, and retrieves the updated tender data through the API.

## Features

* Scrapes Saudi Arabian tender information from TendersInfo.
* Uses Selenium with Microsoft Edge WebDriver for browser automation.
* Extracts:

  * Location
  * Sector
  * Posting date
  * Tender description
  * Organization name
  * Tender link
  * Deadline
* Removes duplicate tenders using their links.
* Saves scraped data to `tender_data.json`.
* Sorts tenders by posting date.
* Provides a REST API using FastAPI.
* Provides WebSocket communication between the client and server.
* Supports PostgreSQL database insertion using SQLAlchemy.
* Uses asynchronous communication with `asyncio`, `aiohttp`, and `websockets`.

## Technologies Used

* **Python**
* **Selenium** — Web scraping and browser automation
* **Microsoft Edge WebDriver** — Browser automation
* **FastAPI** — REST API
* **WebSockets** — Real-time client/server communication
* **aiohttp** — Asynchronous HTTP requests
* **asyncio** — Asynchronous task management
* **Pandas** — Data processing
* **SQLAlchemy** — Database connectivity
* **PostgreSQL** — Database storage
* **JSON** — Local data storage

## Project Structure

```text
Tender-Scraper/
│
├── main.py
├── wsServer.py
├── wsClient.py
├── tender_data.json
└── README.md
```

## How It Works

The system follows this workflow:

```text
                    ┌──────────────────────┐
                    │   wsClient.py        │
                    │                      │
                    │ Sends scrape request │
                    └──────────┬───────────┘
                               │
                         WebSocket :8080
                               │
                               ▼
                    ┌──────────────────────┐
                    │   wsServer.py        │
                    │                      │
                    │ Receives request     │
                    │ Starts scraper       │
                    └──────────┬───────────┘
                               │
                               ▼
                    ┌──────────────────────┐
                    │      main.py         │
                    │                      │
                    │ Selenium scraper     │
                    │ Data cleaning        │
                    │ Duplicate checking   │
                    └──────────┬───────────┘
                               │
                               ▼
                    ┌──────────────────────┐
                    │ tender_data.json     │
                    └──────────┬───────────┘
                               │
                               │ GET /tenders
                               ▼
                    ┌──────────────────────┐
                    │   FastAPI :8000      │
                    └──────────┬───────────┘
                               │
                               ▼
                    ┌──────────────────────┐
                    │   wsClient.py        │
                    │                      │
                    │ Retrieves tenders    │
                    └──────────────────────┘
```

## Installation

### 1. Clone the Repository

```bash
git clone <repository-url>
cd Tender-Scraper
```

### 2. Create a Virtual Environment

Windows:

```powershell
python -m venv venv
```

Activate it:

```powershell
venv\Scripts\activate
```

Linux/macOS:

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

Install the required packages:

```bash
pip install fastapi uvicorn selenium pandas sqlalchemy psycopg2-binary aiohttp websockets schedule
```

## Configuration

Before running the project, update the configuration in `main.py`.

### Edge WebDriver

Set the path to your Microsoft Edge WebDriver:

```python
edge_driver_path = r"C:\path\to\msedgedriver.exe"
```

Make sure the WebDriver is compatible with your installed Microsoft Edge version.

### Database Connection

If PostgreSQL storage is required, configure:

```python
DB_URL = "your-postgresql-connection-string"
```

The database must contain a table named:

```text
Tander_2
```

with a unique column corresponding to:

```text
col
```

> If database storage is not required, the `insert_new_tenders()` functionality can be disabled and the JSON file can be used as the primary storage.

## Running the Application

The project contains three separate services/processes.

### 1. Start the FastAPI Server

Run:

```bash
uvicorn main:app --host localhost --port 8000
```

The API will be available at:

```text
http://localhost:8000
```

FastAPI documentation:

```text
http://localhost:8000/docs
```

### 2. Start the WebSocket Server

In a second terminal:

```bash
python wsServer.py
```

The WebSocket server listens on:

```text
ws://localhost:8080
```

You should see:

```text
WebSocket server started on ws://localhost:8080
```

### 3. Start the WebSocket Client

In a third terminal:

```bash
python wsClient.py
```

The client generates a unique connection ID and sends:

```text
scrape:<connection_id>
```

to the WebSocket server.

After scraping finishes, the server responds with:

```text
scrape-finished:<connection_id>
```

The client then retrieves the updated data from:

```text
GET http://localhost:8000/tenders
```

## API Endpoints

### `GET /`

Checks whether the API is running.

Example response:

```json
{
    "message": "Tender Scraper API is running 🚀",
    "url": "add /docs at the end.."
}
```

### `GET /tenders`

Returns the currently stored tender data from `tender_data.json`.

Example:

```json
[
    {
        "id": 1,
        "LOCATION": "Riyadh",
        "SECTOR": "Information Technology",
        "DATE": "27-Aug-2026",
        "Tender Description": "Example Tender",
        "Org Name": "Example Organization",
        "Link": "https://example.com/tender",
        "DEADLINE": "10-Sep-2026"
    }
]
```

### `PATCH /scrape`

Starts the scraping process directly through the FastAPI API.

Example:

```bash
curl -X PATCH http://localhost:8000/scrape
```

The endpoint returns the updated tender data after scraping is completed.

## WebSocket Communication

### Client → Server

The client sends:

```text
scrape:<connection_id>
```

For example:

```text
scrape:550e8400-e29b-41d4-a716-446655440000
```

### Server → Client

When scraping finishes:

```text
scrape-finished:<connection_id>
```

If an error occurs:

```text
scrape-error:<connection_id>
```

The connection remains open after a successful scrape, allowing the client to continue listening for messages.

## Data Processing

The scraper performs several processing steps.

### Data Extraction

Selenium extracts information from the tender table using:

```text
table#example tbody tr
```

The scraper extracts the required columns and the tender link.

### Cleaning

Tender descriptions and organization names are processed by `clean_summary()`.

The function separates:

* Tender name
* Organization name

from the HTML content returned by the website.

### Duplicate Removal

Existing tender links are collected and compared with newly scraped links.

Only tenders with new links are added:

```python
existing_links = {row["Link"] for row in existing_data if "Link" in row}
```

### Sorting

The JSON data is sorted by posting date, with the newest tenders appearing first.

## JSON Storage

The scraper stores the collected information in:

```text
tender_data.json
```

Each tender follows this structure:

```json
{
    "id": 1,
    "LOCATION": "",
    "SECTOR": "",
    "DATE": "",
    "Tender Description": "",
    "Org Name": "",
    "Link": "",
    "DEADLINE": ""
}
```

## PostgreSQL Integration

The `insert_new_tenders()` function loads the JSON data using Pandas and prepares it for PostgreSQL insertion.

The process:

1. Loads the JSON file.
2. Removes empty rows.
3. Renames `id` to `col`.
4. Removes duplicate IDs.
5. Reflects the existing database table.
6. Inserts records in batches.
7. Uses PostgreSQL `ON CONFLICT DO NOTHING` to prevent duplicate records.

The target table is:

```text
Tander_2
```

## Important Notes

### Running `main.py` Directly

At the bottom of `main.py`, the current code contains:

```python
if __name__ == "__main__":
    insert_new_tenders("tender_data.json")
```

Therefore, running:

```bash
python main.py
```

will execute the database insertion function rather than start the FastAPI server.

For the API, use:

```bash
uvicorn main:app --host localhost --port 8000
```

### Three Processes

For the complete WebSocket workflow, run the components separately:

```text
Terminal 1 → FastAPI
Terminal 2 → WebSocket Server
Terminal 3 → WebSocket Client
```

### WebDriver

The Edge WebDriver must be installed and its path correctly configured in `main.py`.

### Database

The current `DB_URL` is empty:

```python
DB_URL = ""
```

A valid PostgreSQL connection string must be supplied before using `insert_new_tenders()`.

## Troubleshooting

### `ModuleNotFoundError`

Install the missing package:

```bash
pip install <package-name>
```

For example:

```bash
pip install selenium
```

### Edge Driver Error

Verify:

* Microsoft Edge is installed.
* `msedgedriver.exe` exists.
* The path in `edge_driver_path` is correct.
* The driver version is compatible with Edge.

### Cannot Connect to Port 8000

Make sure FastAPI is running:

```bash
uvicorn main:app --host localhost --port 8000
```

Then open:

```text
http://localhost:8000/
```

### WebSocket Connection Error

Make sure `wsServer.py` is running before starting `wsClient.py`:

```bash
python wsServer.py
```

Then:

```bash
python wsClient.py
```

### Database Connection Error

Check that:

* PostgreSQL is accessible.
* `DB_URL` is configured.
* The `Tander_2` table exists.
* The `col` column has the appropriate unique constraint for `ON CONFLICT`.

## Future Improvements

Potential improvements include:

* Move configuration values to environment variables.
* Add a `.env` file for database credentials.
* Add structured logging.
* Run scraping as a background FastAPI task.
* Add automatic scheduled scraping.
* Add stronger error handling for Selenium.
* Add pagination/retry handling.
* Add database migration management.
* Add automated tests.
* Add Docker support.
* Add authentication to API endpoints.
* Add a frontend dashboard for viewing and filtering tenders.

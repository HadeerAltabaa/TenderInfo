# Tender Scraper

A Python-based web scraping project that collects **Saudi Arabia tender information** from TendersInfo, stores the results in JSON format, exposes the data through a **FastAPI REST API**, and provides a **WebSocket interface** for triggering scraping operations and notifying clients when scraping is complete.

## Project Overview

The project automates the collection of tender data and reduces the need for manually monitoring tender listings.

The scraper uses Selenium with Microsoft Edge to navigate through multiple pages of tender listings, extract relevant information, remove duplicate tenders, and save the results locally.

The project also includes:

* A FastAPI backend for accessing tender data.
* A WebSocket server for triggering scraping remotely.
* A WebSocket client for sending scraping requests and receiving completion notifications.
* PostgreSQL database integration through SQLAlchemy.
* JSON-based local data storage.
* Duplicate detection based on tender links.

## Features

* Scrapes multiple pages of Saudi tender listings.
* Extracts:

  * Tender ID
  * Location
  * Sector
  * Posted Date
  * Tender Description
  * Organization Name
  * Tender Link
  * Deadline
* Automatically detects and skips duplicate tenders.
* Saves collected data to `tender_data.json`.
* Sorts tenders by posting date.
* Provides REST API endpoints through FastAPI.
* Supports WebSocket-based scraping requests.
* Includes PostgreSQL integration for storing tender data.
* Uses asynchronous WebSocket communication with `asyncio`.

## Technologies Used

| Technology               | Purpose                               |
| ------------------------ | ------------------------------------- |
| Python                   | Core programming language             |
| Selenium                 | Web scraping and browser automation   |
| Microsoft Edge WebDriver | Browser automation                    |
| FastAPI                  | REST API                              |
| WebSockets               | Real-time client/server communication |
| aiohttp                  | Asynchronous HTTP requests            |
| Pandas                   | Data processing                       |
| SQLAlchemy               | Database interaction                  |
| PostgreSQL               | Database storage                      |
| JSON                     | Local data storage                    |
| asyncio                  | Asynchronous execution                |
| Git/GitHub               | Version control                       |

## Project Structure

```text
Tender-Scraper/
│
├── main.py
├── wsServer.py
├── wsClient.py
├── tender_data.json
├── requirements.txt
└── README.md
```

### `main.py`

Contains the main scraping logic and FastAPI application.

Responsibilities include:

* Opening TendersInfo with Selenium.
* Extracting tender information.
* Navigating between pages.
* Removing duplicate records.
* Saving data to JSON.
* Reading existing tender data.
* Providing FastAPI endpoints.
* Providing PostgreSQL insertion functionality.

### `wsServer.py`

Runs a WebSocket server on:

```text
ws://localhost:8080
```

It listens for scraping commands and executes:

```python
scrape_multiple_pages()
```

After scraping is completed, it sends a notification back to the connected client.

### `wsClient.py`

Connects to the WebSocket server and sends a scraping request:

```text
scrape:<connection_id>
```

When the server responds with:

```text
scrape-finished:<connection_id>
```

the client retrieves the latest tender data through:

```text
http://localhost:8000/tenders
```

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/your-username/Tender-Scraper.git
cd Tender-Scraper
```

### 2. Create a virtual environment

Windows:

```powershell
python -m venv venv
```

Activate it:

```powershell
venv\Scripts\activate
```

### 3. Install dependencies

```powershell
pip install -r requirements.txt
```

If a requirements file is not available, install the main dependencies:

```powershell
pip install selenium fastapi uvicorn pandas sqlalchemy psycopg schedule aiohttp websockets
```

## Configuration

Before running the project, update the configuration in `main.py`.

### Edge WebDriver

Set the correct location of Microsoft Edge WebDriver:

```python
edge_driver_path = r"C:\path\to\msedgedriver.exe"
```

Make sure the WebDriver version is compatible with your installed Microsoft Edge browser.

### Database

If PostgreSQL storage is required, configure:

```python
DB_URL = "your-postgresql-connection-string"
```

Do not commit database credentials or connection strings containing passwords to GitHub.

A safer approach is to use environment variables:

```python
DB_URL = os.getenv("DATABASE_URL")
```

## Running the Project

The project consists of three components:

```text
FastAPI Server
      │
      ▼
localhost:8000
      │
      │
      ▼
Tender Data / Scraper

WebSocket Server
      │
      ▼
localhost:8080
      │
      ▲
      │
WebSocket Client
```

### 1. Start the FastAPI server

Run:

```powershell
uvicorn main:app --reload --host localhost --port 8000
```

The API will be available at:

```text
http://localhost:8000
```

FastAPI documentation:

```text
http://localhost:8000/docs
```

### 2. Start the WebSocket server

Open another terminal and run:

```powershell
python wsServer.py
```

You should see:

```text
WebSocket server started on ws://localhost:8080
```

### 3. Start the WebSocket client

Open another terminal and run:

```powershell
python wsClient.py
```

The client generates a unique connection ID and sends a scraping request to the WebSocket server.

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

Returns all currently stored tenders.

Example:

```text
GET http://localhost:8000/tenders
```

### `PATCH /scrape`

Manually triggers the scraping process.

Example:

```text
PATCH http://localhost:8000/scrape
```

The endpoint returns the updated tender data.

## WebSocket Communication

The WebSocket server listens on:

```text
ws://localhost:8080
```

The client sends:

```text
scrape:<connection_id>
```

For example:

```text
scrape:7c5d8e6c-3d0d-4c83-9e7c-123456789abc
```

After scraping successfully completes, the server responds:

```text
scrape-finished:<connection_id>
```

If scraping fails:

```text
scrape-error:<connection_id>
```

## Data Format

Tender information is stored in `tender_data.json`.

Each record follows this structure:

```json
{
    "id": 1,
    "LOCATION": "Saudi Arabia",
    "SECTOR": "Information Technology",
    "DATE": "27-Aug-2026",
    "Tender Description": "Example Tender",
    "Org Name": "Example Organization",
    "Link": "https://example.com/tender",
    "DEADLINE": "30-Sep-2026"
}
```

## Duplicate Handling

The scraper prevents duplicate tenders by comparing their `Link` values.

Existing links are collected:

```python
existing_links = {
    row["Link"]
    for row in existing_data
    if "Link" in row
}
```

Only tenders with new links are added to the existing dataset.

## Database Integration

The project contains PostgreSQL integration using SQLAlchemy.

The `insert_new_tenders()` function:

1. Loads the JSON dataset using Pandas.
2. Removes incomplete records.
3. Renames the `id` column to `col`.
4. Removes duplicate IDs.
5. Connects to PostgreSQL.
6. Inserts records in batches.
7. Uses PostgreSQL `ON CONFLICT DO NOTHING` to avoid duplicate database records.

The target database table is currently:

```text
Tander_2
```

> Note: `Tander_2` appears to be the existing table name in the project. If this is a typo for `Tender_2`, update it consistently in the database and code.

## Troubleshooting

### Selenium cannot find EdgeDriver

Check:

```python
edge_driver_path = r"C:\path\to\msedgedriver.exe"
```

Make sure the file exists and is compatible with Microsoft Edge.

### WebSocket handler error

If using a recent version of the `websockets` package, the server handler may need to use:

```python
async def WShandler(websocket):
```

instead of:

```python
async def WShandler(websocket, path):
```

The exact handler signature depends on the installed `websockets` version.

Check your version with:

```powershell
python -c "import websockets; print(websockets.__version__)"
```

### Cannot connect to port 8000

Make sure the FastAPI server is running:

```powershell
uvicorn main:app --reload --port 8000
```

Then open:

```text
http://localhost:8000/docs
```

### Cannot connect to WebSocket port 8080

Make sure the WebSocket server is running:

```powershell
python wsServer.py
```

The expected address is:

```text
ws://localhost:8080
```

### Database connection error

Check that:

* PostgreSQL is available.
* The connection string is correct.
* The required PostgreSQL driver is installed.
* The database table `Tander_2` exists.
* `DB_URL` is not empty.

## Security

Do not upload sensitive credentials to GitHub.

Avoid storing:

```text
DATABASE_URL
API keys
passwords
authentication tokens
private credentials
```

directly inside Python source files.

Use environment variables or a `.env` file instead.

Example:

```env
DATABASE_URL=your_database_connection_string
```

Add `.env` to `.gitignore`:

```text
.env
venv/
__pycache__/
*.pyc
```

## Future Improvements

Possible improvements include:

* Replace hard-coded configuration with environment variables.
* Add structured logging.
* Add retry handling for failed pages.
* Improve Selenium error recovery.
* Run the scraper as a scheduled background task.
* Add database migrations.
* Add authentication to the API.
* Add pagination to `/tenders`.
* Add filtering by sector, location, and deadline.
* Containerize the application with Docker.
* Deploy the API and scraper to a cloud environment.
* Add automated tests.
* Replace browser-based scraping with direct API requests if the source website provides a suitable public API.

## Disclaimer

This project is intended for educational and automation purposes. Make sure your use of the source website complies with its terms of service, robots.txt policies, and applicable laws.

## Author

**Hadeer Altabaa**

Computing with Business Graduate | Front-End Developer | Data Analyst | Business Analyst

GitHub: [HadeerAltabaa on GitHub](https://github.com/HadeerAltabaa?utm_source=chatgpt.com)

Portfolio: [Hadeer Altabaa Portfolio](https://hadeeraltabaa.github.io/Portfolio/?utm_source=chatgpt.com)

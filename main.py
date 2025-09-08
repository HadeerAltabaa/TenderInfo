import os
import json
import time
import schedule
import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy import Table, MetaData
from datetime import datetime
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from selenium import webdriver
from selenium.webdriver.edge.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.edge.options import Options
from selenium.common.exceptions import TimeoutException, StaleElementReferenceException

# Config
edge_driver_path = r"C:\Users\haalta\msedgedriver.exe"
output_file = "tender_data.json"
url = "https://www.tendersinfo.com/global-saudi-arabia-tenders.php?utm_source#"

# -------------------------
# Utility Functions
# -------------------------
def clean_summary(summary_text, summary_html):
    tender_name = summary_text.strip()
    org_name = ""
    if "<b>Org Name:" in summary_html:
        try:
            org_name = summary_html.split("<b>Org Name:")[1].split("</a>")[0].replace("</b>", "").strip()
        except IndexError:
            org_name = ""
    if "\nOrg Name:" in tender_name:
        tender_name = tender_name.split("\nOrg Name:")[0].strip()
    return tender_name, org_name

def scrape_table_data(driver, starting_id=1):
    WebDriverWait(driver, 20).until(
        EC.presence_of_element_located((By.CSS_SELECTOR, "table#example tbody tr"))
    )
    rows = driver.find_elements(By.CSS_SELECTOR, "table#example tbody tr")
    data = []
    current_id = starting_id
    for row in rows:
        try: 
            cols = row.find_elements(By.TAG_NAME, "td")
            if len(cols) < 5 or "No data available" in row.text:
                print("⚠️ No data available in this row, skipping...")
                continue

            location = cols[0].text.strip()
            sector = cols[1].text.strip()
            date_posted = cols[2].text.strip()
            
            summary_cell = row.find_elements(By.TAG_NAME, "td")[3]
            link_element = summary_cell.find_element(By.TAG_NAME, "a")

            link = link_element.get_attribute("href")
            summary_text = link_element.text.strip()
            summary_html = summary_cell.get_attribute("innerHTML")

            tender_description, org_name = clean_summary(summary_text, summary_html)
            deadline = cols[4].text.strip()

            data.append({
                "id": current_id,
                "LOCATION": location,
                "SECTOR": sector,
                "DATE": date_posted,
                "Tender Description": tender_description,
                "Org Name": org_name,
                "Link": link,
                "DEADLINE": deadline
            })
            current_id += 1
        except StaleElementReferenceException:
            print("⚠️ Stale element detected, skipping row...")
            continue

    return data, current_id

def load_existing_data(file_path):
    if os.path.exists(file_path):
        with open(file_path, "r", encoding="utf-8") as f:
            try:
                return json.load(f)
            except json.JSONDecodeError:
                return []
    return []

def parse_date(date_str):
    for fmt in ("%d-%b-%Y", "%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(date_str, fmt)
        except ValueError:
            continue
    return None

def save_data(data, file_path):
    data_sorted = sorted(
        data,
        key=lambda x: parse_date(x.get("DATE", "")) or datetime.min,
        reverse=True
    )
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data_sorted, f, ensure_ascii=False, indent=4)

def append_unique_rows(new_rows, existing_data):
    existing_links = {row["Link"] for row in existing_data if "Link" in row}
    unique_rows = [row for row in new_rows if row.get("Link") not in existing_links]
    return unique_rows

def scrape_multiple_pages():
    service = Service(edge_driver_path)
    options = Options()
    # options.add_argument("--headless")  # Uncomment to run in background
    driver = webdriver.Edge(service=service, options=options)

    try:
        driver.get(url)
        all_data = load_existing_data(output_file)
        starting_id = len(all_data) + 1
        page_num = 1
        while True:
            page_data, starting_id = scrape_table_data(driver, starting_id)
            unique_rows = append_unique_rows(page_data, all_data)
            print(f"----------------- Page - {page_num} -----------------")
            if unique_rows:
                all_data.extend(unique_rows)
                save_data(all_data, output_file)
                print(f"✅ Added {len(unique_rows)} new rows. Total now: {len(all_data)}")
            else:
                print("ℹ️ No new unique rows found on this page.")
            try:
                next_btn = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.ID, "example_next"))
                )
                if "disabled" in next_btn.get_attribute("class"):
                    print("ℹ️ Reached last page, stopping...")
                    break
                driver.execute_script("arguments[0].scrollIntoView(true);", next_btn)
                driver.execute_script("arguments[0].click();", next_btn)
                time.sleep(3)
                print("➡️ Moving to next page...")
                page_num += 1
            except TimeoutException:
                break
    finally:
        print("🔚 Scraping complete.")
        print(f"📁 Data saved to {output_file}")
        print(f"📝 Total tenders scraped: {len(all_data)}")
        driver.quit()

    return load_existing_data(output_file)

# -------------------------
# DataBase Setup
# -------------------------
def insert_new_tenders(json_file):
    DB_URL = ""  # your connection string
    engine = create_engine(DB_URL, pool_pre_ping=True)

    # 1) Load JSON
    df = pd.read_json(json_file)
    df.dropna(inplace=True)
    df = df.rename(columns={"id": "col"})

    # 2) Deduplicate inside DataFrame
    df = df.drop_duplicates(subset=["col"])

    if df.empty:
        print("ℹ️ No rows in JSON after cleaning.")
        return

    # 3) Use ON CONFLICT DO NOTHING to avoid race conditions
    metadata = MetaData()
    metadata.reflect(bind=engine)
    tander_table = metadata.tables["Tander_2"]

    # 4) Insert in batches of 100
    batch_size = 100
    total_rows = len(df)
    inserted = 0

    with engine.begin() as conn:
        for start in range(0, total_rows, batch_size):
            batch = df.iloc[start:start + batch_size]

            for _, row in batch.iterrows():
                stmt = insert(tander_table).values(**row.to_dict())
                stmt = stmt.on_conflict_do_nothing(index_elements=["col"])
                conn.execute(stmt)

            inserted += len(batch)
            print(f"✅ Processed {inserted}/{total_rows} rows...")

    print("🎉 All rows processed.")
# def insert_new_tenders(json_file):
#     # 1) Connection string (psycopg v3 driver)
#     DB_URL = "postgresql://neondb_owner:npg_PHtkcgfjz0e5@ep-shiny-voice-a2ruldaf-pooler.eu-central-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require"
    
#     # 2) Create engine
#     engine = create_engine(DB_URL, pool_pre_ping=True)
#     existing = pd.read_sql_query(text('SELECT "col" FROM "Tander_2"'), engine)
#     existing_set = set(existing["col"].astype(str))
    
#     # 3) Load JSON
#     df = pd.read_json(json_file)
#     df.dropna(inplace=True)
#     df = df.rename(columns={
#         "id": "col"
#     })
    
#     # 4) Filter only new rows
#     df_new = df[~df["col"].astype(str).isin(existing_set)].copy()
    
#     if not df_new.empty:
#         # ✅ Insert only the first 100 rows
#         df_to_insert = df_new.head(100)

#         df_to_insert.to_sql(
#             name='Tander_2',
#             con=engine,
#             if_exists='append',
#             index=False,
#             chunksize=10000,
#             method='multi'
#         )
#         print(f"✅ Inserted {len(df_to_insert)} new rows.")
#     else:
#         print("ℹ️ No new rows to insert.")

# -------------------------
# Scheduling
# -------------------------
# schedule.every().day.at("09:42").do(scrape_multiple_pages)
# while True:
#     schedule.run_pending()
#     time.sleep(2)

# -------------------------
# API Endpoints
# -------------------------
app = FastAPI(title="Tender Scraper API")

@app.get("/")
def home():
    return {"message": "Tender Scraper API is running 🚀", "url": "add /docs at the end.."}

@app.patch("/scrape")
def run_scraper():
    """Trigger scraping and return updated data"""
    data = scrape_multiple_pages()
    # insert_new_tenders(output_file)
    return JSONResponse(content=data)

@app.get("/tenders")
def get_tenders():
    """Get already saved tenders (sorted)"""
    data = load_existing_data(output_file)
    return JSONResponse(content=data)

# import json
# import os

# input_file = "tender_data.json"
# output_file = "tender_data.json"  # overwrite same file

# def migrate_data(file_path):
#     if not os.path.exists(file_path):
#         print("⚠️ No existing file found.")
#         return
    
#     with open(file_path, "r", encoding="utf-8") as f:
#         try:
#             data = json.load(f)
#         except json.JSONDecodeError:
#             print("⚠️ Could not parse JSON.")
#             return
    
#     migrated = []
#     for row in data:
#         if "SUMMARY" in row:
#             summary = row["SUMMARY"]
#             migrated.append({
#                 "id": row.get("id"),
#                 "LOCATION": row.get("LOCATION", ""),
#                 "SECTOR": row.get("SECTOR", ""),
#                 "DATE": row.get("DATE", ""),
#                 "Tender Description": summary.get("Tender Name", ""),
#                 "Org Name": summary.get("Org Name", ""),
#                 "Link": summary.get("Link", ""),
#                 "DEADLINE": row.get("DEADLINE", "")
#             })
#         else:
#             # Already migrated format
#             migrated.append(row)
    
#     with open(output_file, "w", encoding="utf-8") as f:
#         json.dump(migrated, f, ensure_ascii=False, indent=4)
    
#     print(f"✅ Migration complete. {len(migrated)} tenders saved in new format.")

# if __name__ == "__main__":
#     migrate_data(input_file)


if __name__ == "__main__":
    # scrape_multiple_pages()
    insert_new_tenders("tender_data.json")


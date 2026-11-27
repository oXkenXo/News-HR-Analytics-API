"""
setup_data.py - jalankan SEKALI untuk bikin & isi tabel milikmu di database.

  1) raw_attrition_<student_name>  <- CSV IBM HR Attrition (ELT, di-load mentah)
  2) articles_<student_name>       <- scraping BBC, NYTimes, books.toscrape, quotes.toscrape

Cara pakai (di folder yang sama dengan db.py dan .env):
    pip install requests beautifulsoup4
    python setup_data.py

Aman dijalankan ulang: artikel pakai ON CONFLICT DO NOTHING, tabel attrition di-replace.
"""
import sys
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from urllib.parse import urljoin

import pandas as pd
import requests
from bs4 import BeautifulSoup

from db import (
    engine, init_db, save_articles, count_articles_by_source,
    SCHEMA, ATTRITION_TABLE_NAME, ARTICLES_TABLE, settings,
)

HEADERS = {"User-Agent": "Mozilla/5.0 (mini-project-2 student scraper)"}
TIMEOUT = 20

ATTRITION_CSV_URLS = [
    "https://raw.githubusercontent.com/nelson-wu/employee-attrition-ml/master/WA_Fn-UseC_-HR-Employee-Attrition.csv",
]
RSS_FEEDS = {
    "bbc": "https://feeds.bbci.co.uk/news/rss.xml",
    "nytimes": "https://rss.nytimes.com/services/xml/rss/nyt/HomePage.xml",
}


# ------------------------------------------------------------------ attrition
def load_attrition() -> int:
    df = None
    for url in ATTRITION_CSV_URLS:
        try:
            df = pd.read_csv(url)
            break
        except Exception as e:
            print(f"  gagal baca {url}: {e}")
    if df is None:
        print("  !! CSV attrition tidak bisa diunduh. Taruh file CSV-nya di folder ini "
              "dengan nama attrition.csv lalu jalankan lagi.")
        try:
            df = pd.read_csv("attrition.csv")
        except Exception:
            return 0

    needed = {"EmployeeNumber", "Department", "JobRole", "MonthlyIncome",
              "Attrition", "OverTime", "YearsAtCompany"}
    missing = needed - set(df.columns)
    if missing:
        print(f"  !! kolom CSV kurang: {missing}")
        return 0

    df.to_sql(ATTRITION_TABLE_NAME, engine, schema=SCHEMA,
              if_exists="replace", index=False)
    return len(df)


# ------------------------------------------------------------------- articles
def parse_rss(xml_text: str, source: str) -> list:
    rows = []
    root = ET.fromstring(xml_text)
    for item in root.iter("item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        if not title or not link:
            continue
        pub = None
        raw = item.findtext("pubDate")
        if raw:
            try:
                pub = parsedate_to_datetime(raw).replace(tzinfo=None)
            except Exception:
                pub = None
        rows.append({
            "title": title,
            "url": link,
            "source": source,
            "content": (item.findtext("description") or "").strip(),
            "published_at": pub,
        })
    return rows


def parse_books_page(html: str, base_url: str) -> list:
    soup = BeautifulSoup(html, "html.parser")
    rows = []
    for pod in soup.select("article.product_pod"):
        a = pod.select_one("h3 a")
        if not a:
            continue
        price = pod.select_one("p.price_color")
        rows.append({
            "title": a.get("title") or a.get_text(strip=True),
            "url": urljoin(base_url, a["href"]),
            "source": "books.toscrape",
            "content": f"Price: {price.get_text(strip=True)}" if price else "",
            "published_at": None,
        })
    return rows


def parse_quotes_page(html: str, page_url: str) -> list:
    soup = BeautifulSoup(html, "html.parser")
    rows = []
    for i, q in enumerate(soup.select("div.quote"), start=1):
        text_el = q.select_one("span.text")
        author = q.select_one("small.author")
        if not text_el:
            continue
        text = text_el.get_text(strip=True)
        rows.append({
            "title": text[:200],
            "url": f"{page_url}#quote-{i}",   # url harus unik per artikel
            "source": "quotes.toscrape",
            "content": f"Author: {author.get_text(strip=True)}" if author else "",
            "published_at": None,
        })
    return rows


def get(url: str) -> str:
    r = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
    r.raise_for_status()
    return r.text


def scrape_all() -> pd.DataFrame:
    rows = []

    for source, url in RSS_FEEDS.items():
        try:
            got = parse_rss(get(url), source)
            print(f"  {source}: {len(got)} artikel")
            rows += got
        except Exception as e:
            print(f"  !! {source} gagal: {e}")

    try:
        got = []
        for p in range(1, 11):  # 10 halaman x 20 buku = 200
            page_url = f"https://books.toscrape.com/catalogue/page-{p}.html"
            got += parse_books_page(get(page_url), page_url)
        print(f"  books.toscrape: {len(got)} artikel")
        rows += got
    except Exception as e:
        print(f"  !! books.toscrape gagal: {e}")

    try:
        got = []
        for p in range(1, 11):  # 10 halaman x 10 quote = 100
            page_url = f"https://quotes.toscrape.com/page/{p}/"
            got += parse_quotes_page(get(page_url), page_url)
        print(f"  quotes.toscrape: {len(got)} artikel")
        rows += got
    except Exception as e:
        print(f"  !! quotes.toscrape gagal: {e}")

    df = pd.DataFrame(rows, columns=["title", "url", "source", "content", "published_at"])
    df["published_at"] = pd.to_datetime(df["published_at"], errors="coerce")
    return df.drop_duplicates(subset="url")


def main():
    print(f"STUDENT_NAME = {settings.student_name}")
    if settings.student_name != settings.student_name.lower():
        print("!! Saran: pakai STUDENT_NAME huruf kecil semua di .env, lalu jalankan lagi.")
        sys.exit(1)

    print(f"\n[1/2] Attrition -> {SCHEMA}.{ATTRITION_TABLE_NAME}")
    n = load_attrition()
    print(f"  {n} baris di-load")

    print(f"\n[2/2] Artikel -> {ARTICLES_TABLE}")
    init_db()
    df = scrape_all()
    inserted = save_articles(df)
    print(f"  {inserted} artikel baru masuk")

    print("\nRingkasan artikel per source:", count_articles_by_source())


if __name__ == "__main__":
    main()
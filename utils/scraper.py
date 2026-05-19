"""
scraper.py — Amazon & Flipkart price scraper.
Primary:  requests + BeautifulSoup
Fallback: Selenium (headless Chrome)
"""

import re
import time
import random
import logging
import requests
from bs4 import BeautifulSoup
from fake_useragent import UserAgent

logger = logging.getLogger(__name__)

ua = UserAgent()

HEADERS_BASE = {
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Accept": "text/html,application/xhtml+xml,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Connection": "keep-alive",
}

PROXIES = None   # Set to {"http": "...", "https": "..."} if you have proxies


def _get_headers():
    headers = HEADERS_BASE.copy()
    headers["User-Agent"] = ua.random
    return headers


def _clean_price(text: str) -> float | None:
    if not text:
        return None
    digits = re.sub(r"[^\d.]", "", text.replace(",", ""))
    try:
        return float(digits)
    except ValueError:
        return None


# ── Amazon ────────────────────────────────────────────────────────────────────

def scrape_amazon(url: str) -> dict:
    """Scrape an Amazon product page. Returns dict with product info."""
    result = {"success": False, "platform": "Amazon", "url": url}
    try:
        time.sleep(random.uniform(1.5, 3.5))
        resp = requests.get(url, headers=_get_headers(), timeout=15, proxies=PROXIES)
        if resp.status_code != 200:
            result["error"] = f"HTTP {resp.status_code}"
            return result

        soup = BeautifulSoup(resp.content, "lxml")

        # Title
        title_tag = (
            soup.find("span", id="productTitle")
            or soup.find("h1", id="title")
        )
        title = title_tag.get_text(strip=True) if title_tag else "Unknown Product"

        # Price — try multiple selectors (Amazon changes layout)
        price = None
        price_selectors = [
            ("span", {"class": "a-price-whole"}),
            ("span", {"id": "priceblock_ourprice"}),
            ("span", {"id": "priceblock_dealprice"}),
            ("span", {"class": "a-offscreen"}),
        ]
        for tag, attrs in price_selectors:
            el = soup.find(tag, attrs)
            if el:
                price = _clean_price(el.get_text())
                if price:
                    break

        if not price:
            result["error"] = "Price not found (possible CAPTCHA or bot block)"
            return result

        # Image
        img_tag = soup.find("img", id="landingImage") or soup.find("img", id="imgBlkFront")
        image_url = img_tag.get("src", "") if img_tag else ""

        # Rating
        rating_tag = soup.find("span", {"class": "a-icon-alt"})
        rating = rating_tag.get_text(strip=True) if rating_tag else "N/A"

        # Availability
        avail_tag = soup.find("div", id="availability")
        availability = avail_tag.get_text(strip=True) if avail_tag else "Unknown"

        result.update({
            "success": True,
            "title": title[:200],
            "price": price,
            "image_url": image_url,
            "rating": rating,
            "availability": availability,
        })

    except requests.exceptions.Timeout:
        result["error"] = "Request timed out"
    except requests.exceptions.ConnectionError:
        result["error"] = "Network connection error"
    except Exception as e:
        result["error"] = str(e)

    return result


# ── Flipkart ──────────────────────────────────────────────────────────────────

# Flipkart CSS classes change frequently — we try many known variants + JSON-LD + regex
_FK_PRICE_CLASSES = [
    # 2024-2025 selectors
    "Nx9bqj CxhGGd", "Nx9bqj", "CxhGGd",
    # Older selectors (still active on some pages)
    "_30jeq3 _16Jk6d", "_30jeq3", "_16Jk6d",
    # Generic price wrappers
    "aBzdBN", "_25b18h", "dyC4hf",
]

_FK_TITLE_CLASSES = [
    "VU-ZEz",        # 2024+
    "B_NuCI",        # older
    "yhB1nd",
]

_FK_RATING_CLASSES = ["XQDdHH", "_3LWZlK", "gUuXy-"]
_FK_IMG_CLASSES    = ["DByuf4", "_396cs4", "_2r_T1I", "q6DClP"]


def _fk_price_from_json_ld(soup) -> float | None:
    """Try extracting price from JSON-LD structured data (most reliable)."""
    import json
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(script.string or "")
            # Handle single object or list
            items = data if isinstance(data, list) else [data]
            for item in items:
                offers = item.get("offers") or item.get("Offers")
                if offers:
                    if isinstance(offers, list):
                        offers = offers[0]
                    p = offers.get("price") or offers.get("lowPrice")
                    if p:
                        return float(str(p).replace(",", ""))
        except Exception:
            continue
    return None


def _fk_price_from_regex(html: str) -> float | None:
    """
    Last-resort: search raw HTML for price patterns like
    "finalPrice":1999 or "price":"1,999"
    """
    patterns = [
        r'"finalPrice"\s*:\s*(\d[\d,]*(?:\.\d+)?)',
        r'"price"\s*:\s*"(\d[\d,]*(?:\.\d+)?)"',
        r'"sellingPrice"\s*:\s*(\d[\d,]*(?:\.\d+)?)',
        r'₹\s*([\d,]+(?:\.\d+)?)',
    ]
    for pat in patterns:
        m = re.search(pat, html)
        if m:
            val = _clean_price(m.group(1))
            if val and val > 10:   # sanity: ignore tiny numbers
                return val
    return None


def scrape_flipkart(url: str) -> dict:
    """
    Scrape a Flipkart product page.
    Strategy: JSON-LD → CSS class selectors → regex fallback.
    """
    result = {"success": False, "platform": "Flipkart", "url": url}
    try:
        time.sleep(random.uniform(1.5, 3.0))

        session = requests.Session()
        # First hit homepage to get cookies (reduces bot detection)
        try:
            session.get("https://www.flipkart.com", headers=_get_headers(), timeout=8)
        except Exception:
            pass

        resp = session.get(url, headers=_get_headers(), timeout=20, proxies=PROXIES)
        if resp.status_code != 200:
            result["error"] = f"HTTP {resp.status_code}"
            return result

        html = resp.text
        soup = BeautifulSoup(resp.content, "lxml")

        # ── Title ──────────────────────────────────────────────────────────
        title = None
        for cls in _FK_TITLE_CLASSES:
            tag = soup.find(attrs={"class": lambda c, k=cls: c and k in c.split()})
            if tag:
                title = tag.get_text(strip=True)
                break
        if not title:
            h1 = soup.find("h1")
            title = h1.get_text(strip=True) if h1 else "Unknown Product"

        # ── Price — try 3 strategies ───────────────────────────────────────
        price = None

        # Strategy 1: JSON-LD structured data
        price = _fk_price_from_json_ld(soup)

        # Strategy 2: CSS class selectors (try every known variant)
        if not price:
            for cls_string in _FK_PRICE_CLASSES:
                classes = cls_string.split()
                # match element that has ALL classes in cls_string
                el = soup.find(
                    lambda tag, cs=classes: tag.name in ("div","span","li")
                    and all(c in (tag.get("class") or []) for c in cs)
                )
                if el:
                    price = _clean_price(el.get_text())
                    if price and price > 10:
                        break

        # Strategy 3: raw HTML regex
        if not price:
            price = _fk_price_from_regex(html)

        if not price:
            result["error"] = "Price not found — Flipkart may be rendering via JavaScript. Try adding the product again or use Selenium mode."
            return result

        # ── Image ──────────────────────────────────────────────────────────
        image_url = ""
        for cls in _FK_IMG_CLASSES:
            img = soup.find("img", attrs={"class": lambda c, k=cls: c and k in c.split()})
            if img:
                image_url = img.get("src", "")
                break

        # ── Rating ─────────────────────────────────────────────────────────
        rating = "N/A"
        for cls in _FK_RATING_CLASSES:
            r_tag = soup.find(attrs={"class": lambda c, k=cls: c and k in c.split()})
            if r_tag:
                rating = f"{r_tag.get_text(strip=True)} ★"
                break

        # ── Availability ───────────────────────────────────────────────────
        avail_tag = soup.find(attrs={"class": lambda c: c and "_16FRp0" in c})
        availability = avail_tag.get_text(strip=True) if avail_tag else "In Stock"

        result.update({
            "success": True,
            "title": title[:200],
            "price": price,
            "image_url": image_url,
            "rating": rating,
            "availability": availability,
        })

    except requests.exceptions.Timeout:
        result["error"] = "Request timed out"
    except requests.exceptions.ConnectionError:
        result["error"] = "Network connection error"
    except Exception as e:
        result["error"] = str(e)

    return result


# ── Selenium Fallback ─────────────────────────────────────────────────────────

def scrape_with_selenium(url: str) -> dict:
    """Headless Chrome fallback when requests get blocked."""
    result = {"success": False, "url": url, "platform": detect_platform(url)}
    try:
        from selenium import webdriver
        from selenium.webdriver.chrome.options import Options
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC

        opts = Options()
        opts.add_argument("--headless")
        opts.add_argument("--no-sandbox")
        opts.add_argument("--disable-dev-shm-usage")
        opts.add_argument(f"user-agent={ua.random}")

        driver = webdriver.Chrome(options=opts)
        driver.get(url)
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.TAG_NAME, "body"))
        )
        time.sleep(2)

        soup = BeautifulSoup(driver.page_source, "lxml")
        driver.quit()

        if "amazon" in url:
            # Reuse amazon parser on selenium source
            temp = scrape_amazon.__wrapped__(soup) if hasattr(scrape_amazon, "__wrapped__") else None
            if temp:
                return temp
        elif "flipkart" in url:
            pass

        result["error"] = "Selenium fallback: could not parse page"

    except ImportError:
        result["error"] = "Selenium not installed"
    except Exception as e:
        result["error"] = f"Selenium error: {e}"

    return result


# ── Main dispatcher ───────────────────────────────────────────────────────────

def detect_platform(url: str) -> str:
    if "amazon" in url.lower():
        return "Amazon"
    elif "flipkart" in url.lower():
        return "Flipkart"
    return "Unknown"


def scrape_product(url: str) -> dict:
    """
    Main entry point. Auto-detects platform, tries requests first,
    falls back to Selenium on failure.
    """
    platform = detect_platform(url)

    if platform == "Amazon":
        result = scrape_amazon(url)
    elif platform == "Flipkart":
        result = scrape_flipkart(url)
    else:
        return {"success": False, "error": "Unsupported platform. Use Amazon or Flipkart URLs."}

    # Selenium fallback
    if not result["success"] and result.get("error"):
        logger.warning(f"Primary scrape failed: {result['error']}. Trying Selenium...")
        selenium_result = scrape_with_selenium(url)
        if selenium_result["success"]:
            return selenium_result

    return result

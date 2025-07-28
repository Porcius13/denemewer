import asyncio
import logging
from playwright.async_api import async_playwright

logging.basicConfig(level=logging.DEBUG)

async def fetch_data(url):
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context()
        page = await context.new_page()

        await page.goto(url, wait_until="networkidle")
        await page.wait_for_timeout(2000)

        try:
            title = await page.title()
            img = await page.get_attribute("img[loading='lazy']", "src") or ""
            price = await page.inner_text("span[data-testid='price']")

            return {
                "title": title.strip(),
                "image": img.strip(),
                "price": price.strip(),
                "url": url
            }
        except Exception as e:
            logging.warning(f"[HATA] Veri çekilemedi: {e}")
            return None
        finally:
            await browser.close()

def scrape_product(url):
    for i in range(3):
        try:
            logging.debug(f"[DEBUG] Deneme {i+1}/3")
            return asyncio.run(fetch_data(url))
        except Exception as e:
            logging.debug(f"[DEBUG] Hata {i+1}: {e}")
    logging.error(f"[HATA] Tüm denemeler başarısız: {url}")
    return None

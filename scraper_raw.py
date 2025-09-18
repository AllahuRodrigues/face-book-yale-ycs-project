# scrape_raw.py
import asyncio
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)  # headful so you can see login
        context = await browser.new_context()
        page = await context.new_page()

        # Go to Yale Facebook (redirects to CAS login)
        await page.goto("https://students.yale.edu/facebook/", wait_until="domcontentloaded")

        # === YOU manually enter your username/password into the CAS login form ===
        # (Don't hardcode credentials here for safety.)

        # Wait for redirect after login to the Facebook home
        await page.wait_for_url("**/facebook/**", timeout=120000)  # 2min timeout

        # Once logged in, dump full HTML
        html = await page.content()
        with open("raw_page.html", "w", encoding="utf-8") as f:
            f.write(html)

        print("✅ Saved raw HTML to raw_page.html")
        await browser.close()

asyncio.run(main())

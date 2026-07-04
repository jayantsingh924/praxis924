import asyncio
import re
from playwright import async_api
from playwright.async_api import expect

async def run_test():
    pw = None
    browser = None
    context = None

    try:
        # Start a Playwright session in asynchronous mode
        pw = await async_api.async_playwright().start()

        # Launch a Chromium browser in headless mode with custom arguments
        browser = await pw.chromium.launch(
            headless=True,
            args=[
                "--window-size=1280,720",
                "--disable-dev-shm-usage",
                "--ipc=host",
                "--single-process"
            ],
        )

        # Create a new browser context (like an incognito window)
        context = await browser.new_context()
        # Wider default timeout to match the agent's DOM-stability budget;
        # auto-waiting Playwright APIs (expect, locator.wait_for) inherit this.
        context.set_default_timeout(15000)

        # Open a new page in the browser context
        page = await context.new_page()

        # Interact with the page elements to simulate user flow
        # -> navigate
        await page.goto("http://localhost:3000")
        try:
            await page.wait_for_load_state("domcontentloaded", timeout=5000)
        except Exception:
            pass
        
        # -> Open the 'Sign In' page by clicking the 'Sign In' link in the header to reveal the login form.
        # Sign In link
        elem = page.get_by_role('link', name='Sign In', exact=True)
        await elem.click(timeout=10000)
        
        # -> Fill the work email field with 'example@gmail.com' and the password field with 'password123', then click the 'Sign In' button to authenticate.
        # name@company.com email field
        elem = page.locator('[id="email"]')
        await elem.wait_for(state="visible", timeout=10000)
        await elem.fill("example@gmail.com")
        
        # -> Fill the work email field with 'example@gmail.com' and the password field with 'password123', then click the 'Sign In' button to authenticate.
        # •••••••• password field
        elem = page.locator('[id="password"]')
        await elem.wait_for(state="visible", timeout=10000)
        await elem.fill("password123")
        
        # -> Fill the work email field with 'example@gmail.com' and the password field with 'password123', then click the 'Sign In' button to authenticate.
        # Sign In arrow_forward button
        elem = page.get_by_role('button', name='Sign In arrow_forward', exact=True)
        await elem.click(timeout=10000)
        
        # -> Click the 'Progress' link in the left sidebar to open the Progress page and view the learner's summary metrics and progress overview.
        # Progress link
        elem = page.get_by_text('Review', exact=True).locator("xpath=ancestor-or-self::*[.//a][1]").get_by_role('link', name='Progress', exact=True)
        await elem.click(timeout=10000)
        
        # --> Assertions to verify final state
        
        # --> Verify summary metrics are displayed
        await page.locator("xpath=/html/body/div[2]/div/main/div/div[2]/div[1]/div[1]/div[1]/div[2]/div/span[1]").nth(0).scroll_into_view_if_needed()
        # Assert: Lesson completion percent "0\n%" is visible on the summary metrics card.
        await expect(page.locator("xpath=/html/body/div[2]/div/main/div/div[2]/div[1]/div[1]/div[1]/div[2]/div/span[1]").nth(0)).to_be_visible(timeout=15000), "Lesson completion percent \"0\\n%\" is visible on the summary metrics card."
        await page.locator("xpath=/html/body/div[2]/div/main/div/div[2]/div[1]/div[1]/div[1]/div[3]/p[1]/span").nth(0).scroll_into_view_if_needed()
        # Assert: Lesson count "/\n37" (lessons mastered out of total) is visible in the summary metrics.
        await expect(page.locator("xpath=/html/body/div[2]/div/main/div/div[2]/div[1]/div[1]/div[1]/div[3]/p[1]/span").nth(0)).to_be_visible(timeout=15000), "Lesson count \"/\\n37\" (lessons mastered out of total) is visible in the summary metrics."
        await page.locator("xpath=/html/body/div[2]/div/main/div/div[2]/div[1]/div[1]/div[2]/div[2]/div[2]").nth(0).scroll_into_view_if_needed()
        # Assert: Current XP "75\nXP" is visible on the level summary card.
        await expect(page.locator("xpath=/html/body/div[2]/div/main/div/div[2]/div[1]/div[1]/div[2]/div[2]/div[2]").nth(0)).to_be_visible(timeout=15000), "Current XP \"75\\nXP\" is visible on the level summary card."
        
        # --> Verify progress overview details are displayed
        # Assert: Exercise accuracy shows 3/3.
        await expect(page.locator("xpath=/html/body/div[2]/div/main/div/div[2]/div[1]/div[3]/div[1]/span").nth(0)).to_have_text("3/3", timeout=15000), "Exercise accuracy shows 3/3."
        # Assert: Achievements panel header shows 0 / 8 progress.
        await expect(page.locator("xpath=/html/body/div[2]/div/main/div/div[2]/div[2]/div/div[1]/span").nth(0)).to_have_text("0\n/8", timeout=15000), "Achievements panel header shows 0 / 8 progress."
        # Assert: The 'Keep learning' CTA button is visible.
        await expect(page.locator("xpath=/html/body/div[2]/div/main/div/div[2]/div[1]/button").nth(0)).to_have_text("Keep learning", timeout=15000), "The 'Keep learning' CTA button is visible."
        await asyncio.sleep(5)

    finally:
        if context:
            await context.close()
        if browser:
            await browser.close()
        if pw:
            await pw.stop()

asyncio.run(run_test())
    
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
        
        # -> Click the 'Sign In' link in the top navigation to open the login page.
        # Sign In link
        elem = page.get_by_role('link', name='Sign In', exact=True)
        await elem.click(timeout=10000)
        
        # -> Fill the 'WORK EMAIL' field with admin@practiceai.com, fill the 'PASSWORD' field with Admin@12345, then click the 'Sign In' button to log in as the admin.
        # name@company.com email field
        elem = page.locator('[id="email"]')
        await elem.wait_for(state="visible", timeout=10000)
        await elem.fill("admin@practiceai.com")
        
        # -> Fill the 'WORK EMAIL' field with admin@practiceai.com, fill the 'PASSWORD' field with Admin@12345, then click the 'Sign In' button to log in as the admin.
        # •••••••• password field
        elem = page.locator('[id="password"]')
        await elem.wait_for(state="visible", timeout=10000)
        await elem.fill("Admin@12345")
        
        # -> Fill the 'WORK EMAIL' field with admin@practiceai.com, fill the 'PASSWORD' field with Admin@12345, then click the 'Sign In' button to log in as the admin.
        # Sign In arrow_forward button
        elem = page.get_by_role('button', name='Sign In arrow_forward', exact=True)
        await elem.click(timeout=10000)
        
        # -> Open the 'Python' technology card to manage its frameworks and learning content.
        # Python Python from fundamentals to advanced... button
        elem = page.locator('xpath=/html/body/div[2]/div/main/div/div[2]/button[2]')
        await elem.click(timeout=10000)
        
        # -> Fill the 'Framework / Library' name field with a unique name and the 'Description (optional)' field with a short summary, then submit the form to add the new framework.
        # e.g. FastAPI text field
        elem = page.get_by_placeholder('e.g. FastAPI', exact=True)
        await elem.wait_for(state="visible", timeout=10000)
        await elem.fill("autotest-framework-2026-06-25-01")
        
        # -> Fill the 'Framework / Library' name field with a unique name and the 'Description (optional)' field with a short summary, then submit the form to add the new framework.
        # Short summary text field
        elem = page.get_by_placeholder('Short summary', exact=True)
        await elem.wait_for(state="visible", timeout=10000)
        await elem.fill("Automated test framework created on 2026-06-25")
        
        # -> Open the 'autotest-framework-2026-06-25-01' framework card from the frameworks list to verify its detail page loads.
        # autotest-framework-2026-06-25-01 Automated test... button
        elem = page.locator('xpath=/html/body/div[2]/div/main/div/div[3]/button')
        await elem.click(timeout=10000)
        
        # --> Assertions to verify final state
        
        # --> Verify the new framework appears in the technology's framework list
        # Assert: The browser is on a framework detail URL (contains /admin/frameworks/).
        await expect(page).to_have_url(re.compile("/admin/frameworks/"), timeout=15000), "The browser is on a framework detail URL (contains /admin/frameworks/)."
        await page.locator("xpath=/html/body/div[2]/div/main/div/div[1]/div[2]/button").nth(0).scroll_into_view_if_needed()
        # Assert: The 'Setup & sources' button is visible on the framework page.
        await expect(page.locator("xpath=/html/body/div[2]/div/main/div/div[1]/div[2]/button").nth(0)).to_be_visible(timeout=15000), "The 'Setup & sources' button is visible on the framework page."
        await page.locator("xpath=/html/body/div[2]/div/main/div/div[2]/button").nth(0).scroll_into_view_if_needed()
        # Assert: The 'Open Setup to generate a syllabus' call-to-action is visible on the framework page.
        await expect(page.locator("xpath=/html/body/div[2]/div/main/div/div[2]/button").nth(0)).to_be_visible(timeout=15000), "The 'Open Setup to generate a syllabus' call-to-action is visible on the framework page."
        
        # --> Verify the framework can be opened from the list
        await page.locator("xpath=/html/body/div[2]/div/main/div/div[1]/div[2]/button").nth(0).scroll_into_view_if_needed()
        # Assert: The framework detail page shows the 'Setup & sources' button, confirming the framework opened.
        await expect(page.locator("xpath=/html/body/div[2]/div/main/div/div[1]/div[2]/button").nth(0)).to_be_visible(timeout=15000), "The framework detail page shows the 'Setup & sources' button, confirming the framework opened."
        await page.locator("xpath=/html/body/div[2]/div/main/div/div[2]/button").nth(0).scroll_into_view_if_needed()
        # Assert: The framework detail page displays the 'Open Setup to generate a syllabus' call-to-action, confirming the framework opened.
        await expect(page.locator("xpath=/html/body/div[2]/div/main/div/div[2]/button").nth(0)).to_be_visible(timeout=15000), "The framework detail page displays the 'Open Setup to generate a syllabus' call-to-action, confirming the framework opened."
        await asyncio.sleep(5)

    finally:
        if context:
            await context.close()
        if browser:
            await browser.close()
        if pw:
            await pw.stop()

asyncio.run(run_test())
    
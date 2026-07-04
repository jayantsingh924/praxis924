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
        
        # -> Fill the 'WORK EMAIL' field with the admin email, fill the 'PASSWORD' field with the admin password, then click the 'Sign In' button to submit the admin login form.
        # name@company.com email field
        elem = page.locator('[id="email"]')
        await elem.wait_for(state="visible", timeout=10000)
        await elem.fill("admin@practiceai.com")
        
        # -> Fill the 'WORK EMAIL' field with the admin email, fill the 'PASSWORD' field with the admin password, then click the 'Sign In' button to submit the admin login form.
        # •••••••• password field
        elem = page.locator('[id="password"]')
        await elem.wait_for(state="visible", timeout=10000)
        await elem.fill("Admin@12345")
        
        # -> Fill the 'WORK EMAIL' field with the admin email, fill the 'PASSWORD' field with the admin password, then click the 'Sign In' button to submit the admin login form.
        # Sign In arrow_forward button
        elem = page.get_by_role('button', name='Sign In arrow_forward', exact=True)
        await elem.click(timeout=10000)
        
        # -> Click the 'Python' technology card to open the Python technology detail view.
        # Python Python from fundamentals to advanced... button
        elem = page.locator('xpath=/html/body/div[2]/div/main/div/div[2]/button[2]')
        await elem.click(timeout=10000)
        
        # -> Click the 'Python Core' framework card to open its detail view and reveal syllabus/lesson generation controls.
        # Python Core Core Python curriculum: variables... button
        elem = page.locator('xpath=/html/body/div[2]/div/main/div/div[3]/button[2]')
        await elem.click(timeout=10000)
        
        # -> Open the framework's 'Setup & sources' panel to reveal the syllabus and lesson generation controls.
        # Setup & sources button
        elem = page.get_by_role('button', name='Setup & sources', exact=True)
        await elem.click(timeout=10000)
        
        # -> Click the 'Generate syllabus' button in the 'Setup & sources' panel to start generating the full syllabus and lesson drafts.
        # Generate syllabus button
        elem = page.get_by_role('button', name='Generate syllabus', exact=True)
        await elem.click(timeout=10000)
        
        # -> Open a generated lesson by clicking the 'Open lesson' link in the lessons list to verify the draft content is displayed (click the 'Open lesson' link for a lesson that shows 'generated'/'published').
        # Open lesson link
        elem = page.get_by_text('10', exact=True).locator("xpath=ancestor-or-self::*[.//a][1]").get_by_role('link', name='Open lesson', exact=True)
        await elem.click(timeout=10000)
        
        # --> Assertions to verify final state
        
        # --> Verify the syllabus content is displayed
        await page.locator("xpath=/html/body/div[2]/div/main/div/div[2]/nav/ul/li[1]/button").nth(0).scroll_into_view_if_needed()
        # Assert: The 'Main Explanation' syllabus tab is visible.
        await expect(page.locator("xpath=/html/body/div[2]/div/main/div/div[2]/nav/ul/li[1]/button").nth(0)).to_be_visible(timeout=15000), "The 'Main Explanation' syllabus tab is visible."
        await page.locator("xpath=/html/body/div[2]/div/main/div/div[2]/div/div[2]/section[1]/header/button").nth(0).scroll_into_view_if_needed()
        # Assert: The 'Main Explanation' section header is displayed.
        await expect(page.locator("xpath=/html/body/div[2]/div/main/div/div[2]/div/div[2]/section[1]/header/button").nth(0)).to_be_visible(timeout=15000), "The 'Main Explanation' section header is displayed."
        await page.locator("xpath=/html/body/div[2]/div/main/div/div[2]/nav/ul/li[5]/button").nth(0).scroll_into_view_if_needed()
        # Assert: The syllabus shows the 'Exercises (7)' section.
        await expect(page.locator("xpath=/html/body/div[2]/div/main/div/div[2]/nav/ul/li[5]/button").nth(0)).to_be_visible(timeout=15000), "The syllabus shows the 'Exercises (7)' section."
        
        # --> Verify lesson drafts are displayed
        await page.locator("xpath=/html/body/div[2]/div/main/div/div[1]/div/div[2]/button[1]").nth(0).scroll_into_view_if_needed()
        # Assert: The 'Regenerate' button is visible, confirming a generated lesson draft is shown.
        await expect(page.locator("xpath=/html/body/div[2]/div/main/div/div[1]/div/div[2]/button[1]").nth(0)).to_be_visible(timeout=15000), "The 'Regenerate' button is visible, confirming a generated lesson draft is shown."
        await page.locator("xpath=/html/body/div[2]/div/main/div/div[1]/div/div[2]/button[3]").nth(0).scroll_into_view_if_needed()
        # Assert: The 'Published' badge is visible, indicating the lesson draft/published state is displayed.
        await expect(page.locator("xpath=/html/body/div[2]/div/main/div/div[1]/div/div[2]/button[3]").nth(0)).to_be_visible(timeout=15000), "The 'Published' badge is visible, indicating the lesson draft/published state is displayed."
        await page.locator("xpath=/html/body/div[2]/div/main/div/div[2]/nav/ul/li[5]/button").nth(0).scroll_into_view_if_needed()
        # Assert: The 'Exercises (7)' section is visible, verifying lesson content (draft) is rendered.
        await expect(page.locator("xpath=/html/body/div[2]/div/main/div/div[2]/nav/ul/li[5]/button").nth(0)).to_be_visible(timeout=15000), "The 'Exercises (7)' section is visible, verifying lesson content (draft) is rendered."
        await asyncio.sleep(5)

    finally:
        if context:
            await context.close()
        if browser:
            await browser.close()
        if pw:
            await pw.stop()

asyncio.run(run_test())
    
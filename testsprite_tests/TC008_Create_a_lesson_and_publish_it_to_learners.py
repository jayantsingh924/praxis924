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
        
        # -> Open the login page at /login (navigate to the site's Sign In / login page) so admin credentials can be entered.
        await page.goto("http://localhost:3000/login")
        try:
            await page.wait_for_load_state("domcontentloaded", timeout=5000)
        except Exception:
            pass
        
        # -> Fill the 'WORK EMAIL' field with admin@practiceai.com, fill the 'PASSWORD' field with Admin@12345, then click the 'Sign In' button to log in as admin.
        # name@company.com email field
        elem = page.locator('[id="email"]')
        await elem.wait_for(state="visible", timeout=10000)
        await elem.fill("admin@practiceai.com")
        
        # -> Fill the 'WORK EMAIL' field with admin@practiceai.com, fill the 'PASSWORD' field with Admin@12345, then click the 'Sign In' button to log in as admin.
        # •••••••• password field
        elem = page.locator('[id="password"]')
        await elem.wait_for(state="visible", timeout=10000)
        await elem.fill("Admin@12345")
        
        # -> Fill the 'WORK EMAIL' field with admin@practiceai.com, fill the 'PASSWORD' field with Admin@12345, then click the 'Sign In' button to log in as admin.
        # Sign In arrow_forward button
        elem = page.get_by_role('button', name='Sign In arrow_forward', exact=True)
        await elem.click(timeout=10000)
        
        # -> Open the 'Python' technology card in the Admin Console to view its frameworks and lessons.
        # Python Python from fundamentals to advanced... button
        elem = page.locator('xpath=/html/body/div[2]/div/main/div/div[2]/button[2]')
        await elem.click(timeout=10000)
        
        # -> Click the 'Python Core' card to open its framework details and view the list of content items or controls for lesson generation.
        # Python Core Core Python curriculum: variables... button
        elem = page.locator('xpath=/html/body/div[2]/div/main/div/div[3]/button[2]')
        await elem.click(timeout=10000)
        
        # -> Open the 'Introduction to Python' lesson by clicking the 'Open lesson' control for that lesson to inspect generated sections and publish controls.
        # Open lesson link
        elem = page.get_by_text('1', exact=True).locator("xpath=ancestor-or-self::*[.//a][1]").get_by_role('link', name='Open lesson', exact=True)
        await elem.click(timeout=10000)
        
        # -> Open the learner-facing view by clicking the 'Learner view' link and verify that the 'Introduction to Python' lesson appears in the learner library.
        # Learner view link
        elem = page.get_by_role('link', name='Learner view', exact=True)
        await elem.click(timeout=10000)
        
        # -> Open the learner library by clicking the 'Browse Lessons' button on the learner dashboard, then search for the 'Introduction to Python' lesson in the library.
        # Browse Lessons Structured lessons, basics to... button
        elem = page.get_by_role('button', name='Browse Lessons Structured lessons, basics to advanced', exact=True)
        await elem.click(timeout=10000)
        
        # -> Click the 'Python' technology card on the Learn page to open its lessons and then look for the 'Introduction to Python' lesson in the learner-facing lesson list.
        # Python Python from fundamentals to advanced... button
        elem = page.get_by_role('button', name='Python Python from fundamentals to advanced metaprogramming, concurrency, and design patterns.', exact=True)
        await elem.click(timeout=10000)
        
        # -> Click the 'Python Core' technology card on the learner-facing Python page to open its lessons and find the 'Introduction to Python' lesson.
        # Python Core Core Python curriculum: variables... button
        elem = page.get_by_role('button', name='Python Core Core Python curriculum: variables, OOP, decorators, generators, async, and more.', exact=True)
        await elem.click(timeout=10000)
        
        # --> Assertions to verify final state
        
        # --> Verify the lesson is published
        # Assert: The learner library shows 'Introduction to Python', indicating the lesson is published.
        await expect(page.locator("xpath=/html/body/div[2]/div/main/div/div[2]/div[3]/div[1]/div[2]/button").nth(0)).to_contain_text("Introduction to Python", timeout=15000), "The learner library shows 'Introduction to Python', indicating the lesson is published."
        
        # --> Verify the lesson appears in the learner library
        # Assert: The 'Introduction to Python' lesson is visible in the learner library.
        await expect(page.locator("xpath=/html/body/div[2]/div/main/div/div[2]/div[3]/div[1]/div[2]/button").nth(0)).to_contain_text("Introduction to Python", timeout=15000), "The 'Introduction to Python' lesson is visible in the learner library."
        await asyncio.sleep(5)

    finally:
        if context:
            await context.close()
        if browser:
            await browser.close()
        if pw:
            await pw.stop()

asyncio.run(run_test())
    
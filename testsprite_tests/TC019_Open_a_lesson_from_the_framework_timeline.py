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
        
        # -> Click the 'Sign In' link to open the login page.
        # Sign In link
        elem = page.get_by_role('link', name='Sign In', exact=True)
        await elem.click(timeout=10000)
        
        # -> Fill the Work Email field with 'example@gmail.com', fill the Password field with 'password123', then click the 'Sign In' button to submit the form.
        # name@company.com email field
        elem = page.locator('[id="email"]')
        await elem.wait_for(state="visible", timeout=10000)
        await elem.fill("example@gmail.com")
        
        # -> Fill the Work Email field with 'example@gmail.com', fill the Password field with 'password123', then click the 'Sign In' button to submit the form.
        # •••••••• password field
        elem = page.locator('[id="password"]')
        await elem.wait_for(state="visible", timeout=10000)
        await elem.fill("password123")
        
        # -> Fill the Work Email field with 'example@gmail.com', fill the Password field with 'password123', then click the 'Sign In' button to submit the form.
        # Sign In arrow_forward button
        elem = page.get_by_role('button', name='Sign In arrow_forward', exact=True)
        await elem.click(timeout=10000)
        
        # -> Click the 'Create Account' link to open the registration / sign-up page so a new learner can be created.
        # Create Account link
        elem = page.get_by_role('link', name='Create Account', exact=True)
        await elem.click(timeout=10000)
        
        # -> Fill the 'Full Name' field with a display name, the 'Email' field with a unique test email, the 'Password' field with a valid password, then click the 'Create account & continue' button to register a new learner.
        # e.g. Jayant Singh text field
        elem = page.locator('[id="full_name"]')
        await elem.wait_for(state="visible", timeout=10000)
        await elem.fill("Test Learner")
        
        # -> Fill the 'Full Name' field with a display name, the 'Email' field with a unique test email, the 'Password' field with a valid password, then click the 'Create account & continue' button to register a new learner.
        # you@example.com email field
        elem = page.locator('[id="email"]')
        await elem.wait_for(state="visible", timeout=10000)
        await elem.fill("testlearner+20260625@example.com")
        
        # -> Fill the 'Full Name' field with a display name, the 'Email' field with a unique test email, the 'Password' field with a valid password, then click the 'Create account & continue' button to register a new learner.
        # At least 8 characters password field
        elem = page.locator('[id="password"]')
        await elem.wait_for(state="visible", timeout=10000)
        await elem.fill("password123")
        
        # -> Fill the 'Full Name' field with a display name, the 'Email' field with a unique test email, the 'Password' field with a valid password, then click the 'Create account & continue' button to register a new learner.
        # Create account & continue arrow_forward button
        elem = page.get_by_role('button', name='Create account & continue arrow_forward', exact=True)
        await elem.click(timeout=10000)
        
        # -> Select the 'Skill Enhancement' option on the onboarding page, then click the 'Continue' button to proceed to the app (reach the learning/catalog area).
        # Skill Enhancement Go deeper in a technology you... button
        elem = page.get_by_role('button', name='Skill Enhancement Go deeper in a technology you already use.', exact=True)
        await elem.click(timeout=10000)
        
        # -> Select the 'Skill Enhancement' option on the onboarding page, then click the 'Continue' button to proceed to the app (reach the learning/catalog area).
        # Continue button
        elem = page.get_by_role('button', name='Continue', exact=True)
        await elem.click(timeout=10000)
        
        # -> Select the 'Fresher' experience option on the 'Tell us about you' onboarding card, then click the 'Continue' button to advance to the next onboarding step.
        # Fresher button
        elem = page.get_by_role('button', name='Fresher', exact=True)
        await elem.click(timeout=10000)
        
        # -> Select the 'Fresher' experience option on the 'Tell us about you' onboarding card, then click the 'Continue' button to advance to the next onboarding step.
        # Continue button
        elem = page.get_by_role('button', name='Continue', exact=True)
        await elem.click(timeout=10000)
        
        # -> Select the 'Python' track on the onboarding card, then click the 'Continue' button to advance to the next onboarding step or the learning area.
        # Python Python from fundamentals to advanced... button
        elem = page.get_by_role('button', name='Python Python from fundamentals to advanced metaprogramming, concurrency, and design patterns.', exact=True)
        await elem.click(timeout=10000)
        
        # -> Select the 'Python' track on the onboarding card, then click the 'Continue' button to advance to the next onboarding step or the learning area.
        # Continue button
        elem = page.get_by_role('button', name='Continue', exact=True)
        await elem.click(timeout=10000)
        
        # -> Select the 'Core Concepts' priority option on the onboarding card, then click the 'Continue' button to proceed into the app and reach the learning/catalog area.
        # Core Concepts button
        elem = page.get_by_role('button', name='Core Concepts', exact=True)
        await elem.click(timeout=10000)
        
        # -> Select the 'Core Concepts' priority option on the onboarding card, then click the 'Continue' button to proceed into the app and reach the learning/catalog area.
        # Continue button
        elem = page.get_by_role('button', name='Continue', exact=True)
        await elem.click(timeout=10000)
        
        # -> Click the 'Continue' button on the onboarding page to finish onboarding and enter the learning/catalog area.
        # Continue button
        elem = page.get_by_role('button', name='Continue', exact=True)
        await elem.click(timeout=10000)
        
        # -> Click the 'Complete Setup' button to finish onboarding and enter the learning/catalog area.
        # Complete Setup button
        elem = page.get_by_role('button', name='Complete Setup', exact=True)
        await elem.click(timeout=10000)
        
        # -> Click the 'View My Roadmap' button to enter the learning/catalog area and reveal published technologies.
        # View My Roadmap button
        elem = page.get_by_role('button', name='View My Roadmap', exact=True)
        await elem.click(timeout=10000)
        
        # -> Open the 'Week 01: FastAPI' framework by clicking the week header, then click the 'Study Now' button on the 'Introduction to FastAPI' lesson to open the lesson viewer.
        # Week 01: FastAPI 8 lessons to master ~3h 0 / 8... button
        elem = page.get_by_role('button', name='Week 01: FastAPI 8 lessons to master ~3h 0 / 8 done', exact=True)
        await elem.click(timeout=10000)
        
        # -> Open the 'Week 01: FastAPI' framework by clicking the week header, then click the 'Study Now' button on the 'Introduction to FastAPI' lesson to open the lesson viewer.
        # Study Now button
        elem = page.locator("xpath=/html/body/div[3]/div/main/div/div[2]/div[1]/div/div[1]/button").nth(0)
        await elem.click(timeout=10000)
        
        # -> Click the 'WEEK 01: FASTAPI' card (the 'Week 01: FASTAPI' week card) to open the framework page or expand its lesson timeline so lessons including 'Introduction to FastAPI' become accessible.
        # Week 01: FastAPI 8 lessons to master ~3h 0 / 8... button
        elem = page.get_by_role('button', name='Week 01: FastAPI 8 lessons to master ~3h 0 / 8 done', exact=True)
        await elem.click(timeout=10000)
        
        # -> Click the 'Study Now' button for the 'Introduction to FastAPI' lesson to open the lesson viewer and then verify the lesson viewer is displayed.
        # Study Now button
        elem = page.locator('xpath=/html/body/div[2]/div/main/div/div[2]/div/div/div/button')
        await elem.click(timeout=10000)
        
        # --> Assertions to verify final state
        
        # --> Verify the lesson viewer is displayed
        # Assert: The URL contains /learn/lessons, indicating a lesson page is open.
        await expect(page).to_have_url(re.compile("learn/lessons"), timeout=15000), "The URL contains /learn/lessons, indicating a lesson page is open."
        await page.locator("xpath=/html/body/div[2]/div/main/div/div[1]/div[1]/div[2]/div/button[1]").nth(0).scroll_into_view_if_needed()
        # Assert: The 'Mark complete' button is visible in the lesson viewer.
        await expect(page.locator("xpath=/html/body/div[2]/div/main/div/div[1]/div[1]/div[2]/div/button[1]").nth(0)).to_be_visible(timeout=15000), "The 'Mark complete' button is visible in the lesson viewer."
        await page.locator("xpath=/html/body/div[2]/div/main/div/div[1]/div[1]/div[2]/button").nth(0).scroll_into_view_if_needed()
        # Assert: The 'Back' button is visible in the lesson viewer.
        await expect(page.locator("xpath=/html/body/div[2]/div/main/div/div[1]/div[1]/div[2]/button").nth(0)).to_be_visible(timeout=15000), "The 'Back' button is visible in the lesson viewer."
        await asyncio.sleep(5)

    finally:
        if context:
            await context.close()
        if browser:
            await browser.close()
        if pw:
            await pw.stop()

asyncio.run(run_test())
    
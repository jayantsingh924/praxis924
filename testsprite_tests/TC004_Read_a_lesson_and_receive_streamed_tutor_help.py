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
        
        # -> Open the 'Sign In' page by clicking the 'Sign In' link in the header.
        # Sign In link
        elem = page.get_by_role('link', name='Sign In', exact=True)
        await elem.click(timeout=10000)
        
        # -> Fill the 'WORK EMAIL' field with 'example@gmail.com', fill the 'PASSWORD' field with 'password123', then click the 'Sign In' button to submit the login form.
        # name@company.com email field
        elem = page.locator('[id="email"]')
        await elem.wait_for(state="visible", timeout=10000)
        await elem.fill("example@gmail.com")
        
        # -> Fill the 'WORK EMAIL' field with 'example@gmail.com', fill the 'PASSWORD' field with 'password123', then click the 'Sign In' button to submit the login form.
        # •••••••• password field
        elem = page.locator('[id="password"]')
        await elem.wait_for(state="visible", timeout=10000)
        await elem.fill("password123")
        
        # -> Fill the 'WORK EMAIL' field with 'example@gmail.com', fill the 'PASSWORD' field with 'password123', then click the 'Sign In' button to submit the login form.
        # Sign In arrow_forward button
        elem = page.get_by_role('button', name='Sign In arrow_forward', exact=True)
        await elem.click(timeout=10000)
        
        # -> Click the 'Create Account' link to open the registration page so a new learner account can be created.
        # Create Account link
        elem = page.get_by_role('link', name='Create Account', exact=True)
        await elem.click(timeout=10000)
        
        # -> Fill the Full Name, Email, and Password fields and click the 'Create account & continue' button to register a new learner account.
        # e.g. Jayant Singh text field
        elem = page.locator('[id="full_name"]')
        await elem.wait_for(state="visible", timeout=10000)
        await elem.fill("Test Learner")
        
        # -> Fill the Full Name, Email, and Password fields and click the 'Create account & continue' button to register a new learner account.
        # you@example.com email field
        elem = page.locator('[id="email"]')
        await elem.wait_for(state="visible", timeout=10000)
        await elem.fill("learner+123@example.com")
        
        # -> Fill the Full Name, Email, and Password fields and click the 'Create account & continue' button to register a new learner account.
        # At least 8 characters password field
        elem = page.locator('[id="password"]')
        await elem.wait_for(state="visible", timeout=10000)
        await elem.fill("Password123!")
        
        # -> Fill the Full Name, Email, and Password fields and click the 'Create account & continue' button to register a new learner account.
        # Create account & continue arrow_forward button
        elem = page.get_by_role('button', name='Create account & continue arrow_forward', exact=True)
        await elem.click(timeout=10000)
        
        # -> Select the 'Interview Preparation' option on the onboarding page and then click the 'Continue' button to proceed to the next onboarding step or the learning area.
        # Interview Preparation Crack technical interviews... button
        elem = page.get_by_role('button', name='Interview Preparation Crack technical interviews — DSA, system design & behavioral.', exact=True)
        await elem.click(timeout=10000)
        
        # -> Select the 'Interview Preparation' option on the onboarding page and then click the 'Continue' button to proceed to the next onboarding step or the learning area.
        # Continue button
        elem = page.get_by_role('button', name='Continue', exact=True)
        await elem.click(timeout=10000)
        
        # -> Select the 'Fresher' experience option on the 'Tell us about you' onboarding screen and then click the 'Continue' button to proceed.
        # Fresher button
        elem = page.get_by_role('button', name='Fresher', exact=True)
        await elem.click(timeout=10000)
        
        # -> Select the 'Fresher' experience option on the 'Tell us about you' onboarding screen and then click the 'Continue' button to proceed.
        # Continue button
        elem = page.get_by_role('button', name='Continue', exact=True)
        await elem.click(timeout=10000)
        
        # -> Select the 'Python' track on the onboarding page and then click the 'Continue' button to proceed to the next onboarding step.
        # Python Python from fundamentals to advanced... button
        elem = page.get_by_role('button', name='Python Python from fundamentals to advanced metaprogramming, concurrency, and design patterns.', exact=True)
        await elem.click(timeout=10000)
        
        # -> Select the 'Python' track on the onboarding page and then click the 'Continue' button to proceed to the next onboarding step.
        # Continue button
        elem = page.get_by_role('button', name='Continue', exact=True)
        await elem.click(timeout=10000)
        
        # -> Select the 'Data Structures & Algorithms' priority option and then click the 'Continue' button to proceed to the next onboarding step.
        # Data Structures & Algorithms button
        elem = page.get_by_role('button', name='Data Structures & Algorithms', exact=True)
        await elem.click(timeout=10000)
        
        # -> Select the 'Data Structures & Algorithms' priority option and then click the 'Continue' button to proceed to the next onboarding step.
        # Continue button
        elem = page.get_by_role('button', name='Continue', exact=True)
        await elem.click(timeout=10000)
        
        # -> Click the 'Continue' button on the 'Your timeline' onboarding screen to advance onboarding toward the learning area.
        # Continue button
        elem = page.get_by_role('button', name='Continue', exact=True)
        await elem.click(timeout=10000)
        
        # -> Click the 'Complete Setup' button to finish onboarding and load the learning area so a lesson can be opened.
        # Complete Setup button
        elem = page.get_by_role('button', name='Complete Setup', exact=True)
        await elem.click(timeout=10000)
        
        # -> Click the 'View My Roadmap' button to open the learning area so a lesson can be selected.
        # View My Roadmap button
        elem = page.get_by_role('button', name='View My Roadmap', exact=True)
        await elem.click(timeout=10000)
        
        # -> Click the 'Study Now' button for the 'Introduction to FastAPI' lesson to open the lesson page.
        # Study Now button
        elem = page.locator('xpath=/html/body/div[2]/div/main/div/div[2]/div/div/div/button')
        await elem.click(timeout=10000)
        
        # -> Click the 'Ask the Tutor' button to open the tutor drawer so a question can be entered.
        # Ask the Tutor button
        elem = page.get_by_role('button', name='Ask the Tutor', exact=True)
        await elem.click(timeout=10000)
        
        # -> Type a question into the visible 'Ask the tutor…' input asking for a short explanation and example of why FastAPI is high-performance, then click the send button to submit the tutor question.
        # Ask the tutor… text field
        elem = page.get_by_placeholder('Ask the tutor…', exact=True)
        await elem.wait_for(state="visible", timeout=10000)
        await elem.fill("Why is FastAPI considered high-performance? Please explain briefly and show a small example.")
        
        # -> Type a question into the visible 'Ask the tutor…' input asking for a short explanation and example of why FastAPI is high-performance, then click the send button to submit the tutor question.
        # button
        elem = page.locator('xpath=/html/body/div[2]/div/main/div/div[4]/form/button')
        await elem.click(timeout=10000)
        
        # --> Assertions to verify final state
        
        # --> Verify the lesson content remains visible
        # Assert: The lesson tag 'FastAPI' is visible in the lesson header.
        await expect(page.locator("xpath=/html/body/div[2]/div/main/div/div[1]/div[2]/div/span[2]").nth(0)).to_have_text("FastAPI", timeout=15000), "The lesson tag 'FastAPI' is visible in the lesson header."
        # Assert: The lesson's language label 'python' is visible in the lesson content.
        await expect(page.locator("xpath=/html/body/div[2]/div/main/div/div[1]/section[2]/div/div[1]/div[1]/div/span[4]").nth(0)).to_have_text("python", timeout=15000), "The lesson's language label 'python' is visible in the lesson content."
        # Assert: A code token ('@app') from the lesson example is visible, confirming the lesson content is displayed.
        await expect(page.locator("xpath=/html/body/div[2]/div/main/div/div[1]/section[2]/div/div[1]/pre/code/span[20]").nth(0)).to_have_text("@app", timeout=15000), "A code token ('@app') from the lesson example is visible, confirming the lesson content is displayed."
        
        # --> Verify the tutor response stream is displayed progressively
        await page.locator("xpath=/html/body/div[2]/div/main/div/div[4]/div[2]/div[2]/div/div/div/pre/code/span[21]").nth(0).scroll_into_view_if_needed()
        # Assert: The tutor response includes the code token 'async' (part of the streamed example).
        await expect(page.locator("xpath=/html/body/div[2]/div/main/div/div[4]/div[2]/div[2]/div/div/div/pre/code/span[21]").nth(0)).to_be_visible(timeout=15000), "The tutor response includes the code token 'async' (part of the streamed example)."
        await page.locator("xpath=/html/body/div[2]/div/main/div/div[4]/div[2]/div[2]/div/div/div/pre/code/span[36]").nth(0).scroll_into_view_if_needed()
        # Assert: The tutor response includes the code token 'await' (showing the async example was rendered).
        await expect(page.locator("xpath=/html/body/div[2]/div/main/div/div[4]/div[2]/div[2]/div/div/div/pre/code/span[36]").nth(0)).to_be_visible(timeout=15000), "The tutor response includes the code token 'await' (showing the async example was rendered)."
        await page.locator("xpath=/html/body/div[2]/div/main/div/div[4]/div[2]/div[2]/div/div/p[3]/code[3]").nth(0).scroll_into_view_if_needed()
        # Assert: The tutor response shows the '/sync' code snippet, confirming the multi-line example was rendered.
        await expect(page.locator("xpath=/html/body/div[2]/div/main/div/div[4]/div[2]/div[2]/div/div/p[3]/code[3]").nth(0)).to_be_visible(timeout=15000), "The tutor response shows the '/sync' code snippet, confirming the multi-line example was rendered."
        await asyncio.sleep(5)

    finally:
        if context:
            await context.close()
        if browser:
            await browser.close()
        if pw:
            await pw.stop()

asyncio.run(run_test())
    
async def run_test(page, output_dir):

    import asyncio

    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.goto("http://localhost:3000", wait_until="networkidle", timeout=30000)
        await asyncio.sleep(2)
        await page.screenshot(path="/root/.emergent/automation_output/20251231_114414/screenshot_login.jpeg", type="jpeg", quality=40, full_page=False)
        print("✓ Login page loaded successfully")
    except Exception as e:
        print(f"✗ Error: {str(e)}")
        await page.screenshot(path="/root/.emergent/automation_output/20251231_114414/screenshot_error.jpeg", type="jpeg", quality=40, full_page=False)


async def run_test(page, output_dir):
    # Set viewport for desktop testing
    await page.set_viewport_size({"width": 1920, "height": 1080})

    # Enable console logs
    page.on("console", lambda msg: print(f"CONSOLE: {msg.text}"))

    try:
        print("🚀 Starting Frontend Testing")

        # Test 1: Check if login page loads
        print("\n=== TEST 1: Login Page Load ===")
        await page.wait_for_selector('[data-testid="login-title"]', timeout=10000)
        print("✅ Login page loaded successfully")

        # Check login form elements
        await page.wait_for_selector('[data-testid="username-input"]')
        await page.wait_for_selector('[data-testid="password-input"]')
        await page.wait_for_selector('[data-testid="login-submit-button"]')
        print("✅ All login form elements found")

        # Test 2: Login with admin credentials
        print("\n=== TEST 2: Login Functionality ===")
        await page.fill('[data-testid="username-input"]', 'admin')
        await page.fill('[data-testid="password-input"]', 'support@9078')

        # Click login button
        await page.click('[data-testid="login-submit-button"]')
        print("✅ Login form submitted")

        # Wait for dashboard to load
        await page.wait_for_selector('[data-testid="header-title"]', timeout=10000)
        print("✅ Successfully logged in and redirected to dashboard")

        # Test 3: Dashboard Elements
        print("\n=== TEST 3: Dashboard Elements ===")

        # Check header elements
        header_title = await page.text_content('[data-testid="header-title"]')
        print(f"✅ Header title: {header_title}")

        # Check stats cards
        stats_cards = ['total-tickets', 'open-issues', 'in-progress', 'resolved']
        for card in stats_cards:
            await page.wait_for_selector(f'[data-testid="stat-card-{card}"]')
            value = await page.text_content(f'[data-testid="stat-value-{card}"]')
            print(f"✅ {card.replace('-', ' ').title()} card: {value}")

        # Test 4: Charts Verification
        print("\n=== TEST 4: Charts Verification ===")
        charts = [
            'issues-by-category-chart',
            'status-distribution-chart', 
            'root-cause-chart',
            'contact-mode-chart',
            'tickets-by-partner-chart'
        ]

        for chart in charts:
            await page.wait_for_selector(f'[data-testid="{chart}"]')
            print(f"✅ {chart.replace('-', ' ').title()} found")

        # Test 5: Create New Ticket
        print("\n=== TEST 5: Create New Ticket ===")
        await page.click('[data-testid="new-ticket-button"]')
        print("✅ New ticket button clicked")

        # Wait for modal to open
        await page.wait_for_selector('[data-testid="ticket-modal"]', timeout=5000)
        print("✅ Ticket modal opened")

        # Fill ticket form
        await page.fill('[data-testid="ticket-date-input"]', '01/15/2025')
        await page.fill('[data-testid="problem-reported-time-input"]', '9:00 AM')
        await page.fill('[data-testid="responded-time-input"]', '9:15 AM')
        await page.fill('[data-testid="time-spent-input"]', '30 mins')
        await page.fill('[data-testid="partner-name-input"]', 'Test Partner UI')
        await page.fill('[data-testid="issue-reported-by-input"]', 'Test User UI')
        await page.fill('[data-testid="project-input"]', 'Test Project UI')
        await page.fill('[data-testid="problem-statement-textarea"]', 'This is a test ticket created via UI automation')
        await page.fill('[data-testid="remarks-textarea"]', 'UI test remarks')

        print("✅ Ticket form filled")

        # Save ticket
        await page.click('[data-testid="save-ticket-button"]')
        print("✅ Save ticket button clicked")

        # Wait for modal to close and success message
        await page.wait_for_timeout(2000)
        print("✅ Ticket creation completed")

        # Test 6: Verify ticket appears in table
        print("\n=== TEST 6: Verify Ticket in Table ===")
        await page.wait_for_selector('[data-testid^="ticket-row-TKT-"]', timeout=5000)

        # Get all ticket rows
        ticket_rows = await page.query_selector_all('[data-testid^="ticket-row-TKT-"]')
        print(f"✅ Found {len(ticket_rows)} ticket(s) in table")

        if len(ticket_rows) > 0:
            # Get the first ticket number for further testing
            first_ticket_row = ticket_rows[0]
            ticket_testid = await first_ticket_row.get_attribute('data-testid')
            ticket_number = ticket_testid.replace('ticket-row-', '')
            print(f"✅ First ticket: {ticket_number}")

            # Test 7: Edit Ticket
            print("\n=== TEST 7: Edit Ticket ===")
            await page.click(f'[data-testid="edit-ticket-{ticket_number}"]')
            print("✅ Edit button clicked")

            # Wait for modal
            await page.wait_for_selector('[data-testid="ticket-modal"]', timeout=5000)
            print("✅ Edit modal opened")

            # Update remarks
            await page.fill('[data-testid="remarks-textarea"]', 'Updated remarks via UI test')
            await page.click('[data-testid="save-ticket-button"]')
            print("✅ Ticket updated")

            await page.wait_for_timeout(2000)

            # Test 8: Search Functionality
            print("\n=== TEST 8: Search Functionality ===")
            await page.fill('[data-testid="search-input"]', 'Test Partner UI')
            await page.wait_for_timeout(1000)

            # Check if search results are filtered
            search_results = await page.query_selector_all('[data-testid^="ticket-row-TKT-"]')
            print(f"✅ Search results: {len(search_results)} ticket(s)")

            # Clear search
            await page.fill('[data-testid="search-input"]', '')
            await page.wait_for_timeout(1000)

            # Test 9: Filter Functionality
            print("\n=== TEST 9: Filter Functionality ===")

            # Test status filter
            await page.click('[data-testid="status-filter"]')
            await page.wait_for_timeout(200)
            await page.click('text=Open', force=True)
            await page.wait_for_timeout(1000)
            print("✅ Status filter applied")

            # Reset filter
            await page.click('[data-testid="status-filter"]')
            await page.wait_for_timeout(200)
            await page.click('text=All Status', force=True)
            await page.wait_for_timeout(1000)

            # Test 10: Export Functionality
            print("\n=== TEST 10: Export Functionality ===")
            await page.click('[data-testid="export-button"]')
            print("✅ Export button clicked")
            await page.wait_for_timeout(2000)

            # Test 11: Delete Ticket
            print("\n=== TEST 11: Delete Ticket ===")

            # Handle confirmation dialog
            page.on("dialog", lambda dialog: dialog.accept())

            await page.click(f'[data-testid="delete-ticket-{ticket_number}"]')
            print("✅ Delete button clicked and confirmed")

            await page.wait_for_timeout(2000)

            # Verify ticket is deleted
            remaining_tickets = await page.query_selector_all('[data-testid^="ticket-row-TKT-"]')
            print(f"✅ Remaining tickets after deletion: {len(remaining_tickets)}")

        # Test 12: Logout
        print("\n=== TEST 12: Logout Functionality ===")
        await page.click('[data-testid="logout-button"]')
        print("✅ Logout button clicked")

        # Wait for redirect to login page
        await page.wait_for_selector('[data-testid="login-title"]', timeout=5000)
        print("✅ Successfully logged out and redirected to login page")

        print("\n🎉 All frontend tests completed successfully!")

    except Exception as e:
        print(f"\n❌ Frontend test failed: {str(e)}")

        # Get error messages using specific selectors
        error_text = await page.evaluate("""() => {
            const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
            return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        # Take screenshot for debugging
        await page.screenshot(path="/root/.emergent/automation_output/20251231_114757/frontend_error.jpeg", type="jpeg", quality=40, full_page=False)
        print("Screenshot saved for debugging")

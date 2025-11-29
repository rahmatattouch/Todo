from playwright.sync_api import sync_playwright
import pytest
import json
import time

# Mock task data for testing
MOCK_TASKS = [
    {
        "_id": "task1",
        "title": "Complete Project Documentation",
        "description": "Finish writing the technical documentation for the project",
        "startDate": "2025-04-10T00:00:00.000Z",
        "endDate": "2025-04-15T00:00:00.000Z",
        "status": "STARTED"
    },
    {
        "_id": "task2",
        "title": "Deploy Application",
        "description": "Deploy the application to production",
        "startDate": "2025-04-16T00:00:00.000Z",
        "endDate": "2025-04-18T00:00:00.000Z",
        "status": "UPCOMING"
    }
]

# Create our own page fixture
@pytest.fixture
def page():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()
        
        # Set up mock API responses
        page.route("/api/tasks", lambda route: route.fulfill(
            status=200,
            body=json.dumps(MOCK_TASKS),
            headers={"Content-Type": "application/json"}
        ))
        
        page.route("/api/tasks/*", lambda route: route.fulfill(
            status=200,
            body=json.dumps({"success": True}),
            headers={"Content-Type": "application/json"}
        ))
        
        yield page
        
        # Clean up
        context.close()
        browser.close()

class TestTaskComponents:
    def test_task_list_rendering(self, page):
        """Test that TaskList component renders tasks correctly"""
        # Navigate to the page with TaskList component
        page.goto("http://localhost:3000/dashboard")
        
        # Check if tasks are rendered
        task_cards = page.locator(".card").all()
        assert len(task_cards) == len(MOCK_TASKS), "Should render all tasks as cards"
        
        # Check if first task title is displayed
        first_task_title = page.locator(".card").first.locator(".text-lg").text_content()
        assert MOCK_TASKS[0]["title"] in first_task_title, "Task title should be displayed"
        
        # Check if status badge is displayed
        status_badge = page.locator(".card").first.locator(".badge").text_content()
        assert MOCK_TASKS[0]["status"] in status_badge, "Task status should be displayed"
        
        print(" TaskList component renders correctly")

    def test_tasks_table_rendering(self, page):
        """Test that TasksTable component renders tasks correctly"""
        # Navigate to the page with TasksTable component
        page.goto("http://localhost:3000/dashboard/table")
        
        # Check if table rows are rendered
        table_rows = page.locator("tbody tr").all()
        assert len(table_rows) == len(MOCK_TASKS), "Should render all tasks as table rows"
        
        # Check if first task title is displayed in the table
        first_row_title = page.locator("tbody tr").first.locator("td").first.text_content()
        assert MOCK_TASKS[0]["title"] in first_row_title, "Task title should be displayed in table"
        
        print(" TasksTable component renders correctly")
    
    def test_task_deletion(self, page):
        """Test task deletion functionality in TasksTable"""
        # Navigate to the page with TasksTable
        page.goto("http://localhost:3000/dashboard/table")
        
        # Count initial number of rows
        initial_row_count = len(page.locator("tbody tr").all())
        
        # Click on the actions menu for the first task
        page.locator("tbody tr").first.locator("button").click()
        
        # Click on the delete option
        page.locator("text=Delete").click()
        
        # Confirm deletion in the alert dialog
        page.locator("text=Delete").nth(1).click()
        
        # Wait for the deletion to complete
        page.wait_for_timeout(500)
        
        # Check if a row was removed
        new_row_count = len(page.locator("tbody tr").all())
        assert new_row_count == initial_row_count - 1, "One row should be removed after deletion"
        
        print(" Task deletion works correctly")
    
    def test_create_task_modal(self, page):
        """Test the create task modal functionality"""
        # Mock the POST request for task creation
        page.route("/api/tasks", lambda route: route.fulfill(
            status=200,
            body=json.dumps({"success": True}),
            headers={"Content-Type": "application/json"}
        ) if route.request.method == "POST" else route.continue_())
        
        # Navigate to the dashboard
        page.goto("http://localhost:3000/dashboard")
        
        # Open the create task modal (assuming there's a button to open it)
        page.locator("text=New Task").click()
        
        # Fill the form
        page.fill("#title", "New Test Task")
        page.fill("#description", "This is a test task created by Playwright")
        
        # Set dates (format depends on your locale, this is a common format)
        tomorrow = "2025-04-13T12:00"
        next_week = "2025-04-20T12:00"
        page.locator("#startDate").fill(tomorrow)
        page.locator("#endDate").fill(next_week)
        
        # Select status
        page.locator("text=Select status").click()
        page.locator("text=Started").click()
        
        # Submit the form
        page.locator("button:text('Create Task')").click()
        
        # Check if success message appears
        success_toast = page.locator("text=Task created successfully")
        assert success_toast.is_visible(), "Success toast should be visible"
        
        print(" Create task modal works correctly")

# Add this block to run tests when the file is executed directly
if __name__ == "__main__":
    print("Running Task Component Tests...")
    pytest.main(["-v", __file__])
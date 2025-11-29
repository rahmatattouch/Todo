from playwright.sync_api import Page, expect
import pytest
import json
from datetime import datetime, timedelta

# Mock task data
MOCK_TASK = {
    "_id": "task123",
    "title": "Existing Task",
    "description": "This is an existing task for testing",
    "startDate": (datetime.now()).strftime("%Y-%m-%dT%H:%M"),
    "endDate": (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M"),
    "status": "pending"
}

@pytest.fixture(autouse=True)
def setup_mock_api(page: Page):
    # Mock the task service API responses
    def handle_task_create(route):
        request_data = json.loads(route.request.post_data())
        new_task = {
            "_id": "newtask123",
            **request_data,
            "createdAt": datetime.now().isoformat(),
            "updatedAt": datetime.now().isoformat()
        }
        route.fulfill(
            status=200,
            body=json.dumps(new_task),
            headers={"Content-Type": "application/json"}
        )
    
    def handle_task_update(route):
        request_data = json.loads(route.request.post_data())
        updated_task = {
            **MOCK_TASK,
            **request_data,
            "updatedAt": datetime.now().isoformat()
        }
        route.fulfill(
            status=200,
            body=json.dumps(updated_task),
            headers={"Content-Type": "application/json"}
        )
    
    # Mock create task endpoint
    page.route("**/api/tasks", handle_task_create, methods=["POST"])
    
    # Mock update task endpoint
    page.route("**/api/tasks/*", handle_task_update, methods=["PUT", "PATCH"])

class TestTaskDialog:
    def test_create_task_dialog(self, page: Page):
        """Test creating a new task with the TaskDialog"""
        # Navigate to the page with the TaskDialog
        page.goto("http://localhost:3000/tasks")
        
        # Open the dialog
        page.click("button:text('New Task')")
        
        # Check if dialog is open with correct title
        expect(page.locator("h2:text('Create New Task')")).to_be_visible()
        
        # Fill the form
        page.fill("#title", "Test Task")
        page.fill("#description", "This is a test task created by Playwright")
        
        # Set dates (adjust format if needed)
        tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")
        next_week = (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%dT%H:%M")
        
        page.fill("#startDate", tomorrow)
        page.fill("#endDate", next_week)
        
        # Submit the form
        page.click("button:text('Create Task')")
        
        # Check for success toast
        expect(page.locator("text=Your task has been created successfully")).to_be_visible()
        
        print(" Create task dialog works correctly")
    
    def test_edit_task_dialog(self, page: Page):
        """Test editing an existing task with the TaskDialog"""
        # Navigate to the page with the TaskDialog for editing
        # This assumes there's a way to pass the task prop to the component
        page.goto("http://localhost:3000/tasks/edit/task123")
        
        # Open the dialog
        page.click("button:text('Edit Task')")
        
        # Check if dialog is open with correct title
        expect(page.locator("h2:text('Edit Task')")).to_be_visible()
        
        # Check if form is pre-filled with task data
        expect(page.locator("#title")).to_have_value(MOCK_TASK["title"])
        expect(page.locator("#description")).to_have_value(MOCK_TASK["description"])
        
        # Modify the task
        page.fill("#title", "Updated Task Title")
        page.fill("#description", "This task has been updated by Playwright")
        
        # Change status
        page.click("button:has-text('Select status')")
        page.click("text=Completed")
        
        # Submit the form
        page.click("button:text('Update Task')")
        
        # Check for success toast
        expect(page.locator("text=Your task has been updated successfully")).to_be_visible()
        
        print(" Edit task dialog works correctly")
    
    def test_cancel_button(self, page: Page):
        """Test that the cancel button closes the dialog without saving"""
        page.goto("http://localhost:3000/tasks")
        
        # Open the dialog
        page.click("button:text('New Task')")
        
        # Fill some data
        page.fill("#title", "Task to be cancelled")
        
        # Click cancel
        page.click("button:text('Cancel')")
        
        # Check if dialog is closed
        expect(page.locator("h2:text('Create New Task')")).to_be_hidden()
        
        # Open dialog again and check that form is not filled with previous data
        page.click("button:text('New Task')")
        expect(page.locator("#title")).not_to_have_value("Task to be cancelled")
        
        print(" Cancel button works correctly")
    
    def test_validation(self, page: Page):
        """Test form validation in the TaskDialog"""
        page.goto("http://localhost:3000/tasks")
        
        # Open the dialog
        page.click("button:text('New Task')")
        
        # Try to submit without required fields
        page.fill("#title", "")  # Clear the title field
        page.click("button:text('Create Task')")
        
        # Check if form validation prevents submission
        # The dialog should still be open
        expect(page.locator("h2:text('Create New Task')")).to_be_visible()
        
        print(" Form validation works correctly")

if __name__ == "__main__":
    print("Running TaskDialog Tests...")
    pytest.main(["-xvs", __file__])
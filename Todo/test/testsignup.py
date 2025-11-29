from playwright.sync_api import Page, expect, Route
import pytest
import json
import time
import re

@pytest.fixture(autouse=True)
def setup_mock_auth(page: Page):
    # Mock the auth service registration API
    def handle_registration(route: Route):
        # Parse the request body
        request_data = json.loads(route.request.post_data())
        
        # Check if email already exists
        if request_data.get("email") == "existing@example.com":
            route.fulfill(
                status=400,
                body=json.dumps({
                    "message": "Email already exists"
                }),
                headers={"Content-Type": "application/json"}
            )
        else:
            # Successful registration
            route.fulfill(
                status=201,
                body=json.dumps({
                    "id": "user123",
                    "firstName": request_data.get("firstName"),
                    "lastName": request_data.get("lastName"),
                    "email": request_data.get("email"),
                    "createdAt": "2025-04-12T23:00:36.000Z"
                }),
                headers={"Content-Type": "application/json"}
            )
    
    # Intercept the registration API call
    page.route(re.compile(r"/api/auth/register"), handle_registration)

class TestSignUpPage:
    def test_signup_page_renders(self, page: Page):
        """Test that the sign-up page renders correctly"""
        page.goto("http://localhost:3000/signup")
        
        # Check if the page title is displayed
        expect(page.locator("h2:text('Sign up')")).to_be_visible()
        
        # Check if form elements are present
        expect(page.locator("div:text('First name')")).to_be_visible()
        expect(page.locator("div:text('Last name')")).to_be_visible()
        expect(page.locator("div:text('Email address')")).to_be_visible()
        expect(page.locator("div:text('Password')")).to_be_visible()
        expect(page.locator("div:text('Confirm password')")).to_be_visible()
        expect(page.locator("button:text('Sign up')")).to_be_visible()
        
        # Check if the sign-in link is present
        expect(page.locator("a:text('Already have an account? Sign in')")).to_be_visible()
        
        print(" Sign-up page renders correctly")
    
    def test_form_validation(self, page: Page):
        """Test form validation for all fields"""
        page.goto("http://localhost:3000/signup")
        
        # Test first name validation
        page.fill("#firstName", "a")  # Too short
        page.click("#lastName")  # Trigger blur event
        expect(page.locator("text=First name is too short")).to_be_visible()
        
        # Test last name validation
        page.fill("#lastName", "a")  # Too short
        page.click("#email")  # Trigger blur event
        expect(page.locator("text=Last name is too short")).to_be_visible()
        
        # Test email validation
        page.fill("#email", "invalid-email")
        page.click("#password")  # Trigger blur event
        expect(page.locator("text=Invalid email address")).to_be_visible()
        
        # Test password validation
        page.fill("#password", "short")  # Too short
        page.click("#confirmPassword")  # Trigger blur event
        expect(page.locator("text=Password must be at least 8 characters")).to_be_visible()
        
        # Test password complexity
        page.fill("#password", "password123")  # Missing uppercase
        page.click("#confirmPassword")  # Trigger blur event
        expect(page.locator("text=Password must contain at least 1 uppercase letter")).to_be_visible()
        
        # Test password match validation
        page.fill("#password", "Password123!")
        page.fill("#confirmPassword", "DifferentPassword123!")
        page.click("#email")  # Trigger blur event
        expect(page.locator("text=Passwords must match")).to_be_visible()
        
        print(" Form validation works correctly")
    
    def test_password_visibility_toggle(self, page: Page):
        """Test password visibility toggle buttons"""
        page.goto("http://localhost:3000/signup")
        
        # Test password field
        page.fill("#password", "Password123!")
        password_field = page.locator("#password")
        expect(password_field).to_have_attribute("type", "password")
        
        # Click eye icon to show password
        page.locator("button").filter(has_text="").nth(0).click()
        expect(password_field).to_have_attribute("type", "text")
        
        # Click eye-off icon to hide password again
        page.locator("button").filter(has_text="").nth(0).click()
        expect(password_field).to_have_attribute("type", "password")
        
        # Test confirm password field
        page.fill("#confirmPassword", "Password123!")
        confirm_password_field = page.locator("#confirmPassword")
        expect(confirm_password_field).to_have_attribute("type", "password")
        
        # Click eye icon to show confirm password
        page.locator("button").filter(has_text="").nth(1).click()
        expect(confirm_password_field).to_have_attribute("type", "text")
        
        # Click eye-off icon to hide confirm password again
        page.locator("button").filter(has_text="").nth(1).click()
        expect(confirm_password_field).to_have_attribute("type", "password")
        
        print(" Password visibility toggle works correctly")
    
    def test_successful_registration(self, page: Page):
        """Test successful registration flow"""
        # Mock the router.push function
        page.evaluate("""
            window.nextRouterPush = null;
            if (window.next && window.next.router) {
                window.nextRouterPushOriginal = window.next.router.push;
                window.next.router.push = (url) => {
                    window.nextRouterPushCalled = url;
                    return Promise.resolve(true);
                };
            }
        """)
        
        page.goto("http://localhost:3000/signup")
        
        # Fill the form with valid data
        page.fill("#firstName", "John")
        page.fill("#lastName", "Doe")
        page.fill("#email", "john.doe@example.com")
        page.fill("#password", "Password123!")
        page.fill("#confirmPassword", "Password123!")
        
        # Submit the form
        page.click("button[type='submit']")
        
        # Check for loading state
        loading_button = page.locator("text=Creating account")
        expect(loading_button).to_be_visible()
        
        # Wait for the API call to complete
        page.wait_for_timeout(1000)
        
        # Check for success toast
        expect(page.locator("text=Account created successfully!")).to_be_visible()
        
        # Check if router.push was called with the correct URL
        router_called = page.evaluate("window.nextRouterPushCalled")
        assert router_called == "/dashboard", f"Expected router.push to be called with '/dashboard', got {router_called}"
        
        print(" Successful registration flow works correctly")
    
    def test_email_already_exists_error(self, page: Page):
        """Test error handling when email already exists"""
        page.goto("http://localhost:3000/signup")
        
        # Fill the form with an existing email
        page.fill("#firstName", "John")
        page.fill("#lastName", "Doe")
        page.fill("#email", "existing@example.com")
        page.fill("#password", "Password123!")
        page.fill("#confirmPassword", "Password123!")
        
        # Submit the form
        page.click("button[type='submit']")
        
        # Wait for the API call to complete
        page.wait_for_timeout(1000)
        
        # Check for error toast
        expect(page.locator("text=Email already exists")).to_be_visible()
        
        print(" Email already exists error handling works correctly")
    
    def test_form_button_disabled_state(self, page: Page):
        """Test that the submit button is disabled when form is invalid"""
        page.goto("http://localhost:3000/signup")
        
        # Initially the button should be disabled (no touched fields)
        submit_button = page.locator("button[type='submit']")
        expect(submit_button).to_be_disabled()
        
        # Fill form with invalid data
        page.fill("#firstName", "John")
        page.fill("#lastName", "Doe")
        page.fill("#email", "invalid-email")  # Invalid email
        page.fill("#password", "Password123!")
        page.fill("#confirmPassword", "Password123!")
        
        # Button should still be disabled due to invalid email
        expect(submit_button).to_be_disabled()
        
        # Fix the email
        page.fill("#email", "john.doe@example.com")
        
        # Now button should be enabled
        expect(submit_button).to_be_enabled()
        
        print(" Submit button disabled state works correctly")
    
    def test_signin_link(self, page: Page):
        """Test that the sign-in link navigates to the correct page"""
        page.goto("http://localhost:3000/signup")
        
        # Click the sign-in link
        with page.expect_navigation() as navigation_info:
            page.click("a:text('Already have an account? Sign in')")
        
        # Check if we navigated to the sign-in page
        expect(page).to_have_url("http://localhost:3000/signin")
        
        print(" Sign-in link works correctly")

if __name__ == "__main__":
    print("Running SignUp Page Tests...")
    pytest.main(["-xvs", __file__])
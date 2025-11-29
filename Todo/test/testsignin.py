from playwright.sync_api import Page, expect, Route
import pytest
import json
import re
import time

# Mock user data for testing
VALID_USER = {
    "email": "test@example.com",
    "password": "Password123!"
}

@pytest.fixture(autouse=True)
def setup_mock_auth(page: Page):
    # Mock the NextAuth signIn API response
    def handle_signin(route: Route):
        # Parse the request body
        body_text = route.request.post_data_json()
        
        # Check credentials
        if body_text.get("email") == VALID_USER["email"] and body_text.get("password") == VALID_USER["password"]:
            route.fulfill(
                status=200,
                body=json.dumps({
                    "ok": True,
                    "error": None,
                    "url": "/dashboard"
                }),
                headers={"Content-Type": "application/json"}
            )
        elif body_text.get("email") != VALID_USER["email"]:
            route.fulfill(
                status=401,
                body=json.dumps({
                    "ok": False,
                    "error": "User not found",
                    "url": null
                }),
                headers={"Content-Type": "application/json"}
            )
        else:
            route.fulfill(
                status=401,
                body=json.dumps({
                    "ok": False,
                    "error": "Invalid password",
                    "url": null
                }),
                headers={"Content-Type": "application/json"}
            )
    
    # Intercept the NextAuth API call
    page.route(re.compile(r"/api/auth/callback/credentials"), handle_signin)
    page.route(re.compile(r"/api/auth/signin/credentials"), handle_signin)

class TestSignInPage:
    def test_signin_page_renders(self, page: Page):
        """Test that the sign-in page renders correctly"""
        page.goto("http://localhost:3000/signin")
        
        # Check if the page title is displayed
        expect(page.locator("h2:text('Sign in')")).to_be_visible()
        
        # Check if form elements are present
        expect(page.locator("label:text('Email')")).to_be_visible()
        expect(page.locator("label:text('Password')")).to_be_visible()
        expect(page.locator("button:text('Sign in')")).to_be_visible()
        
        # Check if the sign-up link is present
        expect(page.locator("a:text('Sign up')")).to_be_visible()
        
        print(" Sign-in page renders correctly")
    
    def test_form_validation(self, page: Page):
        """Test form validation for email and password fields"""
        page.goto("http://localhost:3000/signin")
        
        # Test invalid email format
        page.fill("input[type='email']", "invalid-email")
        page.fill("input[type='password']", "password123")
        page.click("button[type='submit']")
        
        # Check for email validation error
        expect(page.locator("text=Invalid email address")).to_be_visible()
        
        # Test password too short
        page.fill("input[type='email']", "valid@example.com")
        page.fill("input[type='password']", "short")
        page.click("button[type='submit']")
        
        # Check for password validation error
        expect(page.locator("text=Password must be at least 8 characters")).to_be_visible()
        
        print(" Form validation works correctly")
    
    def test_successful_signin(self, page: Page):
        """Test successful sign-in flow"""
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
        
        page.goto("http://localhost:3000/signin")
        
        # Fill the form with valid credentials
        page.fill("input[type='email']", VALID_USER["email"])
        page.fill("input[type='password']", VALID_USER["password"])
        
        # Submit the form
        page.click("button[type='submit']")
        
        # Check for loading state
        expect(page.locator("button:text('Signing in...')")).to_be_visible()
        
        # Wait for the API call to complete
        page.wait_for_timeout(1000)
        
        # Check for success toast
        expect(page.locator("text=Signed in successfully")).to_be_visible()
        
        # Check if router.push was called with the correct URL
        # This is a bit tricky as we're testing client-side navigation
        # We can check if our mock was called
        router_called = page.evaluate("window.nextRouterPushCalled")
        assert router_called == "/dashboard", f"Expected router.push to be called with '/dashboard', got {router_called}"
        
        print(" Successful sign-in flow works correctly")
    
    def test_user_not_found_error(self, page: Page):
        """Test error handling when user is not found"""
        page.goto("http://localhost:3000/signin")
        
        # Fill the form with non-existent user
        page.fill("input[type='email']", "nonexistent@example.com")
        page.fill("input[type='password']", "Password123!")
        
        # Submit the form
        page.click("button[type='submit']")
        
        # Wait for the API call to complete
        page.wait_for_timeout(1000)
        
        # Check for error message
        expect(page.locator("text=Email address not found")).to_be_visible()
        
        print(" User not found error handling works correctly")
    
    def test_invalid_password_error(self, page: Page):
        """Test error handling when password is incorrect"""
        page.goto("http://localhost:3000/signin")
        
        # Fill the form with valid email but wrong password
        page.fill("input[type='email']", VALID_USER["email"])
        page.fill("input[type='password']", "WrongPassword123!")
        
        # Submit the form
        page.click("button[type='submit']")
        
        # Wait for the API call to complete
        page.wait_for_timeout(1000)
        
        # Check for error message
        expect(page.locator("text=Invalid password")).to_be_visible()
        
        print(" Invalid password error handling works correctly")
    
    def test_signup_link(self, page: Page):
        """Test that the sign-up link navigates to the correct page"""
        page.goto("http://localhost:3000/signin")
        
        # Click the sign-up link
        with page.expect_navigation() as navigation_info:
            page.click("a:text('Sign up')")
        
        # Check if we navigated to the sign-up page
        expect(page).to_have_url("http://localhost:3000/signup")
        
        print(" Sign-up link works correctly")
    
    def test_callbackUrl_parameter(self, page: Page):
        """Test that the callbackUrl parameter is respected"""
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
        
        # Navigate to sign-in page with callbackUrl
        page.goto("http://localhost:3000/signin?callbackUrl=/profile")
        
        # Fill the form with valid credentials
        page.fill("input[type='email']", VALID_USER["email"])
        page.fill("input[type='password']", VALID_USER["password"])
        
        # Submit the form
        page.click("button[type='submit']")
        
        # Wait for the API call to complete
        page.wait_for_timeout(1000)
        
        # Check if router.push was called with the correct URL
        router_called = page.evaluate("window.nextRouterPushCalled")
        assert router_called == "/profile", f"Expected router.push to be called with '/profile', got {router_called}"
        
        print(" callbackUrl parameter works correctly")

if __name__ == "__main__":
    print("Running SignIn Page Tests...")
    pytest.main(["-xvs", __file__])
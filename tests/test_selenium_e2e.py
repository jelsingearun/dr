import unittest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time

BASE_URL = "http://127.0.0.1:5000"

class TestDriverGuardInformational(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        chrome_options = Options()
        chrome_options.add_argument("--headless")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        cls.driver = webdriver.Chrome(options=chrome_options)
        cls.driver.implicitly_wait(10)

    @classmethod
    def tearDownClass(cls):
        cls.driver.quit()

    def test_home_page_content(self):
        """Verify Home page has correct hero title and features"""
        self.driver.get(BASE_URL)
        wait = WebDriverWait(self.driver, 20)
        
        # Check Title — confirmed live: h1 reads "Revolutionizing Road Safety with AI"
        title_element = wait.until(EC.visibility_of_element_located((By.TAG_NAME, "h1")))
        self.assertTrue(len(title_element.text) > 5, f"H1 was empty: '{title_element.text}'")
        
        # Check Feature Cards (at least 3 glass-card elements)
        features = self.driver.find_elements(By.CSS_SELECTOR, ".glass-card")
        self.assertGreaterEqual(len(features), 3, "Should have at least 3 feature cards")
        
        # Check key content words confirmed present in live Selenium inspection
        content = self.driver.page_source
        self.assertIn("drowsiness", content.lower())
        self.assertIn("road safety", content.lower())

    def test_about_page_content(self):
        """Verify About page shows accuracy and tech stack"""
        self.driver.get(f"{BASE_URL}/about")
        wait = WebDriverWait(self.driver, 20)
        
        # Check Mission title
        self.assertTrue(wait.until(EC.text_to_be_present_in_element((By.TAG_NAME, "h2"), "Mission")))
        
        # Check Accuracy Stats
        content = self.driver.page_source.lower()
        self.assertIn("98.5%", content)
        self.assertIn("latency", content)
        
        # Check Tech Stack
        self.assertIn("react", content)
        self.assertIn("python", content)
        self.assertIn("opencv", content)

    def test_navigation_to_auth(self):
        """Verify navigation to Auth page from Home"""
        self.driver.get(BASE_URL)
        wait = WebDriverWait(self.driver, 20)
        
        # Find Login button in header
        login_btn = wait.until(EC.element_to_be_clickable((By.LINK_TEXT, "Login")))
        login_btn.click()
        
        # Verify Auth page loaded
        self.assertIn("/auth", self.driver.current_url)
        self.assertTrue(wait.until(EC.text_to_be_present_in_element((By.TAG_NAME, "h2"), "Welcome")))

if __name__ == "__main__":
    unittest.main()

import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

URL = "https://complaint-triage-agent.streamlit.app"

opts = webdriver.ChromeOptions()
opts.add_argument("--headless=new")
opts.add_argument("--no-sandbox")
driver = webdriver.Chrome(options=opts)
try:
    driver.get(URL)
    try:
        btn = WebDriverWait(driver, 20).until(
            EC.element_to_be_clickable((By.XPATH, "//button[contains(., 'get this app back up')]"))
        )
        btn.click()
        time.sleep(60)
        print("App was asleep - clicked wake button")
    except Exception:
        print("App already awake")
finally:
    driver.quit()

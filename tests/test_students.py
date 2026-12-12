import os
import uuid
from pathlib import Path

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

BASE_URL = os.getenv("APP_URL", "http://app")
EVIDENCE_DIR = Path(os.getenv("EVIDENCE_DIR", "/results"))
EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)


def capture(browser, name):
    browser.save_screenshot(str(EVIDENCE_DIR / name))


@pytest.fixture
def browser():
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1440,1000")
    driver = webdriver.Remote(command_executor=os.getenv("SELENIUM_REMOTE_URL", "http://chrome:4444/wd/hub"), options=options)
    driver.set_page_load_timeout(25)
    yield driver
    driver.quit()


def open_app(browser):
    browser.get(BASE_URL)
    WebDriverWait(browser, 20).until(EC.presence_of_element_located((By.ID, "students-table")))


def unique_record():
    token = uuid.uuid4().hex[:8]
    return {"full_name": f"Test Student {token}", "email": f"student-{token}@example.test", "registration_no": f"T-{token.upper()}", "program": "Computer Science", "semester": "7"}


def add_record(browser, record):
    for key, value in record.items():
        browser.find_element(By.NAME, key).send_keys(value)
    browser.find_element(By.ID, "save-button").click()
    WebDriverWait(browser, 15).until(EC.presence_of_element_located((By.ID, "notice")))


def row_for(browser, reg):
    return browser.find_element(By.XPATH, f"//tr[td[contains(@class,'reg') and normalize-space()='{reg}']]")


def test_01_homepage_loads_and_identity_is_visible(browser):
    open_app(browser)
    capture(browser, "01-homepage-dashboard.png")
    assert "Sharia Student Management System" in browser.title
    assert "Sharia Noor" in browser.find_element(By.TAG_NAME, "body").text
    assert "FA23-BDS-036" in browser.find_element(By.TAG_NAME, "body").text


def test_02_empty_form_is_rejected_by_required_fields(browser):
    open_app(browser)
    browser.find_element(By.ID, "save-button").click()
    assert browser.find_element(By.ID, "full_name").get_attribute("required") is not None
    assert browser.find_element(By.ID, "full_name").get_attribute("value") == ""
    assert "Enter a name" in browser.find_element(By.ID, "notice").text


def test_03_invalid_email_is_rejected(browser):
    open_app(browser); r = unique_record(); r["email"] = "not-an-email"
    add_record(browser, r)
    assert "valid email" in browser.find_element(By.ID, "notice").text


def test_04_valid_student_can_be_added(browser):
    open_app(browser); r = unique_record(); add_record(browser, r)
    capture(browser, "02-student-created.png")
    assert "registered successfully" in browser.find_element(By.ID, "notice").text
    assert r["registration_no"] in browser.find_element(By.TAG_NAME, "body").text


def test_05_added_student_is_listed_with_fields(browser):
    open_app(browser); r = unique_record(); add_record(browser, r)
    capture(browser, "03-student-directory.png")
    row = row_for(browser, r["registration_no"])
    assert r["full_name"] in row.text and r["email"] in row.text and r["program"] in row.text


def test_06_search_finds_registration_number(browser):
    open_app(browser); r = unique_record(); add_record(browser, r)
    browser.find_element(By.ID, "search").send_keys(r["registration_no"]); browser.find_element(By.CSS_SELECTOR, "form.tools button").click()
    assert r["registration_no"] in browser.find_element(By.TAG_NAME, "body").text


def test_07_search_nonexistent_shows_empty_state(browser):
    open_app(browser); browser.find_element(By.ID, "search").send_keys("missing-" + uuid.uuid4().hex)
    browser.find_element(By.CSS_SELECTOR, "form.tools button").click()
    assert "No students match" in browser.find_element(By.ID, "empty-state").text


def test_08_student_record_can_be_updated(browser):
    open_app(browser); r = unique_record(); add_record(browser, r)
    row_for(browser, r["registration_no"]).find_element(By.LINK_TEXT, "Edit").click()
    name = browser.find_element(By.ID, "full_name"); name.clear(); name.send_keys("Updated " + r["full_name"])
    browser.find_element(By.ID, "save-button").click()
    WebDriverWait(browser, 10).until(EC.text_to_be_present_in_element((By.ID, "notice"), "record updated"))
    capture(browser, "04-student-updated.png")
    assert "record updated" in browser.find_element(By.ID, "notice").text
    assert "Updated " + r["full_name"] in row_for(browser, r["registration_no"]).text


def test_09_student_record_can_be_deleted(browser):
    open_app(browser); r = unique_record(); add_record(browser, r)
    browser.execute_script("window.confirm = function () { return true; }")
    row_for(browser, r["registration_no"]).find_element(By.CSS_SELECTOR, "button.danger").click()
    notice = WebDriverWait(browser, 15).until(EC.presence_of_element_located((By.ID, "notice")))
    assert "record deleted" in notice.text
    capture(browser, "05-student-deleted.png")
    assert r["registration_no"] not in browser.find_element(By.TAG_NAME, "body").text


def test_10_duplicate_registration_number_is_rejected(browser):
    open_app(browser); first = unique_record(); add_record(browser, first)
    second = unique_record(); second["registration_no"] = first["registration_no"]; add_record(browser, second)
    assert "already exists" in browser.find_element(By.ID, "notice").text


def test_11_duplicate_email_is_rejected(browser):
    open_app(browser); first = unique_record(); add_record(browser, first)
    second = unique_record(); second["email"] = first["email"]; add_record(browser, second)
    assert "already exists" in browser.find_element(By.ID, "notice").text


def test_12_record_persists_after_page_reload(browser):
    open_app(browser); r = unique_record(); add_record(browser, r); browser.refresh()
    assert r["registration_no"] in browser.find_element(By.TAG_NAME, "body").text


def test_13_form_rejects_semester_out_of_range(browser):
    open_app(browser); r = unique_record(); r["semester"] = "13"; add_record(browser, r)
    assert "Semester must be between 1 and 12" in browser.find_element(By.ID, "notice").text


def test_14_clear_search_returns_to_directory(browser):
    open_app(browser); browser.find_element(By.ID, "search").send_keys("no-match-" + uuid.uuid4().hex)
    browser.find_element(By.CSS_SELECTOR, "form.tools button").click()
    browser.find_element(By.LINK_TEXT, "Clear").click()
    assert browser.find_element(By.ID, "search").get_attribute("value") == ""
    assert browser.find_element(By.ID, "students-table")


def test_15_cancel_edit_returns_to_directory(browser):
    open_app(browser); r = unique_record(); add_record(browser, r)
    row_for(browser, r["registration_no"]).find_element(By.LINK_TEXT, "Edit").click()
    browser.find_element(By.LINK_TEXT, "Cancel").click()
    assert browser.find_element(By.ID, "record-form")
    assert browser.find_element(By.ID, "save-button").text == "Add student"


def test_16_missing_required_name_is_rejected(browser):
    open_app(browser); r = unique_record(); r["full_name"] = ""; add_record(browser, r)
    assert "name of 1 to 120 characters" in browser.find_element(By.ID, "notice").text


def test_17_invalid_registration_format_is_rejected(browser):
    open_app(browser); r = unique_record(); r["registration_no"] = "bad value!"; add_record(browser, r)
    assert "valid registration number" in browser.find_element(By.ID, "notice").text

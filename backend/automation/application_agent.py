from typing import Optional

from playwright.sync_api import sync_playwright

from backend.config.config import settings

CAPTCHA_MARKERS = (
    "g-recaptcha",
    "h-captcha",
    "hcaptcha",
    "cf-turnstile",
    "captcha",
    "challenge-platform",
)

SKIP_INPUT_TYPES = {"submit", "button", "hidden", "checkbox", "radio", "reset"}


def detect_captcha(html: str) -> bool:
    lowered = html.lower()
    return any(marker in lowered for marker in CAPTCHA_MARKERS)


def classify_field(name: str, field_type: str, placeholder: str) -> Optional[str]:
    text = f"{name} {placeholder}".lower().replace("_", " ").replace("-", " ")
    if field_type == "email" or "email" in text or "e mail" in text:
        return "email"
    if field_type == "tel" or "phone" in text or "mobile" in text:
        return "phone"
    if "first name" in text or "firstname" in text:
        return "first_name"
    if "last name" in text or "lastname" in text or "surname" in text:
        return "last_name"
    if "name" in text:
        return "full_name"
    if "education" in text or "qualification" in text or "degree" in text:
        return "education"
    if "experience" in text:
        return "experience"
    if "skill" in text:
        return "skills"
    if any(key in text for key in ("linkedin", "portfolio", "website", "github")):
        return "links"
    return None


def launch_browser(playwright):
    return playwright.chromium.launch(headless=settings.automation_headless)


def fill_form(page, profile: dict, resume_path: Optional[str], cover_letter_path: Optional[str]) -> dict:
    report = {"fields_filled": [], "missing_fields": [], "files_uploaded": []}
    for field in page.query_selector_all("input, textarea"):
        field_type = (field.get_attribute("type") or "text").lower()
        name = field.get_attribute("name") or ""
        placeholder = field.get_attribute("placeholder") or ""
        label = f"{name} {placeholder} {field.get_attribute('id') or ''}".lower()
        if field_type == "file":
            target = None
            if "cover" in label and cover_letter_path:
                target = cover_letter_path
            elif resume_path:
                target = resume_path
            if target:
                field.set_input_files(target)
                report["files_uploaded"].append(target)
            continue
        if field_type in SKIP_INPUT_TYPES:
            continue
        key = classify_field(name, field_type, placeholder)
        if key and profile.get(key):
            field.fill(str(profile[key]))
            report["fields_filled"].append(key)
        elif field.get_attribute("required") is not None:
            report["missing_fields"].append(name or placeholder or field_type)
    return report


def collect_blockers(page, report: dict) -> list[str]:
    blockers = []
    if detect_captcha(page.content()):
        blockers.append(
            "CAPTCHA or bot protection detected — please complete it manually"
        )
    if not page.query_selector_all("input, textarea"):
        blockers.append("No application form found on this page")
    if report["missing_fields"]:
        blockers.append(
            "Required fields need manual input: " + ", ".join(report["missing_fields"])
        )
    return blockers


def preview_application(
    url: str,
    profile: dict,
    resume_path: Optional[str],
    cover_letter_path: Optional[str],
    screenshot_path: str,
) -> dict:
    with sync_playwright() as playwright:
        browser = launch_browser(playwright)
        try:
            page = browser.new_page()
            page.goto(url, wait_until="domcontentloaded", timeout=60000)
            report = fill_form(page, profile, resume_path, cover_letter_path)
            blockers = collect_blockers(page, report)
            page.screenshot(path=screenshot_path, full_page=True)
            report["blockers"] = blockers
            report["screenshot"] = screenshot_path
            report["url"] = page.url
            return report
        finally:
            browser.close()


def submit_application(
    url: str,
    profile: dict,
    resume_path: Optional[str],
    cover_letter_path: Optional[str],
    screenshot_path: str,
) -> dict:
    with sync_playwright() as playwright:
        browser = launch_browser(playwright)
        try:
            page = browser.new_page()
            page.goto(url, wait_until="domcontentloaded", timeout=60000)
            report = fill_form(page, profile, resume_path, cover_letter_path)
            blockers = collect_blockers(page, report)
            if blockers:
                page.screenshot(path=screenshot_path, full_page=True)
                return {
                    "submitted": False,
                    "blockers": blockers,
                    "screenshot": screenshot_path,
                }
            page.click("button[type=submit], input[type=submit]")
            page.wait_for_load_state("domcontentloaded", timeout=60000)
            if detect_captcha(page.content()):
                return {
                    "submitted": False,
                    "blockers": [
                        "CAPTCHA appeared after submission — please complete it manually"
                    ],
                    "screenshot": screenshot_path,
                }
            page.screenshot(path=screenshot_path, full_page=True)
            return {
                "submitted": True,
                "confirmation": page.inner_text("body")[:500],
                "screenshot": screenshot_path,
            }
        finally:
            browser.close()

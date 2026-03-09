"""
PMS 리드타임 데이터 자동 수집기
pms.sanhait.com → 2022-01 ~ 2025-12 (48개월) 엑셀 다운로드
"""
import os
import time
import glob
import shutil
from datetime import datetime
from dateutil.relativedelta import relativedelta

from dotenv import load_dotenv
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

load_dotenv()

PMS_COMPANY = os.getenv("PMS_COMPANY")
PMS_ID      = os.getenv("PMS_ID")
PMS_PW      = os.getenv("PMS_PW")
PMS_URL     = "https://pms.sanhait.com/pms/index.do#nbb"

BASE_DIR  = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR   = os.path.join(BASE_DIR, "data", "raw")
os.makedirs(RAW_DIR, exist_ok=True)

START = datetime(2022, 1, 1)
END   = datetime(2025, 12, 1)   # 마지막 순회 월


# ────────────────────────────────────────────────
# 드라이버 초기화
# ────────────────────────────────────────────────
def _build_driver() -> webdriver.Chrome:
    options = Options()
    options.add_experimental_option("prefs", {
        "download.default_directory":        RAW_DIR,
        "download.prompt_for_download":      False,
        "download.directory_upgrade":        True,
        "safebrowsing.enabled":              True,
    })
    options.add_argument("--start-maximized")
    # options.add_argument("--headless=new")  # 화면 없이 실행하려면 주석 해제
    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=options)


# ────────────────────────────────────────────────
# 로그인
# ────────────────────────────────────────────────
def _login(driver: webdriver.Chrome, wait: WebDriverWait):
    driver.get(PMS_URL)
    wait.until(EC.presence_of_element_located((By.ID, "company")))

    # 회사코드
    el_company = driver.find_element(By.ID, "company")
    el_company.clear()
    el_company.send_keys(PMS_COMPANY)

    # 아이디
    el_user = driver.find_element(By.ID, "username")
    el_user.clear()
    el_user.send_keys(PMS_ID)

    # 비밀번호
    el_pw = driver.find_element(By.ID, "userpw")
    el_pw.clear()
    el_pw.send_keys(PMS_PW)

    # 로그인 버튼
    driver.find_element(By.ID, "btn_login").click()

    # 로그인 완료 대기
    time.sleep(2)
    wait.until(EC.presence_of_element_located((By.TAG_NAME, "body")))
    print("로그인 완료")


# ────────────────────────────────────────────────
# 메인 → 검색창으로 Lead Time 페이지 이동
# ────────────────────────────────────────────────
SEARCH_QUERY = "sales products by lead time & LOS"


def _enter_iframe(driver: webdriver.Chrome):
    """첫 번째 iframe으로 강제 진입."""
    driver.switch_to.default_content()
    time.sleep(0.5)
    iframes = driver.find_elements(By.TAG_NAME, "iframe")
    if iframes:
        driver.switch_to.frame(iframes[0])


def _go_to_lead_time_page(driver: webdriver.Chrome, wait: WebDriverWait):
    """로그인 후 검색창(w_search)에 입력 → 자동완성 목록에서 클릭하여 이동."""
    # 검색창은 메인(default) 프레임에 있음
    driver.switch_to.default_content()
    search_input = wait.until(EC.presence_of_element_located((By.ID, "w_search")))
    time.sleep(1)
    search_input.click()
    search_input.clear()
    time.sleep(0.3)
    search_input.send_keys(SEARCH_QUERY)
    time.sleep(2)

    # 자동완성 목록 클릭
    try:
        listbox = wait.until(EC.visibility_of_element_located((By.ID, "w_search_listbox")))
        time.sleep(0.5)
        items = listbox.find_elements(By.CSS_SELECTOR, "li[role='option'], .k-item, li")
        clicked = False
        for item in items:
            text = (item.text or "").lower()
            if "lead time" in text or "los" in text or text.strip():
                driver.execute_script("arguments[0].click();", item)
                clicked = True
                break
        if not clicked and items:
            driver.execute_script("arguments[0].click();", items[0])
    except Exception:
        search_input.send_keys(Keys.ARROW_DOWN)
        time.sleep(0.3)
        search_input.send_keys(Keys.ENTER)

    # iframe 안의 페이지 교체 대기 (충분히 여유 있게)
    time.sleep(5)

    # iframe 진입 후 요소 대기
    _enter_iframe(driver)
    try:
        # 화면 로딩 여부는 기존 예약일자 From 필드로 확인만 하고,
        # 실제 조회는 아래 _collect_month 에서 Sales Date 필드를 사용한다.
        WebDriverWait(driver, 20).until(
            EC.presence_of_element_located((By.ID, "frmS_startRsvnDate"))
        )
        print("Lead Time 페이지 이동 완료")
    except Exception:
        # 디버그: 현재 iframe 안의 내용 확인
        src = driver.execute_script("return document.location.href")
        print(f"  [디버그] 현재 iframe URL: {src}")
        inputs = driver.find_elements(By.TAG_NAME, "input")
        ids = [el.get_attribute("id") for el in inputs[:10] if el.get_attribute("id")]
        print(f"  [디버그] 발견된 input id 목록: {ids}")
        raise


# ────────────────────────────────────────────────
# 날짜 입력 헬퍼
# ────────────────────────────────────────────────
def _set_date_input(driver: webdriver.Chrome, element_id: str, date_str: str):
    """날짜 입력 필드에 값을 강제 주입 (JS + send_keys 병행)."""
    el = driver.find_element(By.ID, element_id)
    driver.execute_script("arguments[0].value = '';", el)
    driver.execute_script(f"arguments[0].value = '{date_str}';", el)
    el.send_keys(date_str)


# ────────────────────────────────────────────────
# 다운로드 완료 대기 + 리네임
# ────────────────────────────────────────────────
def _wait_and_rename(ym: str, timeout: int = 60) -> str:
    """
    RAW_DIR에 새 xlsx 파일이 생길 때까지 대기한 뒤
    leadtime_YYYYMM.xlsx 로 이름을 변경한다.
    """
    target = os.path.join(RAW_DIR, f"leadtime_{ym}.xlsx")

    # 이미 존재하면 스킵
    if os.path.exists(target):
        print(f"  이미 존재, 스킵: {target}")
        return target

    before = set(glob.glob(os.path.join(RAW_DIR, "*.xlsx")))
    deadline = time.time() + timeout

    while time.time() < deadline:
        time.sleep(1)
        current = set(glob.glob(os.path.join(RAW_DIR, "*.xlsx")))
        new_files = current - before
        # .crdownload(크롬 임시파일) 제외
        completed = [f for f in new_files if not f.endswith(".crdownload")]
        if completed:
            downloaded = completed[0]
            shutil.move(downloaded, target)
            print(f"  저장 완료: {target}")
            return target

    raise TimeoutError(f"{ym} 다운로드 타임아웃 ({timeout}s)")


# ────────────────────────────────────────────────
# 월별 조회 + 다운로드
# ────────────────────────────────────────────────
def _collect_month(driver: webdriver.Chrome, wait: WebDriverWait, dt: datetime):
    import calendar

    ym        = dt.strftime("%Y%m")
    first_day = dt.strftime("%m/%d/%Y")  # MM/dd/yyyy 형식
    last_day  = dt.strftime(f"%m/{calendar.monthrange(dt.year, dt.month)[1]:02d}/%Y")

    print(f"\n[{ym}] {first_day} ~ {last_day} 조회 중...")

    # iframe 안으로 재진입 (매 월)
    _enter_iframe(driver)

    # 1. Sales Date 라디오버튼 선택
    sales_radio = wait.until(EC.presence_of_element_located((By.ID, "frmS_DateType_2")))
    driver.execute_script("arguments[0].click();", sales_radio)

    # 2. 시작날짜 입력 (Sales Date From)
    _set_date_input(driver, "frmS_startSalesDate", first_day)

    # 3. 종료날짜 입력 (Sales Date To)
    _set_date_input(driver, "frmS_endSalesDate", last_day)

    # 4. Market Type FIT 라디오버튼 선택
    fit_radio = wait.until(EC.presence_of_element_located((By.ID, "frmS_OptionRadio_1")))
    driver.execute_script("arguments[0].click();", fit_radio)

    time.sleep(0.5)

    # 5. Find 버튼 클릭
    find_btn = wait.until(EC.element_to_be_clickable((By.ID, "comm_btn_find")))
    find_btn.click()

    # 6. 결과 로딩 대기 (넉넉히)
    time.sleep(5)

    # 7. 빈 결과 체크 (No Results Found → 스킵)
    page_text = driver.find_element(By.TAG_NAME, "body").text
    if "No Results Found" in page_text or "No Result" in page_text:
        print(f"  [{ym}] 데이터 없음 (No Results) → 스킵")
        return

    # 8. Excel 버튼 활성화 대기 (최대 30초)
    try:
        excel_btn = WebDriverWait(driver, 30).until(
            EC.element_to_be_clickable((By.ID, "comm_btn_excel"))
        )
    except Exception:
        print(f"  [{ym}] Excel 버튼 비활성화 → 데이터 없거나 로딩 실패, 스킵")
        return
    excel_btn.click()

    # 8. 파일 완료 대기 + 리네임
    _wait_and_rename(ym)


# ────────────────────────────────────────────────
# 메인
# ────────────────────────────────────────────────
def run():
    if not PMS_COMPANY or not PMS_ID or not PMS_PW:
        raise EnvironmentError(".env 파일에 PMS_COMPANY, PMS_ID, PMS_PW를 설정하세요.")

    driver = _build_driver()
    wait   = WebDriverWait(driver, 30)

    try:
        _login(driver, wait)
        _go_to_lead_time_page(driver, wait)

        current = START
        while current <= END:
            try:
                _collect_month(driver, wait, current)
            except Exception as e:
                print(f"  [오류] {current.strftime('%Y-%m')}: {e}")

            current += relativedelta(months=1)

        print("\n전체 수집 완료!")

    finally:
        driver.quit()


if __name__ == "__main__":
    run()

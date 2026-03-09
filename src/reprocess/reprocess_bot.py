"""
예약 재가공 봇: 목록 조회 → 상세 열기 → 재가공 여부 판별 → OTA별 Remark/개인정보 처리
실제 element id/class는 WINGS PMS 화면에서 확인 후 채워야 합니다.
"""
import json
import os
import re
import time
from pathlib import Path

# 상위에서 scraper와 동일한 방식으로 driver 사용 가능
# from selenium import webdriver
# from selenium.webdriver.common.by import By
# from selenium.webdriver.support.ui import WebDriverWait


CONFIG_PATH = Path(__file__).resolve().parent / "ota_rules.json"


def load_ota_rules(path: Path = None) -> dict:
    path = path or CONFIG_PATH
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def is_processed_by_remark(remark_text: str, marker: str) -> bool:
    """Remark에 재가공 마커가 있으면 True (이미 처리됨)."""
    if not remark_text or not marker:
        return False
    return marker in remark_text


def is_processed_by_update_by(update_by_value: str, our_account: str) -> bool:
    """Update by 필드가 우리 계정이면 True (이미 우리가 수정한 것)."""
    if not update_by_value or not our_account:
        return False
    return our_account.strip().lower() in update_by_value.strip().lower()


def find_ota_rule(account_name: str, account_id: str, rules: list) -> dict | None:
    """Account 이름/ID로 OTA 규칙 찾기. 없으면 None."""
    account_upper = (account_name or "").strip().upper()
    account_id_str = (account_id or "").strip()

    for rule in rules:
        keywords = rule.get("account_name_keywords") or []
        rid = (rule.get("account_id") or "").strip()
        if rid and rid == account_id_str:
            return rule
        for kw in keywords:
            if kw.strip().upper() in account_upper:
                return rule
    return None


def build_remark_vcc(amount: str, card_number: str, expiry: str, fmt: str) -> str:
    """규칙의 remark_format으로 VCC 문구 생성. 카드번호는 공백 제거 후 4자리씩 띄우기 등."""
    card_display = re.sub(r"\s+", "", card_number)
    if len(card_display) >= 16:
        card_display = f"{card_display[:4]} {card_display[4:8]} {card_display[8:12]} {card_display[12:16]}"
    return fmt.format(
        amount=amount or "",
        card_number=card_display,
        expiry=expiry or "",
    )


class ReprocessBot:
    """
    재가공 여부: Remark 마커 또는 Update by 확인.
    OTA별: ota_rules.json 로드 → Account로 규칙 조회 → remark_vcc / clear_mobile_email 적용.
    """

    def __init__(self, config_path: Path = None):
        self.config = load_ota_rules(config_path)
        self.marker = self.config.get("processed_marker", "[AUTO:")
        self.ota_rules = self.config.get("ota_rules", [])
        self.our_account = os.getenv("PMS_ID", "").strip()  # 재가공 시 Update by에 찍힐 계정

    def should_skip_reservation(
        self,
        remark_text: str = "",
        update_by_value: str = "",
        use_update_by: bool = True,
    ) -> bool:
        """
        이미 재가공한 건이면 True 반환 (스킵).
        - Remark에 processed_marker 있으면 스킵
        - use_update_by=True 이고 Update by가 우리 계정이면 스킵
        """
        if is_processed_by_remark(remark_text, self.marker):
            return True
        if use_update_by and is_processed_by_update_by(update_by_value, self.our_account):
            return True
        return False

    def get_actions_for_ota(self, account_name: str, account_id: str) -> dict:
        """
        해당 예약의 OTA에 적용할 액션.
        반환: { "remark_vcc": bool, "remark_format": str, "clear_mobile_email": bool, "clear_caller_tel": bool, ... }
        """
        rule = find_ota_rule(account_name, account_id, self.ota_rules)
        if not rule:
            return {
                "remark_vcc": False,
                "clear_mobile_email": False,
                "clear_caller_tel": False,
            }
        return {
            "remark_vcc": rule.get("remark_vcc", False),
            "remark_format": rule.get("remark_format", ""),
            "clear_mobile_email": rule.get("clear_mobile_email", False),
            "clear_caller_tel": rule.get("clear_caller_tel", False),
        }

    def append_processed_marker(self, current_remark: str) -> str:
        """재가공 완료 후 Remark 끝에 넣을 마커 추가. (날짜는 호출 시점 기준)."""
        from datetime import datetime
        tag = f"{self.marker}{datetime.now().strftime('%Y-%m-%d')}]"
        if not current_remark.strip():
            return tag
        return current_remark.rstrip() + "\n" + tag


# ─────────────────────────────────────────────────────────────────────────────
# Selenium 사용 예시 (실제 id/class는 WINGS 화면에 맞게 수정 필요)
# ─────────────────────────────────────────────────────────────────────────────
"""
def open_reservation_list(driver, wait):
    # Reservation List 탭/메뉴 클릭
    pass

def get_list_rows(driver):
    # 테이블에서 Rsvn No 등 목록 행 반환
    return []

def open_reservation_detail(driver, rsvn_no):
    # 해당 Rsvn No 클릭 → FIT Reservation 상세로 이동
    pass

def get_detail_fields(driver):
    # Remark, Update by/Date, Account, Source Type 등 읽기
    return {
        "remark": "",
        "update_by": "",
        "account_name": "",
        "account_id": "",
    }

def set_remark(driver, text):
    # Remark textarea 찾아서 clear 후 send_keys(text)
    pass

def clear_mobile_email(driver):
    # Profile 탭 클릭 후 Mobile/E-Mail, Caller/Tel 필드 clear
    pass

def save_reservation(driver):
    # 저장 버튼 클릭
    pass

def run_one_pass(driver, wait, bot: ReprocessBot):
    open_reservation_list(driver, wait)
    for row in get_list_rows(driver):
        rsvn_no = row.get("rsvn_no")
        open_reservation_detail(driver, rsvn_no)
        time.sleep(0.5)
        fields = get_detail_fields(driver)
        if bot.should_skip_reservation(
            remark_text=fields.get("remark"),
            update_by_value=fields.get("update_by"),
        ):
            continue  # 다음 건
        actions = bot.get_actions_for_ota(
            fields.get("account_name"), fields.get("account_id")
        )
        if actions.get("remark_vcc"):
            # VCC 정보는 별도 소스(다른 필드/API)에서 가져와서
            new_remark = build_remark_vcc(amount, card_no, expiry, actions["remark_format"])
            set_remark(driver, new_remark)
        if actions.get("clear_mobile_email"):
            clear_mobile_email(driver)
        new_remark_with_marker = bot.append_processed_marker(fields.get("remark") or "")
        set_remark(driver, new_remark_with_marker)  # 마커 추가
        save_reservation(driver)
        time.sleep(0.3)
"""

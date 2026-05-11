"""
네이버 밴드 광고 제목 수집기
- Playwright로 Chrome 실행 (headless=False, 로그인 유지)
- 광고 제목 텍스트만 추출하여 CSV에 저장
- 300회 반복, 매 반복마다 5~9초 랜덤 대기 후 새로고침
"""

import csv
import random
import time
import os
from datetime import datetime
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

# ──────────────────────────────────────────────
# ★ 여기서 selector를 수정하세요 ★
AD_SELECTOR  = "#content > section > div.homeMyBandList.gMat20.gPab35._myBandListWrap > div > ul > li:nth-child(3) > div > div > a > div.bandName > p"
LINK_SELECTOR = "#content > section > div.homeMyBandList.gMat20.gPab35._myBandListWrap > div > ul > li:nth-child(3) > div > div > a"
# ──────────────────────────────────────────────

TARGET_URL   = "https://www.band.us/home"
CSV_FILE     = datetime.now().strftime("ad_log_%Y%m%d_%H%M%S.csv")
TOTAL_ROUNDS = 300

# 로그인 상태를 유지하기 위한 Chrome 프로필 저장 경로
USER_DATA_DIR = os.path.join(os.path.dirname(__file__), "chrome_profile")


def get_ad_info(page) -> tuple[str | None, str | None]:
    """
    현재 페이지에서 광고 제목 텍스트와 링크 URL을 추출한다.
    - 광고 요소가 없거나 오류 발생 시 (None, None) 반환 (프로그램 중단 없음)
    """
    try:
        text_element = page.query_selector(AD_SELECTOR)
        link_element = page.query_selector(LINK_SELECTOR)

        ad_text = None
        if text_element:
            raw = text_element.inner_text().strip()
            ad_text = raw if raw else None

        ad_link = None
        if link_element:
            raw = link_element.get_attribute("href")
            ad_link = raw.strip() if raw else None

        return ad_text, ad_link

    except PlaywrightTimeoutError:
        return None, None
    except Exception as e:
        print(f"  [오류] 광고 정보 추출 실패: {e}")
        return None, None


def save_to_csv(timestamp: str, ad_title: str, ad_link: str | None):
    """
    timestamp, ad_title, ad_link을 CSV 파일에 append 방식으로 저장한다.
    - 파일이 없으면 헤더 포함하여 새로 생성
    - 파일이 있으면 헤더 없이 이어서 저장
    """
    file_exists = os.path.isfile(CSV_FILE)

    with open(CSV_FILE, mode="a", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["timestamp", "ad_title", "ad_link"])  # 헤더 작성
        writer.writerow([timestamp, ad_title, ad_link or ""])


def main():
    with sync_playwright() as p:
        # ── 브라우저 실행 (로그인 상태 유지) ──────────────────
        browser = p.chromium.launch_persistent_context(
            user_data_dir=USER_DATA_DIR,   # 프로필 저장 경로 (로그인 유지)
            headless=False,                # 브라우저 화면 표시
            args=["--start-maximized"],
            no_viewport=True,
        )
        page = browser.pages[0] if browser.pages else browser.new_page()

        # 네이버 밴드 홈으로 이동
        print(f"[시작] {TARGET_URL} 로 이동합니다.")
        print("       로그인이 필요하면 브라우저에서 직접 로그인하세요.")
        page.goto(TARGET_URL, wait_until="domcontentloaded")

        # 첫 로딩 후 충분한 대기 (로그인 처리 시간 포함) — 3분
        print("       로그인 완료 후 3분 대기 중...")
        time.sleep(180)

        # ── 메인 수집 루프 ────────────────────────────────────
        for i in range(1, TOTAL_ROUNDS + 1):
            # 1. 광고 텍스트 + 링크 읽기
            ad_title, ad_link = get_ad_info(page)

            # 2. timestamp 생성
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            # 3. CSV 저장 (광고가 있을 때만)
            if ad_title:
                save_to_csv(timestamp, ad_title, ad_link)
                print(f"  [{i:>3}/{TOTAL_ROUNDS}] {timestamp} | {ad_title} | {ad_link or '(링크 없음)'}")
            else:
                print(f"  [{i:>3}/{TOTAL_ROUNDS}] {timestamp} | (광고 없음 - skip)")

            # 4. 랜덤 대기 (5~9초)
            delay = random.uniform(5, 9)
            time.sleep(delay)

            # 5. 새로고침
            try:
                page.reload(wait_until="domcontentloaded")
            except Exception as e:
                print(f"  [오류] 새로고침 실패: {e} — 재시도 없이 계속 진행")

            # 6. 로딩 후 추가 1초 대기
            time.sleep(1)

        print(f"\n[완료] {TOTAL_ROUNDS}회 수집 종료. 결과: {CSV_FILE}")
        browser.close()


if __name__ == "__main__":
    main()

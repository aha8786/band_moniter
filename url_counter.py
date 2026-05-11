"""
CSV 파일에서 ad_link 컬럼을 읽어
중복 없이 URL을 나열하고 각 등장 횟수를 출력 및 저장한다.
- 정렬: 횟수 많은 순 (내림차순)
- 상대경로에 www.band.us 접두어 추가
- 광고 멘트(ad_title) 함께 표시 (중복 제거, 여러 개면 모두 표시)
- '#' 포함
- 저장 파일명: 원본 파일명 앞에 'a_' 추가
"""

import csv
import os
from collections import Counter, defaultdict

CSV_FILE = "ad_log_20260417_190003.csv"
OUTPUT_FILE = "a_" + os.path.basename(CSV_FILE)

BASE_URL = "https://www.band.us"


def normalize_url(link: str) -> str:
    if link.startswith("/"):
        return BASE_URL + link
    return link


def main():
    links = []
    url_titles = defaultdict(list)  # url -> [title, ...]

    with open(CSV_FILE, encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            link = row.get("ad_link", "").strip()
            title = row.get("ad_title", "").strip()
            if link:
                normalized = normalize_url(link)
                links.append(normalized)
                if title and title not in url_titles[normalized]:
                    url_titles[normalized].append(title)

    counter = Counter(links)
    sorted_items = counter.most_common()

    # 터미널 출력
    print(f"{'횟수':>4}  {'URL':<60}  광고 멘트")
    print("-" * 120)
    for url, count in sorted_items:
        titles = " | ".join(url_titles[url])
        print(f"{count:>4}  {url:<60}  {titles}")
    print("-" * 120)
    print(f"총 고유 URL: {len(sorted_items)}개  /  총 수집 건수: {len(links)}건")

    # CSV 저장
    with open(OUTPUT_FILE, mode="w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["count", "ad_link", "ad_titles"])
        for url, count in sorted_items:
            titles = " | ".join(url_titles[url])
            writer.writerow([count, url, titles])

    print(f"\n저장 완료: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()

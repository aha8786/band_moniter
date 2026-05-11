import sys
import os
import re
import pandas as pd

# ──────────────────────────────────────────────
# ★ 여기서 파일을 설정하세요 ★

BASE_FILE = "merged_merged_a_ad_log_20260416_200453.csv"  # 기준 파일

EXTRA_FILES = [
    # 합칠 파일을 아래에 추가하세요
    "a_ad_log_20260417_190003.csv",
]

# ──────────────────────────────────────────────


def parse_col_name(filepath):
    filename = os.path.basename(filepath)
    match = re.search(r"a_ad_log_(\d{8})_(\d{6})\.csv", filename)
    if not match:
        raise ValueError(f"파일명 형식이 맞지 않습니다: {filename}\n  → a_ad_log_YYYYMMDD_HHMMSS.csv 형식이어야 합니다.")
    d, t = match.group(1), match.group(2)
    return f"{d[:4]}-{d[4:6]}-{d[6:]}_{t[:2]}:{t[2:4]}:{t[4:]}"


def load_file(filepath):
    col_name = parse_col_name(filepath)
    df = pd.read_csv(filepath)
    df = df.rename(columns={"count": col_name})
    return col_name, df


def merge_titles(row, title_cols):
    seen = set()
    unique_titles = []
    for col in title_cols:
        val = row[col]
        if pd.notna(val):
            for t in str(val).split("|"):
                t = t.strip()
                if t and t not in seen:
                    seen.add(t)
                    unique_titles.append(t)
    return " | ".join(unique_titles) if unique_titles else ""


def merge_ad_logs(base_path, extra_paths):
    files = [base_path] + extra_paths

    print("병합할 파일 목록:")
    for i, f in enumerate(files):
        label = "(기준)" if i == 0 else f"(추가{i})"
        print(f"  {label} {os.path.basename(f)}")

    # ── 기준 파일 로드 ─────────────────────────────────────
    base_df = pd.read_csv(base_path)

    if "count" in base_df.columns:
        # 단순 a_ 파일 (시간대 컬럼 1개)
        base_col = parse_col_name(base_path)
        base_df = base_df.rename(columns={"count": base_col})
        base_time_cols = [base_col]
    else:
        # 이미 병합된 파일 — 기존 시간대 컬럼 전부 보존
        base_time_cols = [c for c in base_df.columns
                          if re.match(r"\d{4}-\d{2}-\d{2}_\d{2}:\d{2}:\d{2}", c)]
        if not base_time_cols:
            raise ValueError(f"기준 파일에서 시간대 컬럼을 찾을 수 없습니다: {base_path}")

    print(f"  기준 파일 로드 완료: {os.path.basename(base_path)} → 시간 컬럼: {base_time_cols}")

    merged = base_df.copy()
    merged["__order__"] = range(len(merged))  # 기준 파일 순서 기록
    merged = merged.rename(columns={"ad_titles": "__titles__base"})
    title_cols = ["__titles__base"]
    all_time_cols = list(base_time_cols)

    # ── 추가 파일들 순서대로 outer join ────────────────────
    for filepath in extra_paths:
        col_name = parse_col_name(filepath)
        df = pd.read_csv(filepath)
        df = df.rename(columns={"count": col_name, "ad_titles": f"__titles__{col_name}"})
        temp = df[["ad_link", col_name, f"__titles__{col_name}"]].copy()
        merged = pd.merge(merged, temp, on="ad_link", how="outer")
        all_time_cols.append(col_name)
        title_cols.append(f"__titles__{col_name}")
        print(f"  추가 파일 로드 완료: {os.path.basename(filepath)} → 컬럼명: {col_name}")

    # ad_titles: 전 파일 합산 후 중복 제거
    merged["ad_titles"] = merged.apply(lambda row: merge_titles(row, title_cols), axis=1)
    merged = merged.drop(columns=title_cols)

    # 기준 파일 순서 유지, 신규 행(기준에 없던 URL)은 뒤에 추가
    merged = merged.sort_values(by="__order__", ascending=True, na_position="last")
    merged = merged.drop(columns=["__order__"])
    merged = merged.reset_index(drop=True)

    # 컬럼 순서: ad_link → 시간대 컬럼들 → ad_titles
    merged = merged[["ad_link"] + all_time_cols + ["ad_titles"]]

    # 출력 파일명: merged_<기준파일명>.csv
    base_stem = os.path.splitext(os.path.basename(base_path))[0]
    output_path = os.path.join(os.path.dirname(base_path) or ".", f"merged_{base_stem}.csv")
    merged.to_csv(output_path, index=False, encoding="utf-8-sig")

    print(f"\n저장 완료: {output_path}")
    print(f"행 수: {len(merged)}, 컬럼: {list(merged.columns)}")
    print("\n미리보기:")
    print(merged.to_string(max_rows=10, max_colwidth=45))


if __name__ == "__main__":
    # 커맨드라인 인자가 있으면 인자 우선, 없으면 위 변수 사용
    if len(sys.argv) >= 3:
        base_file = sys.argv[1]
        extra_files = sys.argv[2:]
    else:
        base_file = BASE_FILE
        extra_files = EXTRA_FILES

    if not extra_files:
        print("EXTRA_FILES에 합칠 파일을 추가하거나, 커맨드라인 인자로 전달하세요.")
        sys.exit(1)

    missing = [f for f in [base_file] + extra_files if not os.path.exists(f)]
    if missing:
        for f in missing:
            print(f"파일을 찾을 수 없습니다: {f}")
        sys.exit(1)

    merge_ad_logs(base_file, extra_files)

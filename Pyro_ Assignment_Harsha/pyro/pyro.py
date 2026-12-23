"""Pyro Internship Assignment - Part D (Q13 + Q14) in one file.
Author: Harsha Vardhan
Run:  python pyro.py            (uses the sample data built into this file)
      python pyro.py my.csv     (or your own CSV file)
Needs: pip install pandas matplotlib
"""
import io
import re
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

SAMPLE_CSV = """TIMSI,MSG_SEQ,CDT,MDT,DLR_STATUS
001010000000001,1,2026-11-01 10:00:00,2026-11-01 10:00:40,DELIVERED
001010000000001,2,2026-11-01 10:00:05,2026-11-01 10:01:30,DELIVERED
001010000000002,1,2026-11-01 10:02:00,2026-11-01 10:04:10,DELIVERED
001010000000002,2,2026-11-01 10:02:10,2026-11-01 10:06:20,DELIVERED
001010000000003,1,2026-11-01 10:05:00,2026-11-01 10:07:00,DELIVERED
001010000000003,2,2026-11-01 10:05:30,2026-11-01 10:12:45,DELIVERED
001010000000004,1,2026-11-01 10:10:00,2026-11-01 10:22:10,DELIVERED
001010000000005,1,2026-11-01 10:15:00,2026-11-01 10:20:00,DELIVERED
001010000000005,2,2026-11-01 10:15:20,2026-11-01 10:48:30,DELIVERED
001010000000006,1,2026-11-01 10:20:00,2026-11-01 12:05:00,DELIVERED
001010000000007,1,2026-11-01 10:30:00,2026-11-01 10:33:00,DELIVERED
001010000000008,1,2026-11-01 10:40:00,,FAILED
"""

SLOTS = [("0-5 min", 0, 300), ("5-10 min", 300, 600), ("10-15 min", 600, 900),
         ("15-60 min", 900, 3600), ("over 60 min", 3600, float("inf"))]


# ----------------------------- Q13 -----------------------------
def load(source):
    df = pd.read_csv(source, dtype={"TIMSI": str})      # TIMSI stays text (leading zeros)
    df.columns = [c.strip().upper() for c in df.columns]
    df["TIMSI"] = df["TIMSI"].astype(str).str.strip()
    df["DLR_STATUS"] = df["DLR_STATUS"].astype(str).str.strip().str.upper()
    df["CDT"] = pd.to_datetime(df["CDT"], errors="coerce")   # bad/empty -> NaT, no crash
    df["MDT"] = pd.to_datetime(df["MDT"], errors="coerce")
    return df[df["CDT"].notna()]


def delivery_seconds(df):
    ok = df["DLR_STATUS"].eq("DELIVERED") & df["MDT"].notna()
    first_cdt = df.groupby("TIMSI")["CDT"].min()
    last_mdt = df[ok].groupby("TIMSI")["MDT"].max().reindex(first_cdt.index)
    return (last_mdt - first_cdt).dt.total_seconds()      # NaN for never delivered


def slot_table(seconds):
    counts = [int(((seconds >= lo) & (seconds < hi)).sum()) for _, lo, hi in SLOTS]
    t = pd.DataFrame({"slot": [s[0] for s in SLOTS], "timsi_count": counts})
    total = t["timsi_count"].sum()
    t["pct"] = (100 * t["timsi_count"] / total).round(2) if total else 0.0
    t["cumulative_pct"] = (100 * t["timsi_count"].cumsum() / total).round(2) if total else 0.0
    return t


def q13(source):
    secs_all = delivery_seconds(load(source))
    never = secs_all.index[secs_all.isna()].tolist()
    secs = secs_all.dropna()
    secs = secs[secs >= 0]
    table = slot_table(secs)

    print(f"TIMSIs: {len(secs_all)}   delivered: {len(secs)}   never delivered: {len(never)}\n")
    print(table.to_string(index=False, float_format=lambda v: f"{v:.2f}"))
    if never:
        print("\nNever delivered:", ", ".join(never))

    fig, ax = plt.subplots(figsize=(8, 4.5))
    bars = ax.bar(table["slot"], table["pct"], color="#2b6cb0")
    for bar, pct in zip(bars, table["pct"]):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.8,
                f"{pct:.1f}%", ha="center", va="bottom")
    ax.set_xlabel("Delivery time")
    ax.set_ylabel("% of delivered TIMSIs")
    ax.set_title("OTA delivery time distribution")
    ax.set_ylim(0, max(table["pct"].max() * 1.25, 10))
    fig.tight_layout()
    fig.savefig("ota_slots.png", dpi=150)
    print("\nChart saved to ota_slots.png")


# ----------------------------- Q14 -----------------------------
def decode_tbcd(hex_string):
    """'00 01 01 21 43 65 87 F9' -> '001010123456789'"""
    cleaned = re.sub(r"[\s:\-]", "", str(hex_string))
    try:
        data = bytes.fromhex(cleaned)
    except ValueError:
        raise ValueError(f"not a valid hex string: {hex_string!r}") from None
    if not data:
        raise ValueError("empty input")
    digits = []
    for i, byte in enumerate(data):
        low, high = byte & 0x0F, byte >> 4          # first digit = LOW nibble
        if low > 9:
            raise ValueError(f"invalid nibble {low:X} in byte {i}")
        digits.append(str(low))
        if high == 0xF:                              # filler: last byte only
            if i != len(data) - 1:
                raise ValueError(f"filler F before the last byte (byte {i})")
        elif high > 9:
            raise ValueError(f"invalid nibble {high:X} in byte {i}")
        else:
            digits.append(str(high))
    return "".join(digits)


def encode_tbcd(digits):
    """'001010123456789' -> '00 01 01 21 43 65 87 F9'"""
    digits = str(digits).strip()
    if not re.fullmatch(r"[0-9]+", digits):
        raise ValueError(f"digits only (0-9), got {digits!r}")
    if len(digits) % 2:
        digits += "F"                                # filler for odd length
    return " ".join(f"{int(b, 16):X}{int(a, 16):X}"
                    for a, b in zip(digits[0::2], digits[1::2]))


def q14():
    imsi, hex_form = "001010123456789", "00 01 01 21 43 65 87 F9"
    assert decode_tbcd(hex_form) == imsi
    assert encode_tbcd(imsi) == hex_form
    print('decode_tbcd("00 01 01 21 43 65 87 F9") ->', decode_tbcd(hex_form))
    print('encode_tbcd("001010123456789")         ->', encode_tbcd(imsi))


if __name__ == "__main__":
    source = sys.argv[1] if len(sys.argv) > 1 else io.StringIO(SAMPLE_CSV)
    print("=== Q13: slot table ===")
    q13(source)
    print("\n=== Q14: TBCD ===")
    q14()
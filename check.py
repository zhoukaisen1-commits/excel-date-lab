"""订位合表练习，Python 3.9+。仅读取随附的两本样表，不修改文件。"""
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
ORIGINS = {1900: datetime(1899, 12, 30), 1904: datetime(1904, 1, 1)}
TARGET = datetime(2026, 12, 27, 18)


@dataclass(frozen=True)
class Booking:
    code: str
    epoch: int
    value: Decimal
    seats: int


def epoch_of(workbook):
    prop = workbook.find(NS + "workbookPr")
    flag = "0" if prop is None else prop.get("date1904", "0")
    if flag in ("true", "1"):
        return 1904
    if flag in ("false", "0"):
        return 1900
    raise ValueError("无法识别工作簿日期系统")


def read_example(file):
    # 仅适用本题两份未改写的样表。单工作表，A 列直接存文本，B、C 列存数字。
    with ZipFile(file) as book:
        epoch = epoch_of(ET.fromstring(book.read("xl/workbook.xml")))
        sheet = ET.fromstring(book.read("xl/worksheets/sheet1.xml"))
    for row in sheet.find(NS + "sheetData"):
        if row.get("r") == "1":
            continue
        values = {c.get("r")[0]: c.findtext(NS + "v") for c in row}
        yield Booking(values["A"], epoch, Decimal(values["B"]), int(values["C"]))


def show_time(value, epoch):
    # 只处理这批现代日期和整分钟场次，保留小数部分。早期序列号不在练习范围内。
    if epoch not in ORIGINS or value < 61:
        raise ValueError("超出本练习的日期范围")
    minutes = value * 1440
    if minutes != minutes.to_integral_value():
        raise ValueError("本练习只支持精确到整分钟的序列值")
    return ORIGINS[epoch] + timedelta(minutes=int(minutes))


def group(records, *, pretend_1900=False):
    totals = defaultdict(int)
    for r in records:
        moment = show_time(r.value, 1900 if pretend_1900 else r.epoch)
        totals[moment] += r.seats
    return dict(sorted(totals.items()))


def main():
    rows = [r for name in ("A.xlsx", "B.xlsx") for r in read_example(HERE / name)]
    for r in rows:
        when = show_time(r.value, r.epoch)
        print(f"{r.code}  {r.epoch}  {r.value:.2f}  {when:%Y-%m-%d %H:%M}  {r.seats} 人")
    wrong = group(rows, pretend_1900=True)
    right = group(rows)
    for name, result in (("误用同一起点", wrong), ("按工作簿换算", right)):
        print(f"\n{name}  共 {sum(result.values())} 人")
        for moment, seats in result.items():
            print(f"  {moment:%Y-%m-%d %H:%M}  {seats} 人")
    expected = {datetime(2022, 12, 26, 18): 3, TARGET: 11, datetime(2026, 12, 28, 12): 2}
    if (right != expected or wrong.get(TARGET) != 4 or sum(wrong.values()) != 16
            or len(rows) != 4 or {r.code for r in rows} != {"A01", "A02", "B01", "B02"}
            or group(reversed(rows)) != expected):
        raise SystemExit("样例与预期不符，请复查源文件及日期口径。")
    print("\n核对通过。12 月 27 日晚场应备 11 把椅子。")


if __name__ == "__main__":
    main()

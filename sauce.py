#!/usr/bin/env python3
import argparse
import json
import os
import sys
from datetime import datetime

DATA_PATH = os.path.expanduser("~/.hot_sauce.json")
VALID_CHILI_TYPES = {"小米椒", "朝天椒", "灯笼椒", "混合"}


def load_data():
    if os.path.exists(DATA_PATH):
        with open(DATA_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"sauces": []}


def save_data(data):
    with open(DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def gen_id(data):
    if not data["sauces"]:
        return "S001"
    max_num = max(int(s["id"][1:]) for s in data["sauces"])
    return f"S{max_num + 1:03d}"


def cmd_add(args):
    if args.chili_type not in VALID_CHILI_TYPES:
        print(f"错误：辣椒类型必须是 {', '.join(sorted(VALID_CHILI_TYPES))} 之一")
        sys.exit(1)
    if args.chili_ratio < 0 or args.chili_ratio > 1:
        print("错误：辣椒比例应在 0~1 之间")
        sys.exit(1)

    data = load_data()
    entry = {
        "id": gen_id(data),
        "name": args.name,
        "tomato_kg": args.tomato_kg,
        "chili_type": args.chili_type,
        "chili_ratio": args.chili_ratio,
        "spices": args.spices,
        "make_date": args.date or datetime.now().strftime("%Y-%m-%d"),
        "tastings": [],
        "consumed": False,
    }
    data["sauces"].append(entry)
    save_data(data)
    print(f"✅ 已添加配方 [{entry['id']}] {entry['name']}")


def cmd_taste(args):
    if not isinstance(args.score, int) or args.score < 1 or args.score > 10:
        print("错误：评分必须是 1~10 的整数")
        sys.exit(1)

    data = load_data()
    sauce = _find_sauce(data, args.id)
    if sauce is None:
        return

    tasting = {
        "score": args.score,
        "notes": args.notes or "",
        "date": args.date or datetime.now().strftime("%Y-%m-%d"),
    }
    sauce["tastings"].append(tasting)
    save_data(data)
    avg = _avg_score(sauce)
    print(f"👅 已记录品尝 [{sauce['id']}] {sauce['name']}")
    print(f"   本次评分：{args.score}/10  累计均分：{avg:.1f}/10")


def cmd_best(args):
    data = load_data()
    scored = [s for s in data["sauces"] if s["tastings"]]
    if not scored:
        print("暂无评分记录")
        return

    scored.sort(key=lambda s: _avg_score(s), reverse=True)
    top = scored[:3]
    print("🏆 最佳配方 Top3：")
    print("-" * 60)
    for i, s in enumerate(top, 1):
        avg = _avg_score(s)
        count = len(s["tastings"])
        status = " [已用完]" if s["consumed"] else ""
        print(f"  {i}. [{s['id']}] {s['name']}{status}")
        print(f"     均分 {avg:.1f}/10 ({count}次品尝)  "
              f"番茄{s['tomato_kg']}kg  {s['chili_type']} {s['chili_ratio']:.0%}")
        print(f"     调料：{s['spices']}")
        print("-" * 60)


def cmd_compare(args):
    data = load_data()
    s1 = _find_sauce(data, args.id1, quiet=True)
    s2 = _find_sauce(data, args.id2, quiet=True)
    missing = []
    if s1 is None:
        missing.append(args.id1)
    if s2 is None:
        missing.append(args.id2)
    if missing:
        for mid in missing:
            print(f"错误：找不到配方 {mid}")
        sys.exit(1)

    fields = [
        ("名称", lambda s: s["name"]),
        ("制作日期", lambda s: s["make_date"]),
        ("番茄(kg)", lambda s: str(s["tomato_kg"])),
        ("辣椒类型", lambda s: s["chili_type"]),
        ("辣椒比例", lambda s: f"{s['chili_ratio']:.0%}"),
        ("调料", lambda s: s["spices"]),
        ("平均评分", lambda s: f"{_avg_score(s):.1f}/10" if s["tastings"] else "未评分"),
        ("品尝次数", lambda s: str(len(s["tastings"]))),
        ("状态", lambda s: "已用完" if s["consumed"] else "在用"),
    ]

    w = 14
    print(f"{'字段':<{w}} {s1['id'] + ' ' + s1['name']:<24} {s2['id'] + ' ' + s2['name']:<24}")
    print("=" * (w + 50))
    for label, fn in fields:
        print(f"{label:<{w}} {fn(s1):<24} {fn(s2):<24}")
    print("=" * (w + 50))


def cmd_consumed(args):
    data = load_data()
    sauce = _find_sauce(data, args.id)
    if sauce is None:
        return
    if sauce["consumed"]:
        print(f"[{sauce['id']}] {sauce['name']} 已经标记过已用完")
        return
    sauce["consumed"] = True
    save_data(data)
    print(f"🏁 [{sauce['id']}] {sauce['name']} 已标记为用完")


def _find_sauce(data, sid, quiet=False):
    for s in data["sauces"]:
        if s["id"] == sid:
            return s
    if not quiet:
        print(f"错误：找不到配方 {sid}")
    return None


def _avg_score(sauce):
    if not sauce["tastings"]:
        return 0
    return sum(t["score"] for t in sauce["tastings"]) / len(sauce["tastings"])


def main():
    parser = argparse.ArgumentParser(description="番茄辣酱家庭自制记录工具")
    sub = parser.add_subparsers(dest="command")

    p_add = sub.add_parser("add", help="添加新配方")
    p_add.add_argument("name", help="配方名称")
    p_add.add_argument("--tomato-kg", type=float, required=True, help="番茄重量(kg)")
    p_add.add_argument("--chili-type", required=True, choices=sorted(VALID_CHILI_TYPES),
                       help="辣椒类型：小米椒/朝天椒/灯笼椒/混合")
    p_add.add_argument("--chili-ratio", type=float, required=True, help="辣椒占番茄比例(0~1)")
    p_add.add_argument("--spices", required=True, help="调料配方描述")
    p_add.add_argument("--date", help="制作日期 YYYY-MM-DD")

    p_taste = sub.add_parser("taste", help="记录品尝")
    p_taste.add_argument("id", help="配方ID")
    p_taste.add_argument("--score", type=int, required=True, help="评分1-10")
    p_taste.add_argument("--notes", help="品尝笔记")
    p_taste.add_argument("--date", help="品尝日期 YYYY-MM-DD")

    p_best = sub.add_parser("best", help="Top3最高平均分配方")

    p_cmp = sub.add_parser("compare", help="并排对比两个配方")
    p_cmp.add_argument("id1", help="配方ID1")
    p_cmp.add_argument("id2", help="配方ID2")

    p_con = sub.add_parser("consumed", help="标记已用完")
    p_con.add_argument("id", help="配方ID")

    args = parser.parse_args()

    if args.command == "add":
        cmd_add(args)
    elif args.command == "taste":
        cmd_taste(args)
    elif args.command == "best":
        cmd_best(args)
    elif args.command == "compare":
        cmd_compare(args)
    elif args.command == "consumed":
        cmd_consumed(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
生育鸿沟计算器 CLI
usage: python3 cli.py --city 北京 --income 8000 --savings 100000 [--children 1]
"""
import sys, os, argparse
sys.path.insert(0, os.path.dirname(__file__))

from src.data import CITIES
from src.calculator import feasibility, city_compare, counterfactual


def fmt(n):
    if n >= 10000:
        return f"{n/10000:.1f}万"
    return f"{n:,}元"


def print_result(r):
    c = r["cost"]
    print(f"\n{'='*52}")
    print(f"  城市：{r['city']}  |  月收入：{fmt(r['monthly_income'])}  |  储蓄：{fmt(r['savings'])}")
    print(f"{'='*52}")
    print(f"\n【养育全成本到22岁】")
    names = {
        "birth": "生育成本",
        "age_0_3": "0-3岁",
        "age_3_6": "3-6岁",
        "age_6_12": "6-12岁",
        "age_12_18": "12-18岁",
        "age_18_22": "18-22岁",
        "daily_0_18": "日常(0-18)",
    }
    for k, name in names.items():
        bar_len = int(c["stages"][k] / c["total_to_22"] * 30)
        bar = "█" * bar_len
        print(f"  {name:<12} {bar:<30} {fmt(c['stages'][k])}")
    print(f"\n  0-18岁合计：{fmt(c['total_to_18'])}  |  0-22岁合计：{fmt(c['total_to_22'])}")
    print(f"  政府补贴：-{fmt(c['subsidy'])}  |  净支出(22岁)：{fmt(c['net_to_22'])}")
    print(f"  年均：{fmt(c['annual_avg'])}/年")

    print(f"\n【生育可行性评分】")
    score = r["score"]
    bar = "█" * int(score / 5) + "░" * (20 - int(score / 5))
    print(f"  {bar} {score}/100  [{r['grade']}] {r['verdict']}")
    print(f"  年均养育占收入 {r['income_ratio']*100:.1f}%  |  总负担 {r['burden_years']} 年年收入")
    if r["months_to_save"] > 0:
        print(f"  还需攒 {r['months_to_save']:.0f} 个月才能覆盖头3年成本")

    print(f"\n【生育鸿沟：你 vs 百亿富豪】")
    print(f"  富豪可养 {r['xu_bo_can_afford']} 个孩子（按美国代孕108万/个）")
    print(f"  你能养 {r['child_count']} 个  |  财富差距 = 生育能力差距 {r['gap_ratio']}×")
    print()


def print_counterfactual(cf, city):
    print(f"\n【反事实模拟：{city}】基准分 {cf['base_score']:.1f} [{cf['base_grade']}]")
    for s in cf["scenarios"]:
        sign = "+" if s["delta"] > 0 else ""
        print(f"  {s['name']:<16} → {s['score']:.0f}分 ({sign}{s['delta']}分)  {s['note']}")
    print()


def main():
    parser = argparse.ArgumentParser(description="生育鸿沟计算器")
    parser.add_argument("--city", default="北京", choices=list(CITIES.keys()))
    parser.add_argument("--income", type=int, default=8000)
    parser.add_argument("--savings", type=int, default=100000)
    parser.add_argument("--children", type=int, default=1)
    parser.add_argument("--compare", action="store_true", help="横向对比所有城市")
    parser.add_argument("--cf", action="store_true", help="反事实模拟")
    args = parser.parse_args()

    r = feasibility(args.city, args.income, args.savings, args.children)
    print_result(r)

    if args.cf:
        cf = counterfactual(args.city, args.income, args.savings)
        print_counterfactual(cf, args.city)

    if args.compare:
        print(f"\n【城市横向对比（月收入{fmt(args.income)}，储蓄{fmt(args.savings)}）】")
        rows = city_compare(args.income, args.savings, args.children)
        for city, v in rows:
            print(f"  {city:<4} {v['score']:5.1f}分 [{v['grade']}] 养到22岁{fmt(v['total_to_22'])} 负担{v['burden_years']}年")
        print()


if __name__ == "__main__":
    main()

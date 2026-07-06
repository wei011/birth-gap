from src.data import CITIES, XU_BO_SURROGACY_COST_PER_CHILD_USD, XU_BO_NET_WORTH_CNY, USD_TO_CNY


def compute_child_cost(city_name, child_num=1):
    """养育一个孩子到22岁的全成本拆解"""
    c = CITIES[city_name]

    stages = {
        "birth":      c["birth_cost"],
        "age_0_3":    c["age_0_3_monthly"] * 36,
        "age_3_6":    c["age_3_6_annual"] * 3,
        "age_6_12":   c["age_6_12_annual"] * 6,
        "age_12_18":  c["age_12_18_annual"] * 6,
        "age_18_22":  c["age_18_22_annual"] * 4,
        "daily_0_18": c["daily_annual"] * 18,
    }
    total_22 = sum(stages.values())
    total_18 = total_22 - stages["age_18_22"]

    subsidy_key = f"subsidy_{min(child_num, 3)}"
    subsidy = c.get(subsidy_key, c["subsidy_1"])

    return {
        "stages": stages,
        "total_to_18": total_18,
        "total_to_22": total_22,
        "subsidy": subsidy,
        "net_to_18": total_18 - subsidy,
        "net_to_22": total_22 - subsidy,
        "annual_avg": round(total_22 / 22),
    }


def feasibility(city_name, monthly_income, savings, child_count=1):
    """
    生育可行性综合评估
    score 0-100，越高越有能力
    """
    c = CITIES[city_name]
    cost = compute_child_cost(city_name, child_count)
    annual_income = monthly_income * 12

    # 指标1：年均养育支出占年收入比（越低越好，理想<30%）
    annual_cost = cost["annual_avg"]
    income_ratio = annual_cost / annual_income
    score_income = max(0.0, 1.0 - (income_ratio - 0.2) / 0.6) * 40  # 满分40

    # 指标2：储蓄能覆盖头3年成本的比例
    first_3_cost = cost["stages"]["birth"] + cost["stages"]["age_0_3"]
    savings_ratio = savings / first_3_cost if first_3_cost > 0 else 0
    score_savings = min(1.0, savings_ratio) * 30  # 满分30

    # 指标3：总成本相当于多少年年收入（越少越好，理想<4年）
    burden_years = cost["net_to_22"] / annual_income
    score_burden = max(0.0, 1.0 - (burden_years - 4) / 10) * 30  # 满分30

    score = round(score_income + score_savings + score_burden, 1)
    score = max(0.0, min(100.0, score))

    if score >= 75:
        grade, verdict = "A", "财务上完全可以生育"
    elif score >= 55:
        grade, verdict = "B", "基本可行，需要做好规划"
    elif score >= 35:
        grade, verdict = "C", "压力较大，建议先储备资金"
    elif score >= 15:
        grade, verdict = "D", "压力沉重，当前收入难以支撑"
    else:
        grade, verdict = "F", "当前财务状况不建议生育"

    # 攒够头3年需要多少个月（扣除补贴）
    months_to_save = max(0, (first_3_cost - cost["subsidy"] - savings) / monthly_income)

    # 徐波对比
    xu_bo_cost_per_child_cny = XU_BO_SURROGACY_COST_PER_CHILD_USD * USD_TO_CNY
    xu_bo_can_afford = int(XU_BO_NET_WORTH_CNY / xu_bo_cost_per_child_cny)
    gap_ratio = round(xu_bo_can_afford / child_count)

    return {
        "city": city_name,
        "monthly_income": monthly_income,
        "savings": savings,
        "child_count": child_count,
        "cost": cost,
        "score": score,
        "grade": grade,
        "verdict": verdict,
        "income_ratio": round(income_ratio, 3),
        "burden_years": round(burden_years, 1),
        "months_to_save": round(months_to_save, 1),
        "xu_bo_can_afford": xu_bo_can_afford,
        "gap_ratio": gap_ratio,
        "annual_income": annual_income,
        "city_avg_income": c["avg_monthly_income"],
    }


def city_compare(monthly_income=8000, savings=100000, child_count=1):
    """横向对比所有城市的生育可行性（同等收入）"""
    results = {}
    for city in CITIES:
        r = feasibility(city, monthly_income, savings, child_count)
        results[city] = {
            "score": r["score"],
            "grade": r["grade"],
            "total_to_22": r["cost"]["total_to_22"],
            "burden_years": r["burden_years"],
            "verdict": r["verdict"],
        }
    return sorted(results.items(), key=lambda x: x[1]["score"], reverse=True)


def counterfactual(city_name, monthly_income, savings):
    """反事实模拟：政策改变后，可行性变化多少"""
    base = feasibility(city_name, monthly_income, savings)
    base_score = base["score"]

    scenarios = []

    # 场景1：生育补贴翻3倍
    c_mod = dict(CITIES[city_name])
    c_mod["subsidy_1"] = CITIES[city_name]["subsidy_1"] * 3
    import src.data as _d
    _orig = _d.CITIES[city_name]
    _d.CITIES[city_name] = c_mod
    s1 = feasibility(city_name, monthly_income, savings)
    _d.CITIES[city_name] = _orig
    scenarios.append({
        "name": "政府补贴翻3倍",
        "score": s1["score"],
        "delta": round(s1["score"] - base_score, 1),
        "note": f"补贴从{_orig['subsidy_1']//10000}万涨到{c_mod['subsidy_1']//10000}万"
    })

    # 场景2：幼儿园全免费（age_3_6清零）
    c_mod2 = dict(CITIES[city_name])
    c_mod2["age_3_6_annual"] = 0
    _d.CITIES[city_name] = c_mod2
    s2 = feasibility(city_name, monthly_income, savings)
    _d.CITIES[city_name] = _orig
    scenarios.append({
        "name": "幼儿园全免费",
        "score": s2["score"],
        "delta": round(s2["score"] - base_score, 1),
        "note": f"节省{CITIES[city_name]['age_3_6_annual']*3//10000}万"
    })

    # 场景3：义务教育阶段全包（6-18岁辅导费消失）
    c_mod3 = dict(CITIES[city_name])
    c_mod3["age_6_12_annual"] = c_mod3["age_6_12_annual"] // 3   # 只剩基础
    c_mod3["age_12_18_annual"] = c_mod3["age_12_18_annual"] // 3
    _d.CITIES[city_name] = c_mod3
    s3 = feasibility(city_name, monthly_income, savings)
    _d.CITIES[city_name] = _orig
    orig_save = (CITIES[city_name]["age_6_12_annual"] * 4 + CITIES[city_name]["age_12_18_annual"] * 4) // 10000
    scenarios.append({
        "name": "教育培训费降2/3",
        "score": s3["score"],
        "delta": round(s3["score"] - base_score, 1),
        "note": f"节省约{orig_save}万课外培训费"
    })

    # 场景4：月收入翻倍
    s4 = feasibility(city_name, monthly_income * 2, savings)
    scenarios.append({
        "name": "月收入翻倍",
        "score": s4["score"],
        "delta": round(s4["score"] - base_score, 1),
        "note": "自力更生的最直接路径"
    })

    return {
        "base_score": base_score,
        "base_grade": base["grade"],
        "scenarios": scenarios,
    }

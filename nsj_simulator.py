import streamlit as st
import pandas as pd
from datetime import date
import math
import io
import plotly.graph_objects as go

# =========================================================
# 页面设定 / ページ設定
# =========================================================
st.set_page_config(page_title="NSJ Seminar Simulator", layout="wide")

with st.sidebar:
    language = st.radio("语言 / 言語", ["中文", "日本語"], horizontal=True)

def L(cn, jp):
    return cn if language == "中文" else jp

def yen(x):
    return f"{x:,.0f} 円"

# =========================================================
# 定数 / 常量
# =========================================================
EVENT_DATE                    = date(2021, 6, 19)
TIMING_A                      = date(2020, 12, 18)
TIMING_B                      = date(2021, 3, 19)
TIMING_C                      = date(2021, 5, 21)
TIMING_D                      = date(2021, 6, 18)

VENUE_RESERVATION_DATE        = TIMING_A
PRE_MEETING_DATE              = TIMING_A
WEB_AD_CONTRACT               = TIMING_A
LECTURER_ADVANCE_PAYMENT_DATE = date(2020, 12, 31)
WEB_AD_START                  = date(2021, 3, 12)
PAMPHLET_PRINT_DATE           = date(2021, 2, 26)
PAMPHLET_SEND_DATE            = TIMING_B
RECRUIT_START                 = date(2021, 4, 26)
RECRUIT_END                   = date(2021, 5, 14)
# ✅ 修正①：case勘误 — 参加人数确定日为5月第2金曜日（5/14），非5月第3金曜日（5/21）
PARTICIPANT_FIXED_DATE        = date(2021, 5, 14)
VENUE_FULL_PAYMENT_DATE       = TIMING_C
LUNCH_FREE_CANCEL_LIMIT       = date(2021, 6, 16)
COFFEE_FREE_CANCEL_LIMIT      = date(2021, 6, 18)

VENUE_TOTAL                   = 400_000
VENUE_DEPOSIT                 = int(VENUE_TOTAL * 0.30)
LECTURER_TOTAL                = 500_000
LECTURER_CANCEL_AFTER_MEETING = 250_000
STAFF_MONTHLY_SALARY          = 420_000
WORKING_DAYS_PER_MONTH        = 21
STAFF_MAN_DAYS                = 20
STAFF_DAILY_COST              = STAFF_MONTHLY_SALARY / WORKING_DAYS_PER_MONTH
STAFF_COST                    = STAFF_DAILY_COST * STAFF_MAN_DAYS
WEB_AD_TOTAL                  = 250_000
WEB_AD_ADVANCE                = 125_000
PAMPHLET_PRINT_COST           = 80_000
PAMPHLET_SEND_COST            = 120_000
TEXTBOOK_UNIT                 = 200
CASE_UNIT                     = 1_500
NAMEPLATE_UNIT                = 100
SPARE_COPIES                  = 5
LUNCH_UNIT                    = 1_300
COFFEE_UNIT_PER_10_CUPS       = 4_000
STUDENT_CANCEL_PENALTY_RATE   = 0.50

VARIABLE_COST_PER_PERSON = TEXTBOOK_UNIT + CASE_UNIT + NAMEPLATE_UNIT + LUNCH_UNIT  # 3,100
FIXED_COST_TOTAL = (VENUE_TOTAL + LECTURER_TOTAL + STAFF_COST +
                    WEB_AD_TOTAL + PAMPHLET_PRINT_COST + PAMPHLET_SEND_COST)

# =========================================================
# 収入計算 / 收入计算
# =========================================================
def calculate_revenue(registered, student_cancel, final_people, fee, nsj_cancel):
    penalty = student_cancel * fee * STUDENT_CANCEL_PENALTY_RATE
    if nsj_cancel:
        tuition = 0
        process = (
            L("NSJ取消时，实际参加者报名费退还 = 0 円",
              "NSJ側キャンセルのため実参加者受講料は返金 = 0 円")
            + "\n"
            + L(f"募集期内取消违约金 = {student_cancel} × {yen(fee)} × 50% = {yen(penalty)}",
                f"募集期間中受講生キャンセル料 = {student_cancel} × {yen(fee)} × 50% = {yen(penalty)}")
        )
    else:
        tuition = final_people * fee
        process = (
            L(f"参加者报名费 = {final_people} × {yen(fee)} = {yen(tuition)}",
              f"受講料 = {final_people} × {yen(fee)} = {yen(tuition)}")
            + "\n"
            + L(f"募集期内取消违约金 = {student_cancel} × {yen(fee)} × 50% = {yen(penalty)}",
                f"募集期間中受講生キャンセル料 = {student_cancel} × {yen(fee)} × 50% = {yen(penalty)}")
        )
    return tuition + penalty, tuition, penalty, process

# =========================================================
# コーヒー計算 / 咖啡计算
# =========================================================
def calculate_coffee_cost(final_people):
    coffee_people = final_people + 1 + 4
    units = math.ceil(coffee_people / 10)
    cups = units * 10
    cost = units * COFFEE_UNIT_PER_10_CUPS
    process = L(
        f"需要 {coffee_people} 杯（参加者{final_people}+讲师1+员工4），10杯单位→{cups}杯，{units}×{yen(COFFEE_UNIT_PER_10_CUPS)} = {yen(cost)}",
        f"必要 {coffee_people} 杯（受講者{final_people}+講師1+スタッフ4）、10杯単位→{cups}杯、{units}×{yen(COFFEE_UNIT_PER_10_CUPS)} = {yen(cost)}"
    )
    return cost, coffee_people, cups, process

# =========================================================
# 原価コンポーネント計算 / 成本组件计算
# =========================================================
def calculate_component_rows(final_people, cancel_date=None):
    normal_rows = []
    cancel_rows = []
    avoidable_rows = []
    normal_total = cancel_total = avoidable_total = 0

    ITEM    = L("项目", "項目")
    AMOUNT  = L("金额", "金額")
    PROCESS = L("计算过程", "計算過程")

    def add(label, n_amt, n_proc, c_amt=None, c_proc=None):
        nonlocal normal_total, cancel_total, avoidable_total
        normal_rows.append([label, n_amt, n_proc])
        normal_total += n_amt
        if cancel_date is not None:
            cancel_rows.append([label, c_amt, c_proc])
            cancel_total += c_amt
            av = max(0, n_amt - c_amt)
            if av > 0:
                avoidable_rows.append([label, av,
                    L(f"举办时 {yen(n_amt)} − 取消后承担 {yen(c_amt)} = 可回避 {yen(av)}",
                      f"開催時 {yen(n_amt)} − キャンセル後負担 {yen(c_amt)} = 回避可能 {yen(av)}")])
                avoidable_total += av

    # 1. 会場費
    if cancel_date is not None:
        if   cancel_date < VENUE_RESERVATION_DATE:  cv, cp = 0,            L("会场预约前取消 → 0", "会場予約前キャンセル → 0")
        elif cancel_date < VENUE_FULL_PAYMENT_DATE: cv, cp = VENUE_DEPOSIT, L(f"已预约未全付，损失预约金 {yen(VENUE_DEPOSIT)}", f"予約済・全額未払、予約金のみ {yen(VENUE_DEPOSIT)}")
        else:                                        cv, cp = VENUE_TOTAL,   L(f"全额已付，无法回避 {yen(VENUE_TOTAL)}", f"全額支払済、回避不可 {yen(VENUE_TOTAL)}")
    else: cv = cp = None
    add(L("会场费", "会場費"), VENUE_TOTAL,
        L(f"会场使用料 = {yen(VENUE_TOTAL)}", f"会場使用料 = {yen(VENUE_TOTAL)}"), cv, cp)

    # 2. 講師料
    if cancel_date is not None:
        if cancel_date < PRE_MEETING_DATE: lv, lp = 0, L("MTG前取消，讲师费 = 0", "MTG前キャンセル、講師料 = 0")
        else:                               lv, lp = LECTURER_CANCEL_AFTER_MEETING, L(
            f"MTG后NSJ侧取消，讲师费半额 = {yen(LECTURER_CANCEL_AFTER_MEETING)}",
            f"MTG後NSJ都合キャンセル、講師料半額 = {yen(LECTURER_CANCEL_AFTER_MEETING)}")
    else: lv = lp = None
    add(L("讲师费", "講師料"), LECTURER_TOTAL,
        L(f"讲师费 = {yen(LECTURER_TOTAL)}", f"講師料 = {yen(LECTURER_TOTAL)}"), lv, lp)

    # 3. 社内人件費 ✅ 修正②：固定薪资 = 埋没原价，取消后仍全额承担，回避可能原价 = 0
    if cancel_date is not None:
        sv = STAFF_COST
        sp = L(
            f"员工为固定薪资制，无论是否举办均已发生，属于埋没原价，取消后仍承担全额 {yen(STAFF_COST)}",
            f"社内従業員は固定給のため、開催有無に関わらず全額発生。埋没原価であり、キャンセル後も全額負担 {yen(STAFF_COST)}"
        )
    else: sv = sp = None
    add(L("员工工资（固定薪资·埋没原价）", "社内人件費（固定給・埋没原価）"), STAFF_COST,
        L(f"{yen(STAFF_MONTHLY_SALARY)} ÷ {WORKING_DAYS_PER_MONTH}日 × {STAFF_MAN_DAYS}人日 = {yen(STAFF_COST)}",
          f"{yen(STAFF_MONTHLY_SALARY)} ÷ {WORKING_DAYS_PER_MONTH}日 × {STAFF_MAN_DAYS}人日 = {yen(STAFF_COST)}"), sv, sp)

    # 4. Web広告費
    if cancel_date is not None:
        if   cancel_date < WEB_AD_CONTRACT: wv, wp = 0,            L("契约前取消 → 0", "契約前キャンセル → 0")
        elif cancel_date < WEB_AD_START:    wv, wp = WEB_AD_ADVANCE, L(f"契约后开始前，损失前金 {yen(WEB_AD_ADVANCE)}", f"契約後・開始前、前金のみ {yen(WEB_AD_ADVANCE)}")
        else:                                wv, wp = WEB_AD_TOTAL,  L(f"广告已开始，全额 {yen(WEB_AD_TOTAL)}", f"広告開始後、全額 {yen(WEB_AD_TOTAL)}")
    else: wv = wp = None
    add(L("Web广告费", "Web広告費"), WEB_AD_TOTAL,
        L(f"Web广告费 = {yen(WEB_AD_TOTAL)}", f"Web広告費 = {yen(WEB_AD_TOTAL)}"), wv, wp)

    # 5. パンフレット
    total_p = PAMPHLET_PRINT_COST + PAMPHLET_SEND_COST
    if cancel_date is not None:
        if   cancel_date < PAMPHLET_PRINT_DATE: pv, pp = 0,                  L("印刷前取消 → 0", "印刷前キャンセル → 0")
        elif cancel_date < PAMPHLET_SEND_DATE:  pv, pp = PAMPHLET_PRINT_COST, L(f"已印刷未邮送，印刷费 {yen(PAMPHLET_PRINT_COST)}", f"印刷後・発送前、印刷費 {yen(PAMPHLET_PRINT_COST)}")
        else:                                    pv, pp = total_p,             L(f"已邮送，全额 {yen(total_p)}", f"発送済、全額 {yen(total_p)}")
    else: pv = pp = None
    add(L("宣传册费用", "パンフレット費"), total_p,
        L(f"印刷 {yen(PAMPHLET_PRINT_COST)} + 邮送 {yen(PAMPHLET_SEND_COST)} = {yen(total_p)}",
          f"印刷 {yen(PAMPHLET_PRINT_COST)} + 発送 {yen(PAMPHLET_SEND_COST)} = {yen(total_p)}"), pv, pp)

    # 6. 教材・ケース・ネームプレート ✅ 修正①适用：PARTICIPANT_FIXED_DATE = 5/14
    tb = TEXTBOOK_UNIT  * (final_people + SPARE_COPIES)
    ca = CASE_UNIT      * (final_people + SPARE_COPIES)
    nm = NAMEPLATE_UNIT * final_people
    total_m = tb + ca + nm
    if cancel_date is not None:
        if cancel_date < PARTICIPANT_FIXED_DATE:
            mv, mp = 0, L("5/14（人数确定日）前取消，教材尚未发注 → 0",
                          "5/14（受講生数確定日）前キャンセル、教材未発注 → 0")
        else:
            mv, mp = total_m, L(f"5/14以后人数已定，教材已发注 {yen(total_m)}",
                                f"5/14以降、受講生数確定後、教材発注済 {yen(total_m)}")
    else: mv = mp = None
    add(L("教材・案例・名牌", "教材・ケース・ネームプレート"), total_m,
        L(f"教材 {yen(tb)} + 案例 {yen(ca)} + 名牌 {yen(nm)} = {yen(total_m)}",
          f"教材 {yen(tb)} + ケース {yen(ca)} + ネームプレート {yen(nm)} = {yen(total_m)}"), mv, mp)

    # 7. 昼食代
    lunch_count = final_people + 1 + 4
    normal_lunch = LUNCH_UNIT * lunch_count
    if cancel_date is not None:
        if cancel_date <= LUNCH_FREE_CANCEL_LIMIT: luv, lup = 0,           L("3日前以前取消 → 0", "3日前まで → 0")
        else:                                       luv, lup = normal_lunch, L(f"超过免费期限，全额 {yen(normal_lunch)}", f"無料期限後、全額 {yen(normal_lunch)}")
    else: luv = lup = None
    add(L("午餐费", "昼食代"), normal_lunch,
        L(f"{LUNCH_UNIT} × ({final_people}+讲师1+员工4) = {yen(normal_lunch)}",
          f"{LUNCH_UNIT} × ({final_people}+講師1+スタッフ4) = {yen(normal_lunch)}"), luv, lup)

    # 8. コーヒーサービス
    coffee_cost, coffee_ppl, order_cups, coffee_proc = calculate_coffee_cost(final_people)
    if cancel_date is not None:
        if cancel_date <= COFFEE_FREE_CANCEL_LIMIT: cofv, cofp = 0,          L("前日以前取消 → 0", "前日まで → 0")
        else:                                         cofv, cofp = coffee_cost, L(f"超过期限，{yen(coffee_cost)}", f"期限後、{yen(coffee_cost)}")
    else: cofv = cofp = None
    add(L("咖啡服务", "コーヒーサービス"), coffee_cost, coffee_proc, cofv, cofp)

    dn = pd.DataFrame(normal_rows,    columns=[ITEM, AMOUNT, PROCESS])
    dc = pd.DataFrame(cancel_rows,    columns=[ITEM, AMOUNT, PROCESS]) if cancel_date else pd.DataFrame(columns=[ITEM, AMOUNT, PROCESS])
    da = pd.DataFrame(avoidable_rows, columns=[ITEM, AMOUNT, PROCESS]) if avoidable_rows else pd.DataFrame(columns=[ITEM, AMOUNT, PROCESS])
    return dn, normal_total, dc, cancel_total, da, avoidable_total, ITEM, AMOUNT, PROCESS

# =========================================================
# ✅ 修正⑦：时间轴可视化 / タイムライン可視化
# =========================================================
def render_timeline(cancel_date=None):
    events = [
        (TIMING_A,                   L("(a) 半年前\n会场预约・MTG・广告契约", "(a) 半年前\n会場予約・MTG・広告契約"), "#1565C0"),
        (LECTURER_ADVANCE_PAYMENT_DATE, L("讲师前金支付",   "講師前金支払"),   "#37474F"),
        (PAMPHLET_PRINT_DATE,        L("宣传册印刷",       "パンフレット印刷"), "#00838F"),
        (TIMING_B,                   L("(b) 3个月前\n宣传册邮送", "(b) 3ヵ月前\nパンフレット発送"), "#2E7D32"),
        (RECRUIT_START,              L("募集开始",          "募集開始"),         "#558B2F"),
        (RECRUIT_END,                L("募集结束\n人数确定 (5/14)", "募集終了\n受講生数確定 (5/14)"), "#E65100"),
        (TIMING_C,                   L("(c) 1个月前\n会场费全额支付", "(c) 1ヵ月前\n会場費全額支払"), "#6A1B9A"),
        (LUNCH_FREE_CANCEL_LIMIT,    L("午餐免费取消期限",  "昼食無料キャンセル期限"), "#AD1457"),
        (TIMING_D,                   L("(d) 前日",          "(d) 前日"),          "#B71C1C"),
        (EVENT_DATE,                 L("举办日 🎯",         "開催日 🎯"),         "#C62828"),
    ]

    fig = go.Figure()
    y_base = 0

    for i, (d, label, color) in enumerate(events):
        x_val = (d - TIMING_A).days
        y_pos = 0.3 if i % 2 == 0 else -0.3

        fig.add_trace(go.Scatter(
            x=[x_val, x_val], y=[y_base, y_pos],
            mode="lines", line=dict(color=color, width=1.5, dash="dot"),
            showlegend=False, hoverinfo="skip"
        ))
        fig.add_trace(go.Scatter(
            x=[x_val], y=[y_pos],
            mode="markers+text",
            marker=dict(size=10, color=color, symbol="circle"),
            text=[label],
            textposition="top center" if y_pos > 0 else "bottom center",
            textfont=dict(size=9, color=color),
            showlegend=False,
            hovertemplate=f"<b>{label}</b><br>{d}<extra></extra>"
        ))

    # 基準線
    total_x = (EVENT_DATE - TIMING_A).days
    fig.add_shape(type="line", x0=0, x1=total_x, y0=0, y1=0,
                  line=dict(color="#424242", width=2))

    # 取消日マーカー
    if cancel_date is not None:
        cx = (cancel_date - TIMING_A).days
        fig.add_shape(type="line", x0=cx, x1=cx, y0=-0.6, y1=0.6,
                      line=dict(color="#FF5722", width=3, dash="dash"))
        fig.add_annotation(x=cx, y=0.65,
                           text=L(f"⛔ 取消时点\n{cancel_date}", f"⛔ キャンセル時点\n{cancel_date}"),
                           showarrow=False, font=dict(color="#FF5722", size=10),
                           bgcolor="rgba(255,255,255,0.8)")

    fig.update_layout(
        title=L("成本承诺时间轴（各成本锁定节点）", "原価コミットメントタイムライン"),
        xaxis=dict(title=L("距半年前起经过天数", "半年前からの経過日数"), showgrid=False),
        yaxis=dict(visible=False, range=[-0.9, 0.9]),
        height=320, plot_bgcolor="white", paper_bgcolor="white",
        margin=dict(l=20, r=20, t=50, b=40)
    )
    return fig

# =========================================================
# ✅ 修正④：举办 vs 取消对比图 / 開催 vs キャンセル比較
# =========================================================
def render_comparison_chart(hold_rev, normal_total, hold_profit, canc_rev, cancel_total, cancel_result):
    labels = [L("收入", "収入"), L("总成本", "総原価"), L("净损益", "純損益")]
    hold_vals  = [hold_rev,  normal_total, hold_profit]
    canc_vals  = [canc_rev,  cancel_total, cancel_result]

    fig = go.Figure()
    fig.add_trace(go.Bar(
        name=L("正常举办", "開催する"),
        x=labels, y=hold_vals,
        marker_color=["#1976D2", "#E53935", "#43A047" if hold_profit >= 0 else "#E53935"],
        text=[f"{v:,.0f}" for v in hold_vals],
        textposition="outside"
    ))
    fig.add_trace(go.Bar(
        name=L("取消举办", "キャンセル"),
        x=labels, y=canc_vals,
        marker_color=["#90CAF9", "#EF9A9A", "#A5D6A7" if cancel_result >= 0 else "#EF9A9A"],
        text=[f"{v:,.0f}" for v in canc_vals],
        textposition="outside"
    ))
    fig.add_hline(y=0, line_color="black", line_width=1)
    fig.update_layout(
        barmode="group",
        title=L("举办 vs 取消 — 收支对比", "開催 vs キャンセル — 収支比較"),
        yaxis_title=L("金额 (円)", "金額 (円)"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
        plot_bgcolor="white", paper_bgcolor="white",
        height=380
    )
    return fig

# =========================================================
# ✅ 修正③：正常举办原价构成 / 原価構成グラフ
# =========================================================
def render_cost_breakdown(normal_df, cancel_df, avoidable_df, ITEM, AMOUNT, nsj_cancel):
    fig = go.Figure()
    items = normal_df[ITEM].tolist()
    n_vals = normal_df[AMOUNT].tolist()
    fig.add_trace(go.Bar(
        name=L("举办成本", "開催原価"), y=items, x=n_vals,
        orientation="h", marker_color="#1565C0",
        text=[f"{v:,.0f}" for v in n_vals], textposition="outside"
    ))
    if nsj_cancel and not cancel_df.empty:
        c_vals = cancel_df[AMOUNT].tolist()
        fig.add_trace(go.Bar(
            name=L("取消后承担", "キャンセル後負担"), y=items, x=c_vals,
            orientation="h", marker_color="#E53935",
            text=[f"{v:,.0f}" for v in c_vals], textposition="outside"
        ))
    if nsj_cancel and not avoidable_df.empty:
        av_items = avoidable_df[ITEM].tolist()
        av_vals  = avoidable_df[AMOUNT].tolist()
        fig.add_trace(go.Bar(
            name=L("回避可能原价", "回避可能原價"), y=av_items, x=av_vals,
            orientation="h", marker_color="#F57C00",
            text=[f"{v:,.0f}" for v in av_vals], textposition="outside"
        ))
    fig.update_layout(
        barmode="group",
        title=L("原价明细对比", "原価明細比較"),
        xaxis_title=L("金额 (円)", "金額 (円)"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
        plot_bgcolor="white", paper_bgcolor="white",
        height=max(380, len(items) * 55)
    )
    return fig

# =========================================================
# ✅ 修正⑤：敏感性分析 / 感度分析
# =========================================================
def render_sensitivity(registered, student_cancel, fee, normal_total):
    final = registered - student_cancel
    cm = fee - VARIABLE_COST_PER_PERSON

    # 受講料感度
    fees = list(range(25_000, 85_000, 5_000))
    profits_fee = [(final * f + student_cancel * f * 0.5 - normal_total) for f in fees]

    # 参加人数感度
    people_range = list(range(1, 51))
    profits_ppl = [(n * fee + student_cancel * fee * 0.5 - (
        VENUE_TOTAL + LECTURER_TOTAL + STAFF_COST + WEB_AD_TOTAL +
        PAMPHLET_PRINT_COST + PAMPHLET_SEND_COST +
        (TEXTBOOK_UNIT + CASE_UNIT + NAMEPLATE_UNIT) * (n + SPARE_COPIES - SPARE_COPIES) +
        NAMEPLATE_UNIT * n +
        LUNCH_UNIT * (n + 5) +
        math.ceil((n + 5) / 10) * COFFEE_UNIT_PER_10_CUPS
    )) for n in people_range]

    fig1 = go.Figure()
    fig1.add_trace(go.Scatter(
        x=fees, y=profits_fee, mode="lines+markers",
        line=dict(color="#1976D2", width=2),
        marker=dict(color=["#E53935" if p < 0 else "#43A047" for p in profits_fee], size=7),
        hovertemplate=L("受講料: %{x:,}円<br>利润: %{y:,.0f}円", "受講料: %{x:,}円<br>利益: %{y:,.0f}円") + "<extra></extra>"
    ))
    fig1.add_hline(y=0, line_color="red", line_dash="dash", line_width=1)
    fig1.add_vline(x=fee, line_color="#1976D2", line_dash="dot", line_width=2,
                   annotation_text=L(f"当前: {yen(fee)}", f"現在: {yen(fee)}"),
                   annotation_position="top right")
    fig1.update_layout(
        title=L(f"受講料 vs 利润（参加人数 {final} 人固定）",
                f"受講料 vs 利益（受講者 {final} 人固定）"),
        xaxis_title=L("受講料 (円)", "受講料 (円)"),
        yaxis_title=L("利润 (円)", "利益 (円)"),
        plot_bgcolor="white", paper_bgcolor="white", height=320
    )

    fig2 = go.Figure()
    fig2.add_trace(go.Scatter(
        x=people_range, y=profits_ppl, mode="lines+markers",
        line=dict(color="#F57C00", width=2),
        marker=dict(color=["#E53935" if p < 0 else "#43A047" for p in profits_ppl], size=6),
        hovertemplate=L("参加人数: %{x}人<br>利润: %{y:,.0f}円",
                        "参加人数: %{x}人<br>利益: %{y:,.0f}円") + "<extra></extra>"
    ))
    fig2.add_hline(y=0, line_color="red", line_dash="dash", line_width=1)
    fig2.add_vline(x=final, line_color="#F57C00", line_dash="dot", line_width=2,
                   annotation_text=L(f"当前: {final}人", f"現在: {final}人"),
                   annotation_position="top right")
    bep = math.ceil(FIXED_COST_TOTAL / cm) if cm > 0 else None
    if bep:
        fig2.add_vline(x=bep, line_color="#43A047", line_dash="dash", line_width=1.5,
                       annotation_text=L(f"BEP: {bep}人", f"損益分岐: {bep}人"),
                       annotation_position="bottom right")
    fig2.update_layout(
        title=L(f"参加人数 vs 利润（受講料 {yen(fee)} 固定）",
                f"参加人数 vs 利益（受講料 {yen(fee)} 固定）"),
        xaxis_title=L("参加人数 (人)", "参加人数 (人)"),
        yaxis_title=L("利润 (円)", "利益 (円)"),
        plot_bgcolor="white", paper_bgcolor="white", height=320
    )
    return fig1, fig2

# =========================================================
# ✅ 修正⑥：导出功能 / エクスポート機能
# =========================================================
def make_excel(normal_df, cancel_df, avoidable_df, ITEM, AMOUNT, PROCESS,
               hold_rev, normal_total, hold_profit, cancel_total, avoidable_total,
               cancel_result, nsj_cancel, cancel_date, registered, student_cancel,
               final_people, fee):
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        summary_rows = {
            L("报名人数", "申込人数"): registered,
            L("募集期取消", "募集期キャンセル"): student_cancel,
            L("实际参加人数", "実際受講者数"): final_people,
            L("受講料/人", "受講料/人"): fee,
            L("举办收入", "開催収入"): hold_rev,
            L("举办总成本", "開催総原価"): normal_total,
            L("举办净损益", "開催純損益"): hold_profit,
        }
        if nsj_cancel:
            summary_rows.update({
                L("取消时点", "キャンセル日"): str(cancel_date),
                L("取消后承担成本", "キャンセル後負担原価"): cancel_total,
                L("回避可能原价", "回避可能原価"): avoidable_total,
                L("取消净损益", "キャンセル純損益"): cancel_result,
            })
        pd.DataFrame(list(summary_rows.items()),
                     columns=[L("项目", "項目"), L("数值", "数値")]
                     ).to_excel(writer, sheet_name=L("汇总", "サマリー"), index=False)

        normal_df.to_excel(writer, sheet_name=L("举办成本明细", "開催原価明細"), index=False)
        if nsj_cancel and not cancel_df.empty:
            cancel_df.to_excel(writer, sheet_name=L("取消后成本", "キャンセル後原価"), index=False)
        if nsj_cancel and not avoidable_df.empty:
            avoidable_df.to_excel(writer, sheet_name=L("回避可能原价", "回避可能原價"), index=False)
    buf.seek(0)
    return buf.read()

# =========================================================
# UI 输入区 / UIコントロール
# =========================================================
st.title(L(
    "📊 NSJ研修会 利润・取消・回避可能原价模拟器",
    "📊 NSJセミナー 利益・キャンセル・回避可能原価シミュレーター"
))
st.caption(L(
    "基于case勘误修正版 | 员工工资已修正为埋没原价 | 参加人数确定日修正为5月第2金曜日（5/14）",
    "case正誤訂正版 | 社内人件費は埋没原価として修正 | 受講生数確定日を5月第2金曜日（5/14）に修正"
))

with st.sidebar:
    st.header(L("条件设定", "条件設定"))
    registered_people = st.slider(L("报名人数", "申込人数"), 1, 50, 20, 1)
    fee = st.selectbox(
        L("受講料（円/人）", "受講料（円/人）"),
        [25000,30000,35000,40000,45000,50000,55000,60000,65000,70000,75000,80000],
        index=5
    )
    cancel_choice = st.radio(
        L("NSJ是否取消举办？", "NSJ側がキャンセルするか？"),
        [L("不取消", "キャンセルしない"), L("取消", "キャンセルする")],
        index=0
    )
    nsj_cancel = cancel_choice == L("取消", "キャンセルする")

    timing_labels = {
        "a": L("(a) 半年前 2020-12-18  会场预约・MTG・广告契约完成",
               "(a) 半年前 2020-12-18  会場予約・MTG・広告契約完了"),
        "b": L("(b) 3个月前 2021-03-19  宣传册已邮送",
               "(b) 3ヵ月前 2021-03-19  パンフレット郵送済み"),
        "c": L("(c) 1个月前 2021-05-21  会场费全额支付",
               "(c) 1ヵ月前 2021-05-21  会場費全額支払済み"),
        "d": L("(d) 前日  2021-06-18",
               "(d) 前日  2021-06-18"),
        "custom": L("自定义日期", "日付を自由選択")
    }
    timing_dates = {"a": TIMING_A, "b": TIMING_B, "c": TIMING_C, "d": TIMING_D}

    if nsj_cancel:
        timing_choice = st.selectbox(
            L("取消时点", "キャンセル時点"),
            options=["a","b","c","d","custom"],
            format_func=lambda x: timing_labels[x],
            index=2
        )
        cancel_date = (
            st.date_input(L("NSJ取消日期", "NSJキャンセル日"),
                          value=TIMING_A, min_value=TIMING_A, max_value=EVENT_DATE)
            if timing_choice == "custom"
            else timing_dates[timing_choice]
        )
        if timing_choice != "custom":
            st.caption(L(f"取消日：{cancel_date}", f"キャンセル日：{cancel_date}"))
    else:
        cancel_date = None

    if nsj_cancel and cancel_date < RECRUIT_START:
        student_cancel_people = 0
        st.info(L("该时点早于募集开始，取消人数固定为0。",
                  "募集開始前のため、受講生キャンセル人数は0に固定。"))
    else:
        student_cancel_people = st.slider(
            L("募集期内取消人数", "募集期間中受講生キャンセル"),
            0, registered_people, 0, 1
        )

    final_people = registered_people - student_cancel_people
    st.markdown("---")
    st.write(L(f"举办日：{EVENT_DATE}", f"開催日：{EVENT_DATE}"))
    st.write(L(f"报名：{registered_people}人  取消：{student_cancel_people}人  实际：{final_people}人",
               f"申込：{registered_people}人  取消：{student_cancel_people}人  実際：{final_people}人"))

# =========================================================
# 計算実行 / 执行计算
# =========================================================
hold_rev, hold_tu, hold_pen, hold_note = calculate_revenue(
    registered_people, student_cancel_people, final_people, fee, False)
canc_rev, canc_tu, canc_pen, canc_note = calculate_revenue(
    registered_people, student_cancel_people, final_people, fee, nsj_cancel)

normal_df, normal_total, cancel_df, cancel_total, avoidable_df, avoidable_total, ITEM, AMOUNT, PROCESS = \
    calculate_component_rows(final_people, cancel_date if nsj_cancel else None)

hold_profit   = hold_rev - normal_total
cancel_result = canc_rev - cancel_total if nsj_cancel else 0

# =========================================================
# サマリーカード / 汇总卡片
# =========================================================
st.subheader(L("📌 汇总结果", "📌 サマリー"))
c1, c2, c3, c4 = st.columns(4)
c1.metric(L("举办收入", "開催時収入"), yen(hold_rev))
c2.metric(L("举办总成本", "開催時総原価"), yen(normal_total))
c3.metric(L("举办净损益", "開催時純損益"), yen(hold_profit),
          delta=L("盈利✅", "黒字✅") if hold_profit >= 0 else L("亏损❌", "赤字❌"))
if nsj_cancel:
    c4.metric(L("取消净损益", "キャンセル時純損益"), yen(cancel_result))
else:
    c4.metric(L("回避可能原价", "回避可能原價"), "—")

with st.expander(L("查看收入计算过程", "収入計算過程を見る")):
    st.info(L("举办时收入：", "開催時収入：") + "\n" + hold_note)
    if nsj_cancel:
        st.warning(L("取消时收入：", "キャンセル時収入：") + "\n" + canc_note)

# =========================================================
# ✅ 修正⑦：时间轴 / タイムライン
# =========================================================
st.subheader(L("⏱ 成本承诺时间轴", "⏱ 原価コミットメントタイムライン"))
st.plotly_chart(render_timeline(cancel_date if nsj_cancel else None),
                use_container_width=True)

# =========================================================
# ✅ 修正④：举办 vs 取消对比 / 開催 vs キャンセル比較
# =========================================================
if nsj_cancel:
    st.subheader(L("⚖️ 举办 vs 取消 — 收支对比", "⚖️ 開催 vs キャンセル — 収支比較"))
    col_l, col_r = st.columns(2)
    with col_l:
        st.plotly_chart(render_comparison_chart(
            hold_rev, normal_total, hold_profit,
            canc_rev, cancel_total, cancel_result),
            use_container_width=True)
    with col_r:
        st.markdown(f"""
| {L('指标','指標')} | {L('举办','開催')} | {L('取消','キャンセル')} |
|---|---|---|
| {L('收入','収入')} | {yen(hold_rev)} | {yen(canc_rev)} |
| {L('成本','原価')} | {yen(normal_total)} | {yen(cancel_total)} |
| {L('净损益','純損益')} | {yen(hold_profit)} | {yen(cancel_result)} |
| {L('回避可能原价','回避可能原價')} | — | {yen(avoidable_total)} |
""")
        decision = (L("✅ 建议举办", "✅ 開催を推奨") if hold_profit > cancel_result
                    else L("⛔ 建议取消", "⛔ キャンセルを推奨"))
        st.success(decision) if hold_profit > cancel_result else st.warning(decision)

# =========================================================
# 原価明細グラフ / 成本明细图
# =========================================================
st.subheader(L("📊 原价明细", "📊 原価明細"))
st.plotly_chart(render_cost_breakdown(normal_df, cancel_df, avoidable_df, ITEM, AMOUNT, nsj_cancel),
                use_container_width=True)

with st.expander(L("查看正常举办成本明细表", "開催時原価明細テーブルを見る")):
    st.dataframe(normal_df, use_container_width=True)
if nsj_cancel and not cancel_df.empty:
    with st.expander(L("查看取消后成本明细表", "キャンセル後原価明細テーブルを見る")):
        st.dataframe(cancel_df, use_container_width=True)
if nsj_cancel and not avoidable_df.empty:
    with st.expander(L("查看回避可能原价明细", "回避可能原價明細を見る")):
        st.dataframe(avoidable_df, use_container_width=True)

# =========================================================
# ✅ 修正⑤：敏感性分析 / 感度分析
# =========================================================
st.subheader(L("📈 敏感性分析", "📈 感度分析"))
fig_fee, fig_ppl = render_sensitivity(registered_people, student_cancel_people, fee, normal_total)
col_a, col_b = st.columns(2)
with col_a:
    st.plotly_chart(fig_fee, use_container_width=True)
with col_b:
    st.plotly_chart(fig_ppl, use_container_width=True)

# =========================================================
# 損益分岐点 / 损益分岐点
# =========================================================
st.subheader(L("🎯 损益分岐点分析", "🎯 損益分岐点分析"))
vc_per = VARIABLE_COST_PER_PERSON
cm = fee - vc_per
col1, col2, col3 = st.columns(3)
col1.metric(L("变动费/人", "変動費/人"), yen(vc_per))
col2.metric(L("贡献利益/人", "貢献利益/人"), yen(cm))
if cm > 0:
    bep = math.ceil(FIXED_COST_TOTAL / cm)
    col3.metric(L("损益分岐点人数", "損益分岐点人数"), f"{bep} 人")
    if final_people >= bep:
        st.success(L(f"当前 {final_people} 人 ≥ 损益分岐点 {bep} 人 → ✅ 盈利",
                     f"現在 {final_people} 人 ≥ 損益分岐点 {bep} 人 → ✅ 黒字"))
    else:
        st.error(L(f"当前 {final_people} 人 < 损益分岐点 {bep} 人 → ❌ 亏损",
                   f"現在 {final_people} 人 < 損益分岐点 {bep} 人 → ❌ 赤字"))
    with st.expander(L("查看计算过程", "計算過程を見る")):
        st.write(L(
            f"固定費合計 = 会场{yen(VENUE_TOTAL)} + 讲师{yen(LECTURER_TOTAL)} + 员工{yen(STAFF_COST)} + 广告{yen(WEB_AD_TOTAL)} + 宣传册{yen(PAMPHLET_PRINT_COST+PAMPHLET_SEND_COST)} = {yen(FIXED_COST_TOTAL)}",
            f"固定費合計 = 会場{yen(VENUE_TOTAL)} + 講師{yen(LECTURER_TOTAL)} + 人件費{yen(STAFF_COST)} + 広告{yen(WEB_AD_TOTAL)} + パンフ{yen(PAMPHLET_PRINT_COST+PAMPHLET_SEND_COST)} = {yen(FIXED_COST_TOTAL)}"
        ))
        st.write(L(
            f"变动費/人 = 教材{TEXTBOOK_UNIT} + 案例{CASE_UNIT} + 名牌{NAMEPLATE_UNIT} + 午餐{LUNCH_UNIT} = {yen(vc_per)}",
            f"変動費/人 = 教材{TEXTBOOK_UNIT} + ケース{CASE_UNIT} + ネームプレート{NAMEPLATE_UNIT} + 昼食{LUNCH_UNIT} = {yen(vc_per)}"
        ))
        st.write(L(
            f"损益分岐点 = {yen(FIXED_COST_TOTAL)} ÷ {yen(cm)} = {bep} 人",
            f"損益分岐点 = {yen(FIXED_COST_TOTAL)} ÷ {yen(cm)} = {bep} 人"
        ))

# =========================================================
# ✅ 修正⑥：导出Excel / Excelエクスポート
# =========================================================
st.subheader(L("⬇️ 导出数据", "⬇️ データエクスポート"))
excel_bytes = make_excel(
    normal_df, cancel_df, avoidable_df, ITEM, AMOUNT, PROCESS,
    hold_rev, normal_total, hold_profit, cancel_total, avoidable_total,
    cancel_result, nsj_cancel, cancel_date,
    registered_people, student_cancel_people, final_people, fee
)
st.download_button(
    label=L("📥 下载 Excel 分析报告", "📥 Excelレポートをダウンロード"),
    data=excel_bytes,
    file_name=f"NSJ_simulator_{date.today()}.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
)

# 重要日程表
st.subheader(L("📅 重要日程一览", "📅 重要日程一覧"))
date_df = pd.DataFrame({
    L("日期", "日付"): [str(d) for d in [TIMING_A, LECTURER_ADVANCE_PAYMENT_DATE, WEB_AD_START,
        PAMPHLET_PRINT_DATE, TIMING_B, RECRUIT_START, PARTICIPANT_FIXED_DATE,
        TIMING_C, LUNCH_FREE_CANCEL_LIMIT, TIMING_D, EVENT_DATE]],
    L("含义", "意味"): [
        L("(a) 半年前：会场预约・MTG・广告契约完成",  "(a) 半年前：会場予約・MTG・広告契約完了"),
        L("讲师前金支付日",                           "講師前金支払日"),
        L("Web广告开始",                              "Web広告開始"),
        L("宣传册印刷完成",                           "パンフレット印刷完了"),
        L("(b) 3个月前：宣传册已邮送",                "(b) 3ヵ月前：パンフレット郵送済み"),
        L("募集开始",                                  "募集開始"),
        L("✅ 募集结束・参加人数确定（5/14 勘误修正）", "✅ 募集終了・受講生数確定（5/14 正誤訂正）"),
        L("(c) 1个月前：会场费全额支付",              "(c) 1ヵ月前：会場費全額支払済み"),
        L("午餐免费取消期限（举办3日前）",             "昼食無料キャンセル期限（開催3日前）"),
        L("(d) 前日：咖啡仍可免费取消",               "(d) 前日：コーヒーはまだ無料キャンセル可"),
        L("举办日 🎯",                                "開催日 🎯"),
    ]
})
st.dataframe(date_df, use_container_width=True)

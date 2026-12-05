import os
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from esg_engine import (
    BENEFIT_SHEET_GROUPS,
    ROLE_GUIDES,
    ROLES,
    load_and_compute,
    load_benefit_workbook,
    load_emission_factors,
    make_benefit_sheet_charts,
    make_home_charts,
    read_csv_smart,
    resolve_default_benefit_xlsx,
    summarize_kpis,
    to_excel_bytes,
)

st.set_page_config(
    page_title="ESG 數據決策平臺 - 循環材",
    page_icon="🌿",
    layout="wide",
)

if "custom_df" not in st.session_state:
    st.session_state.custom_df = None
if "custom_benefit_bytes" not in st.session_state:
    st.session_state.custom_benefit_bytes = None
if "custom_benefit_name" not in st.session_state:
    st.session_state.custom_benefit_name = None


def resolve_default_project_csv() -> str | None:
    """自動尋找預設專案碳足跡 CSV 檔案（相容 .csv 與 .csv.csv 檔名）。"""
    for path in ["循環材料碳足跡資料v7.csv", "循環材料碳足跡資料v7.csv.csv"]:
        if os.path.exists(path):
            return path
    return None


# --- 左側導覽列：角色入口 + 全域篩選與碳費參數 ---
st.sidebar.title("🧭 組織角色與篩選設定")
selected_role = st.sidebar.selectbox("選擇您的工作職能（角色視角）", ROLES, index=0)
st.sidebar.info(ROLE_GUIDES[selected_role]["banner"])

carbon_fee = st.sidebar.number_input(
    "碳費基準費率（元 / 公噸 CO2e）",
    min_value=0.0,
    max_value=5000.0,
    value=300.0,
    step=50.0,
)

default_csv_path = resolve_default_project_csv()
if st.session_state.custom_df is None and default_csv_path is None:
    st.error("找不到預設專案資料檔（`循環材料碳足跡資料v7.csv`），請確認檔案位置或前往「模組四」上傳資料。")
    st.stop()

df_all = load_and_compute(
    csv_path=default_csv_path or "循環材料碳足跡資料v7.csv",
    carbon_fee=carbon_fee,
    custom_df=st.session_state.custom_df,
)

# 全域篩選器
st.sidebar.markdown("---")
st.sidebar.subheader("🔍 全域資料篩選")
years = sorted(df_all["專案年份"].dropna().unique().tolist())
sel_years = st.sidebar.multiselect("專案年份", years, default=years)

proj_types = sorted(df_all["專案類型"].dropna().unique().tolist())
sel_types = st.sidebar.multiselect("專案類型", proj_types, default=proj_types)

projects = sorted(df_all["工程專案編號"].dropna().unique().tolist())
sel_projects = st.sidebar.multiselect("工程專案編號", projects, default=projects)

df_filtered = df_all[
    df_all["專案年份"].isin(sel_years)
    & df_all["專案類型"].isin(sel_types)
    & df_all["工程專案編號"].isin(sel_projects)
].copy()

if df_filtered.empty:
    st.warning("目前篩選條件下無符合資料，請調整左側篩選器。")
    st.stop()

# 讀取完工案效益分析 .xlsx（優先使用模組四上傳之檔案，否則自動讀取專案目錄預設檔）
benefit_data = None
benefit_source_label = "未載入"
if st.session_state.custom_benefit_bytes is not None:
    benefit_data = load_benefit_workbook(
        st.session_state.custom_benefit_bytes,
        df_computed=df_all,
        carbon_fee=carbon_fee,
    )
    benefit_source_label = f"已上傳：{st.session_state.custom_benefit_name}"
else:
    default_xlsx = resolve_default_benefit_xlsx()
    if default_xlsx is not None:
        benefit_data = load_benefit_workbook(
            default_xlsx,
            df_computed=df_all,
            carbon_fee=carbon_fee,
        )
        benefit_source_label = f"預設活頁簿：{default_xlsx}"

# --- 主畫面標題與分頁導覽 ---
st.markdown(
    """
    <h1 style="font-size: 3.5rem; color: #fcccb6; margin-bottom: 0.25rem; line-height: 1.3;">
        ESG 數據決策平臺 - 循環材
    </h1>
    """,
    unsafe_allow_html=True,
)
st.caption(f"目前視角：**{selected_role}** ｜ 建議優先檢視：**{ROLE_GUIDES[selected_role]['focus_tab']}**")

tabs = st.tabs(
    [
        "首頁：全廠永續與決策總覽",
        "模組一：專案碳足跡追蹤",
        "模組二：循環材料與供應鏈分析",
        "模組三：完工案效益分析（.xlsx 試算表）",
        "模組四：資料管理與係數維護",
    ]
)

# ==============================================================================
# 首頁：全廠永續與決策總覽
# ==============================================================================
with tabs[0]:
    kpis = summarize_kpis(df_filtered, carbon_fee=carbon_fee)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("全生命週期總碳排 (A1–A4)", f"{kpis['total_co2e']:,.2f} 公噸", f"運輸占比 {kpis['trans_share_pct']:.2f}%")
    c2.metric("純再生材料淨重占比", f"{kpis['recycled_net_pct']:.2f} %", f"循環材料使用占比 {kpis['circular_gross_pct']:.2f}%")
    c3.metric("相對原生基準總減碳量", f"{kpis['total_reduction']:,.2f} 公噸", f"碳費潛在節省 {kpis['carbon_fee_saving']:,.0f} 元")
    c4.metric("循環材料價差效益（實際−原生）", f"{kpis['price_diff']:,.0f} 元", f"單位減碳成本 {kpis['unit_abatement_cost']:,.2f} 元/噸")

    st.markdown("---")
    fig_proj, fig_rec = make_home_charts(df_filtered)
    col_left, col_right = st.columns(2)
    with col_left:
        st.plotly_chart(fig_proj, use_container_width=True)
    with col_right:
        st.plotly_chart(fig_rec, use_container_width=True)

    with st.expander("📋 檢視篩選範圍內逐筆碳足跡與減碳效益明細表（可下載 Excel）", expanded=False):
        st.dataframe(df_filtered, use_container_width=True, height=340)
        st.download_button(
            label="📥 匯出篩選結果多工作表 Excel (.xlsx)",
            data=to_excel_bytes(df_filtered),
            file_name="ESG_循環材料碳足跡彙總報表.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

# ==============================================================================
# 模組一：專案碳足跡追蹤
# ==============================================================================
with tabs[1]:
    st.subheader("🏗️ 工程專案 A1–A4 碳足跡結構與減碳績效追蹤")
    proj_table = (
        df_filtered.groupby(["工程專案編號", "專案類型", "專案年份"], as_index=False)[
            [
                "材料使用量_公斤",
                "純再生材料淨重_公斤",
                "材料採購總成本_元",
                "循環材料價差效益_元",
                "材料階段碳排放量_公噸CO2e",
                "運輸階段碳排放量_公噸CO2e",
                "總碳足跡_公噸CO2e",
                "總減碳量_公噸CO2e",
            ]
        ]
        .sum()
        .sort_values("總碳足跡_公噸CO2e", ascending=False)
    )
    proj_table["純再生淨重占比(%)"] = np.where(
        proj_table["材料使用量_公斤"] > 0,
        proj_table["純再生材料淨重_公斤"] / proj_table["材料使用量_公斤"] * 100.0,
        0.0,
    )

    fig_p_bar = px.bar(
        proj_table,
        x="工程專案編號",
        y=["總碳足跡_公噸CO2e", "總減碳量_公噸CO2e"],
        barmode="group",
        title="各工程專案實際總碳足跡 vs. 相對原生基準減碳量（公噸 CO2e）",
        labels={"value": "公噸 CO2e", "variable": "碳排指標"},
        color_discrete_sequence=["#1B4332", "#40916C"],
    )
    st.plotly_chart(fig_p_bar, use_container_width=True)
    st.dataframe(proj_table, use_container_width=True)

# ==============================================================================
# 模組二：循環材料與供應鏈分析
# ==============================================================================
with tabs[2]:
    st.subheader("♻️ 循環材料類別、供應商績效與運輸碳排分析")
    col_f1, col_f2 = st.columns(2)
    with col_f1:
        mat_cats = sorted(df_filtered["材料類別"].dropna().unique().tolist())
        sel_cats = st.multiselect("篩選材料類別", mat_cats, default=mat_cats, key="mod2_cat")
    with col_f2:
        suppliers = sorted(df_filtered["供應商名稱"].dropna().unique().tolist())
        sel_sups = st.multiselect("篩選供應商名稱", suppliers, default=suppliers, key="mod2_sup")

    df_mod2 = df_filtered[
        df_filtered["材料類別"].isin(sel_cats) & df_filtered["供應商名稱"].isin(sel_sups)
    ].copy()

    if not df_mod2.empty:
        c_m1, c_m2 = st.columns(2)
        with c_m1:
            cat_agg = (
                df_mod2.groupby("材料類別", as_index=False)[
                    ["材料階段碳排放量_公噸CO2e", "運輸階段碳排放量_公噸CO2e", "總減碳量_公噸CO2e"]
                ]
                .sum()
            )
            fig_cat = px.bar(
                cat_agg,
                x="材料類別",
                y=["材料階段碳排放量_公噸CO2e", "運輸階段碳排放量_公噸CO2e"],
                barmode="stack",
                title="各材料類別製造與運輸碳排放結構（公噸 CO2e）",
                color_discrete_sequence=["#264653", "#E9C46A"],
            )
            st.plotly_chart(fig_cat, use_container_width=True)

        with c_m2:
            sup_agg = (
                df_mod2.groupby("供應商名稱", as_index=False)[
                    ["材料使用量_公斤", "純再生材料淨重_公斤", "總減碳量_公噸CO2e"]
                ]
                .sum()
                .sort_values("總減碳量_公噸CO2e", ascending=False)
                .head(10)
            )
            fig_sup = px.bar(
                sup_agg,
                x="總減碳量_公噸CO2e",
                y="供應商名稱",
                orientation="h",
                title="前十大減碳貢獻供應商排行（公噸 CO2e）",
                color_discrete_sequence=["#2A9D8F"],
            )
            fig_sup.update_layout(yaxis={"categoryorder": "total ascending"})
            st.plotly_chart(fig_sup, use_container_width=True)

        st.dataframe(df_mod2, use_container_width=True, height=300)

# ==============================================================================
# 模組三：完工案效益分析（.xlsx 試算表工作表選擇與圖表顯示）
# ==============================================================================
with tabs[3]:
    st.subheader("📊 完工案效益分析試算表（.xlsx 多工作表檢視與視覺化）")
    st.caption(f"目前資料來源：**{benefit_source_label}**")

    if benefit_data is None:
        st.warning(
            "專案目錄中尚未偵測到 `數據分析效益表v2.xlsx`（或 `數據分析效益表v1.xlsx`）。"
            "請將標準 `.xlsx` 檔案放入專案目錄，或前往「模組四：資料管理與係數維護」上傳 `.xlsx` 檔案。"
        )
    else:
        all_sheets: list[str] = benefit_data["sheet_names"]
        group_options = ["全部工作表（共 " + str(len(all_sheets)) + " 張）"] + list(BENEFIT_SHEET_GROUPS.keys())

        col_s1, col_s2 = st.columns([1, 2])
        with col_s1:
            selected_group = st.selectbox("1️⃣ 選擇分析工作表分類", group_options)
        with col_s2:
            if selected_group in BENEFIT_SHEET_GROUPS:
                filtered_sheets = [s for s in BENEFIT_SHEET_GROUPS[selected_group] if s in all_sheets]
                if not filtered_sheets:
                    filtered_sheets = all_sheets
            else:
                filtered_sheets = all_sheets

            selected_sheet = st.selectbox("2️⃣ 選擇要檢視的試算表工作表", filtered_sheets)

        df_sheet = benefit_data["sheets"][selected_sheet]
        meta = benefit_data["meta"][selected_sheet]

        info_cols = st.columns(3)
        info_cols[0].metric("目前工作表", selected_sheet)
        info_cols[1].metric("資料筆數 × 欄位數", f"{meta['rows']} 列 × {meta['cols']} 欄")
        info_cols[2].metric(
            "數值來源狀態",
            "Python 即時重算補齊公式" if meta["formula_recomputed"] else "直接讀取試算表快取值",
        )

        fig_b1, fig_b2, chart_note = make_benefit_sheet_charts(selected_sheet, df_sheet)
        st.info(f"💡 **圖表解讀**：{chart_note}")

        if fig_b1 is not None and fig_b2 is not None:
            ch1, ch2 = st.columns(2)
            with ch1:
                st.plotly_chart(fig_b1, use_container_width=True)
            with ch2:
                st.plotly_chart(fig_b2, use_container_width=True)
        elif fig_b1 is not None:
            st.plotly_chart(fig_b1, use_container_width=True)

        st.markdown(f"#### 📄 「{selected_sheet}」完整資料明細")
        st.dataframe(df_sheet, use_container_width=True, height=380)

        csv_bytes = df_sheet.to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            label=f"📥 下載「{selected_sheet}」為 CSV 檔",
            data=csv_bytes,
            file_name=f"完工案效益分析_{selected_sheet}.csv",
            mime="text/csv",
        )

# ==============================================================================
# 模組四：資料管理與係數維護
# ==============================================================================
with tabs[4]:
    st.subheader("🛠️ 原始資料上傳、欄位結構檢核與係數維護")

    up_col1, up_col2 = st.columns(2)
    with up_col1:
        st.markdown("#### 1. 更新專案碳足跡原始資料（`.csv`）")
        uploaded_csv = st.file_uploader("上傳 `循環材料碳足跡資料.csv`", type=["csv"], key="upload_proj_csv")
        if uploaded_csv is not None:
            new_df = read_csv_smart(uploaded_csv)
            st.session_state.custom_df = new_df
            st.success(f"已載入自訂碳足跡 CSV（共 {len(new_df)} 筆紀錄），請重新執行或切換分頁檢視。")

    with up_col2:
        st.markdown("#### 2. 更新完工案效益分析試算表（`.xlsx`）")
        uploaded_xlsx = st.file_uploader("上傳 `數據分析效益表v2.xlsx`", type=["xlsx"], key="upload_benefit_xlsx")
        if uploaded_xlsx is not None:
            st.session_state.custom_benefit_bytes = uploaded_xlsx.getvalue()
            st.session_state.custom_benefit_name = uploaded_xlsx.name
            st.success(f"已成功載入試算表 `{uploaded_xlsx.name}`，請前往「模組三」選擇工作表與檢視圖表。")

    st.markdown("---")
    st.markdown("#### 3. 原始資料缺漏值與品質稽核摘要")
    q1, q2, q3 = st.columns(3)
    q1.metric("總紀錄筆數", f"{len(df_all)} 筆")
    q2.metric("缺漏排放係數筆數", f"{int(df_all['材料排放係數_公斤二氧化碳當量每公斤'].isna().sum())} 筆")
    q3.metric("未提供再生比例筆數", f"{int(df_all['再生材料含量_百分比'].isna().sum())} 筆")

    ef_df = load_emission_factors("emission_factors.csv")
    if not ef_df.empty:
        with st.expander("📚 檢視碳排放係數對照表（`emission_factors.csv`）", expanded=False):
            st.dataframe(ef_df, use_container_width=True, height=300)
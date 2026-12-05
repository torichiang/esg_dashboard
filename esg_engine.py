from __future__ import annotations

import io
import os
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


ROLES: List[str] = [
    "全廠永續與決策總覽（管理層／ESG 負責人）",
    "供應鏈與採購管理（採購／資材人員）",
    "專案管理與碳足跡核算（專案工程師／環安人員）",
    "系統管理與資料維護（IT／數據分析人員）",
]

ROLE_GUIDES: Dict[str, Dict[str, str]] = {
    "全廠永續與決策總覽（管理層／ESG 負責人）": {
        "banner": "聚焦全廠碳排總量、循環材料採購滲透率、減碳績效與碳費財務影響，支援跨年度策略決策。",
        "focus_tab": "首頁：全廠永續與決策總覽",
    },
    "供應鏈與採購管理（採購／資材人員）": {
        "banner": "聚焦供應商再生材料表現、各材料類別價差與採購成本結構，支援綠色採購議價與供應商評鑑。",
        "focus_tab": "模組二：循環材料與供應鏈分析",
    },
    "專案管理與碳足跡核算（專案工程師／環安人員）": {
        "banner": "聚焦個別工程專案 A1–A4 製造與運輸碳排結構、排放係數來源與完工案效益表檢核。",
        "focus_tab": "模組一：專案碳足跡追蹤",
    },
    "系統管理與資料維護（IT／數據分析人員）": {
        "banner": "聚焦原始資料上傳、欄位結構與缺漏值稽核、係數表維護與多工作表 Excel 報表匯出。",
        "focus_tab": "模組四：資料管理與係數維護",
    },
}

DEFAULT_BASELINE_MAP: Dict[Tuple[str, int, str], Dict[str, Any]] = {
    ("MAT-001", 2023, "再生材料添加/回收再利用"): {"base_price": 1.25, "base_ef": 0.145, "note": "同年度純原生預拌混凝土基準"},
    ("MAT-001", 2024, "再生材料添加/回收再利用"): {"base_price": 1.30, "base_ef": 0.145, "note": "同年度純原生預拌混凝土基準"},
    ("MAT-001", 2025, "再生材料添加/回收再利用"): {"base_price": 1.35, "base_ef": 0.145, "note": "同年度純原生預拌混凝土基準"},
    ("MAT-003", 2023, "再生材料添加/回收再利用"): {"base_price": 21.50, "base_ef": 1.85, "note": "原生高爐轉爐鋼筋基準"},
    ("MAT-003", 2024, "再生材料添加/回收再利用"): {"base_price": 20.80, "base_ef": 1.85, "note": "原生高爐轉爐鋼筋基準"},
    ("MAT-003", 2025, "再生材料添加/回收再利用"): {"base_price": 20.20, "base_ef": 1.85, "note": "原生高爐轉爐鋼筋基準"},
    ("MAT-005", 2023, "副產物再利用"): {"base_price": 3.70, "base_ef": 0.94, "note": "替代同年度原生水泥"},
    ("MAT-005", 2024, "副產物再利用"): {"base_price": 3.85, "base_ef": 0.94, "note": "替代同年度原生水泥"},
    ("MAT-005", 2025, "副產物再利用"): {"base_price": 3.95, "base_ef": 0.94, "note": "替代同年度原生水泥"},
    ("MAT-006", 2023, "副產物再利用"): {"base_price": 3.70, "base_ef": 0.94, "note": "替代同年度原生水泥"},
    ("MAT-006", 2024, "副產物再利用"): {"base_price": 3.85, "base_ef": 0.94, "note": "替代同年度原生水泥"},
    ("MAT-007", 2023, "副產物再利用"): {"base_price": 3.70, "base_ef": 0.94, "note": "替代同年度原生水泥"},
    ("MAT-007", 2024, "副產物再利用"): {"base_price": 3.85, "base_ef": 0.94, "note": "替代同年度原生水泥"},
    ("MAT-011", 2023, "廠內製程廢坯回收再利用"): {"base_price": 1.45, "base_ef": 0.056, "note": "純原生瓷土/長石原料基準"},
    ("MAT-011", 2024, "廠內製程廢坯回收再利用"): {"base_price": 1.50, "base_ef": 0.056, "note": "純原生瓷土/長石原料基準"},
    ("MAT-013", 2023, "包材重複使用/循環利用"): {"base_price": 18.00, "base_ef": 0.72, "note": "全新原生木棧板單次採購基準"},
    ("MAT-013", 2024, "包材重複使用/循環利用"): {"base_price": 18.50, "base_ef": 0.72, "note": "全新原生木棧板單次採購基準"},
}


def read_csv_smart(source: Any) -> pd.DataFrame:
    """自動嘗試 UTF-8-SIG、UTF-8、CP950 與 Big5 編碼讀取 CSV 檔案或 BytesIO。"""
    encodings = ["utf-8-sig", "utf-8", "cp950", "big5"]
    if isinstance(source, (str, os.PathLike)):
        for enc in encodings:
            try:
                return pd.read_csv(source, encoding=enc)
            except UnicodeDecodeError:
                continue
        return pd.read_csv(source, encoding="utf-8", errors="replace")

    raw_bytes = source.read() if hasattr(source, "read") else bytes(source)
    for enc in encodings:
        try:
            return pd.read_csv(io.BytesIO(raw_bytes), encoding=enc)
        except UnicodeDecodeError:
            continue
    return pd.read_csv(io.BytesIO(raw_bytes), encoding="utf-8", errors="replace")


def load_emission_factors(csv_path: str = "emission_factors.csv") -> pd.DataFrame:
    """讀取碳排放係數對照表。"""
    if not os.path.exists(csv_path):
        return pd.DataFrame()
    return read_csv_smart(csv_path)


def load_and_compute(
    csv_path: str = "循環材料碳足跡資料v7.csv",
    carbon_fee: float = 300.0,
    custom_df: Optional[pd.DataFrame] = None,
) -> pd.DataFrame:
    """讀取原始碳足跡資料並執行 A1-A4 碳排、再生淨重、原生基準價差與減碳成本運算。"""
    df = custom_df.copy() if custom_df is not None else read_csv_smart(csv_path)
    df.columns = [str(c).strip() for c in df.columns]

    num_cols = [
        "專案年份",
        "材料使用量_公斤",
        "材料採購單價_元每公斤",
        "再生材料含量_百分比",
        "材料排放係數_公斤二氧化碳當量每公斤",
        "運輸距離_公里",
        "運輸排放係數_公斤二氧化碳當量每噸公里",
        "資料參考年度",
        "材料階段碳排放量_公噸CO2e",
        "運輸階段碳排放量_公噸CO2e",
        "總碳足跡_公噸CO2e",
        "材料採購總價_元",
    ]
    for col in num_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    df["係數狀態"] = np.where(
        df["材料排放係數_公斤二氧化碳當量每公斤"].isna(),
        "缺漏係數（暫以 0 計）",
        "已具備係數",
    )
    df["再生資訊狀態"] = np.where(
        df["再生材料含量_百分比"].isna(),
        "未提供再生比例",
        "已提供再生比例",
    )

    qty_kg = df["材料使用量_公斤"].fillna(0.0)
    unit_price = df["材料採購單價_元每公斤"].fillna(0.0)
    recycled_pct = df["再生材料含量_百分比"].fillna(0.0)
    mat_ef = df["材料排放係數_公斤二氧化碳當量每公斤"].fillna(0.0)
    dist_km = df["運輸距離_公里"].fillna(0.0)
    trans_ef = df["運輸排放係數_公斤二氧化碳當量每噸公里"].fillna(0.0)

    df["純再生材料淨重_公斤"] = qty_kg * (recycled_pct / 100.0)
    df["是否循環材料"] = np.where(recycled_pct > 0, "循環／再生材料", "原生／未標示材料")
    df["材料採購總成本_元"] = df["材料採購總價_元"].fillna(qty_kg * unit_price)
    df["材料階段碳排放量_公噸CO2e"] = df["材料階段碳排放量_公噸CO2e"].fillna(qty_kg * mat_ef / 1000.0)
    df["運輸階段碳排放量_公噸CO2e"] = df["運輸階段碳排放量_公噸CO2e"].fillna(
        (qty_kg / 1000.0) * dist_km * trans_ef / 1000.0
    )
    df["總碳足跡_公噸CO2e"] = df["總碳足跡_公噸CO2e"].fillna(
        df["材料階段碳排放量_公噸CO2e"] + df["運輸階段碳排放量_公噸CO2e"]
    )

    base_prices: List[float] = []
    base_efs: List[float] = []
    base_notes: List[str] = []
    for _, row in df.iterrows():
        key = (
            str(row.get("材料編號", "")).strip(),
            int(row["專案年份"]) if pd.notna(row.get("專案年份")) else 0,
            str(row.get("循環利用類型", "")).strip(),
        )
        matched = DEFAULT_BASELINE_MAP.get(key)
        if matched:
            base_prices.append(float(matched["base_price"]))
            base_efs.append(float(matched["base_ef"]))
            base_notes.append(str(matched["note"]))
        else:
            base_prices.append(float(row["材料採購單價_元每公斤"]) if pd.notna(row.get("材料採購單價_元每公斤")) else 0.0)
            base_efs.append(float(row["材料排放係數_公斤二氧化碳當量每公斤"]) if pd.notna(row.get("材料排放係數_公斤二氧化碳當量每公斤")) else 0.0)
            base_notes.append("基準同實際值")

    df["原生基準單價_元每公斤"] = base_prices
    df["原生基準排放係數_公斤二氧化碳當量每公斤"] = base_efs
    df["原生基準設定依據"] = base_notes

    df["原生基準材料成本_元"] = qty_kg * df["原生基準單價_元每公斤"]
    df["循環材料價差效益_元"] = df["材料採購總成本_元"] - df["原生基準材料成本_元"]
    df["總減碳量_公噸CO2e"] = qty_kg * (df["原生基準排放係數_公斤二氧化碳當量每公斤"] - mat_ef) / 1000.0
    df["單位減碳成本_元每公噸CO2e"] = np.where(
        df["總減碳量_公噸CO2e"] > 0,
        df["循環材料價差效益_元"] / df["總減碳量_公噸CO2e"],
        np.nan,
    )
    df["碳費潛在節省金額_元"] = df["總減碳量_公噸CO2e"] * float(carbon_fee)
    df["碳費估算成本_元"] = df["總碳足跡_公噸CO2e"] * float(carbon_fee)
    return df


def summarize_kpis(df: pd.DataFrame, carbon_fee: float = 300.0) -> Dict[str, float]:
    """彙總篩選範圍內之關鍵績效指標。"""
    total_qty_kg = float(df["材料使用量_公斤"].sum())
    recycled_net_kg = float(df["純再生材料淨重_公斤"].sum())
    circular_gross_kg = float(df.loc[df["再生材料含量_百分比"].fillna(0) > 0, "材料使用量_公斤"].sum())
    total_cost = float(df["材料採購總成本_元"].sum())
    base_cost = float(df["原生基準材料成本_元"].sum())
    price_diff = float(df["循環材料價差效益_元"].sum())
    mat_co2e = float(df["材料階段碳排放量_公噸CO2e"].sum())
    trans_co2e = float(df["運輸階段碳排放量_公噸CO2e"].sum())
    total_co2e = float(df["總碳足跡_公噸CO2e"].sum())
    total_reduction = float(df["總減碳量_公噸CO2e"].sum())

    return {
        "record_count": float(len(df)),
        "project_count": float(df["工程專案編號"].nunique()) if "工程專案編號" in df.columns else 0.0,
        "total_qty_ton": total_qty_kg / 1000.0,
        "recycled_net_ton": recycled_net_kg / 1000.0,
        "recycled_net_pct": (recycled_net_kg / total_qty_kg * 100.0) if total_qty_kg > 0 else 0.0,
        "circular_gross_pct": (circular_gross_kg / total_qty_kg * 100.0) if total_qty_kg > 0 else 0.0,
        "total_cost": total_cost,
        "base_cost": base_cost,
        "price_diff": price_diff,
        "mat_co2e": mat_co2e,
        "trans_co2e": trans_co2e,
        "total_co2e": total_co2e,
        "trans_share_pct": (trans_co2e / total_co2e * 100.0) if total_co2e > 0 else 0.0,
        "total_reduction": total_reduction,
        "unit_abatement_cost": (price_diff / total_reduction) if total_reduction > 0 else 0.0,
        "carbon_fee_saving": total_reduction * float(carbon_fee),
        "carbon_fee_liability": total_co2e * float(carbon_fee),
    }


def make_home_charts(df: pd.DataFrame) -> Tuple[go.Figure, go.Figure]:
    """建立首頁雙核心視覺化圖表：專案碳排堆疊長條圖 & 循環利用類型碳排占比圓餅圖。"""
    proj_agg = (
        df.groupby(["工程專案編號", "專案類型"], as_index=False)[
            ["材料階段碳排放量_公噸CO2e", "運輸階段碳排放量_公噸CO2e", "總碳足跡_公噸CO2e"]
        ]
        .sum()
        .sort_values("總碳足跡_公噸CO2e", ascending=False)
    )
    fig_proj = px.bar(
        proj_agg,
        x="工程專案編號",
        y=["材料階段碳排放量_公噸CO2e", "運輸階段碳排放量_公噸CO2e"],
        title="各工程專案生命週期碳排放結構（A1-A3 製造 vs. A4 運輸）",
        labels={"value": "碳排放量（公噸 CO2e）", "variable": "排放階段", "工程專案編號": "工程專案"},
        barmode="stack",
        color_discrete_map={
            "材料階段碳排放量_公噸CO2e": "#1B4332",
            "運輸階段碳排放量_公噸CO2e": "#74C69D",
        },
        hover_data=["專案類型"],
    )
    fig_proj.update_layout(legend_title_text="排放階段", height=400)

    rec_agg = (
        df.groupby("循環利用類型", as_index=False)["總碳足跡_公噸CO2e"]
        .sum()
        .sort_values("總碳足跡_公噸CO2e", ascending=False)
    )
    fig_rec = px.pie(
        rec_agg,
        names="循環利用類型",
        values="總碳足跡_公噸CO2e",
        title="各循環利用類型總碳足跡分布占比",
        hole=0.42,
        color_discrete_sequence=px.colors.sequential.Tealgrn_r,
    )
    fig_rec.update_traces(textposition="inside", textinfo="percent+label")
    fig_rec.update_layout(height=400)
    return fig_proj, fig_rec


def to_excel_bytes(df: pd.DataFrame) -> bytes:
    """將處理後明細與彙總結果匯出為多工作表 Excel 檔案位元組。"""
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="逐筆碳足跡與財務明細", index=False)
        if "工程專案編號" in df.columns:
            proj_summary = (
                df.groupby(["工程專案編號", "專案類型"], as_index=False)[
                    [
                        "材料使用量_公斤",
                        "純再生材料淨重_公斤",
                        "材料採購總成本_元",
                        "原生基準材料成本_元",
                        "循環材料價差效益_元",
                        "材料階段碳排放量_公噸CO2e",
                        "運輸階段碳排放量_公噸CO2e",
                        "總碳足跡_公噸CO2e",
                        "總減碳量_公噸CO2e",
                        "碳費潛在節省金額_元",
                    ]
                ]
                .sum()
            )
            proj_summary.to_excel(writer, sheet_name="工程專案彙總", index=False)
    return output.getvalue()


BENEFIT_SHEET_GROUPS: Dict[str, List[str]] = {
    "一、財務與減碳效益精算（v2 新增）": [
        "財務與減碳效益總覽",
        "參數與原生基準設定",
        "逐筆財務與減碳效益明細",
        "工程專案財務減碳績效",
        "專案類型財務減碳分析",
        "循環利用類型財務效益",
        "材料類別財務減碳比較",
        "年度財務減碳績效",
        "供應商財務減碳績效",
    ],
    "二、循環材料與碳足跡基礎分析（v1 延續）": [
        "循環材料使用量",
        "循環材料使用比例",
        "再生材料含量",
        "材料碳排放量",
        "運輸碳排放量",
        "材料總碳排放量",
        "單位材料碳排放強度",
        "材料類別碳排放比較",
        "循環利用類型分析",
        "材料來源分析",
        "運輸排放占比",
        "運輸距離分析",
        "供應商材料績效",
        "年度循環材料績效",
        "工程專案材料績效",
    ],
}


def resolve_default_benefit_xlsx() -> Optional[str]:
    """自動尋找專案目錄中的完工案效益分析 .xlsx 檔案。"""
    candidates = [
        "數據分析效益表v2.xlsx",
        "數據分析效益表v1.xlsx",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return None


def _build_recomputed_benefit_sheets(
    df_computed: pd.DataFrame,
    carbon_fee: float,
) -> Dict[str, pd.DataFrame]:
    """當 .xlsx 內部公式儲存格尚未快取計算值（data_only=True 為 None）時，依同一基準重算各財務效益工作表。"""
    sheets: Dict[str, pd.DataFrame] = {}

    kpis = summarize_kpis(df_computed, carbon_fee=carbon_fee)
    sheets["財務與減碳效益總覽"] = pd.DataFrame(
        [
            {"核心績效指標 (KPI)": "材料總使用量", "數值": kpis["total_qty_ton"] * 1000.0, "單位": "公斤", "財務與減碳意義解讀": f"涵蓋 {int(kpis['project_count'])} 項工程專案（約 {kpis['total_qty_ton']/10000:.2f} 萬公噸）"},
            {"核心績效指標 (KPI)": "純再生材料淨重", "數值": kpis["recycled_net_ton"] * 1000.0, "單位": "公斤", "財務與減碳意義解讀": f"整體純再生淨重占比 {kpis['recycled_net_pct']:.2f}%（循環材料使用量占比 {kpis['circular_gross_pct']:.2f}%）"},
            {"核心績效指標 (KPI)": "材料採購總成本（實際）", "數值": kpis["total_cost"], "單位": "元", "財務與減碳意義解讀": "依各年度實際採購單價 × 使用量加總"},
            {"核心績效指標 (KPI)": "原生基準材料總成本", "數值": kpis["base_cost"], "單位": "元", "財務與減碳意義解讀": "若全數採用對應原生基準材料之推估採購成本"},
            {"核心績效指標 (KPI)": "循環材料價差效益（實際 − 原生）", "數值": kpis["price_diff"], "單位": "元", "財務與減碳意義解讀": "負值代表淨採購節省（副產物與再生料帶來顯著採購成本下降）"},
            {"核心績效指標 (KPI)": "實際全生命週期總碳排 (A1–A4)", "數值": kpis["total_co2e"], "單位": "公噸 CO2e", "財務與減碳意義解讀": f"含製造階段 {kpis['mat_co2e']:,.2f} 公噸與運輸階段 {kpis['trans_co2e']:,.2f} 公噸"},
            {"核心績效指標 (KPI)": "循環材料總減碳量（相對原生基準）", "數值": kpis["total_reduction"], "單位": "公噸 CO2e", "財務與減碳意義解讀": "導入工業副產物、電爐鋼筋、廢坯礦土及循環木棧板之減碳貢獻"},
            {"核心績效指標 (KPI)": "整體平均單位減碳成本", "數值": kpis["unit_abatement_cost"], "單位": "元 / 公噸 CO2e", "財務與減碳意義解讀": "負值表示每減碳 1 公噸平均同步節省採購成本（負成本減碳效益）"},
            {"核心績效指標 (KPI)": "碳費／碳稅潛在節省金額", "數值": kpis["carbon_fee_saving"], "單位": "元", "財務與減碳意義解讀": f"依環境部 {carbon_fee:,.0f} 元/公噸 CO2e 估算之潛在碳費減免效益"},
        ]
    )

    detail_cols = [
        "資料紀錄編號", "工程專案編號", "專案年份", "專案類型", "材料編號", "材料名稱",
        "材料類別", "循環利用類型", "材料來源", "供應商名稱",
        "材料使用量_公斤", "再生材料含量_百分比", "純再生材料淨重_公斤",
        "材料採購單價_元每公斤", "原生基準單價_元每公斤",
        "材料採購總成本_元", "原生基準材料成本_元", "循環材料價差效益_元",
        "材料排放係數_公斤二氧化碳當量每公斤", "原生基準排放係數_公斤二氧化碳當量每公斤",
        "材料階段碳排放量_公噸CO2e", "運輸階段碳排放量_公噸CO2e", "總碳足跡_公噸CO2e",
        "總減碳量_公噸CO2e", "單位減碳成本_元每公噸CO2e", "碳費潛在節省金額_元",
    ]
    available_detail_cols = [c for c in detail_cols if c in df_computed.columns]
    sheets["逐筆財務與減碳效益明細"] = df_computed[available_detail_cols].copy()

    def _agg_fin(group_cols: List[str]) -> pd.DataFrame:
        agg = (
            df_computed.groupby(group_cols, as_index=False)[
                [
                    "材料使用量_公斤",
                    "純再生材料淨重_公斤",
                    "材料採購總成本_元",
                    "原生基準材料成本_元",
                    "循環材料價差效益_元",
                    "材料階段碳排放量_公噸CO2e",
                    "總碳足跡_公噸CO2e",
                    "總減碳量_公噸CO2e",
                    "碳費潛在節省金額_元",
                ]
            ]
            .sum()
        )
        agg["平均再生比例（%）"] = np.where(
            agg["材料使用量_公斤"] > 0,
            agg["純再生材料淨重_公斤"] / agg["材料使用量_公斤"] * 100.0,
            0.0,
        )
        agg["單位減碳成本（元/公噸CO2e）"] = np.where(
            agg["總減碳量_公噸CO2e"] > 0,
            agg["循環材料價差效益_元"] / agg["總減碳量_公噸CO2e"],
            np.nan,
        )
        agg = agg.rename(
            columns={
                "材料使用量_公斤": "材料使用量（公斤）",
                "純再生材料淨重_公斤": "純再生材料淨重（公斤）",
                "材料採購總成本_元": "材料採購總成本（元）",
                "原生基準材料成本_元": "原生基準材料成本（元）",
                "循環材料價差效益_元": "循環材料價差效益（元）",
                "材料階段碳排放量_公噸CO2e": "實際製造階段碳排（公噸CO2e）",
                "總碳足跡_公噸CO2e": "材料與運輸合計碳排（公噸CO2e）",
                "總減碳量_公噸CO2e": "總減碳量（公噸CO2e）",
                "碳費潛在節省金額_元": "碳費潛在節省金額（元）",
            }
        )
        return agg

    sheets["工程專案財務減碳績效"] = _agg_fin(["工程專案編號", "專案類型", "資料參考年度"])
    sheets["專案類型財務減碳分析"] = _agg_fin(["專案類型"])
    sheets["循環利用類型財務效益"] = _agg_fin(["循環利用類型"])
    sheets["材料類別財務減碳比較"] = _agg_fin(["材料類別"])
    sheets["年度財務減碳績效"] = _agg_fin(["資料參考年度"])
    sheets["供應商財務減碳績效"] = _agg_fin(["供應商名稱"])
    return sheets


def load_benefit_workbook(
    xlsx_source: Any,
    df_computed: Optional[pd.DataFrame] = None,
    carbon_fee: float = 300.0,
) -> Dict[str, Any]:
    """直接讀取完工案效益分析 .xlsx 試算表，並自動處理標題列與未快取公式。"""
    if isinstance(xlsx_source, (str, os.PathLike)):
        xls = pd.ExcelFile(xlsx_source)
    else:
        raw = xlsx_source.read() if hasattr(xlsx_source, "read") else bytes(xlsx_source)
        xls = pd.ExcelFile(io.BytesIO(raw))

    recomputed = (
        _build_recomputed_benefit_sheets(df_computed, carbon_fee=carbon_fee)
        if df_computed is not None and not df_computed.empty
        else {}
    )

    parsed_sheets: Dict[str, pd.DataFrame] = {}
    sheet_meta: Dict[str, Dict[str, Any]] = {}

    for sheet_name in xls.sheet_names:
        raw_df = pd.read_excel(xls, sheet_name=sheet_name)
        formula_fallback_used = False

        if sheet_name == "參數與原生基準設定":
            df_param = pd.read_excel(xls, sheet_name=sheet_name, header=8)
            df_param = df_param.dropna(how="all").reset_index(drop=True)
            parsed_sheets[sheet_name] = df_param
        elif sheet_name in recomputed:
            numeric_candidates = raw_df.iloc[:, 1:] if raw_df.shape[1] > 1 else raw_df
            non_null_numbers = pd.to_numeric(numeric_candidates.stack(), errors="coerce").notna().sum()
            if non_null_numbers == 0:
                parsed_sheets[sheet_name] = recomputed[sheet_name]
                formula_fallback_used = True
            else:
                parsed_sheets[sheet_name] = raw_df.dropna(how="all").reset_index(drop=True)
        else:
            parsed_sheets[sheet_name] = raw_df.dropna(how="all").reset_index(drop=True)

        sheet_meta[sheet_name] = {
            "rows": len(parsed_sheets[sheet_name]),
            "cols": len(parsed_sheets[sheet_name].columns),
            "formula_recomputed": formula_fallback_used,
        }

    return {
        "sheet_names": xls.sheet_names,
        "sheets": parsed_sheets,
        "meta": sheet_meta,
    }


def make_benefit_sheet_charts(
    sheet_name: str,
    df_sheet: pd.DataFrame,
) -> Tuple[Optional[go.Figure], Optional[go.Figure], str]:
    """依所選「完工案效益分析」工作表結構，自動生成對應的互動式 Plotly 圖表與解讀說明。"""
    if df_sheet is None or df_sheet.empty:
        return None, None, "此工作表目前無可視化資料。"

    df_plot = df_sheet.copy()
    first_col = str(df_plot.columns[0])
    df_plot = df_plot[
        ~df_plot[first_col].astype(str).str.strip().isin(["總計", "全資料庫整體", "nan", "None"])
    ].copy()

    if df_plot.empty:
        return None, None, "此工作表僅含總計列，請檢視上方彙總指標與明細表。"

    for col in df_plot.columns[1:]:
        if col not in [
            "專案類型",
            "材料名稱",
            "循環利用類型",
            "材料來源",
            "供應商名稱",
            "材料結構（涵蓋品項）",
            "計算方式或分析方法",
            "原生基準設定依據說明",
            "單位",
            "財務與減碳意義解讀",
        ]:
            converted = pd.to_numeric(df_plot[col], errors="coerce")
            if converted.notna().sum() > 0:
                df_plot[col] = converted

    if sheet_name == "財務與減碳效益總覽" and {"核心績效指標 (KPI)", "數值"}.issubset(df_plot.columns):
        cost_rows = df_plot[
            df_plot["核心績效指標 (KPI)"].isin(
                ["材料採購總成本（實際）", "原生基準材料總成本", "循環材料價差效益（實際 − 原生）", "碳費／碳稅潛在節省金額"]
            )
        ]
        co2_rows = df_plot[
            df_plot["核心績效指標 (KPI)"].isin(
                ["實際全生命週期總碳排 (A1–A4)", "循環材料總減碳量（相對原生基準）"]
            )
        ]
        fig1 = px.bar(
            cost_rows,
            x="核心績效指標 (KPI)",
            y="數值",
            color="核心績效指標 (KPI)",
            text_auto=",.0f",
            title="全資料庫採購成本基準比較與減碳財務效益（元）",
            labels={"數值": "金額（新台幣元）"},
            color_discrete_sequence=["#1B4332", "#40916C", "#2D6A4F", "#52B788"],
        )
        fig1.update_layout(showlegend=False, height=400)

        fig2 = px.bar(
            co2_rows,
            x="核心績效指標 (KPI)",
            y="數值",
            color="核心績效指標 (KPI)",
            text_auto=",.2f",
            title="全生命週期總碳排 vs. 循環材料總減碳量（公噸 CO2e）",
            labels={"數值": "碳排／減碳量（公噸 CO2e）"},
            color_discrete_sequence=["#2B2D42", "#2A9D8F"],
        )
        fig2.update_layout(showlegend=False, height=400)
        return fig1, fig2, "圖表呈現全資料庫實際採購成本與原生基準成本之差額效益，以及相對原生基準之總減碳貢獻。"

    if "循環材料價差效益（元）" in df_plot.columns and "總減碳量（公噸CO2e）" in df_plot.columns:
        x_col = first_col
        df_sorted = df_plot.sort_values("總減碳量（公噸CO2e）", ascending=False).head(15)
        if x_col == "資料參考年度":
            df_sorted[x_col] = df_sorted[x_col].astype(str)

        fig1 = px.bar(
            df_sorted,
            x=x_col,
            y=["總減碳量（公噸CO2e）", "材料與運輸合計碳排（公噸CO2e）"]
            if "材料與運輸合計碳排（公噸CO2e）" in df_sorted.columns
            else ["總減碳量（公噸CO2e）"],
            barmode="group",
            title=f"依【{x_col}】比較總碳排與總減碳量（公噸 CO2e）",
            labels={"value": "公噸 CO2e", "variable": "指標"},
            color_discrete_sequence=["#2A9D8F", "#264653"],
        )
        fig1.update_layout(height=420, xaxis_tickangle=-25)

        fig2 = px.bar(
            df_sorted,
            x=x_col,
            y="循環材料價差效益（元）",
            color="碳費潛在節省金額（元）" if "碳費潛在節省金額（元）" in df_sorted.columns else None,
            text_auto=",.0f",
            title=f"依【{x_col}】比較循環材料價差效益（負值＝採購成本淨節省，元）",
            labels={"循環材料價差效益（元）": "價差效益（元）"},
            color_continuous_scale="Tealgrn",
        )
        fig2.update_layout(height=420, xaxis_tickangle=-25)
        return fig1, fig2, f"左圖比較各【{x_col}】之總碳排與減碳量；右圖呈現採購價差效益（負值越深代表採購成本節省越多）。"

    if sheet_name == "運輸排放占比" and "運輸碳排放占材料與運輸合計排放比例（%）" in df_plot.columns:
        fig1 = px.bar(
            df_plot,
            x="分析維度",
            y="運輸碳排放占材料與運輸合計排放比例（%）",
            text_auto=".2f",
            title="各材料類別運輸階段碳排放占比（%）",
            color="運輸碳排放占材料與運輸合計排放比例（%）",
            color_continuous_scale="YlGnBu",
        )
        fig1.update_layout(height=400, xaxis_tickangle=-20)

        fig2 = px.bar(
            df_plot,
            x="分析維度",
            y="材料運輸階段碳排放量（kgCO2e）",
            text_auto=",.0f",
            title="各材料類別運輸階段絕對碳排放量（kgCO2e）",
            color_discrete_sequence=["#40916C"],
        )
        fig2.update_layout(height=400, xaxis_tickangle=-20)
        return fig1, fig2, "工業副產物與摻料因製造階段碳排極低，運輸碳排占比達 20.47%；混凝土與粒料類雖占比 9.67%，但絕對運輸碳排量最高。"

    if sheet_name == "運輸距離分析" and {"分組維度", "分組名稱", "重量加權平均運輸距離（公里）"}.issubset(df_plot.columns):
        df_plot["維度與分組"] = df_plot["分組維度"].astype(str) + "｜" + df_plot["分組名稱"].astype(str)
        fig1 = px.bar(
            df_plot,
            x="維度與分組",
            y=["算術平均運輸距離（公里）", "重量加權平均運輸距離（公里）"],
            barmode="group",
            title="算術平均 vs. 重量加權平均運輸距離（公里）",
            labels={"value": "運輸距離（公里）", "variable": "距離指標"},
            color_discrete_sequence=["#74C69D", "#1B4332"],
        )
        fig1.update_layout(height=430, xaxis_tickangle=-30)
        return fig1, None, "比較各材料類別與材料來源之算術平均運距與重量加權平均運距，評估高噸數大宗材料之物流距離。"

    cat_cols = [
        c for c in df_plot.columns
        if df_plot[c].dtype == "object" and c not in ["計算方式或分析方法", "原生基準設定依據說明", "材料結構（涵蓋品項）"]
    ]
    num_cols = [
        c for c in df_plot.columns
        if pd.api.types.is_numeric_dtype(df_plot[c]) and c not in ["專案年份", "資料參考年度"]
    ]

    if not num_cols:
        return None, None, "此工作表以文字與參數對照為主，請直接檢視下方資料表。"

    x_axis = cat_cols[0] if cat_cols else str(df_plot.columns[0])
    if x_axis == "資料紀錄編號" and "材料名稱" in df_plot.columns:
        df_grouped = df_plot.groupby("材料名稱", as_index=False)[num_cols].sum()
        x_axis = "材料名稱"
    elif df_plot[x_axis].duplicated().any() and len(num_cols) > 0:
        df_grouped = df_plot.groupby(x_axis, as_index=False)[num_cols].sum()
    else:
        df_grouped = df_plot.copy()

    primary_y = num_cols[0]
    df_grouped = df_grouped.sort_values(primary_y, ascending=False).head(15)
    df_grouped[x_axis] = df_grouped[x_axis].astype(str)

    fig1 = px.bar(
        df_grouped,
        x=x_axis,
        y=primary_y,
        text_auto=",.2f",
        title=f"【{sheet_name}】依 {x_axis} 比較「{primary_y}」",
        color=primary_y,
        color_continuous_scale="Tealgrn",
    )
    fig1.update_layout(height=410, xaxis_tickangle=-25)

    fig2 = None
    if len(num_cols) >= 2:
        secondary_y = num_cols[-1] if num_cols[-1] != primary_y else num_cols[1]
        fig2 = px.bar(
            df_grouped,
            x=x_axis,
            y=secondary_y,
            text_auto=",.2f",
            title=f"【{sheet_name}】依 {x_axis} 比較「{secondary_y}」",
            color_discrete_sequence=["#264653"],
        )
        fig2.update_layout(height=410, xaxis_tickangle=-25)

    return fig1, fig2, f"已自動解析「{sheet_name}」工作表並依【{x_axis}】繪製核心數值指標分布圖。"
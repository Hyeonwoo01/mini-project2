import os
from pathlib import Path

import streamlit as st

from charts import draw_horizontal_bar, draw_line_chart
from repository import DashboardDataError, get_blueocean_kpi, get_hourly_pattern, get_recovered_kpi

st.set_page_config(page_title="2030 카페 상권 분석", layout="wide")

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def show_saved_results(reason):
    st.title("2030 카페 상권 분석")
    st.warning(f"{reason} 아래는 2026년 7월 15일 기준 분석 결과를 저장한 화면입니다.")
    st.button("다시 불러오기", on_click=load_kpi.clear)

    tabs = st.tabs(["핵심 지표", "전체 시장", "상권별 격차", "시간대별 추이"])
    screenshots = [
        "dashboard_01_main_kpi.png",
        "dashboard_02_tab1_market_table.png",
        "dashboard_03_tab2_blueocean_chart.png",
        "dashboard_04_tab3_hourly_trend.png",
    ]
    for tab, screenshot in zip(tabs, screenshots):
        with tab:
            st.image(str(PROJECT_ROOT / screenshot), width="stretch")
    st.stop()


use_sqlite = os.getenv("DASHBOARD_DATA_SOURCE") != "mysql"
load_kpi = get_recovered_kpi if use_sqlite else get_blueocean_kpi

try:
    df_kpi = load_kpi()
except DashboardDataError as exc:
    show_saved_results(str(exc))

if df_kpi.empty:
    show_saved_results("데이터베이스에 분석 결과가 아직 없습니다.")
df_kpi_top10 = df_kpi.sort_values(by='blue_ocean_score', ascending=False).head(10)
df_kpi_top10.index = range(1, len(df_kpi_top10) + 1)

with st.sidebar:
    st.header("상권 상세 검색")
    target_region = st.selectbox(
        "분석할 행정동을 선택하세요:",
        options=df_kpi_top10['dong_name'].tolist()
    )
    st.markdown("---")
    st.markdown("**데이터 추출**")
    csv = df_kpi_top10.to_csv(index=False).encode('utf-8-sig')
    st.download_button(
        label="Top 10 상권 데이터 다운로드",
        data=csv,
        file_name="top10_cafe_kpi_2026-07-15_recovered.csv" if use_sqlite else "top10_cafe_kpi.csv",
        mime='text/csv',
    )

df_valid_kpi = df_kpi[(df_kpi['resident_pop_2030'] >= 100) & (df_kpi['cafe_count'] >= 3)]
top3_dongs = df_valid_kpi.sort_values(by='blue_ocean_score', ascending=False).head(3)['dong_name'].tolist()
dynamic_title = f"{'·'.join(top3_dongs)}, 2030 타겟 카페 창업 최적 입지로 도출되었습니다"

st.title(dynamic_title)
if use_sqlite:
    st.info(
        "2026년 7월 15일 분석 화면에서 확인한 상위 10개 행정동의 기록입니다. "
        "표에 공개된 수치로 활동 배율, 점포당 잠재고객, 블루오션 지수를 다시 계산했습니다."
    )
st.markdown("거주 인구 대비 유동 인구가 풍부하고 경쟁 점포가 적은 블루오션 상권 분석 결과입니다.")
st.info(" **안내:** 데이터 표 상위권인 일부 상권(예: 반포본동 등)은 대규모 재건축 및 이주로 인한 통계적 이상치(거주인구 및 상가 수 급감)로 인하여, 최종 추천 입지 순위에서는 제외되었습니다.")

selected_kpi = df_kpi_top10[df_kpi_top10['dong_name'] == target_region].iloc[0]

avg_blue_ocean = df_kpi_top10['blue_ocean_score'].mean()
avg_living_pop = df_kpi_top10['living_pop_2030'].mean()
avg_activity = df_kpi_top10['activity_ratio'].mean()
avg_pop_per_cafe = df_kpi_top10['pop_per_cafe'].mean()

c1, c2, c3, c4 = st.columns(4)

c1.metric(
    label="블루오션 지수", 
    value=f"{selected_kpi['blue_ocean_score']:,.1f}점",
    delta=f"{(selected_kpi['blue_ocean_score'] - avg_blue_ocean):+,.1f}점 (Top 10 평균 대비)"
)
c2.metric(
    label="2030 생활인구 합계" if use_sqlite else "2030 일평균 유동인구",
    value=f"{int(selected_kpi['living_pop_2030']):,}명",
    delta=f"{(selected_kpi['living_pop_2030'] - avg_living_pop):+,.0f}명 (Top 10 평균 대비)"
)
c3.metric(
    label="주간 활동 배율 (유동/거주)", 
    value=f"{selected_kpi['activity_ratio']:.1f}배",
    delta=f"{(selected_kpi['activity_ratio'] - avg_activity):+,.1f}배 (Top 10 평균 대비)"
)
c4.metric(
    label="점포당 2030 잠재고객", 
    value=f"{int(selected_kpi['pop_per_cafe']):,}명",
    delta=f"{(selected_kpi['pop_per_cafe'] - avg_pop_per_cafe):+,.0f}명 (Top 10 평균 대비)"
)


st.markdown("---")

tab1, tab2, tab3 = st.tabs(["상황 - 전체 시장", "문제 - 상권별 격차", "근거 - 상세 프로파일"])

with tab1:
    st.subheader("거주인구와 유동인구는 비례하지 않습니다")
    st.write("단순히 주거지가 밀집된 곳이 아닌, 외부 2030 인구를 강하게 끌어들이는 상권을 발굴해야 합니다.")
    
    display_df = df_kpi_top10[['dong_name', 'living_pop_2030', 'resident_pop_2030', 'activity_ratio', 'cafe_count']].rename(columns={
        'dong_name': '행정동명',
        'living_pop_2030': '2030 유동인구(명)',
        'resident_pop_2030': '2030 거주인구(명)',
        'activity_ratio': '주간 활동 배율',
        'cafe_count': '경쟁 카페 수(개)'
    })
    
    st.dataframe(display_df, width="stretch")

with tab2:
    st.subheader("상권별 블루오션 지수 격차 (Top 10)")
    st.caption("차트 설명: 유동인구(수요) 대비 경쟁 카페 수(공급)를 교차 연산한 '블루오션 지수'를 비교한 정렬형 가로 막대 차트입니다.")
    
    fig_bar = draw_horizontal_bar(df_kpi_top10)
    st.plotly_chart(fig_bar, width="stretch")

with tab3:
    st.subheader(f"[{target_region}] 24시간 시간대별 유동인구 추이")
    st.caption("차트 설명: 해당 상권의 시간에 따른 유동인구 변동 흐름을 보여주는 선 그래프입니다. 피크 타임에 맞춘 인력 배치 전략 수립에 활용할 수 있습니다.")
    
    if use_sqlite:
        if target_region == "반포본동":
            st.caption("기존 보고서에 공개된 반포본동 차트입니다.")
            st.image(str(PROJECT_ROOT / "dashboard_04_tab3_hourly_trend.png"), width="stretch")
        else:
            st.info("이 행정동의 시간대별 수치는 확보되지 않았습니다. 저장된 차트는 반포본동을 선택하면 볼 수 있습니다.")
    else:
        try:
            df_hourly = get_hourly_pattern(selected_kpi["region_code"])
        except DashboardDataError:
            st.warning("시간대별 유동인구를 불러오지 못했습니다. 잠시 후 다시 시도해 주세요.")
        else:
            if df_hourly.empty:
                st.warning("해당 지역의 시간대별 데이터가 존재하지 않습니다.")
            else:
                fig_line = draw_line_chart(df_hourly, target_region)
                st.plotly_chart(fig_line, width="stretch")

st.markdown("---")

st.caption("""
**[데이터 한계 및 가정사항]**
* **데이터 기준시점:** 2026년 7월 15일(수) 24시간 생활인구 기준이며, 요일 및 계절적 요인은 반영되지 않았습니다.
* **가정사항:** 경쟁 카페 수는 '카페/커피숍' 중분류 기준이며, 개별 매장의 면적이나 브랜드 파워는 동일하다고 가정했습니다.
* **수집 제약:** 서울시 OpenAPI의 일일 트래픽 한도 및 데이터 제공 주기에 따라 최신화 시점이 일부 지연될 수 있습니다.
""")

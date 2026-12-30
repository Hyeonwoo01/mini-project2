import logging
import os
import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd
import pymysql
import streamlit as st
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)


class DashboardDataError(Exception):
    """A database configuration or query error with a public-safe message."""


def read_recovered_data(query, params=None):
    sql_path = Path(__file__).resolve().parent.parent / "db" / "recovered_kpi.sql"
    try:
        with closing(sqlite3.connect(":memory:")) as connection:
            connection.executescript(sql_path.read_text(encoding="utf-8"))
            return pd.read_sql_query(query, connection, params=params)
    except (OSError, sqlite3.Error, pd.errors.DatabaseError):
        logger.warning("Could not load the bundled SQLite dashboard data.")
        raise DashboardDataError("복구된 분석 데이터를 불러오지 못했습니다.") from None


@st.cache_data(show_spinner=False)
def get_recovered_kpi():
    return read_recovered_data("""
        SELECT dong_name, living_pop_2030, resident_pop_2030,
               living_pop_2030 / resident_pop_2030 AS activity_ratio,
               cafe_count,
               living_pop_2030 / cafe_count AS pop_per_cafe,
               (living_pop_2030 / resident_pop_2030)
                   * (living_pop_2030 / cafe_count) AS blue_ocean_score
        FROM recovered_kpi
        ORDER BY blue_ocean_score DESC
    """)


@st.cache_data(show_spinner=False)
def get_recovered_hourly_pattern(dong_name):
    return read_recovered_data("""
        SELECT time_hour, avg_pop_2030
        FROM recovered_hourly_pattern
        WHERE dong_name = ?
        ORDER BY time_hour
    """, (dong_name,))


def read_mart(query, params=None):
    # Streamlit Cloud exports top-level Secrets as environment variables.
    config = {
        "host": os.getenv("DB_HOST"),
        "user": os.getenv("DB_USER"),
        "database": os.getenv("DB_NAME"),
    }
    if not all(config.values()):
        logger.warning("Missing dashboard database settings (DB_HOST, DB_USER or DB_NAME).")
        raise DashboardDataError("데이터베이스 연결 설정이 누락되었습니다.")

    try:
        port = int(os.getenv("DB_PORT") or "3306")
        if not 1 <= port <= 65535:
            raise ValueError
    except ValueError:
        logger.warning("DB_PORT must be an integer between 1 and 65535.")
        raise DashboardDataError("데이터베이스 포트 설정을 확인해 주세요.") from None

    try:
        with pymysql.connect(
            **config,
            port=port,
            password=os.getenv("DB_PASSWORD"),
            charset="utf8mb4",
            connect_timeout=5,
            read_timeout=10,
            write_timeout=10,
        ) as connection, connection.cursor() as cursor:
            cursor.execute(query, params)
            rows = cursor.fetchall()
            columns = [column[0] for column in cursor.description]
    except (pymysql.MySQLError, OSError) as exc:
        code = exc.args[0] if exc.args and isinstance(exc.args[0], int) else "unknown"
        logger.warning("Dashboard database read failed (%s, code %s).", type(exc).__name__, code)
        raise DashboardDataError("데이터베이스에서 분석 결과를 불러오지 못했습니다.") from None

    return pd.DataFrame.from_records(rows, columns=columns, coerce_float=True)


@st.cache_data(ttl=3600, show_spinner="상권 분석 데이터를 불러오는 중입니다.")
def get_blueocean_kpi():
    return read_mart("""
        SELECT
            m.gu_name, m.dong_name, k.living_pop_2030, k.resident_pop_2030,
            k.activity_ratio, k.cafe_count, k.pop_per_cafe, k.blue_ocean_score, k.region_code
        FROM mart_cafe_blueocean_kpi k
        JOIN dim_region_mapping m ON k.region_code = m.region_code
        ORDER BY k.blue_ocean_score DESC
    """)


@st.cache_data(ttl=3600, show_spinner="시간대별 유동인구를 불러오는 중입니다.")
def get_hourly_pattern(region_code):
    return read_mart("""
        SELECT time_hour, avg_pop_2030
        FROM mart_hourly_pattern
        WHERE region_code = %s
        ORDER BY time_hour
    """, (region_code,))

"""Application controller layer responsible for Snowflake-backed operations."""

from __future__ import annotations

import os
import re
from enum import Enum
from textwrap import dedent
from typing import Any, Iterable, Mapping, Sequence

from snowflake.connector import DictCursor

from app import snowflake_client


class TrendType(str, Enum):
    pollutant_pm25 = "pollutant_pm25"
    pollutant_no2 = "pollutant_no2"
    pollutant_ozone = "pollutant_ozone"
    gdp = "gdp"
    population = "population"


city_to_fips: dict[str, list[str]] = {
  "Atlanta": [
    "13089",
    "13135",
    "13131",
    "13151",
    "13067"
  ],
  "Boston": [
    "25025"
  ],
  "Chicago": [
    "17031"
  ],
  "Denver": [
    "08031"
  ],
  "Houston": [
    "48201"
  ],
  "Los Angeles": [
    "06037"
  ],
  "Miami": [
    "12086"
  ],
  "Minneapolis": [
    "27053"
  ],
  "New York City": [
    "36005",
    "36047",
    "36061",
    "36081",
    "36085"
  ],
  "San Francisco": [
    "06075"
  ],
  "Seattle": [
    "53033"
  ],
  "St. Louis": [
    "29189",
    "29510"
  ],
  "Washington D.C.": [
    "11001"
  ]
}


def get_map_data() -> dict[str, Any]:
    """Fetch real time data."""
    city_data = {
        "Atlanta": {
            "fips": "13089",
            "lat": 40.759120,
            "lon": -73.966610,
            "value": 0,
        },
        "Boston": {
            "fips": "25025",
            "lat": 42.348873,
            "lon": -71.097163,
            "value": 0,
        },
        "Chicago": {
            "fips": "17031",
            "lat": 41.670992,
            "lon": -87.732457,
            "value": 0,
        },
        "Denver": {
            "fips": "08031",
            "lat": 39.739236,
            "lon": -104.990251,
            "value": 0,
        },
        "Houston": {
            "fips": "48201",
            "lat": 29.760427,
            "lon": -95.369804,
            "value": 0,
        },
        "Los Angeles": {
            "fips": "06037",
            "lat": 34.052235,
            "lon": -118.243683,
            "value": 0,
        },
        "Miami": {
            "fips": "12086",
            "lat": 25.761681,
            "lon": -80.191788,
            "value": 0,
        },
        "Minneapolis": {
            "fips": "27123",
            "lat": 44.977753,
            "lon": -93.265011,
            "value": 0,
        },
        "New York City": {
            "fips": "36061",
            "lat": 40.712776,
            "lon": -74.005974,
            "value": 0,
        },
        "San Francisco": {
            "fips": "06075",
            "lat": 37.774929,
            "lon": -122.419418,
            "value": 0,
        },
        "Seattle": {
            "fips": "53033",
            "lat": 47.606209,
            "lon": -122.332069,
            "value": 0,
        },
        "St. Louis": {
            "fips": "29189",
            "lat": 38.627003,
            "lon": -90.199402,
            "value": 0,
        },
        "Washington D.C.": {
            "fips": "11001",
            "lat": 38.907192,
            "lon": -77.036873,
            "value": 0,
        },
    }

    sql_aqi = dedent(
        """
        SELECT 
            CITY, 
            VALUE 
        FROM AQI_REALTIME 
        WHERE POLLUTANT_TYPE = 'PM2.5'
        """
    )
    
    try:
        aqi_rows = _fetch_rows(sql_aqi)
        
        for row in aqi_rows:
            db_city_name = row['CITY']
            pm25_value = row['VALUE']

            if db_city_name == "Washington DC":
                db_city_name = "Washington D.C."

            if db_city_name in city_data:
                city_data[db_city_name]['value'] = pm25_value

    except Exception as e:
        print(f"Error fetching/updating AQI data: {e}")
        for city_details in city_data.values():
            city_details["value"] = 0

    return {
        "data": city_data
    }


def get_detail_data(*, region: str) -> dict[str, Any]:
    """Fetch county-level detail record by FIPS code."""

    pollution_table = "MERGE_POLLUTANT_DATA"
    sql_pollution = dedent(
        f"""
        SELECT
            YEAR,
            AVG(NO2_MEAN) AS AVG_NO2_MEAN,
            MAX(NO2_MAX) AS MAX_NO2_MAX,
            AVG(OZONE_MEAN) AS AVG_OZONE_MEAN,
            MAX(OZONE_MAX) AS MAX_OZONE_MAX,
            AVG(PM25_MEAN) AS AVG_PM25_MEAN,
            MAX(PM25_MAX) AS MAX_PM25_MAX,
            COUNT(*) AS RECORDS_COUNT
        FROM
            {pollution_table}
        WHERE
            REGION = %s
        GROUP BY
            YEAR
        ORDER BY
            YEAR
        """
    )
    pollution_rows = _fetch_rows(sql_pollution, (region,))

    pollution_metric_fields = (
        "AVG_NO2_MEAN",
        "MAX_NO2_MAX",
        "AVG_OZONE_MEAN",
        "MAX_OZONE_MAX",
        "AVG_PM25_MEAN",
        "MAX_PM25_MAX",
    )
    pollution_metric_summary = _build_metric_summary(pollution_rows, pollution_metric_fields)

    # Get GDP data for the region
    gdp_metric_summary: dict[str, dict[str, Any]] = {}
    population_metric_summary: dict[str, dict[str, Any]] = {}
    fips_codes = city_to_fips.get(region, [])

    if fips_codes:
        gdp_table = "GDP_BY_YEAR"
        placeholders = ",".join(["%s"] * len(fips_codes))
        sql_gdp = dedent(
            f"""
            SELECT
                YEAR,
                SUM(GDP_VALUE) AS TOTAL_GDP,
            FROM
                {gdp_table}
            WHERE
                FIPS_CODE IN ({placeholders})
            GROUP BY
                YEAR
            ORDER BY
                YEAR
            """
        )
        gdp_rows = _fetch_rows(sql_gdp, tuple(fips_codes))
        gdp_metric_fields = (
            "TOTAL_GDP",
        )
        gdp_metric_summary = _build_metric_summary(gdp_rows, gdp_metric_fields)
        gdp_metric_summary = gdp_metric_summary.get("TOTAL_GDP", {})

    if fips_codes:
        population_table = "POPULATION_DATA"
        placeholders = ",".join(["%s"] * len(fips_codes))
        sql_population = dedent(
            f"""
            SELECT
                YEAR,
                SUM(TOTAL_POPULATION) AS TOTAL_POPULATION,
                SUM(MALE_POPULATION) AS TOTAL_MALE_POPULATION,
                SUM(FEMALE_POPULATION) AS TOTAL_FEMALE_POPULATION,
                SUM(POPULATION_0_4) AS POPULATION_0_4,
                SUM(POPULATION_5_17) AS POPULATION_5_17,
                SUM(POPULATION_18_64) AS POPULATION_18_64,
                SUM(POPULATION_65_PLUS) AS POPULATION_65_PLUS,
            FROM
                {population_table}
            WHERE
                FIPS_CODE IN ({placeholders})
            GROUP BY
                YEAR
            ORDER BY
                YEAR
            """
        )
        population_rows = _fetch_rows(sql_population, tuple(fips_codes))
        population_metric_fields = (
            "TOTAL_POPULATION",
            "TOTAL_MALE_POPULATION",
            "TOTAL_FEMALE_POPULATION",
            "POPULATION_0_4",
            "POPULATION_5_17",
            "POPULATION_18_64",
            "POPULATION_65_PLUS",
        )
        population_metric_summary = _build_metric_summary(population_rows, population_metric_fields)

    return {
        "city": region,
        "pollution": pollution_metric_summary,
        "gdp": gdp_metric_summary,
        "population": population_metric_summary
    }


def get_trend_data(*, trend_type: TrendType | str) -> dict[str, Any]:
    """Fetch trend data for pollutants, GDP, or population."""

    try:
        normalized_type = TrendType(trend_type)
    except ValueError as exc:
        raise ValueError(f"Unsupported trend type: {trend_type}") from exc

    if normalized_type in _POLLUTANT_METRICS:
        points = _fetch_pollutant_trend(metric_field=_POLLUTANT_METRICS[normalized_type])
    elif normalized_type is TrendType.gdp:
        points = _fetch_gdp_trend()
    elif normalized_type is TrendType.population:
        points = _fetch_population_trend()
    else:  # pragma: no cover - exhaustive guard
        raise ValueError(f"Unsupported trend type: {trend_type}")

    grouped_points = _group_points_by_city(points)
    response: dict[str, Any] = {"type": normalized_type.value}
    response.update(grouped_points)
    return response


_POLLUTANT_METRICS: dict[TrendType, str] = {
    TrendType.pollutant_pm25: "PM25_MEAN",
    TrendType.pollutant_no2: "NO2_MEAN",
    TrendType.pollutant_ozone: "OZONE_MEAN",
}


def _fetch_pollutant_trend(*, metric_field: str) -> list[dict[str, Any]]:
    pollution_table = "MERGE_POLLUTANT_DATA"
    sql = dedent(
        f"""
        SELECT
            REGION,
            YEAR,
            AVG({metric_field}) AS VALUE
        FROM
            {pollution_table}
        WHERE
            REGION IS NOT NULL
            AND {metric_field} IS NOT NULL
        GROUP BY
            REGION,
            YEAR
        ORDER BY
            REGION,
            YEAR
        """
    )
    rows = _fetch_rows(sql)
    points: list[dict[str, Any]] = []
    for row in rows:
        city = row.get("REGION")
        year = _coerce_year(row.get("YEAR"))
        value = _coerce_numeric(row.get("VALUE"))
        if not city or year is None or value is None:
            continue
        points.append({"city": city, "year": year, "value": value})
    return points


def _fetch_gdp_trend() -> list[dict[str, Any]]:
    return _fetch_city_aggregate(table="GDP_BY_YEAR", column="GDP_VALUE", alias="TOTAL_GDP")


def _fetch_population_trend() -> list[dict[str, Any]]:
    return _fetch_city_aggregate(
        table="POPULATION_DATA",
        column="TOTAL_POPULATION",
        alias="TOTAL_POPULATION",
    )


def _fetch_city_aggregate(*, table: str, column: str, alias: str) -> list[dict[str, Any]]:
    fips_lookup = _fips_to_city_lookup()
    if not fips_lookup:
        return []

    fips_codes = sorted(fips_lookup.keys())
    placeholders = ",".join(["%s"] * len(fips_codes))
    sql = dedent(
        f"""
        SELECT
            YEAR,
            FIPS_CODE,
            SUM({column}) AS {alias}
        FROM
            {table}
        WHERE
            FIPS_CODE IN ({placeholders})
        GROUP BY
            YEAR,
            FIPS_CODE
        ORDER BY
            YEAR,
            FIPS_CODE
        """
    )
    rows = _fetch_rows(sql, tuple(fips_codes))
    return _aggregate_rows_by_city(rows, alias, fips_lookup)


def _aggregate_rows_by_city(
    rows: Sequence[Mapping[str, Any]],
    value_field: str,
    fips_lookup: Mapping[str, str],
) -> list[dict[str, Any]]:
    combined: dict[tuple[str, int], float] = {}
    for row in rows:
        fips = row.get("FIPS_CODE")
        if fips is None:
            continue
        city = fips_lookup.get(str(fips))
        if city is None:
            continue
        year = _coerce_year(row.get("YEAR"))
        value = _coerce_numeric(row.get(value_field))
        if year is None or value is None:
            continue
        key = (city, year)
        combined[key] = combined.get(key, 0.0) + float(value)

    sorted_items = sorted(combined.items(), key=lambda item: (item[0][0], item[0][1]))
    return [
        {"city": city, "year": year, "value": value}
        for (city, year), value in sorted_items
    ]


def _group_points_by_city(points: Sequence[Mapping[str, Any]]) -> dict[str, dict[str, Any]]:
    grouped: dict[str, list[tuple[int, float]]] = {}
    for point in points:
        city = point.get("city")
        year = _coerce_year(point.get("year"))
        value_numeric = _coerce_numeric(point.get("value"))
        if not city or year is None or value_numeric is None:
            continue
        grouped.setdefault(city, []).append((year, float(value_numeric)))

    summary: dict[str, dict[str, Any]] = {}
    for city, entries in grouped.items():
        entries.sort(key=lambda item: item[0])
        years = [year for year, _ in entries]
        values = [value for _, value in entries]
        summary[city] = {
            "city": city,
            "start_year": years[0] if years else None,
            "end_year": years[-1] if years else None,
            "values": values,
        }
    return summary


def _fips_to_city_lookup() -> dict[str, str]:
    lookup: dict[str, str] = {}
    for city, codes in city_to_fips.items():
        for code in codes:
            string_code = str(code)
            lookup[string_code] = city
            try:
                lookup[str(int(string_code))] = city
            except ValueError:
                continue
    return lookup


def _fetch_rows(sql: str, params: Sequence[Any] | Mapping[str, Any] | None = None) -> list[dict[str, Any]]:
    """Execute the provided SQL and return rows as dictionaries."""
    print(f"Executing Snowflake query: {sql} with params: {params}")
    with snowflake_client.get_connection() as connection:
        with connection.cursor(DictCursor) as cursor:
            cursor.execute(sql, params or ())
            result: Iterable[dict[str, Any]] = cursor.fetchall()
    return list(result)


def _build_metric_summary(
    rows: Sequence[Mapping[str, Any]],
    metric_fields: Sequence[str],
) -> dict[str, dict[str, Any]]:
    summary: dict[str, dict[str, Any]] = {}
    for field in metric_fields:
        values: list[Any] = []
        start_year: int | None = None
        end_year: int | None = None
        for row in rows:
            value = _coerce_numeric(row.get(field))
            values.append(value)
            if value is not None:
                year_int = _coerce_year(row.get("YEAR"))
                if year_int is not None:
                    if start_year is None:
                        start_year = year_int
                    end_year = year_int
        summary[field] = {
            "start_year": start_year,
            "end_year": end_year,
            "values": values,
        }
    return summary


def _coerce_numeric(value: Any) -> float | int | None:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return value
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _coerce_year(value: Any) -> int | None:
    if value is None:
        return None
    if isinstance(value, int):
        return value
    try:
        return int(value)
    except (TypeError, ValueError):
        return None

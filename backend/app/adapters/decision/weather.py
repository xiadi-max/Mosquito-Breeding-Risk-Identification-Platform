"""Fetch dated weather evidence; never ask the language model to invent it."""
from __future__ import annotations

import json
import re
from datetime import date, datetime
from zoneinfo import ZoneInfo
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, build_opener


class WeatherLookupError(Exception):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _get(url: str) -> dict:
    try:
        with build_opener(NoRedirect()).open(url, timeout=8) as response:
            raw = response.read(100_001)
        if len(raw) > 100_000:
            raise ValueError("response too large")
        return json.loads(raw)
    except Exception as exc:
        raise WeatherLookupError("天气服务暂不可用，请稍后重试。") from exc


def requested(context: str | None) -> bool:
    text = context or ""
    return bool(re.search(r"查|查询|获取|检索", text)) and any(
        word in text for word in ("天气", "湿度", "降雨", "下雨", "气温", "温度", "雨量")
    )


def lookup(location: str, survey_date: date) -> dict:
    location = location.strip()
    if len(location) < 2:
        raise WeatherLookupError("请在“天气查询地点”填写城市或区县，再生成建议。")
    today = datetime.now(ZoneInfo("Asia/Shanghai")).date()
    if survey_date > today:
        raise WeatherLookupError("任务调查日期尚未到来，无法查询当日实况天气。")
    candidates = [location]
    city = re.search(r"(?:^|[省自治区])([^省自治区市县区]{2,12})市", location)
    if city:
        if "区" in location or "县" in location:
            candidates.insert(0, city.group(1))
        else:
            candidates.append(city.group(1))
    matches = []
    for candidate in dict.fromkeys(candidates):
        search = _get("https://geocoding-api.open-meteo.com/v1/search?" + urlencode({
            "name": candidate, "count": 3, "language": "zh", "countryCode": "CN",
        }))
        matches = search.get("results") or []
        if matches:
            break
    if not matches:
        raise WeatherLookupError("无法根据任务区域找到天气地点；请填写明确的城市或区县名称。")
    place = matches[0]
    matched_name = "·".join(filter(None, [place.get("admin1"), place.get("admin2"), place.get("name")]))
    endpoint = "https://api.open-meteo.com/v1/forecast" if (today - survey_date).days <= 5 else "https://archive-api.open-meteo.com/v1/archive"
    weather = _get(endpoint + "?" + urlencode({
        "latitude": place["latitude"], "longitude": place["longitude"],
        "start_date": survey_date.isoformat(), "end_date": survey_date.isoformat(),
        "daily": "temperature_2m_max,temperature_2m_min,relative_humidity_2m_mean,precipitation_sum",
        "timezone": place.get("timezone") or "Asia/Shanghai",
    }))
    daily = weather.get("daily") or {}
    fields = ("temperature_2m_max", "temperature_2m_min", "relative_humidity_2m_mean", "precipitation_sum")
    values = {key: (daily.get(key) or [None])[0] for key in fields}
    if not any(value is not None for value in values.values()):
        raise WeatherLookupError("天气服务没有返回该日期的数据；请核对任务调查日期。")
    return {"source": "Open-Meteo", "source_url": "https://open-meteo.com/",
            "requested_location": location, "matched_location": matched_name,
            "date": survey_date.isoformat(), "data_kind": "预报/近期模型数据" if "forecast" in endpoint else "历史再分析数据",
            **values}

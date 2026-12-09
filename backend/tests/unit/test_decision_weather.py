from datetime import date
from unittest.mock import patch

import pytest

from app.adapters.decision.weather import WeatherLookupError, lookup, requested


def test_weather_request_is_explicit():
    assert requested('帮我查当日天气、湿度等信息')
    assert not requested('H01 附近有学校')
    assert not requested('近期连续降雨')


def test_city_fallback_and_dated_weather_evidence():
    def fake_get(url):
        if 'geocoding' in url:
            return {'results': [{'name': '杭州', 'admin1': '浙江省',
                                 'latitude': 30.2, 'longitude': 120.1,
                                 'timezone': 'Asia/Shanghai'}]} if 'name=%E6%9D%AD%E5%B7%9E' in url else {}
        return {'daily': {'relative_humidity_2m_mean': [79], 'precipitation_sum': [0.0]}}

    with patch('app.adapters.decision.weather._get', side_effect=fake_get):
        result = lookup('杭州市西湖区', date(2026, 12, 4))
    assert result['matched_location'] == '浙江省·杭州'
    assert result['relative_humidity_2m_mean'] == 79
    assert result['date'] == '2026-12-04'


def test_missing_location_requests_user_input():
    with pytest.raises(WeatherLookupError, match='天气查询地点'):
        lookup('', date(2026, 12, 4))

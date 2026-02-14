#!/usr/bin/env python3
"""
날씨 프로그램 - OpenWeatherMap API를 사용한 날씨 조회 애플리케이션
"""

import argparse
import json
import os
import sys
from datetime import datetime

import requests

DEFAULT_API_KEY_ENV = "OPENWEATHER_API_KEY"
BASE_URL = "https://api.openweathermap.org/data/2.5"


def get_api_key():
    """환경 변수에서 API 키를 가져옵니다."""
    api_key = os.environ.get(DEFAULT_API_KEY_ENV)
    if not api_key:
        print(f"오류: {DEFAULT_API_KEY_ENV} 환경 변수를 설정해주세요.")
        print(f"  export {DEFAULT_API_KEY_ENV}='your_api_key_here'")
        print("  https://openweathermap.org/appid 에서 무료 API 키를 발급받을 수 있습니다.")
        sys.exit(1)
    return api_key


def get_current_weather(city, api_key, units="metric", lang="kr"):
    """현재 날씨 정보를 가져옵니다."""
    params = {
        "q": city,
        "appid": api_key,
        "units": units,
        "lang": lang,
    }
    response = requests.get(f"{BASE_URL}/weather", params=params, timeout=10)

    if response.status_code == 404:
        print(f"오류: '{city}' 도시를 찾을 수 없습니다.")
        sys.exit(1)
    elif response.status_code == 401:
        print("오류: API 키가 유효하지 않습니다.")
        sys.exit(1)
    elif response.status_code != 200:
        print(f"오류: API 요청 실패 (상태 코드: {response.status_code})")
        sys.exit(1)

    return response.json()


def get_forecast(city, api_key, units="metric", lang="kr"):
    """5일 예보 정보를 가져옵니다."""
    params = {
        "q": city,
        "appid": api_key,
        "units": units,
        "lang": lang,
    }
    response = requests.get(f"{BASE_URL}/forecast", params=params, timeout=10)

    if response.status_code != 200:
        print(f"오류: 예보 데이터를 가져올 수 없습니다 (상태 코드: {response.status_code})")
        sys.exit(1)

    return response.json()


def wind_direction(degrees):
    """풍향을 각도에서 방위로 변환합니다."""
    directions = ["북", "북북동", "북동", "동북동", "동", "동남동", "남동", "남남동",
                   "남", "남남서", "남서", "서남서", "서", "서북서", "북서", "북북서"]
    idx = round(degrees / 22.5) % 16
    return directions[idx]


def format_current_weather(data):
    """현재 날씨 데이터를 포맷팅합니다."""
    city = data["name"]
    country = data["sys"]["country"]
    weather_desc = data["weather"][0]["description"]
    temp = data["main"]["temp"]
    feels_like = data["main"]["feels_like"]
    humidity = data["main"]["humidity"]
    pressure = data["main"]["pressure"]
    wind_speed = data["wind"]["speed"]
    wind_deg = data["wind"].get("deg", 0)
    visibility = data.get("visibility", 0) / 1000
    clouds = data["clouds"]["all"]

    sunrise = datetime.fromtimestamp(data["sys"]["sunrise"]).strftime("%H:%M")
    sunset = datetime.fromtimestamp(data["sys"]["sunset"]).strftime("%H:%M")

    output = f"""
====================================
  {city}, {country} - 현재 날씨
====================================
  날씨:      {weather_desc}
  온도:      {temp}°C (체감 {feels_like}°C)
  습도:      {humidity}%
  기압:      {pressure} hPa
  바람:      {wind_speed} m/s {wind_direction(wind_deg)}
  구름:      {clouds}%
  가시거리:  {visibility:.1f} km
  일출:      {sunrise}
  일몰:      {sunset}
====================================
"""
    return output


def format_forecast(data):
    """5일 예보 데이터를 포맷팅합니다."""
    city = data["city"]["name"]
    country = data["city"]["country"]

    output = f"\n{'=' * 50}\n"
    output += f"  {city}, {country} - 5일 예보\n"
    output += f"{'=' * 50}\n"

    current_date = ""
    for item in data["list"]:
        dt = datetime.fromtimestamp(item["dt"])
        date_str = dt.strftime("%Y-%m-%d")
        time_str = dt.strftime("%H:%M")

        if date_str != current_date:
            current_date = date_str
            weekday = ["월", "화", "수", "목", "금", "토", "일"][dt.weekday()]
            output += f"\n  --- {date_str} ({weekday}) ---\n"

        temp = item["main"]["temp"]
        desc = item["weather"][0]["description"]
        humidity = item["main"]["humidity"]
        wind = item["wind"]["speed"]

        output += f"  {time_str}  {temp:5.1f}°C  {desc:<10s}  습도 {humidity}%  바람 {wind}m/s\n"

    output += f"\n{'=' * 50}\n"
    return output


def interactive_mode():
    """대화형 모드로 날씨를 조회합니다."""
    print("=" * 40)
    print("  날씨 프로그램 (대화형 모드)")
    print("=" * 40)

    api_key = get_api_key()

    while True:
        print()
        city = input("도시 이름을 입력하세요 (종료: q): ").strip()
        if not city or city.lower() == "q":
            print("프로그램을 종료합니다.")
            break

        try:
            current = get_current_weather(city, api_key)
            print(format_current_weather(current))

            show_forecast = input("5일 예보도 볼까요? (y/n): ").strip().lower()
            if show_forecast == "y":
                forecast = get_forecast(city, api_key)
                print(format_forecast(forecast))
        except SystemExit:
            continue


def main():
    parser = argparse.ArgumentParser(
        description="날씨 프로그램 - 도시의 현재 날씨와 예보를 확인합니다"
    )
    parser.add_argument("city", nargs="?", default=None,
                        help="날씨를 조회할 도시 이름 (예: Seoul, Tokyo, London). 생략하면 대화형 모드")
    parser.add_argument(
        "-f", "--forecast",
        action="store_true",
        help="5일 예보를 함께 표시합니다"
    )
    parser.add_argument(
        "-u", "--units",
        choices=["metric", "imperial"],
        default="metric",
        help="온도 단위 (metric: 섭씨, imperial: 화씨, 기본값: metric)"
    )
    parser.add_argument(
        "-j", "--json",
        action="store_true",
        help="JSON 형식으로 출력합니다"
    )

    args = parser.parse_args()

    if args.city is None:
        interactive_mode()
        return

    api_key = get_api_key()

    current = get_current_weather(args.city, api_key, units=args.units)

    if args.json:
        result = {"current": current}
        if args.forecast:
            forecast = get_forecast(args.city, api_key, units=args.units)
            result["forecast"] = forecast
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(format_current_weather(current))
        if args.forecast:
            forecast = get_forecast(args.city, api_key, units=args.units)
            print(format_forecast(forecast))


if __name__ == "__main__":
    main()

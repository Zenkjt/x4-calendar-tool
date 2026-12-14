# X4 Calendar Tool

Daily data source for the CrossPoint X4 RoundedRaff Home screen.

## What it generates

The scheduled workflow updates `today.json` every day at 00:05 Vietnam time:

- Gregorian date, weekday and Vietnamese lunar date.
- Current temperature and feels-like temperature.
- Today's minimum / maximum temperature and relative humidity.
- Weather condition code plus a stable icon key for the X4 monochrome bitmap.
- Countdown to a configurable target date and display label.
- Device owner information.

Weather is fetched from the free Open-Meteo Forecast API. No API key is needed. If the weather service is unavailable, the generator still publishes calendar, lunar date, countdown and owner data; `weather.valid` is then `false`.

## Configure city and countdown

Edit `config/settings.json`, or use **GitHub → Actions → Update Home display settings → Run workflow**.

Example:

```json
{
  "city": "Hà Nội",
  "latitude": 21.0285,
  "longitude": 105.8542,
  "timezone": "Asia/Ho_Chi_Minh",
  "countdown": {
    "target_date": "2027-02-06",
    "label": "đến Tết Âm lịch"
  }
}
```

- Change `city`, `latitude` and `longitude` together.
- `target_date` uses `YYYY-MM-DD`.
- `label` is the second line of the countdown.
- `timezone` is an IANA timezone. The default is Vietnam time.
- Blank fields in the Actions form preserve their existing values.

The default date `2027-02-06` is configured as the 2027 Lunar New Year target. Change it whenever you want to count down to a different event.

## Weather icon keys

The JSON contains both `weather.weather_code` (raw WMO code) and `weather.icon` (stable key). The firmware should map the key to a local monochrome bitmap; it does not need to download icons.

| Icon key | Meaning | WMO codes |
|---|---|---|
| `clear` | Clear sky | 0 |
| `mainly_clear` | Mainly clear | 1 |
| `partly_cloudy` | Partly cloudy | 2 |
| `overcast` | Overcast | 3 |
| `fog` | Fog | 45, 48 |
| `drizzle` | Drizzle | 51, 53, 55 |
| `freezing_drizzle` | Freezing drizzle | 56, 57 |
| `rain` | Rain | 61, 63 |
| `heavy_rain` | Heavy rain | 65 |
| `freezing_rain` | Freezing rain | 66, 67 |
| `snow` | Snow | 71, 73 |
| `heavy_snow` | Heavy snow | 75 |
| `snow_grains` | Snow grains | 77 |
| `rain_showers` | Rain showers | 80, 81 |
| `heavy_rain_showers` | Heavy rain showers | 82 |
| `snow_showers` | Snow showers | 85 |
| `heavy_snow_showers` | Heavy snow showers | 86 |
| `thunderstorm` | Thunderstorm | 95 |
| `thunderstorm_hail` | Thunderstorm with hail | 96, 99 |

## Owner information

Owner data remains separate in `config/owner.json`. Use **GitHub → Actions → Update owner information → Run workflow**. Empty inputs preserve existing values.

## X4 endpoint

```text
https://raw.githubusercontent.com/Zenkjt/x4-calendar-tool/main/today.json
```

The X4 only needs to fetch this one small JSON file.

## JSON shape

```json
{
  "date": "2026-12-15",
  "updated_at": "2026-12-15T00:05:00+07:00",
  "timezone": "Asia/Ho_Chi_Minh",
  "calendar": {
    "day": 15,
    "month": 12,
    "weekday": 2,
    "weekday_text": "THỨ BA",
    "lunar_day": 7,
    "lunar_month": 11
  },
  "weather": {
    "valid": true,
    "city": "HÀ NỘI",
    "temperature_c": 22,
    "feels_like_c": 22,
    "minimum_c": 18,
    "maximum_c": 24,
    "humidity_percent": 70,
    "weather_code": 2,
    "icon": "partly_cloudy"
  },
  "countdown": {
    "days": 53,
    "target_date": "2027-02-06",
    "label": "đến Tết Âm lịch",
    "valid": true
  },
  "owner": {
    "name": "Máy đọc sách này",
    "phone": "thuộc về Zenkjt",
    "email": "fb.com/zenkjt"
  }
}
```

Weather values above are illustrative only; the workflow writes the live provider response.

## Privacy

This repository and `today.json` are public. Do not store private information in owner fields unless you are comfortable making it public.

import os
import zoneinfo
from datetime import datetime, timezone
from typing import Optional, Union


def get_app_timezone() -> Union[zoneinfo.ZoneInfo, timezone]:
    """
    Returns the configured application timezone.
    First checks the APP_TIMEZONE environment variable (e.g. 'Asia/Jayapura' for WIT, 'Asia/Jakarta' for WIB, 'Asia/Makassar' for WITA).
    If not set or invalid, defaults to the local operating system timezone.
    """
    tz_env = os.getenv("APP_TIMEZONE", "").strip()
    if tz_env:
        try:
            return zoneinfo.ZoneInfo(tz_env)
        except Exception:
            pass
    # Fallback to local system timezone
    local_tz = datetime.now().astimezone().tzinfo
    return local_tz or timezone.utc


def get_timezone_abbr(tz: Optional[Union[zoneinfo.ZoneInfo, timezone]] = None) -> str:
    """
    Returns the user-friendly abbreviation for the Indonesian/local timezone (WIB, WITA, WIT, or standard code).
    """
    if tz is None:
        tz = get_app_timezone()
    now = datetime.now(tz)
    offset = now.utcoffset()
    total_hours = offset.total_seconds() / 3600 if offset else 0
    if total_hours == 7:
        return "WIB"
    elif total_hours == 8:
        return "WITA"
    elif total_hours == 9:
        return "WIT"
    return now.strftime("%Z") or (f"UTC+{int(total_hours)}" if total_hours >= 0 else f"UTC{int(total_hours)}")


def to_local_datetime(dt: Optional[Union[datetime, str]]) -> Optional[datetime]:
    """
    Converts a naive or UTC-aware datetime (as stored in DB) to application local datetime.
    """
    if dt is None:
        return None
    if isinstance(dt, str):
        try:
            dt = datetime.fromisoformat(dt)
        except Exception:
            return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(get_app_timezone())


def to_utc_datetime(dt: Optional[Union[datetime, str]]) -> Optional[datetime]:
    """
    Converts a local input datetime to a naive UTC datetime for standardized database storage.
    """
    if dt is None:
        return None
    if isinstance(dt, str):
        try:
            dt = datetime.fromisoformat(dt)
        except Exception:
            return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=get_app_timezone())
    return dt.astimezone(timezone.utc).replace(tzinfo=None)


def format_datetime(dt: Optional[Union[datetime, str]], fmt: str = "%d %b %Y, %H:%M", include_tz: bool = True) -> str:
    """
    Formats a datetime object to local time string with appropriate timezone abbreviation.
    Example: '19 Aug 2026, 13:00 WIT'
    """
    if not dt:
        return "-"
    local_dt = to_local_datetime(dt)
    if not local_dt:
        return "-"
    formatted = local_dt.strftime(fmt)
    if include_tz:
        formatted += f" {get_timezone_abbr()}"
    return formatted


def format_date(dt: Optional[Union[datetime, str]], fmt: str = "%d %b %Y") -> str:
    """
    Formats a datetime object to local date string.
    Example: '19 Aug 2026'
    """
    if not dt:
        return "-"
    local_dt = to_local_datetime(dt)
    if not local_dt:
        return "-"
    return local_dt.strftime(fmt)


def format_datetime_local_input(dt: Optional[Union[datetime, str]]) -> str:
    """
    Formats datetime for HTML5 <input type="datetime-local"> in local time.
    Format: 'YYYY-MM-DDTHH:MM'
    """
    if not dt:
        return ""
    local_dt = to_local_datetime(dt)
    if not local_dt:
        return ""
    return local_dt.strftime("%Y-%m-%dT%H:%M")


INDONESIAN_DAYS = {
    0: "Senin",
    1: "Selasa",
    2: "Rabu",
    3: "Kamis",
    4: "Jumat",
    5: "Sabtu",
    6: "Minggu"
}


def get_current_indonesian_day(now_local: Optional[datetime] = None) -> str:
    """
    Returns the current day of the week in Indonesian name (Senin, Selasa, dll) based on local timezone.
    """
    if now_local is None:
        now_local = datetime.now(get_app_timezone())
    return INDONESIAN_DAYS.get(now_local.weekday(), "")


def is_within_schedule(
    hari: Optional[str],
    jam_mulai: Optional[str],
    jam_selesai: Optional[str],
    now_local: Optional[datetime] = None
) -> bool:
    """
    Checks whether the current local time falls within the given course schedule.
    E.g. hari="Senin", jam_mulai="08:00", jam_selesai="10:00"
    """
    if not hari or not jam_mulai or not jam_selesai:
        return False

    if now_local is None:
        now_local = datetime.now(get_app_timezone())

    current_day = INDONESIAN_DAYS.get(now_local.weekday(), "").strip().lower()
    if hari.strip().lower() != current_day:
        return False

    current_time_str = now_local.strftime("%H:%M")
    start_time_str = jam_mulai.strip()
    end_time_str = jam_selesai.strip()

    if len(start_time_str) == 4 and start_time_str[1] == ':':
        start_time_str = '0' + start_time_str
    if len(end_time_str) == 4 and end_time_str[1] == ':':
        end_time_str = '0' + end_time_str

    return start_time_str <= current_time_str <= end_time_str


def get_remaining_schedule_minutes(
    jam_selesai: Optional[str],
    now_local: Optional[datetime] = None
) -> int:
    """
    Calculates remaining minutes until class ends (jam_selesai).
    Returns 0 if already passed or invalid.
    """
    if not jam_selesai:
        return 0
    if now_local is None:
        now_local = datetime.now(get_app_timezone())

    try:
        parts = jam_selesai.strip().split(":")
        h = int(parts[0])
        m = int(parts[1]) if len(parts) > 1 else 0
        end_dt = now_local.replace(hour=h, minute=m, second=0, microsecond=0)
        diff_seconds = (end_dt - now_local).total_seconds()
        return max(0, int(diff_seconds // 60))
    except Exception:
        return 0


def register_timezone_filters(templates):
    """
    Registers custom timezone formatting filters and globals to a Jinja2Templates instance.
    """
    templates.env.filters["format_datetime"] = format_datetime
    templates.env.filters["format_date"] = format_date
    templates.env.filters["format_datetime_local_input"] = format_datetime_local_input
    templates.env.filters["to_local_datetime"] = to_local_datetime

    templates.env.globals["format_datetime"] = format_datetime
    templates.env.globals["format_date"] = format_date
    templates.env.globals["format_datetime_local_input"] = format_datetime_local_input
    templates.env.globals["to_local_datetime"] = to_local_datetime
    templates.env.globals["get_timezone_abbr"] = get_timezone_abbr
    templates.env.globals["get_current_indonesian_day"] = get_current_indonesian_day
    templates.env.globals["is_within_schedule"] = is_within_schedule
    templates.env.globals["get_remaining_schedule_minutes"] = get_remaining_schedule_minutes
    templates.env.globals["INDONESIAN_DAYS"] = INDONESIAN_DAYS
    return templates


# DomoticzEx TUYA Plugin
#
# Author: Xenomes (xenomes@outlook.com)
#
"""
<plugin key="tinytuya" name="TinyTUYA" author="Xenomes" version="3.4.6" wikilink="" externallink="https://github.com/Xenomes/Domoticz-TinyTUYA-Plugin.git">
    <description>
        Support forum:
        <a href="https://www.domoticz.com/forum/viewtopic.php?f=65&amp;t=39441">
            https://www.domoticz.com/forum/viewtopic.php?f=65&amp;t=39441
        </a>
        <br/><br/>

        <h2>TinyTuya Plugin - Hybrid Local / Cloud Control version 3.4.6</h2><br/>

        This plugin uses the Tuya IoT Cloud Platform <b>only for initial device discovery, DPS mapping and configuration</b>.
        Once devices are configured, commands and status updates are handled locally using <b>TinyTuya</b> whenever possible.
        If a device is not reachable locally, the plugin automatically falls back to Tuya Cloud control.
        <br/><br/>

        Cloud setup instructions can be found here:<br/>
        https://github.com/jasonacox/tinytuya (step 3)<br/>
        or via PDF:<br/>
        https://github.com/jasonacox/tinytuya/files/8145832/Tuya.IoT.API.Setup.pdf
        <br/><br/>

        <h3>Features</h3>
        <ul style="list-style-type:square">
            <li>Automatic discovery of Tuya devices using the Tuya IoT Cloud</li>
            <li>Automatic DPS (data point) detection and mapping</li>
            <li>Local device control via TinyTuya (LAN)</li>
            <li>Automatic fallback to Tuya Cloud when local control is unavailable</li>
            <li>On/Off control, dimming, colour temperature and device-specific features</li>
            <li>Status updates from local devices when available</li>
        </ul>

        <h3>Devices</h3>
        <ul style="list-style-type:square">
            <li>Most Tuya-based WiFi devices are supported</li>
            <li>Support depends on available DPS provided by the device</li>
        </ul>

        <h3>Configuration</h3>
        <ul style="list-style-type:square">
            <li>
                Enter your <b>Region</b>, <b>Access ID / Client ID</b>,
                <b>Access Secret / Client Secret</b> and a <b>Search Device ID</b>
                from your Tuya IoT account.
            </li>
            <li>
                A Device ID can be found in the Tuya IoT platform:
                Cloud → Your Project → Devices → select a device.
                This Device ID is only used to discover all other devices.
            </li>
            <li>
                Complete the initial setup of your devices using the official Tuya app.
                The plugin will automatically import device settings, DPS mapping and local keys.
            </li>
            <li>
                Set the API polling interval carefully.
                Due to Tuya API rate limits, a <b>15-minute interval</b> is recommended for most accounts.
                Keep the <b>Data Timeout</b> option disabled.
            </li>
            <li>
                Refresh button: device IDs listed in "Refresh button for device IDs" (comma separated) get an extra push button that reads just that device from the cloud right away, without waiting for the polling interval - e.g. for a dzVents script triggered when the device is seen talking to the cloud.
            </li>
            <li>
                Ignore devices: device IDs listed in "Ignore device IDs" (comma separated) are dropped from the device list right after it is loaded, before any per-device cloud request. They cost no API calls, get no Domoticz units and are not polled, listened to or updated over Pulsar. Existing units of such a device are marked inactive (unused) but are not deleted; remove the ID from the list and restart the plugin to use the device again.
            </li>
            <li>
                After setup, the plugin minimizes cloud usage and prefers local LAN communication.
            </li>
            <li>
                Local connection: a device found on the LAN keeps one connection open with its local key.
                Values it pushes by itself arrive without waiting for a poll, and the plugin no longer sets
                up a socket per device per cycle. Domoticz must be in the same network segment as the devices.
            </li>
        </ul>

        If your Tuya Cloud development subscription has expired, you can extend it
        <a href="https://iot.tuya.com/cloud/products/apply-extension">HERE</a>.
    </description>
    <params>
        <param field="Mode1" label="Region" width="150px" required="true" default="EU">
            <options>
                <option label="EU" value="eu" default="true" />
                <option label="US" value="us"/>
                <option label="CN" value="cn"/>
                <option label="IND" value="in"/>
            </options>
        </param>
        <param field="Username" label="Access ID" width="300px" required="true" default="" />
        <param field="Password" label="Access Secret" width="300px" required="true" default="" password="true" />
        <param field="Mode2" label="Search DeviceID" width="300px" required="true" />
        <param field="Mode3" label="API Polling interval" width="150px" required="true" default="15 minutes">
            <options>
                <option label="1 minute" value="60" />
                <option label="5 minutes" value="300" />
                <option label="10 minutes" value="600" />
                <option label="15 minutes" value="900" />
                <option label="30 minutes" value="1800" default="true"/>
                <option label="1 hour" value="3600" />
                <option label="2 hour" value="7200" />
                <option label="3 hour" value="10800" />
                <option label="6 hour" value="21600" />
                <option label="12 hour" value="43200" />
            </options>
        </param>
        <param field="Mode4" label="Local IP rescan interval" width="200px" required="true" default="3600">
            <options>
                <option label="1 hour" value="3600"/>
                <option label="6 hours" value="21600"/>
                <option label="12 hours" value="43200"/>
                <option label="24 hours" value="86400" default="true"/>
                <option label="Static (no rescan)" value="0"/>
            </options>
        </param>
        <param field="Mode5" label="Refresh button for device IDs" width="300px" default="" />
        <param field="Address" label="Ignore device IDs (comma separated)" width="300px" default="" />
        <param field="Mode6" label="Debug" width="150px">
            <options>
                <option label="None" value="0"  default="true" />
                <option label="Python Only" value="2"/>
                <option label="Basic Debugging" value="62"/>
                <option label="Basic + Messages" value="126"/>
                <option label="Queue" value="128"/>
                <option label="Connections Only" value="16"/>
                <option label="Connections + Queue" value="144"/>
                <option label="All" value="-1"/>
            </options>
        </param>
    </params>
</plugin>
"""
import os
import sys
import ast
import json
import colorsys
import time
import re
import base64
import binascii
import traceback
import threading
import datetime
import calendar
import locale

# Runtime timing
last_update = 0
last_ip_scan = 0
TuyaError = None
# Last cloud call attempt per device (successful or failed) and last success.
# cloud_status_time keeps the last successful read for cache purposes;
# cloud_attempt_time rate-limits retries after failed calls (issue #241).
cloud_status_time = {}
cloud_attempt_time = {}
# Filled in onStart(); declared here so helpers can read them safely before
# the first start (e.g. in a unit test or after a failed onStart).
testdata = False
fulllocal = False

# Prevents overlapping heartbeat poll cycles from blocking onCommand
_handle_lock = threading.Lock()

# Parameters that must never appear verbatim in the debug log.
# Shown as '<set>' so a user debugging a missing credential can tell
# "empty" apart from "configured but hidden".
SENSITIVE_PARAMETERS = frozenset({'Username', 'Password'})

# Device IDs that exist in Domoticz for this hardware instance but are no
# longer reported by Tuya. Filled once during startup, then checked in
# every update path (cloud poll, LAN listener, Pulsar fast path, testdata)
# so an orphaned device is never read again after being marked inactive.
orphaned_devices = set()

# Device IDs that no longer have any unit in Domoticz (the user deleted them
# in Setup > Devices) while Tuya -- or a stale testdata dump -- still reports
# them. Reported once with a clear "device removed" line instead of a
# "Device read failed" error on every heartbeat.
removed_in_domoticz = set()

# Tuya device IDs the user asked the plugin to ignore completely, read once
# per start from the "Ignore device IDs" hardware field (Parameters['Address']).
# Ignored devices are dropped from the device list immediately after it is
# loaded, i.e. before the first per-device cloud request, so they never cost
# API calls and never get a Domoticz unit, a LAN listener or a processed
# Pulsar push.
ignored_devices = set()

# --- Tuya Pulsar (realtime push) support -----------------------------------
# Optional dependency: pip3 install tuya-connector-python --break-system-packages
# If it's not installed, the plugin silently falls back to poll-only behaviour
# (exactly as before) instead of crashing on startup.
import logging as _logging
try:
    from tuya_connector import TUYA_LOGGER, TuyaOpenPulsar, TuyaCloudPulsarTopic
    PULSAR_AVAILABLE = True
except ImportError:
    PULSAR_AVAILABLE = False
class _DomoticzPulsarLogHandler(_logging.Handler):
    """Forwards tuya-connector-python's own internal logging (connection
    established / closed / auth errors / reconnect attempts) into the
    plugin's normal Domoticz log, instead of it silently going nowhere.
    Without this, a failed Pulsar handshake (e.g. Message Service not
    enabled, or bad credentials) produces zero visible output."""

    def emit(self, record):
        try:
            msg = self.format(record)
        except Exception:
            msg = record.getMessage()
        if record.levelno >= _logging.ERROR:
            Error(event='error', message=f"Pulsar (lib): {msg}")
        else:
            Debug(event='debug', message=f"Pulsar (lib): {msg}")

def _configure_pulsar_logging():
    """Route the tuya-connector-python library's own log output into
    DomoticzEx, at DEBUG level whenever this hardware instance has Mode6
    debugging enabled -- so connection problems on the Tuya side actually
    become visible instead of being silently swallowed."""
    if not PULSAR_AVAILABLE:
        return
    handler = _DomoticzPulsarLogHandler()
    handler.setFormatter(_logging.Formatter("%(message)s"))
    # Remove the library's own default StreamHandler (writes to stdout,
    # which may or may not end up in the Domoticz log depending on how
    # Domoticz captures the embedded interpreter's output) and replace it
    # with ours so everything reliably lands in DomoticzEx.Debug/Error.
    for existing in list(TUYA_LOGGER.handlers):
        TUYA_LOGGER.removeHandler(existing)
    TUYA_LOGGER.addHandler(handler)
    debug_enabled = Parameters.get('Mode6', '0') != '0'
    TUYA_LOGGER.setLevel(_logging.DEBUG if debug_enabled else _logging.WARNING)

PULSAR_REGION_ENDPOINTS = {
    'eu': 'wss://mqe.tuyaeu.com:8285/',
    'us': 'wss://mqe.tuyaus.com:8285/',
    'cn': 'wss://mqe.tuyacn.com:8285/',
    'in': 'wss://mqe.tuyain.com:8285/',
}

# Per-process (= per hardware instance) Pulsar client handle. Because every
# Domoticz Hardware entry of this plugin type runs in its own Python
# process, this global is automatically isolated per instance -- no
# cross-instance state, no shared files, no naming collisions.
pulsar_client = None
def _device_name(dev_id):
    """Best-effort human-readable name for a Tuya dev_id, for log lines
    that otherwise only show the raw ID. Tries the Tuya-side device list
    first (works even before Domoticz has created the device), then the
    Domoticz device's own Name (covers orphaned devices Tuya no longer
    reports), then falls back to the bare ID."""
    for dev in globals().get('devs') or []:
        if dev.get('id') == dev_id:
            return dev.get('name', dev_id)
    try:
        return Devices[dev_id].Units[1].Name
    except Exception:
        return dev_id

# --- Cloud usage counters ---------------------------------------------------
# Counts how many requests this plugin sends to the Tuya cloud ("API calls") and
# how many Pulsar push messages it receives ("messages"), per calendar day, so
# day / week (Monday-Sunday) / month totals can be shown. The counters are kept
# in the Domoticz plugin configuration so they survive a restart. This is what
# THIS plugin uses; other programs on the same Tuya project are not included, so
# the Tuya console (Cloud > Usage) can show a higher number.
USAGE_KEY = 'cloud_usage'
USAGE_KEEP_DAYS = 100          # older days are dropped from the store
USAGE_SAVE_INTERVAL = 60       # seconds; changes are written at most this often
USAGE_LOG_INTERVAL = 3600      # seconds between the periodic INFO summary
# Maximums of the Tuya account (per month, and devices in total) and the share of
# a maximum from which an expected month total is reported as a warning
USAGE_LIMITS = {'api': 30000, 'msg': 140000}
USAGE_LABELS = {'api': 'API calls', 'msg': 'Pulsar messages'}
USAGE_MAX_DEVICES = 50
USAGE_WARN_FRACTION = 0.9
# Battery-related DP codes, shared by the cloud poll, the Pulsar fast
# paths and is_battery_device(). Keeping one list means they can never
# disagree about what counts as a battery device.
BATTERY_CODES = (
    'battery_state',
    'battery',
    'battery_percentage',
    'va_battery',
    'residual_electricity',
    'BatteryStatus',
)
# Fixed DeviceID/Units for the two "credits" indicator devices this plugin
# creates for itself. 'CloudCredits' can never collide with a real Tuya
# device id (those are long alphanumeric strings from Tuya)
USAGE_DEVICE_ID = 'CloudCredits'
USAGE_UNIT_API = 1
USAGE_UNIT_MSG = 2
USAGE_DEVICE_UPDATE_INTERVAL = 3600     # seconds between device updates (hourly)
_usage_last_device_update = 0
_usage_lock = threading.Lock()
_usage_days = {}               # 'YYYY-MM-DD' -> {'api': n, 'msg': n}
_usage_dirty = False
_usage_last_save = 0
_usage_last_log = 0
_usage_last_day = None
def _usage_count(kind, amount=1):
    """Add to today's counter ('api' or 'msg'). Cheap and thread-safe; the
    actual saving to the configuration is done from the heartbeat."""
    global _usage_dirty
    try:
        day = datetime.date.today().isoformat()
        with _usage_lock:
            bucket = _usage_days.setdefault(day, {'api': 0, 'msg': 0})
            bucket[kind] = bucket.get(kind, 0) + amount
            _usage_dirty = True
    except Exception:
        pass

def _usage_totals():
    """{'day': (api, msg), 'week': (api, msg), 'month': (api, msg)} for the
    current calendar day, ISO week (Mon-Sun) and calendar month."""
    today = datetime.date.today()
    week_start = today - datetime.timedelta(days=today.weekday())
    totals = {'day': [0, 0], 'week': [0, 0], 'month': [0, 0]}
    with _usage_lock:
        items = [(k, dict(v)) for k, v in _usage_days.items()]
    for key, bucket in items:
        try:
            d = datetime.date.fromisoformat(key)
        except ValueError:
            continue
        api, msg = bucket.get('api', 0), bucket.get('msg', 0)
        periods = []
        if d == today:
            periods.append('day')
        if week_start <= d <= today:
            periods.append('week')
        if d.year == today.year and d.month == today.month:
            periods.append('month')
        for period in periods:
            totals[period][0] += api
            totals[period][1] += msg
    return totals

def _usage_summary():
    t = _usage_totals()
    return (f"API calls: today {t['day'][0]}, this week {t['week'][0]}, this month {t['month'][0]} | "
            f"Pulsar messages: today {t['day'][1]}, this week {t['week'][1]}, this month {t['month'][1]}")

def _usage_load():
    """Restore the counters saved before the last stop/restart."""
    global _usage_last_day, _usage_last_log
    try:
        config = getConfigItem()
        stored = config.get(USAGE_KEY) if isinstance(config, dict) else None
        if isinstance(stored, dict):
            with _usage_lock:
                for day, bucket in stored.items():
                    if isinstance(bucket, dict):
                        mine = _usage_days.setdefault(day, {'api': 0, 'msg': 0})
                        mine['api'] += int(bucket.get('api', 0))
                        mine['msg'] += int(bucket.get('msg', 0))
        _usage_last_day = datetime.date.today().isoformat()
        _usage_last_log = time.time()
        Log(event='cloud-usage', message=f"Tuya cloud usage (restored after start) - {_usage_summary()}")
    except Exception as e:
        Error(event='cloud-usage', message=f"Cloud usage: could not restore counters: {e}")

def _usage_save(force=False):
    """Write the counters to the plugin configuration (throttled unless forced)."""
    global _usage_dirty, _usage_last_save
    try:
        if not _usage_dirty:
            return
        now = time.time()
        if not force and now - _usage_last_save < USAGE_SAVE_INTERVAL:
            return
        cutoff = (datetime.date.today() - datetime.timedelta(days=USAGE_KEEP_DAYS)).isoformat()
        with _usage_lock:
            for day in [d for d in _usage_days if d < cutoff]:
                del _usage_days[day]
            snapshot = {d: dict(b) for d, b in _usage_days.items()}
            _usage_dirty = False
        _usage_last_save = now
        setConfigItem(USAGE_KEY, snapshot)
    except Exception as e:
        Error(event='cloud-usage', message=f"Cloud usage: could not save counters: {e}")

_locale_lock = threading.Lock()

def _sys_date(d, kind='day'):
    """Date in the format of the system Domoticz runs on (the locale set in its
    environment, e.g. 28-09-2026 on a Dutch system): kind 'day' gives the
    locale's date format, kind 'month' gives month name and year. LC_TIME is
    only switched for the moment of formatting and then put back. Without a
    usable system locale (plain C/POSIX) the ISO format is used, as the C
    format is the ambiguous US one."""
    iso = d.isoformat() if kind == 'day' else d.strftime('%Y-%m')
    try:
        with _locale_lock:
            previous = locale.setlocale(locale.LC_TIME)
            try:
                current = locale.setlocale(locale.LC_TIME, '')
                if current in ('C', 'POSIX') or current.startswith('C.'):
                    return iso
                return d.strftime('%x' if kind == 'day' else '%B %Y')
            finally:
                locale.setlocale(locale.LC_TIME, previous)
    except Exception:
        return iso

def _log_status(text):
    """Log at Status level; a Domoticz without Status() gets a normal line."""
    (getattr(DomoticzEx, 'Status', None) or DomoticzEx.Log)(text)

# --- Structured logging -----------------------------------------------------
# Every log line the plugin produces goes through these three wrappers, so
# each message carries the same fixed fields in the same order:
#
#     [device=X unit=U name="Y" ip=Z event=E] <message>
#
#   device : Tuya device ID (= Domoticz DeviceID)
#   unit   : Domoticz unit number, when the message concerns one unit
#   name   : human-readable device name (auto-resolved from device ID)
#   ip     : LAN IP, when known (auto-resolved from the local-scan cache)
#   event  : short tag for what happened (startup, command, recovered, ...)
#
# This makes the Domoticz log greppable/parseable: filter on device=, ip=,
# event=... regardless of which part of the plugin produced the line.
#
# name and ip are filled in automatically from the device ID when the caller
# does not supply them, so call sites only need to pass what they really know.
# Values containing spaces, tabs or quotes are quoted, so a single log line
# never breaks the key=value pairing.

def _log_quote(value):
    """Quote a log value if it contains whitespace or quotes, so one log
    line can never break the key=value pairing."""
    text = str(value)
    if any(ch in text for ch in ' \t"'):
        return '"' + text.replace('"', '\\"') + '"'
    return text

def _log_resolve(device, name, ip):
    """Fill in name/ip from the device ID when the caller omitted them.
    Never raises: logging must not be able to break the caller."""
    if not device:
        return name, ip
    try:
        if not name:
            resolved = _device_name(device)
            # _device_name falls back to the raw ID when it knows nothing;
            # in that case omit the field instead of duplicating device=
            name = resolved if resolved and resolved != device else None
        if not ip:
            try:
                ip = (localtuya.get(device) or {}).get('ip') or None
            except NameError:
                ip = None
            if not ip:
                try:
                    ip = getConfigItem(device, 'ip') or None
                except Exception:
                    ip = None
    except Exception:
        pass
    return name, ip

def _log_fields(device=None, unit=None, name=None, ip=None, event=None):
    """Build the bracketed key=value prefix. Fields are always emitted in
    the same order, so every structured log line stays parseable."""
    fields = []
    if device:
        fields.append(f"device={_log_quote(device)}")
    if unit is not None:
        fields.append(f"unit={unit}")
    if name:
        fields.append(f"name={_log_quote(name)}")
    if ip:
        fields.append(f"ip={_log_quote(ip)}")
    if event:
        fields.append(f"event={_log_quote(event)}")
    return f"[{' '.join(fields)}] " if fields else ""

def Log(device=None, unit=None, name=None, ip=None, event=None, message=""):
    """Structured INFO log line."""
    name, ip = _log_resolve(device, name, ip)
    DomoticzEx.Log(_log_fields(device, unit, name, ip, event) + str(message))

def Debug(device=None, unit=None, name=None, ip=None, event=None, message=""):
    """Structured DEBUG log line."""
    name, ip = _log_resolve(device, name, ip)
    DomoticzEx.Debug(_log_fields(device, unit, name, ip, event) + str(message))

def Error(device=None, unit=None, name=None, ip=None, event=None, message=""):
    """Structured ERROR log line."""
    name, ip = _log_resolve(device, name, ip)
    DomoticzEx.Error(_log_fields(device, unit, name, ip, event) + str(message))

def _usage_forecast(kind):
    """Expected month total for 'api' or 'msg', from the days of this month
    that are complete (yesterday and earlier). Returns a dict with used (so far,
    through yesterday), avg (per day, None if there is no complete day of data
    yet), projected (expected month total, or None) and reached (date the
    maximum is expected to be reached, or None).

    The first day this plugin ever counted is normally a partial day, so it is
    left out of the average (but not out of 'used')."""
    limit = USAGE_LIMITS[kind]
    today = datetime.date.today()
    month_start = today.replace(day=1)
    days_in_month = calendar.monthrange(today.year, today.month)[1]
    with _usage_lock:
        items = [(k, dict(v)) for k, v in _usage_days.items()]
    per_day = {}
    recorded = []
    for key, bucket in items:
        try:
            d = datetime.date.fromisoformat(key)
        except ValueError:
            continue
        recorded.append(d)
        if month_start <= d < today:
            per_day[d] = bucket.get(kind, 0)
    used = sum(per_day.values())
    first_full = month_start
    if recorded and min(recorded) >= month_start:
        first_full = min(recorded) + datetime.timedelta(days=1)
    n_full = (today - first_full).days
    avg = projected = reached = None
    if n_full >= 1:
        total_full = sum(per_day.get(first_full + datetime.timedelta(days=i), 0) for i in range(n_full))
        avg = total_full / n_full
        remaining_days = days_in_month - (today.day - 1)      # today up to and including the last day
        projected = used + avg * remaining_days
        if projected > limit and avg > 0 and used < limit:
            reached = today + datetime.timedelta(days=int((limit - used) // avg))
    return {'limit': limit, 'used': used, 'avg': avg, 'projected': projected, 'reached': reached}

def _usage_forecast_lines():
    """[(text, is_warning), ...] for the API-call and message forecast."""
    lines = []
    for kind in ('api', 'msg'):
        f = _usage_forecast(kind)
        label, limit = USAGE_LABELS[kind], f['limit']
        head = f"Month estimate {label}: used {f['used']:,} through yesterday, maximum {limit:,}"
        if f['used'] >= limit:
            lines.append((f"{head} - MAXIMUM REACHED, no credits left for this month", True))
        elif f['projected'] is None:
            lines.append((f"{head} - no estimate yet, needs at least one complete day of data this month", False))
        else:
            pct = f['projected'] / limit * 100
            body = f"{head}, average {f['avg']:,.0f}/day, expected month total {f['projected']:,.0f} ({pct:.0f}% of maximum)"
            if f['projected'] > limit:
                when = f", maximum expected around {_sys_date(f['reached'])}" if f['reached'] else ''
                lines.append((f"{body} - SHORTAGE expected{when}", True))
            elif f['projected'] > limit * USAGE_WARN_FRACTION:
                lines.append((f"{body} - WARNING: more than {USAGE_WARN_FRACTION * 100:.0f}% of the maximum expected, "
                              f"risk of running short", True))
            else:
                lines.append((f"{body} - OK", False))
    return lines

def _usage_device_line():
    """(text, is_warning) for the number of devices against the account maximum."""
    try:
        count = len(devs) if isinstance(devs, list) else None
    except NameError:
        count = None
    if count is None:
        return ("Tuya devices: number not known yet (device list not loaded), "
                f"maximum {USAGE_MAX_DEVICES}", False)
    pct = count / USAGE_MAX_DEVICES * 100
    text = f"Tuya devices: {count} of maximum {USAGE_MAX_DEVICES} ({pct:.0f}%)"
    if count > USAGE_MAX_DEVICES:
        return (f"{text} - OVER THE MAXIMUM by {count - USAGE_MAX_DEVICES}", True)
    if count > USAGE_MAX_DEVICES * USAGE_WARN_FRACTION:
        return (f"{text} - WARNING: almost at the maximum, {USAGE_MAX_DEVICES - count} free", True)
    return (f"{text} - {USAGE_MAX_DEVICES - count} free", False)

def _usage_midnight_report(ended_day):
    """Everything logged when a day has ended: the final total of that day, the
    devices, and the estimate for the rest of the month (all Status level).
    A warning is repeated as an Error line, so it shows up red in the log."""
    with _usage_lock:
        bucket = dict(_usage_days.get(ended_day, {}))
    _log_status(f"Tuya cloud usage on {_sys_date(datetime.date.fromisoformat(ended_day))} (final) - API calls: {bucket.get('api', 0)}, "
                f"Pulsar messages: {bucket.get('msg', 0)}")
    warnings = []
    text, warn = _usage_device_line()
    _log_status(text)
    if warn:
        warnings.append(text)
    if datetime.date.today().day == 1:
        # A new month has just started: report how the month that ended closed,
        # there is no data yet to estimate the new one
        ended = datetime.date.fromisoformat(ended_day)
        month_prefix = ended_day[:7]
        with _usage_lock:
            month = {k: dict(v) for k, v in _usage_days.items() if k.startswith(month_prefix)}
        for kind in ('api', 'msg'):
            total = sum(b.get(kind, 0) for b in month.values())
            limit = USAGE_LIMITS[kind]
            text = (f"Month result {_sys_date(ended, 'month')} {USAGE_LABELS[kind]}: {total:,} of maximum {limit:,} "
                    f"({total / limit * 100:.0f}%)")
            if total > limit:
                text += " - MAXIMUM EXCEEDED"
                warnings.append(text)
            _log_status(text)
        _log_status(f"Month estimate {_sys_date(datetime.date.today(), 'month')}: new month, "
                    f"no estimate until one complete day of data is available")
    else:
        for text, warn in _usage_forecast_lines():
            _log_status(text)
            if warn:
                warnings.append(text)
    for text in warnings:
        Error(event='cloud-usage', message=f"WARNING Tuya cloud credits: {text}")

def _usage_create_devices():
    """Create the two 'credits' Custom Sensor devices for this hardware
    instance if they do not exist yet (e.g. after an upgrade, or if they were
    removed). They show how much of the monthly API-call and Pulsar-message
    budget has been used so far this month. Renaming them in the GUI is fine;
    the plugin only ever addresses them by DeviceID/Unit, never by name.

    Ranges/colours for the Utility-tab bar indicator (Dashboard Dynamic, "Bar
    Ranges") are NOT set here: that Domoticz feature is very recent and its
    internal storage format could not be confirmed, so setting it blind risks
    silently doing nothing or storing something wrong. Set it once by hand:
    Setup > Devices, edit the device, click the bar-chart icon, and enter the
    ranges below. It is saved with the device and survives restarts."""
    try:
        hw_name = Parameters.get('Name', 'Tuya')
        if createDevice(USAGE_DEVICE_ID, USAGE_UNIT_API):
            DomoticzEx.Unit(Name=f"{hw_name} API Credits", DeviceID=USAGE_DEVICE_ID,
                             Unit=USAGE_UNIT_API, Type=243, Subtype=31,
                             Options={'Custom': '1;Calls'}, Used=1).Create()
            Log(event='cloud-usage', message=f"Created device '{hw_name} API Credits' "
                            f"(DeviceID={USAGE_DEVICE_ID}, Unit={USAGE_UNIT_API})")
        if createDevice(USAGE_DEVICE_ID, USAGE_UNIT_MSG):
            DomoticzEx.Unit(Name=f"{hw_name} Message Credits", DeviceID=USAGE_DEVICE_ID,
                             Unit=USAGE_UNIT_MSG, Type=243, Subtype=31,
                             Options={'Custom': '1;Msg'}, Used=1).Create()
            Log(event='cloud-usage', message=f"Created device '{hw_name} Message Credits' "
                            f"(DeviceID={USAGE_DEVICE_ID}, Unit={USAGE_UNIT_MSG})")
    except Exception as e:
        Error(event='cloud-usage', message=f"Cloud usage: could not create credits devices: {e}")

def _usage_update_devices(force=False):
    """Push the running month-to-date totals (today included) to the two
    credits devices. Runs every USAGE_DEVICE_UPDATE_INTERVAL seconds so the
    devices' LastUpdate also shows the plugin is alive, hence AlwaysUpdate."""
    global _usage_last_device_update
    try:
        now = time.time()
        if not force and now - _usage_last_device_update < USAGE_DEVICE_UPDATE_INTERVAL:
            return
        _usage_last_device_update = now
        if not checkDevice(USAGE_DEVICE_ID, USAGE_UNIT_API):
            return
        totals = _usage_totals()
        month_api, month_msg = totals['month']
        UpdateDomoticz(USAGE_DEVICE_ID, USAGE_UNIT_API, month_api, 0, 0, AlwaysUpdate=1, source='credits')
        UpdateDomoticz(USAGE_DEVICE_ID, USAGE_UNIT_MSG, month_msg, 0, 0, AlwaysUpdate=1, source='credits')
    except Exception as e:
        Error(event='cloud-usage', message=f"Cloud usage: could not update credits devices: {e}")

def _usage_tick():
    """Called from onHeartbeat: save changes, report the final total of a day
    that just ended, and log the periodic summary."""
    global _usage_last_day, _usage_last_log
    try:
        today = datetime.date.today().isoformat()
        if _usage_last_day and _usage_last_day != today:
            _usage_midnight_report(_usage_last_day)
            Log(event='cloud-usage', message=f"Tuya cloud usage - {_usage_summary()}")
            _usage_last_log = time.time()
        _usage_last_day = today
        if time.time() - _usage_last_log >= USAGE_LOG_INTERVAL:
            _usage_last_log = time.time()
            Log(event='cloud-usage', message=f"Tuya cloud usage - {_usage_summary()}")
        _usage_update_devices()
        _usage_save()
    except Exception as e:
        Error(event='cloud-usage', message=f"Cloud usage: tick failed: {e}")

def _count_cloud_calls(cloud):
    """Make a tinytuya.Cloud object count its requests. Every HTTP request to
    Tuya (token, device list, status, commands, ...) goes through
    Cloud._tuyaplatform(), so that is what gets wrapped. If a tinytuya version
    has no such method, the public methods are counted instead (then one
    method call = one request, which can be lower than what Tuya counts)."""
    try:
        if getattr(cloud, '_usage_counted', False):
            return
        original = getattr(cloud, '_tuyaplatform', None)
        if callable(original):
            def counted(*args, **kwargs):
                _usage_count('api')
                return original(*args, **kwargs)
            cloud._tuyaplatform = counted
        else:
            Log(event='cloud-usage', message="Cloud usage: this tinytuya version has no _tuyaplatform(), counting public calls (approximate)")
            for name in ('cloudrequest', 'getdevices', 'getstatus', 'getproperties', 'getdps',
                         'getfunctions', 'sendcommand', 'getconnectstatus', 'getdevicelog'):
                method = getattr(cloud, name, None)
                if callable(method):
                    def make(m):
                        def counted(*args, **kwargs):
                            _usage_count('api')
                            return m(*args, **kwargs)
                        return counted
                    setattr(cloud, name, make(method))
        cloud._usage_counted = True
    except Exception as e:
        Error(event='cloud-usage', message=f"Cloud usage: could not enable call counting: {e}")

def _format_value(value, max_len=80):
    """Readable rendering of a DP value for log lines. Long values (e.g.
    base64 blobs from LED strips or cameras) are shortened."""
    if isinstance(value, bool):
        text = 'true' if value else 'false'
    elif isinstance(value, str):
        text = f"'{value}'"
    else:
        try:
            text = json.dumps(value, ensure_ascii=False)
        except Exception:
            text = str(value)
    if len(text) > max_len:
        text = f"{text[:max_len]}... ({len(text)} chars)"
    return text

def _dp_code(dev_id, dp_id):
    """Function code (e.g. 'switch_1') for a local DP id, or None if the
    plugin does not (yet) know that DP for this device."""
    try:
        code = dps_map[dev_id]['by_id'].get(int(dp_id))
        return None if not code or code == 'None' else code
    except Exception:
        return None

def _describe_local_dps(dev_id, dps):
    """'switch_1 (DP 1) = true, bright_value_v2 (DP 3) = 500' for a local
    {dp_id: value} dict. Unknown DPs are marked as unmapped."""
    parts = []
    for dp_id, value in dps.items():
        code = _dp_code(dev_id, dp_id)
        label = f"{code} (DP {dp_id})" if code else f"DP {dp_id} (not mapped)"
        parts.append(f"{label} = {_format_value(value)}")
    return ', '.join(parts) if parts else 'no data points'

# TinyTuya error codes that a device connection can return, with a plain
# explanation and a hint what to check
_LOCAL_ERRORS = {
    '901': ('network error, could not connect', 'check that the device is powered and reachable on the LAN'),
    '902': ('timeout, no answer from device', 'device may be offline, asleep or busy with another connection'),
    '904': ('unexpected payload, could not decode the answer', 'check the device key and protocol version'),
    '905': ('device unreachable (no route to host)', 'check that the IP address is still correct, rescan the LAN'),
    '914': ('answer could not be decrypted: wrong local key or protocol version',
            'the device was probably re-paired (new local key) or the protocol version is wrong; refresh the device data from the Tuya cloud and check the version with "python3 -m tinytuya scan"'),
}
# One error line per device and error code per hour; repeats go to Debug so a
# device with a permanent problem does not fill the log every heartbeat
_QUIET_ERROR_SOURCES = (
    'pushed by device',
    'heartbeat reply',
    'status reply, single query',
    'status reply to wake-up ping',
)
_LOCAL_ERROR_REPEAT = 3600
_local_error_logged = {}
_local_failures = {}
_local_last_wake = {}

def _log_local_error(dev_id, source, reply):
    """Clear ERROR line for a device that answered with an error instead of
    data. Returns True if the reply was an error reply (and so handled).

    Errors from sources listed in _QUIET_ERROR_SOURCES are logged at Debug
    level only: they are expected hiccups (device briefly asleep, sent a
    packet TinyTuya could not decode, or is simply off) that will resolve
    on the next reconnect. The failure is still registered for the
    "is not recovering" detection, so a device that keeps failing without
    a single successful reply in between will still be warned about.
    """
    if not isinstance(reply, dict) or not ('Err' in reply or 'Error' in reply):
        return False
    err = str(reply.get('Err', ''))
    text = reply.get('Error', '')
    ip = (localtuya.get(dev_id) or {}).get('ip', '?')
    meaning, hint = _LOCAL_ERRORS.get(err, (f"{text or 'unknown error'}", 'see the TinyTuya error codes'))
    msg = f"{meaning} (TinyTuya error {err or '?'}: {text}). Hint: {hint}"
    now = time.time()
    # Register this failure for the "is not recovering" detection. It
    # counts even when the individual log line is throttled or downgraded
    # to Debug below.
    _local_note_failure(dev_id, err, now)

    if source in _QUIET_ERROR_SOURCES:
        # Expected hiccup, not a problem: only visible with debug enabled.
        Debug(device=dev_id, name=_device_name(dev_id), ip=ip, event=source, message=msg)
        return True

    key = (dev_id, err)
    if now - _local_error_logged.get(key, 0) >= _LOCAL_ERROR_REPEAT:
        _local_error_logged[key] = now
        Error(device=dev_id, name=_device_name(dev_id), ip=ip, event=source,
              message=msg + f" (repeats are only logged in debug, next in {_LOCAL_ERROR_REPEAT // 3600} h)")
    else:
        Debug(device=dev_id, name=_device_name(dev_id), ip=ip, event=source, message=msg)
    return True
def _local_note_success(dev_id):
    """Register a successful exchange with a device. Clears the error
    history for it, restarts the settling period, and if there had been
    failures since the last success, logs one clear INFO line saying it
    recovered."""
    state = _local_failures.setdefault(
        dev_id,
        {'errors': [], 'last_success': 0.0, 'alerted_at': 0.0, 'started_at': 0.0},
    )
    errors = state.get('errors') or []
    if errors:
        first_err = errors[0][1] if errors[0][1] else '?'
        last_err = errors[-1][1] if errors[-1][1] else '?'
        Log(
            device=dev_id, name=_device_name(dev_id), event="recovered",
            message=f"after {len(errors)} failed attempt(s) "
                    f"(first error {first_err}, last error {last_err})"
        )
    state['errors'] = []
    state['last_success'] = time.time()
    state['started_at'] = time.time()

def _local_note_failure(dev_id, err_code, now):
    """Register a failed exchange. If enough errors have accumulated in
    LOCAL_ALERT_WINDOW without any successful reply in between, raise a
    clear, throttled warning once.

    A settling period after a (re)connect is honoured: a Tuya device can
    take half a minute before it accepts a new TCP connection, and a
    burst of errors in that window is not a problem.
    """
    state = _local_failures.setdefault(
        dev_id,
        {'errors': [], 'last_success': 0.0, 'alerted_at': 0.0, 'started_at': 0.0},
    )
    state['errors'].append((now, err_code))
    # keep only the errors that fall inside the window
    cutoff = now - LOCAL_ALERT_WINDOW
    state['errors'] = [(t, e) for t, e in state['errors'] if t >= cutoff]

    if len(state['errors']) < LOCAL_ALERT_MIN_ERRORS:
        return

    # Do not raise the warning during the settling period after a plugin
    # start or a reconnect.
    started = state.get('started_at') or 0.0
    if started and now - started < LOCAL_ALERT_GRACE:
        return

    # Did the device answer successfully at any point since the first
    # error in the current burst? If yes, the hik recovered by itself and
    # this is not a sustained failure.
    first_error_at = state['errors'][0][0]
    if state['last_success'] >= first_error_at:
        return

    # Throttle the warning so it does not fill the log
    if now - state['alerted_at'] < LOCAL_ALERT_REPEAT:
        return

    state['alerted_at'] = now
    ip = (localtuya.get(dev_id) or {}).get('ip', '?')
    first_err = state['errors'][0][1] or '?'
    last_err = state['errors'][-1][1] or '?'
    Error(
        device=dev_id, name=_device_name(dev_id), ip=ip, event="is not recovering",
        message=f"{len(state['errors'])} failed attempt(s) in the last "
                f"{LOCAL_ALERT_WINDOW // 60} minutes without a successful reply "
                f"(first error {first_err}, last error {last_err}). "
                f"Device may be offline, on a different IP, or blocked on the network."
    )

def _log_local_message(dev_id, source, reply):
    """INFO log entry for every message that arrives from a device over the
    LAN. `source` says what kind of message it is (status reply, push by the
    device itself, heartbeat reply, ...). Never raises: logging must not be
    able to break the connection."""
    state = _local_failures.setdefault(
        dev_id, {'errors': [], 'last_success': 0.0, 'alerted_at': 0.0, 'started_at': 0.0}
    )
    state['started_at'] = time.time()
    try:
        if _log_local_error(dev_id, source, reply):
            return
        # Any reply that is not an error counts as a successful exchange:
        # it clears the failure history for this device and may log a
        # "recovered" line if there had been errors since the last one.
        _local_note_success(dev_id)
        ip = (localtuya.get(dev_id) or {}).get('ip', '?')
        if isinstance(reply, dict) and isinstance(reply.get('dps'), dict):
            Log(device=dev_id, name=_device_name(dev_id), ip=ip, event=source,
                message=_describe_local_dps(dev_id, reply['dps']))
        else:
            Log(device=dev_id, name=_device_name(dev_id), ip=ip, event=source,
                message=f"no data points, raw message: {_format_value(reply, 200)}")
    except Exception as e:
        try:
            Error(device=dev_id, event="log error", message=f"could not log incoming message: {e}")
        except Exception:
            pass

def _log_pulsar_message(data):
    """INFO log entry for every message that arrives via Tuya Pulsar, in
    both supported shapes (legacy 'status' and IoT Core 'bizData'), before
    the plugin decides whether it does anything with it. Never raises."""
    try:
        if not isinstance(data, dict):
            Log(event="pulsar", message=f"message received (unexpected format): {_format_value(data, 200)}")
            return
        biz_code = data.get('bizCode')
        biz_data = data.get('bizData') if isinstance(data.get('bizData'), dict) else {}
        dev_id = biz_data.get('devId') or data.get('devId')

        if isinstance(biz_data.get('properties'), list):
            items = biz_data['properties']
            kind = f"property report, bizCode {biz_code}" if biz_code else 'property report'
        elif isinstance(data.get('status'), list):
            items = data['status']
            kind = 'status update'
        else:
            items = None
            kind = f"bizCode {biz_code}" if biz_code else 'message'

        if items is not None:
            text = ', '.join(
                f"{i.get('code')} = {_format_value(i.get('value'))}"
                for i in items if isinstance(i, dict)
            ) or 'no data points'
        else:
            # online/offline, events, and anything else without data points
            rest = {k: v for k, v in (biz_data or data).items() if k not in ('devId', 'bizCode')}
            text = _format_value(rest, 200) if rest else 'no further details'

        try:
            ip = (localtuya.get(dev_id) or {}).get('ip', '') if dev_id else ''
        except Exception:
            ip = ''
        note = f" -- will be ignored, device is reachable locally at {ip}" if ip else ''
        Log(device=dev_id, name=_device_name(dev_id) if dev_id else None, ip=ip or None, event=kind,
            message=text + note)
    except Exception as e:
        try:
            Error(event="pulsar", message=f"could not log incoming message: {e}")
        except Exception:
            pass

def _merge_pulsar_into_result(dev_id, status_list):
    """Write the DP values from a Pulsar push into result[dev_id], so the
    next cloud-fallback read (which returns held values when rate-limited)
    does not overwrite the fresh value with a stale one."""
    held = result.get(dev_id)
    if not isinstance(held, list):
        held = []
    by_code = {item.get('code'): item for item in held if isinstance(item, dict)}
    for item in status_list:
        code = item.get('code')
        if code is None:
            continue
        if code in by_code:
            by_code[code]['value'] = item.get('value')
        else:
            held.append({'code': code, 'value': item.get('value')})
    result[dev_id] = held

# --- Camera motion event tracking ------------------------------------------
# A Tuya security camera has no boolean "motion detected" DP. Instead it
# reports movement through the Raw DP 'movement_detect_pic', which is
# empty until something happens and then contains a unique base64 blob
# (timestamp + snapshot path). So "the value changed" IS the motion event.
#
# To prevent double triggers when both Pulsar and the regular cloud poll
# observe the same change, the last seen value is stored in the plugin
# config under '{dev_id}:motion' / 'last_pic'. The first observer wins;
# the second sees the same value and does nothing.
#
# Unit 21 is pulsed to On and reset to Off after
# CAMERA_MOTION_RESET_SECONDS. A per-device generation counter cancels
# a pending reset when a newer motion arrives, so the unit stays On for
# the full window after the most recent motion (same behaviour as a real
# PIR sensor).
_camera_motion_gen = {}
CAMERA_MOTION_RESET_SECONDS = 15
CAMERA_MOTION_UNIT = 21

def _camera_motion_check(dev_id, current_value, source):
    """Called from the Pulsar fast path and from the regular poll loop
    whenever the camera reports its movement_detect_pic DP. Triggers a
    Domoticz motion event only when the value actually changed since the
    last time it was seen."""
    if current_value is None or current_value == '':
        # Nothing to report (no motion recorded, or the DP was cleared)
        return
    try:
        stored = getConfigItem(f"{dev_id}:motion", 'last_pic') or ''
        if str(current_value) == str(stored):
            # Already seen and handled (probably by the other channel)
            return
        setConfigItem(f"{dev_id}:motion", {'last_pic': current_value})
    except Exception as e:
        Debug(device=dev_id, name=_device_name(dev_id), event="motion",
              message=f"could not access motion tracking config: {e}")
        return
    _camera_trigger_motion(dev_id, source=source)

def _camera_trigger_motion(dev_id, unit=CAMERA_MOTION_UNIT, source='poll'):
    """Pulse the motion sensor to 'On' and schedule an automatic reset to
    'Off' after CAMERA_MOTION_RESET_SECONDS. A generation counter
    guarantees that a newer motion cancels the reset scheduled by an
    earlier one, so the sensor stays 'On' for the full window after the
    most recent motion."""
    if not checkDevice(dev_id, unit):
        return
    gen = _camera_motion_gen.get(dev_id, 0) + 1
    _camera_motion_gen[dev_id] = gen
    UpdateDomoticz(dev_id, unit, True, 1, 0, source=source)
    Debug(device=dev_id, name=_device_name(dev_id), unit=unit, event="motion",
          message=f"motion detected via {source}, "
                  f"unit will reset in {CAMERA_MOTION_RESET_SECONDS}s")

    def _reset():
        time.sleep(CAMERA_MOTION_RESET_SECONDS)
        if _camera_motion_gen.get(dev_id, 0) != gen:
            # A newer motion arrived in the meantime, skip this reset
            return
        try:
            UpdateDomoticz(dev_id, unit, False, 0, 0, source='motion-reset')
        except Exception:
            pass

    threading.Thread(target=_reset, daemon=True).start()

def _decode_closed_opened_kit(value):
    """Return True when a TF1 strike is locked, False when released, None when unknown.

    `closed_opened_kit` is a Raw DP carrying three bytes. The last byte is
    2 for closed/locked and 1 for released/unlocked (issue #240). AQAC is
    therefore locked and AQAB is unlocked.
    """
    if not isinstance(value, str) or not value:
        return None
    try:
        raw = base64.b64decode(value, validate=True)
    except (binascii.Error, ValueError):
        return None
    if len(raw) == 3 and raw[-1] in (1, 2):
        return raw[-1] == 2
    return None

def _pulsar_on_message(msg):
    """Called from the Pulsar network thread the instant Tuya reports a
    device status change (the same channel the Tuya app uses). We don't
    trust the raw payload values directly -- we just use it as a trigger
    and re-run the plugin's own, already-correct local/cloud status
    resolution for that single device, via onHandleThread's target_dev_id
    filter. This means zero duplicated DP-mapping logic and zero risk of
    the realtime path disagreeing with the regular poll path.

    NOTE on message shape: tuya-connector-python's TuyaOpenPulsar already
    base64-decodes and AES-decrypts the raw websocket frame before calling
    this listener, so `msg` here is already the final plaintext JSON
    string -- there is no outer {"payload": {"data": ...}} envelope left
    to unwrap at this point (an earlier version of this code incorrectly
    assumed there was, which would have raised on every real message).

    Two message shapes are supported, since which one you get depends on
    which BizCode(s) you enabled under Message Service -> Messaging Rules:
      - legacy style:   {"devId": "...", "status": [{"code":..,"value":..}]}
      - IoT Core style:  {"bizCode": "devicePropertyMessage",
                          "bizData": {"devId": "...",
                                      "properties": [{"code":..,"value":..}]}}
    """
    _usage_count('msg')
    try:
        data = json.loads(msg)
    except Exception as e:
        Log(event='pulsar', message=f"Pulsar message received but could not be parsed ({e}): {_format_value(msg, 200)}")
        return

    # A device the user asked us to ignore must not even produce a log line
    # per push, so check that before the general incoming-message log.
    try:
        early_dev_id = (data.get('bizData') or {}).get('devId') if 'bizData' in data else data.get('devId')
    except Exception:
        early_dev_id = None
    if early_dev_id and str(early_dev_id).lower() in ignored_devices:
        Debug(event='pulsar',
              message=f"Pulsar: ignoring push for ignored device {_device_name(early_dev_id)} ({early_dev_id})")
        return

    # Log every incoming Pulsar message at INFO level, before anything else
    # decides to ignore or process it
    _log_pulsar_message(data)

    try:
        if 'bizData' in data:
            # IoT Core style message (e.g. bizCode 'devicePropertyMessage'
            # or 'deviceEventMessage')
            biz_data = data.get('bizData', {})
            dev_id = biz_data.get('devId')
            status_list = [
                {'code': p.get('code'), 'value': p.get('value')}
                for p in biz_data.get('properties', [])
            ]
            Debug(event='pulsar', message=f"Pulsar: bizCode={data.get('bizCode')} devId={dev_id} ({_device_name(dev_id)}) properties={status_list}")
        else:
            # Legacy style message
            dev_id = data.get('devId')
            status_list = data.get('status', [])
    except Exception as e:
        Debug(event='pulsar', message=f"Pulsar: could not interpret message contents ({e}): {data}")
        return

    if not dev_id:
        return

    if dev_id in orphaned_devices:
        Debug(event='pulsar',
              message=f"Pulsar: ignoring push for orphaned device {_device_name(dev_id)} ({dev_id})")
        return

    # Keep result[] in sync with the pushed values, so a subsequent
    # CloudFallback() (which returns held values when rate-limited) does
    # not overwrite the fresh value with a stale one.
    _merge_pulsar_into_result(dev_id, status_list)

    Debug(event='pulsar', message=f"Pulsar: push event received for device {_device_name(dev_id)} ({dev_id})")

    # --- Fast path: doorcontact sensors -------------------------------
    # For simple boolean sensors (category 'mcs' -> dev_type 'doorcontact',
    # always Domoticz Unit 1, DP code 'doorcontact_state') we trust the
    # pushed value directly and update Domoticz immediately, in-process,
    # with zero extra network round-trip. This is safe specifically for
    # this device type because the mapping (DP code -> Unit, boolean
    # True=open/False=closed) is fixed and simple -- unlike switches,
    # lights, covers etc. which have per-device DP layouts that only the
    # full onHandleThread logic can resolve correctly, so those still go
    # through the slower, verified fallback path below.
    try:
        category = properties.get(dev_id, {}).get('category')
        product_name = properties.get(dev_id, {}).get('product_name')
        product_id = properties.get(dev_id, {}).get('product_id', '')
        dev_type = DeviceType(category, product_id, product_name) if category else None
    except Exception:
        dev_type = None

    if dev_type == 'doorcontact':
        for item in status_list:
            if item.get('code') == 'doorcontact_state':
                is_open = bool(item.get('value'))
                UpdateDomoticz(dev_id, 1, bool(is_open), int(is_open), 0, source='pulsar')
                Debug(event='pulsar', message=f"Pulsar: fast path applied for {_device_name(dev_id)} ({dev_id}) (doorcontact) -> {'open' if is_open else 'closed'}")
                return

    # --- Fast path: Security Camera (category 'cdsxj') ------------------
    # Only the motion event is handled directly. All other camera DPs go
    # through the verified slow path (targeted cloud poll) so they always
    # agree with the next regular poll.
    if dev_type == 'camera':
        for item in status_list:
            if item.get('code') == 'movement_detect_pic':
                _camera_motion_check(dev_id, item.get('value'), source='pulsar')
                return

    # PIR / motion sensors: several categories (e.g. 'pir', but also 'tdq'
    # -> dev_type 'switch/sensor') share this same broad dev_type bucket,
    # matching the exact set the regular poll logic uses -- so instead of
    # gating on a single dev_type, we gate on the specific DP codes ('pir' /
    # 'pir_state') that this plugin always maps to Domoticz Unit 48, with
    # "value != 'none'" meaning motion detected. Any other DP code on a
    # device in this bucket (temperature, CO2, etc.) simply won't match
    # here and falls through to the verified fallback path below.
    # Note: 'smartir' devices (infrared controllers) are excluded here as
    # they are not supported for realtime updates.
    if dev_type in ('sensor', 'switch/sensor'):
        temperature = None
        humidity = None
        handled = False

        for item in status_list:
            code = item.get('code')
            value = item.get('value')

            # Motion: value != 'none' means detected
            if code in ('pir', 'pir_state'):
                motion_detected = str(value) != 'none'
                UpdateDomoticz(dev_id, 48, bool(motion_detected), int(motion_detected), 0, source='pulsar')
                Debug(event='pulsar', message=f"Pulsar: fast path applied for {_device_name(dev_id)} ({dev_id}) (motion) -> {'detected' if motion_detected else 'clear'}")
                return

            # Temperature: tenths of a degree, same scaling as the cloud poll
            if code in ('va_temperature', 'temp_current', 'local_temp', 'Tin'):
                try:
                    temperature = float(value) / 10.0
                except (TypeError, ValueError):
                    temperature = None
                handled = True
                continue

            # Humidity: convert the pushed value to a whole percent using this device's scale
            if code in ('va_humidity', 'humidity_value', 'humidity', 'local_hum', 'Hin'):
                try:
                    status = properties.get(dev_id, {}).get('status') or []
                    spec = next((dp for dp in status if dp.get('code') == code), {})
                    scale = int(json.loads(spec.get('values') or '{}').get('scale', 0))
                    percent = float(value) / (10.0 ** scale)
                    humidity = round(percent) if 0 <= percent <= 100 else None
                except (TypeError, ValueError, OverflowError, ZeroDivisionError, AttributeError):
                    humidity = None
                handled = True
                continue

            # Battery: same mapping the cloud poll uses
            if code in BATTERY_CODES:
                battery_level = None
                if code == 'battery_state':
                    battery_level = {'high': 100, 'middle': 50, 'low': 5}.get(value)
                elif code == 'battery':
                    try:
                        battery_level = int(value) * 10
                    except (TypeError, ValueError):
                        battery_level = None
                elif code in ('va_battery', 'battery_percentage', 'residual_electricity', 'BatteryStatus'):
                    try:
                        battery_level = int(value)
                    except (TypeError, ValueError):
                        battery_level = None

                if battery_level is not None and 0 <= battery_level <= 100:
                    for unit in Devices[dev_id].Units:
                        if Devices[dev_id].Units[unit].BatteryLevel != battery_level:
                            Devices[dev_id].Units[unit].BatteryLevel = battery_level
                            Devices[dev_id].Units[unit].Update()
                    Debug(event='pulsar', message=f"Pulsar: updated battery for {_device_name(dev_id)} ({dev_id}) -> {battery_level}%")
                handled = True
                continue

        # Write temperature and/or humidity to the units the startup block made.
        # The pushed DPs were merged into result[dev_id] at the top of this
        # function (see _merge_pulsar_into_result), so the next CloudFallback()
        # returns these fresh values instead of a stale held value -- no
        # AlwaysUpdate=1 is needed for the fast path any more.
        if temperature is not None and checkDevice(dev_id, 1):
            Debug(event='pulsar', message=f"Pulsar: fast path BEFORE for {_device_name(dev_id)} ({dev_id}) unit 1: mem={Devices[dev_id].Units[1].sValue!r}, new={temperature!r}, TimedOut={Devices[dev_id].TimedOut}")
            UpdateDomoticz(dev_id, 1, temperature, 0, 0, source='pulsar')
            Debug(event='pulsar', message=f"Pulsar: fast path applied for {_device_name(dev_id)} ({dev_id}) (temperature) -> {temperature}")

        if humidity is not None and checkDevice(dev_id, 2):
            UpdateDomoticz(dev_id, 2, 0, humidity, 0, source='pulsar')
            Debug(event='pulsar', message=f"Pulsar: fast path applied for {_device_name(dev_id)} ({dev_id}) (humidity) -> {humidity}")

        if temperature is not None and humidity is not None and checkDevice(dev_id, 3):
            UpdateDomoticz(dev_id, 3, f"{temperature};{humidity};0", 0, 0, source='pulsar')
            Debug(event='pulsar', message=f"Pulsar: fast path applied for {_device_name(dev_id)} ({dev_id}) (temp+hum) -> {temperature};{humidity}")

        # Any sensor/switch-sensor push we got here carried at least one DP
        # this plugin knows how to write (temperature, humidity or battery):
        # the units are updated, so do NOT fall through to the targeted cloud
        # update below. That update runs CloudFallback(), which returns the
        # held value whenever the synctime timer has not yet elapsed, and
        # that stale value would overwrite the fresh one we just wrote --
        # which is exactly the "value reverts a few seconds later" the users
        # reported. Battery sensors in particular are almost never within
        # their cloud-poll window when a push arrives, so the fallback would
        # practically always republish the old value.
        return

    # --- Fast path: Doorbell (category 'sp') ----------------------------
    # Doorbell devices have several boolean switches that we can update
    # immediately without full poll. We handle each known DP code separately.
    if dev_type == 'doorbell':
        # Map DP codes to Domoticz units (based on createDevice logic in onHandleThread)
        doorbell_unit_map = {
            'doorbell_active': 1,      # Doorbell button pressed (switch)
            'floodlight_switch': 11,   # Floodlight switch (unit 11)
            'motion_switch': 3,        # Motion switch
            'basic_indicator': 4,      # Indicator LED
            'decibel_switch': 5,       # Decibel switch
            'basic_private': 6,        # Privacy mode
            'motion_tracking': 7,      # Motion tracking
            'motion_area_switch': 8,   # Motion area switch
            'siren_switch': 9,         # Siren switch
            'nightvision_mode': 10,    # Night vision mode (selector)
        }

        for item in status_list:
            code = item.get('code')
            value = item.get('value')

            # Handle boolean switches
            if code in doorbell_unit_map:
                unit = doorbell_unit_map[code]

                # For selector (nightvision_mode), handle differently
                if code == 'nightvision_mode':
                    # We need to map the value to a level
                    try:
                        # Get the mode list from StatusProperties
                        status_props = properties.get(dev_id, {}).get('status', [])
                        for prop in status_props:
                            if prop.get('code') == 'nightvision_mode':
                                the_values = json.loads(prop.get('values', '{}'))
                                mode_list = []
                                if prop.get('type') == 'Bitmap':
                                    mode_list.extend(the_values.get('label', []))
                                else:
                                    mode_list.extend(the_values.get('range', []))
                                # Find the index of the value
                                try:
                                    level = mode_list.index(str(value)) * 10
                                    UpdateDomoticz(dev_id, unit, level, 1, 0, source='pulsar')
                                    Debug(event='pulsar', message=f"Pulsar: fast path applied for {_device_name(dev_id)} ({dev_id}) (doorbell nightvision) -> {value}")
                                except ValueError:
                                    Debug(event='pulsar', message=f"Pulsar: unknown nightvision mode value '{value}' for {_device_name(dev_id)}")
                                break
                    except Exception as e:
                        Debug(event='pulsar', message=f"Pulsar: error processing nightvision_mode for {_device_name(dev_id)}: {e}")
                else:
                    # Boolean switch
                    is_on = bool(value)
                    UpdateDomoticz(dev_id, unit, bool(is_on), int(is_on), 0, source='pulsar')
                    Debug(event='pulsar', message=f"Pulsar: fast path applied for {_device_name(dev_id)} ({dev_id}) (doorbell {code}) -> {is_on}")

                # Don't return immediately - process all doorbell DPs in this message

    # --- Fast path: Video Doorbell (additional DP codes) ----------------
    # Some video doorbells may have additional DP codes not covered above
    if dev_type == 'doorbell':
        # Additional DP codes for video doorbells
        video_doorbell_map = {
            'doorbell_calling': 1,      # Doorbell ring (some models use this)
            'bell_ring': 1,             # Bell ring (alternative name)
            'doorbell_ring': 1,         # Doorbell ring (alternative name)
            'floodlight': 11,           # Floodlight (alternative name)
            'light_switch': 11,         # Light switch (alternative name)
            'motion_switch': 3,         # Already covered, but keep for completeness
            'pir_sensor': 3,            # PIR sensor (alternative name)
        }

        for item in status_list:
            code = item.get('code')
            value = item.get('value')

            # Handle additional video doorbell DP codes
            if code in video_doorbell_map and code not in doorbell_unit_map:
                unit = video_doorbell_map[code]
                is_on = bool(value)
                UpdateDomoticz(dev_id, unit, bool(is_on), int(is_on), 0, source='pulsar')
                Debug(event='pulsar', message=f"Pulsar: fast path applied for {_device_name(dev_id)} ({dev_id}) (video doorbell {code}) -> {is_on}")

    # --- Fast path: Smoke detector (category 'qt' / 'ywbj') --------------
    # Smoke detectors typically have a simple boolean status (alarm/normal)
    # and often a battery level. We handle the main status DP codes directly.
    if dev_type == 'smokedetector':
        # Map DP codes to Domoticz units
        smoke_unit_map = {
            'smoke_sensor_status': 1,   # Smoke status (Unit 1 is the main switch)
            'smoke_state': 1,           # Alternative smoke state
            'alarm_state': 1,           # Alternative alarm state
            'PIR': 1,                   # PIR detection (some smoke detectors have this)
            'battery_state': 0,         # Battery state (handled separately)
            'battery': 0,               # Battery level (handled separately)
            'battery_percentage': 0,    # Battery percentage (handled separately)
        }

        for item in status_list:
            code = item.get('code')
            value = item.get('value')

            # Handle smoke status codes
            if code in ('smoke_sensor_status', 'smoke_state', 'alarm_state'):
                # Check if value indicates alarm
                is_alarm = False
                if isinstance(value, str):
                    is_alarm = value.lower() == 'alarm'
                elif isinstance(value, (int, float)):
                    is_alarm = bool(value)

                # Update Unit 1 (switch) with alarm status
                UpdateDomoticz(dev_id, 1, bool(is_alarm), int(is_alarm), 0, source='pulsar')
                Debug(event='pulsar', message=f"Pulsar: fast path applied for {_device_name(dev_id)} ({dev_id}) (smoke detector {code}) -> {'alarm' if is_alarm else 'normal'}")

                # Also update Unit 2 (alarm status text) if it exists
                if checkDevice(dev_id, 2):
                    status_text = 'Alarm' if is_alarm else 'Normal'
                    UpdateDomoticz(dev_id, 2, status_text, int(is_alarm), 0, source='pulsar')
                    Debug(event='pulsar', message=f"Pulsar: updated Unit 2 for {_device_name(dev_id)} ({dev_id}) -> {status_text}")

            # Handle PIR detection (some smoke detectors have PIR)
            elif code == 'PIR':
                is_detected = bool(value) if isinstance(value, (int, float)) else str(value) != '0'
                UpdateDomoticz(dev_id, 1, bool(is_detected), int(is_detected), 0, source='pulsar')
                Debug(event='pulsar', message=f"Pulsar: fast path applied for {_device_name(dev_id)} ({dev_id}) (smoke detector PIR) -> {'detected' if is_detected else 'clear'}")

            # Handle battery status - update battery level for all units
            elif code in BATTERY_CODES:
                try:
                    battery_level = None
                    if code == 'battery_state':
                        if value == 'high':
                            battery_level = 100
                        elif value == 'middle':
                            battery_level = 50
                        elif value == 'low':
                            battery_level = 5
                    elif code == 'battery':
                        battery_level = int(value) * 10 if value is not None else None
                    elif code == 'va_battery':
                        battery_level = int(value) if value is not None else None
                    elif code == 'battery_percentage':
                        battery_level = int(value) if value is not None else None
                    elif code == 'residual_electricity':
                        battery_level = int(value) if value is not None else None

                    if battery_level is not None and 0 <= battery_level <= 100:
                        # Update battery level for all units of this device
                        for unit in Devices[dev_id].Units:
                            if Devices[dev_id].Units[unit].BatteryLevel != battery_level:
                                Devices[dev_id].Units[unit].BatteryLevel = battery_level
                                Devices[dev_id].Units[unit].Update()
                        Debug(event='pulsar', message=f"Pulsar: updated battery for {_device_name(dev_id)} ({dev_id}) -> {battery_level}%")
                except Exception as e:
                    Debug(event='pulsar', message=f"Pulsar: error updating battery for {_device_name(dev_id)}: {e}")

    # --- Fast path: Water leak sensor (category 'sj') --------------------
    # Water leak sensors have a simple boolean status (leak/normal)
    if dev_type == 'waterleak':

        for item in status_list:
            code = item.get('code')
            value = item.get('value')

            if code in ('watersensor_state', 'leak_state', 'water_leak', 'alarm_state'):
                is_leak = False
                if isinstance(value, str):
                    is_leak = value.lower() == 'leak' or value.lower() == 'alarm'
                elif isinstance(value, (int, float)):
                    is_leak = bool(value)

                # Update Unit 1 (switch) with leak status
                UpdateDomoticz(dev_id, 1, bool(is_leak), int(is_leak), 0, source='pulsar')
                Debug(event='pulsar', message=f"Pulsar: fast path applied for {_device_name(dev_id)} ({dev_id}) (water leak {code}) -> {'leak' if is_leak else 'normal'}")

            # Handle battery status
            elif code in BATTERY_CODES:
                try:
                    battery_level = None
                    if code == 'battery_state':
                        if value == 'high':
                            battery_level = 100
                        elif value == 'middle':
                            battery_level = 50
                        elif value == 'low':
                            battery_level = 5
                    elif code == 'battery':
                        battery_level = int(value) * 10 if value is not None else None
                    elif code == 'va_battery':
                        battery_level = int(value) if value is not None else None
                    elif code == 'battery_percentage':
                        battery_level = int(value) if value is not None else None
                    elif code == 'residual_electricity':
                        battery_level = int(value) if value is not None else None

                    if battery_level is not None and 0 <= battery_level <= 100:
                        for unit in Devices[dev_id].Units:
                            if Devices[dev_id].Units[unit].BatteryLevel != battery_level:
                                Devices[dev_id].Units[unit].BatteryLevel = battery_level
                                Devices[dev_id].Units[unit].Update()
                        Debug(event='pulsar', message=f"Pulsar: updated battery for {_device_name(dev_id)} ({dev_id}) -> {battery_level}%")
                except Exception as e:
                    Debug(event='pulsar', message=f"Pulsar: error updating battery for {_device_name(dev_id)}: {e}")

    # --- Fast path: Smart Lock (category 'ms' / 'jtmspro') --------------
    # Smart locks have lock/unlock state, alarm status, and battery level
    if dev_type == 'smartlock':

        for item in status_list:
            code = item.get('code')
            value = item.get('value')

            # Lock motor state (Unit 1)
            if code in ('lock_motor_state', 'rtc_lock', 'switch', 'closed_opened', 'closed_opened_kit'):
                if code in ('closed_opened', 'closed_opened_kit') and isinstance(value, str):
                    # Only closed_opened_kit has a documented three-byte frame. Treat
                    # other string payloads as opaque instead of guessing a state.
                    is_locked = _decode_closed_opened_kit(value) if code == 'closed_opened_kit' else None
                    if is_locked is None:
                        Debug(event='pulsar', message=f"Pulsar: ignored unrecognised smartlock state payload for {_device_name(dev_id)} ({dev_id}) ({code}) value={value!r}")
                        continue
                else:
                    is_locked = bool(value) if isinstance(value, (int, float, bool)) else str(value) not in ('0', 'false', 'False', 'open', 'unlocked')
                # Unit 1: nValue=0 means locked (closed), nValue=1 means unlocked (open)
                UpdateDomoticz(dev_id, 1, bool(not is_locked), int(not is_locked), 0, source='pulsar')
                Debug(event='pulsar', message=f"Pulsar: fast path applied for {_device_name(dev_id)} ({dev_id}) (smartlock {code}) -> {'locked' if is_locked else 'unlocked'}")

            # Alarm lock status (Unit 2 - selector)
            elif code in ('alarm_lock', 'lock_alarm_kit'):
                try:
                    if code == 'lock_alarm_kit':
                        level = 10 if str(value) not in ('', '0', 'False', 'false', 'None') else 0
                        UpdateDomoticz(dev_id, 2, level, 1, 0, source='pulsar')
                        Debug(event='pulsar', message=f"Pulsar: fast path applied for {_device_name(dev_id)} ({dev_id}) (smartlock {code}) -> {value}")
                    else:
                        status_props = properties.get(dev_id, {}).get('status', [])
                        matched = False
                        for prop in status_props:
                            if prop.get('code') == 'alarm_lock':
                                the_values = json.loads(prop.get('values', '{}'))
                                mode_list = []
                                if prop.get('type') == 'Bitmap':
                                    mode_list.extend(the_values.get('label', []))
                                else:
                                    mode_list.extend(the_values.get('range', []))
                                try:
                                    level = mode_list.index(str(value)) * 10
                                    UpdateDomoticz(dev_id, 2, level, 1, 0, source='pulsar')
                                    Debug(event='pulsar', message=f"Pulsar: fast path applied for {_device_name(dev_id)} ({dev_id}) (smartlock alarm_lock) -> {value}")
                                except ValueError:
                                    Debug(event='pulsar', message=f"Pulsar: unknown alarm_lock value '{value}' for {_device_name(dev_id)}")
                                matched = True
                                break
                        if not matched:
                            UpdateDomoticz(dev_id, 2, 10 if str(value) not in ('', '0', 'False', 'false', 'None') else 0, 1, 0, source='pulsar')
                except Exception as e:
                    Debug(event='pulsar', message=f"Pulsar: error processing {code} for {_device_name(dev_id)}: {e}")

            # Unlock methods (Units 3-11 - switches) - maintain compatibility with existing units
            elif code in ('unlock_ble', 'unlock_card', 'unlock_card_kit', 'unlock_fingerprint', 'unlock_fingerprint_kit', 'unlock_password', 'unlock_password_kit', 'unlock_app', 'unlock_phone_remote_kit', 'unlock_key', 'unlock_face', 'unlock_hand', 'unlock_temporary', 'unlock_temporary_kit'):
                unit_map = {
                    'unlock_ble': 3,
                    'unlock_card': 4, 'unlock_card_kit': 4,
                    'unlock_fingerprint': 5, 'unlock_fingerprint_kit': 5,
                    'unlock_password': 6, 'unlock_password_kit': 6,
                    'unlock_app': 7, 'unlock_phone_remote_kit': 7,
                    'unlock_key': 8,
                    'unlock_face': 9,
                    'unlock_hand': 10,
                    'unlock_temporary': 11, 'unlock_temporary_kit': 11,
                }
                unit = unit_map[code]
                is_unlocked = str(value) not in ('', '0', 'False', 'false', 'None')
                UpdateDomoticz(dev_id, unit, bool(is_unlocked), int(is_unlocked), 0, source='pulsar')
                Debug(event='pulsar', message=f"Pulsar: fast path applied for {_device_name(dev_id)} ({dev_id}) (smartlock {code}) -> {is_unlocked}")

            # Handle battery status
            elif code in BATTERY_CODES:
                try:
                    battery_level = None
                    if code == 'battery_state':
                        if value == 'high':
                            battery_level = 100
                        elif value == 'middle':
                            battery_level = 50
                        elif value == 'low':
                            battery_level = 5
                    elif code == 'battery':
                        battery_level = int(value) * 10 if value is not None else None
                    elif code == 'va_battery':
                        battery_level = int(value) if value is not None else None
                    elif code == 'battery_percentage':
                        battery_level = int(value) if value is not None else None
                    elif code == 'residual_electricity':
                        battery_level = int(value) if value is not None else None

                    if battery_level is not None and 0 <= battery_level <= 100:
                        for unit in Devices[dev_id].Units:
                            if Devices[dev_id].Units[unit].BatteryLevel != battery_level:
                                Devices[dev_id].Units[unit].BatteryLevel = battery_level
                                Devices[dev_id].Units[unit].Update()
                        Debug(event='pulsar', message=f"Pulsar: updated battery for {_device_name(dev_id)} ({dev_id}) -> {battery_level}%")
                except Exception as e:
                    Debug(event='pulsar', message=f"Pulsar: error updating battery for {_device_name(dev_id)}: {e}")

    # --- Fast path: Human Presence Sensor (category 'hps') --------------
    # Human presence sensors have presence state, sensitivity, and battery level
    if dev_type == 'human_presence':

        for item in status_list:
            code = item.get('code')
            value = item.get('value')

            # Presence state (Unit 1 - switch)
            if code == 'presence_state':
                is_present = bool(value) if isinstance(value, (int, float)) else str(value) != '0'
                UpdateDomoticz(dev_id, 1, bool(is_present), int(is_present), 0, source='pulsar')
                Debug(event='pulsar', message=f"Pulsar: fast path applied for {_device_name(dev_id)} ({dev_id}) (human_presence presence_state) -> {'present' if is_present else 'absent'}")

            # Sensitivity (Unit 2 - selector)
            elif code == 'sensitivity':
                try:
                    status_props = properties.get(dev_id, {}).get('status', [])
                    for prop in status_props:
                        if prop.get('code') == 'sensitivity':
                            the_values = json.loads(prop.get('values', '{}'))
                            mode_list = []
                            if prop.get('type') == 'Bitmap':
                                mode_list.extend(the_values.get('label', []))
                            else:
                                mode_list.extend(the_values.get('range', []))
                            # Find the index of the value
                            try:
                                level = mode_list.index(str(value)) * 10
                                UpdateDomoticz(dev_id, 2, level, 1, 0, source='pulsar')
                                Debug(event='pulsar', message=f"Pulsar: fast path applied for {_device_name(dev_id)} ({dev_id}) (human_presence sensitivity) -> {level}")
                            except ValueError:
                                Debug(event='pulsar', message=f"Pulsar: unknown sensitivity value '{value}' for {_device_name(dev_id)}")
                            break
                except Exception as e:
                    Debug(event='pulsar', message=f"Pulsar: error processing sensitivity for {_device_name(dev_id)}: {e}")

            # Near detection (Unit 3 - scale)
            elif code == 'near_detection':
                try:
                    # Scale the value to 0-100 range for Domoticz
                    scaled_value = int(value) if isinstance(value, (int, float)) else 0
                    if scaled_value > 100:
                        scaled_value = 100
                    UpdateDomoticz(dev_id, 3, str(scaled_value), 0, 0, source='pulsar')
                    Debug(event='pulsar', message=f"Pulsar: fast path applied for {_device_name(dev_id)} ({dev_id}) (human_presence near_detection) -> {scaled_value}")
                except Exception as e:
                    Debug(event='pulsar', message=f"Pulsar: error processing near_detection for {_device_name(dev_id)}: {e}")

            # Far detection (Unit 4 - scale)
            elif code == 'far_detection':
                try:
                    # Scale the value to 0-100 range for Domoticz
                    scaled_value = int(value) if isinstance(value, (int, float)) else 0
                    if scaled_value > 100:
                        scaled_value = 100
                    UpdateDomoticz(dev_id, 4, str(scaled_value), 0, 0, source='pulsar')
                    Debug(event='pulsar', message=f"Pulsar: fast path applied for {_device_name(dev_id)} ({dev_id}) (human_presence far_detection) -> {scaled_value}")
                except Exception as e:
                    Debug(event='pulsar', message=f"Pulsar: error processing far_detection for {_device_name(dev_id)}: {e}")

            # Checking result (Unit 5 - selector)
            elif code == 'checking_result':
                try:
                    status_props = properties.get(dev_id, {}).get('status', [])
                    for prop in status_props:
                        if prop.get('code') == 'checking_result':
                            the_values = json.loads(prop.get('values', '{}'))
                            mode_list = []
                            if prop.get('type') == 'Bitmap':
                                mode_list.extend(the_values.get('label', []))
                            else:
                                mode_list.extend(the_values.get('range', []))
                            # Find the index of the value
                            try:
                                level = mode_list.index(str(value)) * 10
                                UpdateDomoticz(dev_id, 5, level, 1, 0, source='pulsar')
                                result_text = mode_list[int(level/10)] if int(level/10) < len(mode_list) else str(value)
                                Debug(event='pulsar', message=f"Pulsar: fast path applied for {_device_name(dev_id)} ({dev_id}) (human_presence checking_result) -> {result_text}")
                            except ValueError:
                                Debug(event='pulsar', message=f"Pulsar: unknown checking_result value '{value}' for {_device_name(dev_id)}")
                            break
                except Exception as e:
                    Debug(event='pulsar', message=f"Pulsar: error processing checking_result for {_device_name(dev_id)}: {e}")

            # Target distance closest (Unit 6 - scale)
            elif code == 'target_dis_closest':
                try:
                    # Scale the value to 0-100 range for Domoticz
                    scaled_value = int(value) if isinstance(value, (int, float)) else 0
                    if scaled_value > 100:
                        scaled_value = 100
                    UpdateDomoticz(dev_id, 6, str(scaled_value), 0, 0, source='pulsar')
                    Debug(event='pulsar', message=f"Pulsar: fast path applied for {_device_name(dev_id)} ({dev_id}) (human_presence target_dis_closest) -> {scaled_value}")
                except Exception as e:
                    Debug(event='pulsar', message=f"Pulsar: error processing target_dis_closest for {_device_name(dev_id)}: {e}")

            # Presence state selector (Unit 7 - selector)
            elif code == 'presence_state_selector':
                try:
                    status_props = properties.get(dev_id, {}).get('status', [])
                    for prop in status_props:
                        if prop.get('code') == 'presence_state_selector':
                            the_values = json.loads(prop.get('values', '{}'))
                            mode_list = []
                            if prop.get('type') == 'Bitmap':
                                mode_list.extend(the_values.get('label', []))
                            else:
                                mode_list.extend(the_values.get('range', []))
                            # Find the index of the value
                            try:
                                level = mode_list.index(str(value)) * 10
                                UpdateDomoticz(dev_id, 7, level, 1, 0, source='pulsar')
                                Debug(event='pulsar', message=f"Pulsar: fast path applied for {_device_name(dev_id)} ({dev_id}) (human_presence presence_state_selector) -> {value}")
                            except ValueError:
                                Debug(event='pulsar', message=f"Pulsar: unknown presence_state value '{value}' for {_device_name(dev_id)}")
                            break
                except Exception as e:
                    Debug(event='pulsar', message=f"Pulsar: error processing presence_state selector for {_device_name(dev_id)}: {e}")

            # Handle battery status
            elif code in BATTERY_CODES:
                try:
                    battery_level = None
                    if code == 'battery_state':
                        if value == 'high':
                            battery_level = 100
                        elif value == 'middle':
                            battery_level = 50
                        elif value == 'low':
                            battery_level = 5
                    elif code == 'battery':
                        battery_level = int(value) * 10 if value is not None else None
                    elif code == 'va_battery':
                        battery_level = int(value) if value is not None else None
                    elif code == 'battery_percentage':
                        battery_level = int(value) if value is not None else None
                    elif code == 'residual_electricity':
                        battery_level = int(value) if value is not None else None

                    if battery_level is not None and 0 <= battery_level <= 100:
                        for unit in Devices[dev_id].Units:
                            if Devices[dev_id].Units[unit].BatteryLevel != battery_level:
                                Devices[dev_id].Units[unit].BatteryLevel = battery_level
                                Devices[dev_id].Units[unit].Update()
                        Debug(event='pulsar', message=f"Pulsar: updated battery for {_device_name(dev_id)} ({dev_id}) -> {battery_level}%")
                except Exception as e:
                    Debug(event='pulsar', message=f"Pulsar: error updating battery for {_device_name(dev_id)}: {e}")

    # -------------------------------------------------------------------

    def _run_targeted_update():
        # If a LAN listener is already connected for this device, the
        # listener will deliver the same data on its own cycle. Running
        # a targeted cloud update would only duplicate work.
        listener = local_listeners.get(dev_id)
        if listener is not None and listener.connected and LocalCovered(dev_id, _device_name(dev_id)) == []:
            Debug(event='pulsar', message=f"Pulsar: skipping targeted update ..., LAN listener covers all DPs")
            return

        if not _handle_lock.acquire(timeout=10):
            Debug(event='pulsar', message=f"Pulsar: poll busy, dropping event for {_device_name(dev_id)} ({dev_id}) (next heartbeat will catch up)")
            return
        try:
            onHandleThread(False, False, target_dev_id=dev_id)
        except Exception as e:
            Error(event='pulsar', message=f"Pulsar: error handling push event for {_device_name(dev_id)} ({dev_id}): {e}")
        finally:
            _handle_lock.release()

    threading.Thread(target=_run_targeted_update, daemon=True).start()

def start_pulsar_listener():
    """Start the realtime push listener for this hardware instance, using
    the same Access ID / Access Secret / Region already configured for
    this plugin instance (Username / Password / Mode1). No extra setup
    or config file needed beyond what the plugin already requires."""
    global pulsar_client

    if not PULSAR_AVAILABLE:
        Log(event='pulsar', message="Pulsar realtime updates disabled: 'tuya-connector-python' package not installed. "
            "Install with: pip3 install tuya-connector-python --break-system-packages. "
            "Falling back to poll-only mode.")
        return

    region = Parameters.get('Mode1', 'eu')
    endpoint = PULSAR_REGION_ENDPOINTS.get(region)
    if not endpoint:
        Error(event='pulsar', message=f"Pulsar: unknown region '{region}', realtime updates disabled")
        return

    _configure_pulsar_logging()
    Log(event='pulsar', message=f"Pulsar realtime listener starting (region={region})...")

    try:
        pulsar_client = TuyaOpenPulsar(
            Parameters['Username'],
            Parameters['Password'],
            endpoint,
            TuyaCloudPulsarTopic.PROD,
        )
        pulsar_client.add_message_listener(_pulsar_on_message)
        pulsar_client.start()
        Log(event='pulsar', message=f"Pulsar realtime listener started (region={region})")
        _log_realtime_capable_devices()
    except Exception as e:
        Error(event='pulsar', message=f"Pulsar: failed to start realtime listener: {e}")
        pulsar_client = None

def _log_realtime_capable_devices():
    """Log a clear startup overview of the realtime (Pulsar) situation for
    every device type covered by the fast path (door contacts, motion sensors,
    and doorbells), distinguishing every case that matters instead of leaving it
    to be discovered via Debug logging:

      1. OK        - Tuya reports it as a covered device type AND Domoticz
                      has the device -> realtime updates will apply
                      correctly.
      2. MISMATCH  - Tuya reports it as a covered device type but Domoticz
                      has NOT (yet) created a device for it -- e.g. right
                      after startup, before the first regular poll has run.
      3. MISMATCH  - a device exists in Domoticz for this hardware instance,
                      but Tuya no longer reports that device ID at all --
                      typically means the physical sensor was re-paired /
                      factory reset and got a new ID; the Domoticz device
                      is now orphaned and stops receiving updates.
    """
    try:
        tuya_ids = set()
        realtime_devices = {}  # dev_id -> (name, unit, label)
        dev_list = devs or []
        if not dev_list:
            # Startup starts the device fetch in a background thread; Pulsar can be
            # ready before devs/properties are populated. Reporting then would mark
            # every Domoticz device as orphaned, which is a false positive.
            Debug(event="pulsar", message="Realtime overview skipped: device list not loaded yet")
            return
        for dev in dev_list:
            dev_id = dev.get('id')
            tuya_ids.add(dev_id)
            category = properties.get(dev_id, {}).get('category')
            dev_product_name = dev.get('product_name', 'Unknown')
            dev_type = DeviceType(category, None, dev_product_name) if category else None
            status_props = properties.get(dev_id, {}).get('status', [])

            if dev_type == 'doorcontact':
                realtime_devices[dev_id] = (dev.get('name', 'Unknown'), 1, 'door contact')
            elif dev_type in ('sensor', 'switch/sensor') and (searchCode('pir', status_props) or searchCode('pir_state', status_props)):
                realtime_devices[dev_id] = (dev.get('name', 'Unknown'), 48, 'motion sensor')
            elif dev_type == 'smartir':
                # Infrared devices are not supported for realtime updates
                pass
            elif dev_type == 'doorbell':
                # Doorbell devices have multiple units that can be updated
                realtime_devices[dev_id] = (dev.get('name', 'Unknown'), 1, 'doorbell (multiple units)')
            elif dev_type == 'camera':
                # Only the motion event (Unit 21) is handled by the fast path
                if searchCode('movement_detect_pic', status_props):
                    realtime_devices[dev_id] = (dev.get('name', 'Unknown'), 21, 'camera motion')
        active = []
        missing_in_domoticz = []
        for dev_id, (name, unit, label) in realtime_devices.items():
            if dev_id in orphaned_devices:
                continue
            entry = f"{name} ({dev_id}) [{label}]"
            if checkDevice(dev_id, unit):
                active.append(entry)
            else:
                missing_in_domoticz.append(entry)

        # Orphaned: a device exists in Domoticz for this hardware instance,
        # but its ID no longer appears anywhere in Tuya's current device
        # list at all (any device type, not just the ones covered by the
        # fast path -- an ID that vanished from Tuya's side is abnormal
        # regardless of type). Devices already marked inactive are skipped.
        orphaned = []
        try:
            for existing_id in Devices:
                if existing_id == USAGE_DEVICE_ID:
                    continue      # plugin's own credits device, never reported by Tuya
                if existing_id in orphaned_devices:
                    continue
                if str(existing_id).lower() in ignored_devices:
                    continue      # user asked us to leave this device alone
                if existing_id not in tuya_ids:
                    try:
                        existing_name = Devices[existing_id].Units[1].Name
                    except Exception:
                        existing_name = existing_id
                    orphaned.append(f"{existing_name} ({existing_id})")
        except Exception as e:
            Debug(event="pulsar", message=f"could not enumerate existing Domoticz devices for orphan check: {e}")

        if active:
            Log(event="pulsar", message=f"Realtime updates active for {len(active)} device(s):")
            for entry in active:
                Log(event="pulsar", message=f"  - OK: {entry}")

        if missing_in_domoticz:
            Log(event="pulsar", message=f"MISMATCH: {len(missing_in_domoticz)} device(s) known to Tuya, but not yet created in Domoticz (will appear after the next regular poll):")
            for entry in missing_in_domoticz:
                Log(event="pulsar", message=f"  - {entry}")

        if orphaned:
            Log(event="pulsar", message=f"MISMATCH: {len(orphaned)} orphaned device(s) found in Domoticz (present here, but Tuya no longer reports this ID -- likely after re-pairing/resetting the physical device; the old device no longer receives updates and can be removed manually):")
            for entry in orphaned:
                Log(event="pulsar", message=f"  - {entry}")

        if not realtime_devices and not orphaned:
            Log(event="pulsar", message="No door contacts, motion sensors, or doorbells found for this instance -- realtime Pulsar updates are not applicable right now.")
    except Exception as e:
        Debug(event="pulsar", message=f"could not build realtime-devices overview: {e}")

def stop_pulsar_listener():
    """Cleanly tear down the Pulsar connection for this hardware instance.
    Important for multi-instance setups: without this, disabling/reloading
    one instance could leave an orphaned background thread and websocket
    connection running."""
    global pulsar_client
    if pulsar_client is not None:
        Log(event='pulsar', message="Pulsar realtime listener stopping...")
        try:
            pulsar_client.stop()
            Log(event='pulsar', message="Pulsar realtime listener stopped")
        except AttributeError as e:
            # Handle case where internal Pulsar state is already corrupted
            Error(event='pulsar', message=f"Pulsar: internal state error while stopping listener: {e}")
        except Exception as e:
            Error(event='pulsar', message=f"Pulsar: error while stopping listener: {e}")
        finally:
            # Clear the reference even if stop() failed to prevent further errors
            pulsar_client = None
# -----------------------------------------------------------------------

try:
    import DomoticzEx
except ImportError:
    import fakeDomoticz as DomoticzEx
try:
    import tinytuya
except ImportError as e:
    # DomoticzEx may not be available yet here, so keep this safe.
    raise ImportError(
        "TinyTUYA plugin: 'tinytuya' module not found. "
        "Install it with: pip3 install tinytuya"
    ) from e

# --- Local connection (LAN) -------------------------------------------------
# A device that answers on the LAN keeps one connection open with its local key. The values it reports -
# both the replies to a status query and the pushes it sends by itself when something changes - are
# collected by that connection and read on the next cycle, so no socket is set up per device per cycle
# and a change on the device shows up in Domoticz without waiting for a poll.
# LOCAL_BEAT: heartbeat that keeps the connection open - devices drop it ~30 s after the last packet from
# the client (their own pushes do not count) and a beat can come up to LOCAL_TIMEOUT late, so 20 s leaves
# a margin. LOCAL_REFRESH: how often the full status is read again over the same connection.
# LOCAL_RETRY: pause before reconnecting after a connection is lost.
LOCAL_BEAT = 20
LOCAL_TIMEOUT = 5
LOCAL_REFRESH = 300
LOCAL_RETRY = 60
LOCAL_WAKE_BEFORE_CONNECT = True
LOCAL_WAKE_MIN_INTERVAL = 30
LOCAL_ALERT_WINDOW = 300
LOCAL_ALERT_MIN_ERRORS = 3
LOCAL_ALERT_REPEAT = 3600
LOCAL_ALERT_GRACE = 300
local_listeners = {}
local_state = {}
local_used = {}
local_skipped = {}
reading_dev = None

def _wake_device(dev_id):
    """Send a quick UDP broadcast that Tuya devices answer to, to pull a
    sleeping WiFi module back online before the first TCP connect. This
    is the same mechanism the IP scan uses; a device that is answering
    normally is not affected because the broadcast is just a packet on
    the network. Throttled per device by LOCAL_WAKE_MIN_INTERVAL."""
    if not LOCAL_WAKE_BEFORE_CONNECT:
        return
    now = time.time()
    if now - _local_last_wake.get(dev_id, 0) < LOCAL_WAKE_MIN_INTERVAL:
        return
    _local_last_wake[dev_id] = now
    try:
        # tinytuya's broadcast scanner sends the standard UDP discovery
        # packet and listens briefly. The response itself is not needed:
        # receiving the packet is what wakes the device up.
        tinytuya.deviceScan(verbose=False, maxretry=1, byID=True)
    except Exception as e:
        Debug(device=dev_id, name=_device_name(dev_id), event="wake-up", message=f"broadcast failed: {e}")

class LocalListener(threading.Thread):
    # Keeps one LAN connection to a device and collects the DPs it reports. Runs outside the plugin
    # thread and touches neither the Domoticz API nor the cloud client: onHandleThread only reads
    # values() from it.
    def __init__(self, dev_id, key):
        threading.Thread.__init__(self, name='TinyTuyaLocal-' + dev_id, daemon=True)
        self.dev_id = dev_id
        self.key = key
        self.dps = {}
        self.connected = False
        self.error = None
        self.stopping = threading.Event()

    def values(self):
        # A copy, so the plugin thread never reads the dict while the connection is writing to it
        return dict(self.dps)

    def run(self):
        while not self.stopping.is_set():
            endpoint = localtuya.get(self.dev_id) or {}
            if endpoint.get('ip'):
                self.listen(endpoint)
            self.stopping.wait(LOCAL_RETRY)

    def listen(self, endpoint):
        device = None
        self.dps = {}
        if self.error or not self.connected:
            _wake_device(self.dev_id)
        try:
            device = tinytuya.Device(self.dev_id, endpoint['ip'], self.key,
                                     version=float(endpoint.get('version') or 3.3),
                                     persist=True, connection_timeout=3,
                                     connection_retry_limit=1, connection_retry_delay=1)
            device.set_socketTimeout(LOCAL_TIMEOUT)
            reply = device.status()
            source = 'status reply on connect'
            next_status = time.time() + LOCAL_REFRESH
            next_beat = time.time() + LOCAL_BEAT
            while not self.stopping.is_set():
                if isinstance(reply, dict) and 'Err' in reply:
                    err = str(reply.get('Err', ''))
                    # A device can push a message TinyTuya does not understand
                    # without the connection actually being broken. Do not tear
                    # the socket down for that: log it and keep listening. Only
                    # the first connect and the periodic status reads need a
                    # working decoder -- a bad push in between is noise.
                    transient = (err == '904' and source == 'pushed by device')
                    self.error = None if transient else str(reply.get('Error'))
                    _log_local_message(self.dev_id, source, reply)
                    if not transient:
                        return
                elif isinstance(reply, dict) and isinstance(reply.get('dps'), dict):
                    self.dps.update({str(dp): value for dp, value in reply['dps'].items()})
                    self.connected, self.error = True, None
                    _log_local_message(self.dev_id, source, reply)
                elif isinstance(reply, dict) and reply:
                    # A message without data points (e.g. heartbeat answer): still log it
                    _log_local_message(self.dev_id, source, reply)
                now = time.time()
                if now >= next_status:
                    next_status = now + LOCAL_REFRESH
                    reply = device.status()
                    source = 'periodic status reply'
                elif now >= next_beat:
                    next_beat = now + LOCAL_BEAT
                    reply = device.heartbeat(nowait=True)
                    source = 'heartbeat reply'
                else:
                    reply = device.receive()
                    source = 'pushed by device'
        except Exception as e:
            self.error = str(e)
        finally:
            self.connected = False
            if device is not None:
                device.close()

def start_local_listeners():
    # One listener per device the IP scan found and whose local key is known. A device that only answers
    # later is picked up after the next scan, and a listener follows its device to a new IP by itself.
    #
    # Tuya protocol v3.1 devices only accept a single TCP connection: a persistent listener would hold
    # the only available slot, so the short-lived socket that SendCommandTuya() opens for each command
    # would be accepted at the TCP layer but have its payload silently dropped by the device. No error
    # is raised, the device simply does not act. Hence v3.1 devices are polled through the same
    # short-lived socket used for commands, and no persistent listener is started for them.
    for dev in (devs or []):
        dev_id = dev.get('id')
        if not dev_id or not dev.get('key') or not (localtuya.get(dev_id) or {}).get('ip'):
            continue
        try:
            version = float((localtuya.get(dev_id) or {}).get('version') or 3.3)
        except (TypeError, ValueError):
            version = 3.3
        if version == 3.1:
            if local_state.get(dev_id) is not False:
                local_state[dev_id] = False
                Log(device=dev_id, name=dev.get('name', dev_id), event="skip listener",
                    message="v3.1: single-connection protocol")
            continue
        # IR controllers do not speak the normal Tuya LAN protocol for status.
        # Opening a persistent connection to them only produces 905/904 errors.
        try:
            category = properties.get(dev_id, {}).get('category', '')
            product_name = properties.get(dev_id, {}).get('product_name', '')
            if DeviceType(category, None, product_name) in ('smartir', 'infrared', 'infrared_ac'):
                if local_state.get(dev_id) is not False:
                    local_state[dev_id] = False
                    Log(device=dev_id, name=dev.get('name', dev_id), event="skip listener",
                        message="IR controller: no local status")
                continue
        except Exception:
            pass
        if dev_id not in local_listeners:
            local_listeners[dev_id] = LocalListener(dev_id, dev['key'])
            local_listeners[dev_id].start()
        listener = local_listeners[dev_id]
        if listener.connected != local_state.get(dev_id):
            local_state[dev_id] = listener.connected
            if listener.connected:
                Log(device=dev_id, name=dev.get('name', dev_id), ip=(localtuya.get(dev_id) or {}).get('ip'),
                    event="connection established", message="")
            else:
                Log(device=dev_id, name=dev.get('name', dev_id), ip=(localtuya.get(dev_id) or {}).get('ip'),
                    event="connection lost", message=listener.error or "unknown error")

def stop_local_listeners():
    # Domoticz cannot unload the plugin while these threads are still running
    for listener in local_listeners.values():
        listener.stopping.set()
    for listener in list(local_listeners.values()):
        if listener.is_alive():
            listener.join(30)
    local_listeners.clear()
    local_state.clear()
    _local_failures.clear()
    _local_last_wake.clear()

def MergeLocalDps(dev_id, dps, ResultValue):
    # Lay the DPs a device reported over the LAN on top of the status the plugin holds for it, in the
    # same shape the cloud returns, and keep it as the device's current result
    if dev_id not in dps_map:
        return ResultValue
    if isinstance(ResultValue, str):
        try:
            ResultValue = json.loads(ResultValue)
        except json.JSONDecodeError:
            ResultValue = []
    if not isinstance(ResultValue, list):
        ResultValue = []
    for dp_id, value in dps.items():
        code = dps_map[dev_id]['by_id'].get(int(dp_id))
        if not code:
            if dp_id not in dps_map[dev_id]['by_id']:
                dps_map[dev_id]['by_id'][int(dp_id)] = 'None'
                dps_map[dev_id]['by_code']['None'] = int(dp_id)
            continue
        for item in ResultValue:
            if isinstance(item, dict) and item.get('code') == code:
                item['value'] = value
                break
        else:
            ResultValue.append({'code': code, 'value': value})
    result[dev_id] = ResultValue
    return list(ResultValue)

def LocalCovered(dev_id, dev_name):
    # Which values the cloud poll would still have to bring for this device. An empty list means the open
    # local connection already delivers everything the device's units read, so reading it from the cloud
    # adds nothing and can be skipped; None means there is no live connection to judge by.
    #
    # Only the codes the units actually read count (local_used, collected in StatusDeviceTuya). Taking every
    # code of the last status instead would keep a device in the poll forever over values nothing displays:
    # a weather station, for instance, reports its empty spare sensor slots on every cloud read.
    listener = local_listeners.get(dev_id)
    if listener is None or not listener.connected:
        missing = None
    else:
        by_id = dps_map.get(dev_id, {}).get('by_id', {})
        seen = {by_id[int(dp)] for dp in listener.values() if int(dp) in by_id}
        used = local_used.get(dev_id)
        held = result.get(dev_id) or []
        missing = sorted(item.get('code') for item in held
                         if isinstance(item, dict) and item.get('code') not in seen
                         and (not used or item.get('code') in used))
    if missing != local_skipped.get(dev_id, False):
        previous = local_skipped.get(dev_id)
        local_skipped[dev_id] = missing
        reason = 'the local connection is gone' if missing is None else f"the cloud still brings {', '.join(missing)}"
        if missing == []:
            Log(device=dev_id, name=dev_name, event="local coverage",
                message="sends every value its units read over the LAN, leaving it out of the cloud poll")
        elif previous == []:
            Log(device=dev_id, name=dev_name, event="local coverage",
                message=f"is back in the cloud poll: {reason}")
        else:
            Debug(device=dev_id, name=dev_name, event="local coverage",
                  message=f"is read from the cloud: {reason}")
    return missing

def _valid_cloud_status(cloud):
    """Return a non-empty status list when the Tuya response is usable, else None."""
    if not isinstance(cloud, dict) or cloud.get('success') is False:
        return None
    status = cloud.get('result')
    if not isinstance(status, list) or len(status) == 0:
        return None
    return status


def _merge_cloud_status(dev_id, cloud_status):
    """Merge a valid cloud status list into the cached result by DP code.

    Existing cached entries (including local-only DPs not present in the cloud
    response) are preserved; only matching codes are updated. Returns the merged
    list that is stored in result[dev_id].
    """
    held = result.get(dev_id)
    if not isinstance(held, list):
        held = []
    merged = list(held)
    for new_item in cloud_status:
        if not isinstance(new_item, dict):
            continue
        code = new_item.get('code')
        if not code:
            merged.append(new_item)
            continue
        for i, old in enumerate(merged):
            if isinstance(old, dict) and old.get('code') == code:
                merged[i] = new_item
                break
        else:
            merged.append(new_item)
    result[dev_id] = merged
    return list(merged)


def CloudFallback(dev_id, dev_name, now):
    # Held result for this device, or an empty list if we have nothing yet
    held = result.get(dev_id)
    if not isinstance(held, list):
        held = []

    last_attempt = cloud_attempt_time.get(dev_id, 0)
    last_success = cloud_status_time.get(dev_id, 0)
    last = last_attempt or last_success
    if now - last < synctime:
        # Not due yet: keep what we have and stay online
        Debug(device=dev_id, name=dev_name, event="cloud fallback",
              message=f"skipped: {int(now - last)}s since last cloud read/attempt, interval is {synctime}s")
        return held, True

    # Record the attempt before the call so a failed/slow call still respects
    # the configured poll interval (prevents retrying on every heartbeat).
    cloud_attempt_time[dev_id] = now
    try:
        cloud = tuya.getstatus(dev_id)
        cloud_status = _valid_cloud_status(cloud)
        if cloud_status is None:
            Debug(device=dev_id, name=dev_name, event="cloud fallback",
                  message=f"failed: API error/empty response {cloud}")
            # Failed call does not move the last-success timestamp, so cached
            # good readings are kept. The attempt timestamp above prevents a
            # retry storm on every heartbeat.
            return held, False
        cloud_status_time[dev_id] = now
        # Merge fresh cloud values into the cache so subsequent heartbeats
        # (before the interval expires) return fresh values, while preserving
        # local-only DP entries that the cloud response does not include.
        merged = _merge_cloud_status(dev_id, cloud_status)
        return merged, True
    except Exception as e:
        Debug(device=dev_id, name=dev_name, event="cloud fallback", message=f"failed: {e}")
        # Failed call does not move the last-success timestamp; keep held values.
        return held, False

class BasePlugin:
    def __init__(self):
        self.enabled = True
        return

    def onStart(self):
        if Parameters['Mode6'] != '0':
            DomoticzEx.Debugging(int(Parameters['Mode6']))
            # Log(event='startup', message='Debugger started, use 'telnet 0.0.0.0 4444' to connect')
            # import rpdb
            # rpdb.set_trace()
            DumpConfigToLog()

        Log(event="startup", message=f"Domoticz version: {Parameters['DomoticzVersion']}")
        Log(event="startup", message=f"TinyTUYA {Parameters['Version']} plugin started")
        Log(event="startup", message=f"TinyTuya Version: {tinytuya.version}")

        global testdata, TuyaError, fulllocal, ignored_devices

        if os.path.isfile(Parameters['HomeFolder'] + '/debug_devices.json'):
            testdata = True
            fulllocal = False
            Error(event="startup", message='!!! Warning Plugin overruled by local json files (debug_devices.json, debug_functions.json, debug_result.json) - delete them and restart the plugin for normal operation !!!')
        elif os.path.isfile(Parameters['HomeFolder'] + '/tuya-raw.json'):
            testdata = False
            fulllocal = True
            Debug(event="startup", message='Plugin is full local mode from tuya-raw.json')
        else:
            testdata = False
            fulllocal = False

        # Read the ignore list once per start, before the first device load
        ignored_devices = _load_ignored_devices()
        # DomoticzEx.Heartbeat(2)
        _usage_load()
        def _run_startup():
            # The startup poll must take the same lock as heartbeat/refresh/Pulsar,
            # otherwise it can race and corrupt the shared device state (e.g. devs=None).
            if not _handle_lock.acquire(timeout=120):
                Error(event="startup", message="Startup poll could not acquire lock")
                return
            try:
                onHandleThread(True, False)
                # The device list (devs) exists only after the startup poll, so the Refresh and Sync
                # names buttons are created here; right after starting the thread it was still missing
                # and CreateRefreshUnits() returned without creating anything on a fresh start
                CreateRefreshUnits()
            finally:
                _handle_lock.release()
        threading.Thread(target=_run_startup, daemon=True).start()
        # onHandleThread(True, False)
        _usage_create_devices()
        _usage_update_devices(force=True)

        # Start realtime push updates (falls back to poll-only if the
        # tuya-connector-python package isn't installed, or if it's not
        # a cloud-mode setup)
        if not testdata and not fulllocal:
            Log(event="startup", message="Initializing Pulsar realtime listener...")
            start_pulsar_listener()
        else:
            Log(event="startup", message="Pulsar realtime listener skipped (testdata/fulllocal mode active)")

    def onStop(self):
        Log(event="shutdown", message='onStop called')

        global orphaned_devices
        orphaned_devices.clear()
        removed_in_domoticz.clear()
        ignored_devices.clear()
        stop_pulsar_listener()
        stop_local_listeners()

        # Keep the cloud usage counters across the restart
        _usage_save(force=True)
        Log(event="shutdown", message=f"Tuya cloud usage (at stop) - {_usage_summary()}")

        # Give background threads time to exit cleanly
        time.sleep(0.5)

        try:
            # Cleanup devices that are not recognized
            devs = Devices
            for dev in devs:
                if 'This device is not recognized.' in Devices[dev].Units[1].sValue:
                    Devices[dev].Units[1].Delete()
        except Exception as e:
            Error(event="shutdown", message=f"Error during device cleanup: {e}")

        # Start the shutdown process
        start_time = time.time()

        Log(event="shutdown", message='Exiting plugin.')

    def onConnect(self, Connection, Status, Description):
        Log(event="connect", message='onConnect called')

    def onMessage(self, Connection, Data):
        Log(event="message", message='onMessage called')

    def onCommand(self, DeviceID, Unit, Command, Level, Color):
        if DeviceID in orphaned_devices:
            Debug(event="command", message=f"Skipping command for orphaned device {DeviceID}")
            return
        if str(DeviceID).lower() in ignored_devices:
            Debug(event="command", message=f"Skipping command for ignored device {DeviceID}")
            return
        # device for the DomoticzEx
        dev = Devices[DeviceID].Units[Unit]
        # Prefer the device-level name if available, otherwise fall back to unit name or ID
        dev_name = Devices[DeviceID].Name if DeviceID in Devices and hasattr(Devices[DeviceID], 'Name') else getattr(dev, 'Name', DeviceID)
        Debug(device=DeviceID, name=dev_name, event="command",
              message=f"called for Unit {Unit}: Parameter '{Command}', Level: {Level}, Color: {Color}")
        Debug(device=DeviceID, name=dev_name, event="command", message=f"Device Name: {dev_name}")
        Debug(device=DeviceID, name=dev_name, event="command", message=f"nValue: {dev.nValue}")
        Debug(device=DeviceID, name=dev_name, event="command", message=f"sValue: {dev.sValue} Type {type(dev.sValue)}")
        Debug(device=DeviceID, name=dev_name, event="command", message=f"LastLevel: {dev.LastLevel}")

        # Push button from Mode5: read this one device from the cloud now
        if Unit == REFRESH_UNIT:
            if Command == 'On':
                RefreshDevice(DeviceID)
            return
        if Unit == SYNC_NAMES_UNIT:
            if Command == 'On':
                SyncNames()
            return

        try:
            if TuyaError is not None:
                Error(event='error', message=TuyaError['Payload'])
            else:
                # Control device and update status in DomoticzEx
                dev_type = getConfigItem(DeviceID, 'category')
                # scalemode = getConfigItem(DeviceID, 'scalemode')
                product_id = getConfigItem(DeviceID, 'product_id')
                # if len(properties) == 0:
                #     properties = {}
                #     for dev in devs:
                #         properties[dev_id] = tuya.getproperties(dev_id)['result']

                function = properties[DeviceID]['functions']
                status = properties[DeviceID]['status']
                if len(Color) != 0:
                    Color = ast.literal_eval(Color)

                if dev_type in ('switch', 'switch/sensor'):
                    code = None
                    if Unit == 1 and searchCode('switch', function):
                        code = 'switch'
                    elif Unit == 1 and searchCode('switch_on', function):
                        code = 'switch_on'
                    elif searchCode(f"switch_{Unit}", function):
                        code = f"switch_{Unit}"
                    elif searchCode(f"switch{Unit}", function):
                        code = f"switch{Unit}"
                    elif searchCode(f"switch_on_{Unit}", function):
                        code = f"switch_on_{Unit}"
                    if code and Command in ('On', 'Off'):
                        SendCommandTuya(DeviceID, code, Command == 'On')
                        UpdateDomoticz(DeviceID, Unit, Command == 'On',
                                    int(Command == 'On'), 0, source='command')
                        return
                    Log(device=DeviceID, unit=Unit, event='command',
                        message=f"No switch DP found. Available: "
                                f"{[f.get('code') for f in function]}")

                if dev_type in ('switch', 'switch/sensor') and Unit == 2 and searchCode('switch_led', function):
                    if Command == 'Off':
                        SendCommandTuya(DeviceID, 'switch_led', False)
                        UpdateDomoticz(DeviceID, Unit, False, 0, 0, source='command')
                    elif Command == 'On':
                        SendCommandTuya(DeviceID, 'switch_led', True)
                        UpdateDomoticz(DeviceID, Unit, True, 1, 0, source='command')
                    elif Command == 'Set Level':
                        SendCommandTuya(DeviceID, 'switch_led', True)
                        SendCommandTuya(DeviceID, 'bright_value', Level)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif (Command == 'Set Color' or Command == 'Set Level') and len(Color) != 0:
                        if Color.get('m') == 2:
                            SendCommandTuya(DeviceID, 'switch_led', True)
                            SendCommandTuya(DeviceID, 'work_mode', 'white')
                            SendCommandTuya(DeviceID, 'bright_value', Level)
                            UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                            UpdateDomoticz(DeviceID, Unit, Color, 1, 0, source='command')
                        elif Color.get('m') == 3:
                            h, s, v = rgb_to_hsv(int(Color['r']), int(Color['g']), int(Color['b']))
                            hvs = {'h': h, 's': s, 'v': v}
                            colour_code = 'colour_data_v2' if searchCode('colour_data_v2', function) else 'colour_data'
                            SendCommandTuya(DeviceID, 'switch_led', True)
                            SendCommandTuya(DeviceID, 'work_mode', 'colour')
                            SendCommandTuya(DeviceID, colour_code, hvs)
                            UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                            UpdateDomoticz(DeviceID, Unit, Color, 1, 0, source='command')

                if dev_type == 'wswitch':
                    if Command == 'Set Level':
                        mode = Devices[DeviceID].Units[Unit].Options['LevelNames'].split('|')
                        if searchCode(f"switch{Unit}_value", status):
                            SendCommandTuya(DeviceID, f"switch{Unit}_value", mode[int(Level / 10)])
                        if searchCode(f"switch_type_{Unit}", status):
                            SendCommandTuya(DeviceID, f"switch_type_{Unit}", mode[int(Level / 10)])
                        if searchCode(f"switch_mode{Unit}", status):
                            SendCommandTuya(DeviceID, f"switch_mode{Unit}", mode[int(Level / 10)])
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')

                if dev_type in ('dimmer'):
                    if Command == 'Off':
                        SendCommandTuya(DeviceID, f"switch_led_{Unit}", False)
                        UpdateDomoticz(DeviceID, Unit, False, 0, 0, source='command')
                    elif Command == 'Set Level':
                        SendCommandTuya(DeviceID, f"switch_led_{Unit}", True)
                        SendCommandTuya(DeviceID, f"bright_value_{Unit}", Level)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')

                if (dev_type in ('light') or dev_type in ('fanlight') or dev_type in ('pirlight')) and Unit == 1:
                    if searchCode('led_switch', function):
                        switch = 'led_switch'
                    elif searchCode('switch_led', function):
                        switch = 'switch_led'
                    elif searchCode('Light', function):
                        switch = 'Light'

                    # Determine whether the colour value uses the v2 scale (s/v 0..1000).
                    # Do not trust the DP name alone: the Smart Led Strip reports
                    # v2 on `colour_data` (issue #237). Devices with a
                    # `control_data` DP always use the 0..1000 scale.
                    use_v1000 = colour_data_layout_v2(DeviceID, function) or uses_control_data(function)

                    if Command == 'Off':
                        SendCommandTuya(DeviceID, switch, False)
                        UpdateDomoticz(DeviceID, Unit, False, 0, 0, source='command')
                    elif Command == 'On':
                        SendCommandTuya(DeviceID, switch, True)
                        UpdateDomoticz(DeviceID, Unit, True, 1, 0, source='command')
                    elif Command == 'Set Level':
                        if searchCode('bright_value_v2', function):
                            SendCommandTuya(DeviceID, switch, True)
                            SendCommandTuya(DeviceID, 'bright_value_v2', Level)
                            UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                        elif searchCode('bright_value', function):
                            SendCommandTuya(DeviceID, switch, True)
                            SendCommandTuya(DeviceID, 'bright_value', Level)
                            UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                        elif searchCode('colour_data', function) or searchCode('colour_data_v2', function):
                            # No separate brightness DP: on an RGB strip the
                            # brightness is the 'v' of colour_data (issue #237).
                            # Keep the chosen colour and change only the brightness.
                            v_scaled = int(Level * 10) if use_v1000 else round(Level * 2.55)
                            if uses_control_data(function) and len(Color) != 0 and Color.get('m') == 2:
                                # White tab of the color switch: keep the white
                                # setting and change only the brightness (issue #237).
                                t_dom = max(0, min(255, int(Color.get('t', 0) or 0)))
                                t_tuya = round((255 - t_dom) * 1000 / 255)
                                send_light_state(DeviceID, function, switch, 'white',
                                                 h=0, s=0, v=v_scaled,
                                                 bright=v_scaled, temperature=t_tuya)
                            else:
                                # Raw colour as the device reports it itself.
                                # That value is exact (no RGB<->HSV rounding) and
                                # is reused when the chosen colour is the same, so
                                # only the brightness changes.
                                raw_cd = None
                                for it in (result.get(DeviceID) or []):
                                    if it.get('code') in ('colour_data', 'colour_data_v2'):
                                        raw_cd = it.get('value')
                                        break
                                raw_hs = _colour_hs_from_raw(raw_cd)

                                h = s = None
                                if len(Color) != 0 and Color.get('m') == 3:
                                    if use_v1000:
                                        h, s, _ = rgb_to_hsv_v2(int(Color['r']), int(Color['g']), int(Color['b']))
                                    else:
                                        h, s, _ = rgb_to_hsv(int(Color['r']), int(Color['g']), int(Color['b']))
                                    # Colour unchanged (brightness only)? Then use
                                    # the exact H/S from the device instead of the
                                    # RGB value converted back (issue #237).
                                    if _colour_hs_close(raw_hs, (h, s)):
                                        h, s = raw_hs
                                if h is None:
                                    if raw_hs is not None:
                                        h, s = raw_hs
                                    else:
                                        h, s = 0, (1000 if use_v1000 else 255)
                                # With no saturation (white/grey) also set the
                                # white brightness (B) of control_data.
                                bright = v_scaled if s == 0 else 0
                                send_light_state(DeviceID, function, switch, 'colour',
                                                 h=h, s=s, v=v_scaled, bright=bright)
                            UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif (Command == 'Set Color' or Command == 'Set Level') and len(Color) != 0:
                        if Color['m'] == 2:
                            if uses_control_data(function):
                                # RGB strip without its own white/brightness DP
                                # (issue #237): send the white state via
                                # colour_data (s=0) and control_data (B/T).
                                v_white = int(max(0, min(100, int(Level))) * 10)
                                t_dom = max(0, min(255, int(Color.get('t', 0) or 0)))
                                t_tuya = round((255 - t_dom) * 1000 / 255)
                                send_light_state(DeviceID, function, switch, 'white',
                                                 h=0, s=0, v=v_white,
                                                 bright=v_white, temperature=t_tuya)
                                UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                                UpdateDomoticz(DeviceID, Unit, Color, 1, 0, source='command')
                            else:
                                SendCommandTuya(DeviceID, switch, True)
                                SendCommandTuya(DeviceID, 'work_mode', 'white')
                                if searchCode('bright_value_v2', function):
                                    SendCommandTuya(DeviceID, 'bright_value_v2', Level)
                                    SendCommandTuya(DeviceID, 'temp_value_v2', int(Color['t']))
                                    UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                                    UpdateDomoticz(DeviceID, Unit, Color, 1, 0, source='command')
                                elif searchCode('bright_value', function):
                                    SendCommandTuya(DeviceID, 'bright_value', Level)
                                    SendCommandTuya(DeviceID, 'temp_value', int(Color['t']))
                                    UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                                    UpdateDomoticz(DeviceID, Unit, Color, 1, 0, source='command')
                        elif Color['m'] == 3:
                            if use_v1000:
                                h, s, v = rgb_to_hsv_v2(int(Color['r']), int(Color['g']), int(Color['b']))
                                v_scaled = int(Level * 10)
                            else:
                                h, s, v = rgb_to_hsv(int(Color['r']), int(Color['g']), int(Color['b']))
                                v_scaled = Level * 2.55

                            send_light_state(DeviceID, function, switch, 'colour',
                                             h=h, s=s, v=v_scaled)
                            UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                            UpdateDomoticz(DeviceID, Unit, Color, 1, 0, source='command')

                    # KSIX: broadcast to all spots when the main unit is used.
                    # Only fires for the KSIX BXOUTL1 (product_id tihpfl49x2ozdkab),
                    # which ignores colour_data and needs draw_tool frames instead.
                    if getConfigItem(DeviceID, 'product_id') == 'tihpfl49x2ozdkab' and searchCode('draw_tool', function):
                        if isinstance(Color, dict) and Color.get('m') == 3:
                            rr, gg, bb = int(Color['r']), int(Color['g']), int(Color['b'])
                        else:
                            rr = gg = bb = 255
                        send_draw_tool_command(DeviceID, None, rr, gg, bb, Level)

                if dev_type in ('light') and Unit == 2:
                    if searchCode('Power', function):
                        if Command == 'Off':
                            SendCommandTuya(DeviceID, 'Power', False)
                            UpdateDomoticz(DeviceID, Unit, False, 0, 0, source='command')
                        elif Command == 'On':
                            SendCommandTuya(DeviceID, 'Power', True)
                            UpdateDomoticz(DeviceID, Unit, True, 1, 0, source='command')
                    # Handle Set Color / Set Level for non-Unit-1 color-capable devices (e.g., Unit 11)
                    elif (Command == 'Set Color' or Command == 'Set Level') and len(Color) != 0 and (searchCode('colour_data', function) or searchCode('colour_data_v2', function)):
                        # determine switch name if present
                        if searchCode('led_switch', function):
                            switch = 'led_switch'
                        elif searchCode('switch_led', function):
                            switch = 'switch_led'
                        elif searchCode('Light', function):
                            switch = 'Light'
                        else:
                            switch = None

                        # Determine whether the colour value uses the v2 scale (s/v 0..1000)
                        use_v1000 = colour_data_layout_v2(DeviceID, function)

                        if Color.get('m') == 2:
                            if switch:
                                SendCommandTuya(DeviceID, switch, True)
                            SendCommandTuya(DeviceID, 'work_mode', 'white')
                            if searchCode('bright_value_v2', function):
                                SendCommandTuya(DeviceID, 'bright_value_v2', Level)
                                SendCommandTuya(DeviceID, 'temp_value_v2', int(Color['t']))
                            elif searchCode('bright_value', function):
                                SendCommandTuya(DeviceID, 'bright_value', Level)
                                SendCommandTuya(DeviceID, 'temp_value', int(Color['t']))
                        elif Color.get('m') == 3:
                            if use_v1000:
                                h, s, v = rgb_to_hsv_v2(int(Color['r']), int(Color['g']), int(Color['b']))
                                v_scaled = int(Level * 10)
                            else:
                                h, s, v = rgb_to_hsv(int(Color['r']), int(Color['g']), int(Color['b']))
                                v_scaled = Level * 2.55

                            hvs = {'h': h, 's': s, 'v': v_scaled}
                            colour_code = 'colour_data_v2' if searchCode('colour_data_v2', function) else 'colour_data'
                            if switch:
                                SendCommandTuya(DeviceID, switch, True)
                                SendCommandTuya(DeviceID, colour_code, hvs)

                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                        UpdateDomoticz(DeviceID, Unit, Color, 1, 0, source='command')
                if dev_type in ('light') and Unit == 3:
                    if searchCode('lightmode', function):
                        switch = 'lightmode'
                        if Command == 'Set Level' and Unit  == 3:
                            mode = Devices[DeviceID].Units[Unit].Options['LevelNames'].split('|')
                            SendCommandTuya(DeviceID, switch, mode[int(Level / 10)])
                            UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                if dev_type in ('light') and Unit == 4:
                    if searchCode('dp_mist_grade', function):
                        switch = 'dp_mist_grade'
                        if Command == 'Set Level' and Unit  == 4:
                            mode = Devices[DeviceID].Units[Unit].Options['LevelNames'].split('|')
                            SendCommandTuya(DeviceID, switch, mode[int(Level / 10)])
                            UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                # Multi-LED support for draw_tool (outside the Unit == 1 check)
                if dev_type in ('light', 'fanlight', 'pirlight') and Unit >= 11:
                    if searchCode('draw_tool', function):
                        led_index = Unit - 11
                        product_id = getConfigItem(DeviceID, 'product_id') or ''
                        Log(event='log', message=f"Multi-LED detected: LED {led_index}, command {Command}, product_id {product_id}")

                        if Command == 'Off':
                            max_value = get_draw_tool_max_value(DeviceID)
                            white_type = detect_white_channel_type(DeviceID)
                            white = 0 if white_type == 'rgbw' else None
                            send_draw_tool_command(DeviceID, led_index, 0, 0, 0, 0, max_value, white)
                            UpdateDomoticz(DeviceID, Unit, 0, 0, 0, source='command')

                        elif Command == 'On':
                            current_level = 100
                            current_colour = get_led_color(DeviceID, Unit)
                            max_value = get_draw_tool_max_value(DeviceID)
                            white_type = detect_white_channel_type(DeviceID)
                            white = current_level if white_type == 'rgbw' else None
                            send_draw_tool_command(DeviceID, led_index,
                                                current_colour['r'],
                                                current_colour['g'],
                                                current_colour['b'],
                                                current_level, max_value, white)
                            UpdateDomoticz(DeviceID, Unit, current_level, 1, 0, source='command')

                        elif Command == 'Set Level':
                            current_colour = get_led_color(DeviceID, Unit)
                            max_value = get_draw_tool_max_value(DeviceID)
                            white_type = detect_white_channel_type(DeviceID)
                            white = Level if white_type == 'rgbw' else None
                            send_draw_tool_command(DeviceID, led_index,
                                                current_colour['r'],
                                                current_colour['g'],
                                                current_colour['b'],
                                                Level, max_value, white)
                            UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')

                        elif (Command == 'Set Color' or Command == 'Set Level') and len(Color) != 0:
                            max_value = get_draw_tool_max_value(DeviceID)
                            white_type = detect_white_channel_type(DeviceID)
                            white = Level if white_type == 'rgbw' else None
                            if Color['m'] == 2:
                                send_draw_tool_command(DeviceID, led_index, 255, 255, 255, Level, max_value, white)
                            elif Color['m'] == 3:
                                send_draw_tool_command(DeviceID, led_index,
                                                    int(Color['r']),
                                                    int(Color['g']),
                                                    int(Color['b']),
                                                    Level, max_value, white)
                            UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                            if Color['m'] == 3:
                                colour_string = f"{int(Color['r'])},{int(Color['g'])},{int(Color['b'])}"
                                UpdateDomoticz(DeviceID, Unit, colour_string, 1, 0, source='command')

                if dev_type == 'aromatherapy':
                    if Command == 'On' and Unit == 1:
                        if searchCode('Power', function):
                            SendCommandTuya(DeviceID, 'Power', True)
                            UpdateDomoticz(DeviceID, Unit, True, 1, 0, source='command')
                    elif Command == 'Off' and Unit == 1:
                        if searchCode('Power', function):
                            SendCommandTuya(DeviceID, 'Power', False)
                            UpdateDomoticz(DeviceID, Unit, False, 0, 1, source='command')
                    elif Command == 'On' and Unit == 2:
                        if searchCode('Light', function):
                            SendCommandTuya(DeviceID, 'Light', True)
                            steady = find_steady_lightmode(function)
                            if steady is not None:
                                SendCommandTuya(DeviceID, 'lightmode', steady)
                            UpdateDomoticz(DeviceID, Unit, True, 1, 0, source='command')
                    elif Command == 'Off' and Unit == 2:
                        if searchCode('Light', function):
                            SendCommandTuya(DeviceID, 'Light', False)
                            UpdateDomoticz(DeviceID, Unit, False, 0, 0, source='command')
                    elif Command == 'On' and Unit == 6:
                        # Turn on RGB by switching to colour mode
                        if searchCode('work_mode', function):
                            SendCommandTuya(DeviceID, 'work_mode', 'colour')
                            UpdateDomoticz(DeviceID, Unit, True, 1, 0, source='command')
                    elif Command == 'Off' and Unit == 6:
                        # Turn off RGB by switching to white mode
                        if searchCode('work_mode', function):
                            SendCommandTuya(DeviceID, 'work_mode', 'white')
                            UpdateDomoticz(DeviceID, Unit, False, 0, 0, source='command')
                    elif Command == 'Set Level' and Unit == 3:
                        if searchCode('lightmode', function):
                            switch = 'lightmode'
                            mode = Devices[DeviceID].Units[Unit].Options['LevelNames'].split('|')
                            SendCommandTuya(DeviceID, switch, mode[int(Level / 10)])
                            UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Command == 'Set Level' and Unit == 4:
                        if searchCode('dp_mist_grade', function):
                            switch = 'dp_mist_grade'
                            mode = Devices[DeviceID].Units[Unit].Options['LevelNames'].split('|')
                            SendCommandTuya(DeviceID, switch, mode[int(Level / 10)])
                            UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Command == 'Set Level' and Unit == 5:
                        if searchCode('work_mode', function):
                            switch = 'work_mode'
                            mode = Devices[DeviceID].Units[Unit].Options['LevelNames'].split('|')
                            Debug(event='debug', message=f"Aromatherapy scene: Level={Level}, mode={mode}, sending={mode[int(Level / 10)]}")
                            SendCommandTuya(DeviceID, switch, mode[int(Level / 10)])
                            UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Command == 'Set Color' and Unit == 6:
                        if searchCode('colour_data', function):
                            steady = find_steady_lightmode(function)
                            colour_code = 'colour_data_v2' if searchCode('colour_data_v2', function) else 'colour_data'
                            if steady is not None:
                                SendCommandTuya(DeviceID, 'lightmode', steady)
                            if len(Color) > 0 and 'm' in Color:
                                if Color['m'] == 2:
                                    colour_data_value = {"h": 0, "s": 0, "v": Level}
                                elif Color['m'] == 3:
                                    h, s, v = rgb_to_hsv(int(Color['r']), int(Color['g']), int(Color['b']))
                                    colour_data_value = {"h": h, "s": s, "v": v}
                                else:
                                    colour_data_value = {"h": 0, "s": 0, "v": Level}
                            else:
                                colour_data_value = {"h": 0, "s": 0, "v": Level}
                            SendCommandTuya(DeviceID, colour_code, colour_data_value)
                            UpdateDomoticz(DeviceID, Unit, Color, 1, 0, source='command')

                if dev_type == ('cover'):
                    ext = '_' + str(Unit) if Unit > 1 else ''
                    if Command == 'Open':
                        if searchCode(f"mach_operate{ext}", function):
                            SendCommandTuya(DeviceID, f"mach_operate{ext}", 'FZ')
                        elif searchCode(f"status{ext}" , function):
                            SendCommandTuya(DeviceID, 'status', '1')
                        else:
                            SendCommandTuya(DeviceID, f"control{ext}", 'open')
                        UpdateDomoticz(DeviceID, Unit, 'Open', 1, 0, source='command')
                    elif Command == 'Close':
                        if searchCode(f"mach_operate{ext}", function):
                            SendCommandTuya(DeviceID, f"mach_operate{ext}", 'ZZ')
                        elif searchCode(f"status{ext}" , function):
                            SendCommandTuya(DeviceID, 'status', '2')
                        else:
                            SendCommandTuya(DeviceID, f"control{ext}", 'close')
                        UpdateDomoticz(DeviceID, Unit, 'Close', 0, 0, source='command')
                    elif Command == 'Stop':
                        if searchCode(f"mach_operate{ext}", function):
                            SendCommandTuya(DeviceID, f"mach_operate{ext}", 'STOP')
                        elif searchCode(f"status{ext}" , function):
                            SendCommandTuya(DeviceID, 'status', '3')
                        else:
                            SendCommandTuya(DeviceID, f"control{ext}", 'stop')
                        UpdateDomoticz(DeviceID, Unit, 'Stop', 1, 0, source='command')
                    elif Command == 'Set Level':
                        if searchCode(f"percent_control{ext}", function):
                            control = f"percent_control{ext}"
                        elif searchCode(f"position{ext}", function):
                            control = f"position{ext}"
                        SendCommandTuya(DeviceID, control, Level)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')

                elif dev_type == 'smartheatpump' :
                    if searchCode('switch', function):
                        switch = 'switch'
                        if Command == 'Off' and Unit == 1:
                            SendCommandTuya(DeviceID, switch, False)
                            UpdateDomoticz(DeviceID, 1, False, 0, 0, source='command')
                        elif Command == 'On' and Unit == 1:
                            SendCommandTuya(DeviceID, switch, True)
                            UpdateDomoticz(DeviceID, 1, True, 1, 0, source='command')
                    if searchCode('ach_stemp', function):
                        switch = 'ach_stemp'
                        if Command == 'Set Level' and Unit  == 11:
                            SendCommandTuya(DeviceID, switch, Level)
                            UpdateDomoticz(DeviceID, 11, Level, 1, 0, source='command')
                    if searchCode('wth_stemp', function):
                        switch = 'wth_stemp'
                        if Command == 'Set Level' and Unit  == 12:
                            SendCommandTuya(DeviceID, switch, Level)
                            UpdateDomoticz(DeviceID, 12, Level, 1, 0, source='command')
                    if searchCode('aircond_temp_diff', function):
                        switch = 'aircond_temp_diff'
                        if Command == 'Set Level' and Unit  == 13:
                            SendCommandTuya(DeviceID, switch, Level)
                            UpdateDomoticz(DeviceID, 13, Level, 1, 0, source='command')
                    if searchCode('wth_temp_diff', function):
                        switch = 'wth_temp_diff'
                        if Command == 'Set Level' and Unit  == 14:
                            SendCommandTuya(DeviceID, switch, Level)
                            UpdateDomoticz(DeviceID, 14, Level, 1, 0, source='command')
                    if searchCode('acc_stemp', function):
                        switch = 'acc_stemp'
                        if Command == 'Set Level' and Unit  == 15:
                            SendCommandTuya(DeviceID, switch, Level)
                            UpdateDomoticz(DeviceID, 15, Level, 1, 0, source='command')
                    if searchCode('mode', function):
                        if Command == 'Set Level' and Unit == 16:
                            mode = Devices[DeviceID].Units[Unit].Options['LevelNames'].split('|')
                            SendCommandTuya(DeviceID, 'mode', mode[int(Level / 10)])
                            UpdateDomoticz(DeviceID, 16, Level, 1, 0, source='command')
                    if searchCode('work_mode', function):
                        if Command == 'Set Level' and Unit == 17:
                            mode = Devices[DeviceID].Units[Unit].Options['LevelNames'].split('|')
                            SendCommandTuya(DeviceID, 'work_mode', mode[int(Level / 10)])
                            UpdateDomoticz(DeviceID, 17, Level, 1, 0, source='command')
                    if searchCode('temp_set', function):
                        switch = 'temp_set'
                        if Command == 'Set Level' and Unit  == 19:
                            SendCommandTuya(DeviceID, switch, Level)
                            UpdateDomoticz(DeviceID, 19, Level, 1, 0, source='command')
                    # if searchCode('water_set', function):
                    #     switch = 'water_set'
                    #     if Command == 'Set Level' and Unit  == 20:
                    #         SendCommandTuya(DeviceID, switch, Level)
                    #         UpdateDomoticz(DeviceID, 20, Level, 1, 0, source='command')
                    if searchCode('compressor_state', function):
                        switch = 'compressor_state'
                        if Command == 'Off' and Unit == 24:
                            SendCommandTuya(DeviceID, switch, False)
                            UpdateDomoticz(DeviceID, 24, False, 0, 0, source='command')
                        elif Command == 'On' and Unit == 24:
                            SendCommandTuya(DeviceID, switch, True)
                            UpdateDomoticz(DeviceID, 24, True, 1, 0, source='command')

                elif dev_type == 'thermostat' or dev_type == 'heater' or dev_type == 'heatpump':
                    if searchCode('switch_1', function):
                        switch = 'switch_1'
                    elif searchCode('Power', function):
                        switch = 'Power'
                    elif searchCode('infared_switch', function):
                        switch = 'infared_switch'
                    else:
                        switch = 'switch'
                    if searchCode('temp_set', function):
                        switch3 = 'temp_set'
                    elif searchCode('set_temp', function):
                        switch3 = 'set_temp'
                    elif searchCode('temperature_c', function):
                        switch3 = 'temperature_c'
                    elif searchCode('TempSet', function):
                        switch3 = 'TempSet'
                    elif searchCode('target_temp', function):
                        switch3 = 'target_temp'
                    if searchCode('Mode', function):
                        switch4 = 'Mode'
                    elif searchCode('mode', function):
                        switch4 = 'mode'
                    #Disabled for isseu #147
                    # elif searchCode('work_mode', function):
                    #     switch4 = 'work_mode'
                    if Command == 'Off' and Unit == 1:
                        SendCommandTuya(DeviceID, switch, False)
                        UpdateDomoticz(DeviceID, 1, False, 0, 0, source='command')
                    elif Command == 'On' and Unit == 1:
                        SendCommandTuya(DeviceID, switch, True)
                        UpdateDomoticz(DeviceID, 1, True, 1, 0, source='command')
                    elif Command == 'Set Level' and Unit  == 3:
                        SendCommandTuya(DeviceID, switch3, Level)
                        UpdateDomoticz(DeviceID, 3, Level, 1, 0, source='command')
                    elif Command == 'Set Level' and Unit == 4:
                        mode = getConfigItem(f"{DeviceID}-4", 'mode') if not None else Devices[DeviceID].Units[Unit].Options['LevelNames'].split('|')
                        SendCommandTuya(DeviceID, switch4, mode[int(Level / 10)])
                        UpdateDomoticz(DeviceID, 4, Level, 1, 0, source='command')
                    if Command == 'Off' and Unit == 5:
                        SendCommandTuya(DeviceID, 'window_check', False)
                        UpdateDomoticz(DeviceID, 5, False, 0, 0, source='command')
                    elif Command == 'On' and Unit == 5:
                        SendCommandTuya(DeviceID, 'window_check', True)
                        UpdateDomoticz(DeviceID, 5, True, 1, 0, source='command')
                    if Command == 'Off' and Unit == 6:
                        SendCommandTuya(DeviceID, 'child_lock', False)
                        UpdateDomoticz(DeviceID, 6, False, 0, 0, source='command')
                    elif Command == 'On' and Unit == 6:
                        SendCommandTuya(DeviceID, 'child_lock', True)
                        UpdateDomoticz(DeviceID, 6, True, 1, 0, source='command')
                    if Command == 'Off' and Unit == 7:
                        SendCommandTuya(DeviceID, 'eco', False)
                        UpdateDomoticz(DeviceID, 7, False, 0, 0, source='command')
                    elif Command == 'On' and Unit == 7:
                        SendCommandTuya(DeviceID, 'eco', True)
                        UpdateDomoticz(DeviceID, 7, True, 1, 0, source='command')
                    elif Command == 'Set Level' and Unit  == 9:
                        if searchCode('fan_level', function) or searchCode('fan_speed_enum', function):
                            fan_code = 'fan_level' if searchCode('fan_level', function) else 'fan_speed_enum'
                            mode = Devices[DeviceID].Units[Unit].Options['LevelNames'].split('|')
                            SendCommandTuya(DeviceID, fan_code, mode[int(Level / 10)])
                            UpdateDomoticz(DeviceID, 9, Level, 1, 0, source='command')
                        else:
                            wind = 'windspeed'
                            SendCommandTuya(DeviceID, wind, Level)
                            UpdateDomoticz(DeviceID, 9, Level, 1, 0, source='command')
                    if Command == 'Off' and Unit == 17:
                        SendCommandTuya(DeviceID, 'anti_bother', False)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Command == 'On' and Unit == 17:
                        SendCommandTuya(DeviceID, 'anti_bother', True)
                        UpdateDomoticz(DeviceID, Unit, True, 1, 0, source='command')
                    if Unit == 19:
                        # Inverted for the j13qydx3msgu6vnq heater (issue #232): display off = true.
                        light_value = (Command == 'On')
                        if dev_type == 'heater' and str(product_id) == 'j13qydx3msgu6vnq':
                            light_value = not light_value
                        if Command in ('Off', 'On'):
                            SendCommandTuya(DeviceID, 'light', light_value)
                            UpdateDomoticz(DeviceID, 19, Command == 'On', int(Command == 'On'), 0, source='command')
                    elif Unit == 20:
                        if Command == 'Off':
                            SendCommandTuya(DeviceID, 'baiye', False)
                            UpdateDomoticz(DeviceID, 20, False, 0, 0, source='command')
                        elif Command == 'On':
                            SendCommandTuya(DeviceID, 'baiye', True)
                            UpdateDomoticz(DeviceID, 20, True, 1, 0, source='command')
                    elif Unit == 21:
                        if Command == 'Off':
                            SendCommandTuya(DeviceID, 'openwindow', False)
                            UpdateDomoticz(DeviceID, 21, False, 0, 0, source='command')
                        elif Command == 'On':
                            SendCommandTuya(DeviceID, 'openwindow', True)
                            UpdateDomoticz(DeviceID, 21, True, 1, 0, source='command')
                    elif Command == 'Set Level' and Unit == 22:
                        mode = Devices[DeviceID].Units[Unit].Options['LevelNames'].split('|')
                        SendCommandTuya(DeviceID, 'level', mode[int(Level / 10)])
                        UpdateDomoticz(DeviceID, 22, Level, 1, 0, source='command')
                    # elif Command == 'Set Level' and Unit == 23:
                    #     mode = Devices[DeviceID].Units[Unit].Options['LevelNames'].split('|')
                    #     SendCommandTuya(DeviceID, 'countdown', mode[int(Level / 10)])
                    #     UpdateDomoticz(DeviceID, 23, Level, 1, 0, source='command')
                    extra = {30: 'turbo', 31: 'quiet', 32: 'sleep', 33: 'energy_save', 34: 'healthy', 35: 'light',
                             50: 'anion', 51: 'heat', 52: 'mute', 53: 'wind_horizontal', 54: 'wind_vertical', 55: 'ac_limiter'}
                    if Unit in extra and Command in ('On', 'Off'):
                        value = (Command == 'On')
                        # Inverted for the j13qydx3msgu6vnq heater display light (issue #232).
                        if extra[Unit] == 'light' and dev_type == 'heater' and str(product_id) == 'j13qydx3msgu6vnq':
                            value = not value
                        SendCommandTuya(DeviceID, extra[Unit], value)
                        UpdateDomoticz(DeviceID, Unit, Command == 'On', int(Command == 'On'), 0)
                if dev_type in ('sensor', 'switch/sensor'):
                    if Command == 'Set Level' and Unit == 15:
                        SendCommandTuya(DeviceID, 'ph_warn_min', Level)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    if Command == 'Set Level' and Unit == 16:
                        SendCommandTuya(DeviceID, 'ph_warn_max', Level)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    if Command == 'Set Level' and Unit == 17:
                        SendCommandTuya(DeviceID, 'pro_warn_min', Level)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    if Command == 'Set Level' and Unit == 18:
                        SendCommandTuya(DeviceID, 'pro_warn_max', Level)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    if Command == 'Set Level' and Unit == 19:
                        SendCommandTuya(DeviceID, 'orp_warn_min', Level)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    if Command == 'Set Level' and Unit == 20:
                        SendCommandTuya(DeviceID, 'orp_warn_max', Level)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    if Command == 'Set Level' and Unit == 24:
                        SendCommandTuya(DeviceID, 'temp_warn_min', Level)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    if Command == 'Set Level' and Unit == 25:
                        SendCommandTuya(DeviceID, 'temp_warn_max', Level)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    if Command == 'Set Level' and Unit == 45:
                        SendCommandTuya(DeviceID, 'cook_temperature', Level)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    if Command == 'Set Level' and Unit == 46:
                        SendCommandTuya(DeviceID, 'cook_temperature_2', Level)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    # if Command == 'Off' and Unit == 47:
                    #     SendCommandTuya(DeviceID, 'alarm_switch', False)
                    #     UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    # elif Command == 'On' and Unit == 47:
                    #     SendCommandTuya(DeviceID, 'alarm_switch', True)
                    #     UpdateDomoticz(DeviceID, Unit, True, 1, 0, source='command')

                if dev_type == 'doorbell':
                    if Command == 'Off' and Unit == 2:
                        SendCommandTuya(DeviceID, 'floodlight_switch', False)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Command == 'On' and Unit == 2:
                        SendCommandTuya(DeviceID, 'floodlight_switch', True)
                        UpdateDomoticz(DeviceID, Unit, True, 1, 0, source='command')
                    if Command == 'Off' and Unit == 3:
                        SendCommandTuya(DeviceID, 'motion_switch', False)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Command == 'On' and Unit == 3:
                        SendCommandTuya(DeviceID, 'motion_switch', True)
                        UpdateDomoticz(DeviceID, Unit, True, 1, 0, source='command')
                    if Command == 'Off' and Unit == 4:
                        SendCommandTuya(DeviceID, 'basic_indicator', False)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Command == 'On' and Unit == 4:
                        SendCommandTuya(DeviceID, 'basic_indicator', True)
                        UpdateDomoticz(DeviceID, Unit, True, 1, 0, source='command')
                    if Command == 'Off' and Unit == 5:
                        SendCommandTuya(DeviceID, 'decibel_switch', False)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Command == 'On' and Unit == 5:
                        SendCommandTuya(DeviceID, 'decibel_switch', True)
                        UpdateDomoticz(DeviceID, Unit, True, 1, 0, source='command')
                    if Command == 'Off' and Unit == 6:
                        SendCommandTuya(DeviceID, 'basic_private', False)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Command == 'On' and Unit == 6:
                        SendCommandTuya(DeviceID, 'basic_private', True)
                        UpdateDomoticz(DeviceID, Unit, True, 1, 0, source='command')
                    if Command == 'Off' and Unit == 7:
                        SendCommandTuya(DeviceID, 'motion_tracking', False)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Command == 'On' and Unit == 7:
                        SendCommandTuya(DeviceID, 'motion_tracking', True)
                        UpdateDomoticz(DeviceID, Unit, True, 1, 0, source='command')
                    if Command == 'Off' and Unit == 8:
                        SendCommandTuya(DeviceID, 'motion_area_switch', False)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Command == 'On' and Unit == 8:
                        SendCommandTuya(DeviceID, 'motion_area_switch', True)
                        UpdateDomoticz(DeviceID, Unit, True, 1, 0, source='command')
                    if Command == 'Off' and Unit == 9:
                        SendCommandTuya(DeviceID, 'siren_switch', False)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Command == 'On' and Unit == 9:
                        SendCommandTuya(DeviceID, 'siren_switch', True)
                        UpdateDomoticz(DeviceID, Unit, True, 1, 0, source='command')
                    if Command == 'Set Level' and Unit  == 10:
                        mode = Devices[DeviceID].Units[Unit].Options['LevelNames'].split('|')
                        SendCommandTuya(DeviceID, 10, mode[int(Level / 10)])
                        UpdateDomoticz(DeviceID, 10, Level, 1, 0, source='command')
                    if Command == 'Off' and Unit == 11:
                        SendCommandTuya(DeviceID, 'floodlight_switch', False)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Command == 'On' and Unit == 11:
                        SendCommandTuya(DeviceID, 'floodlight_switch', True)
                        UpdateDomoticz(DeviceID, Unit, True, 1, 0, source='command')
                    if Command == 'Set Level' and Unit == 12:
                        SendCommandTuya(DeviceID, 'ipc_siren_volume', Level)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    if Command == 'Set Level' and Unit == 13:
                        SendCommandTuya(DeviceID, 'ipc_siren_duration', Level)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')

                if dev_type == 'camera':
                    camera_toggles = {
                        1: 'basic_osd',
                        2: 'floodlight_switch',
                        3: 'motion_switch',
                        4: 'basic_flip',
                        5: 'decibel_switch',
                        6: 'basic_private',
                        7: 'ipc_auto_siren',
                        8: 'record_switch',
                        9: 'siren_switch',
                        11: 'humanoid_filter',
                    }
                    if Unit in camera_toggles and Command in ('On', 'Off'):
                        code = camera_toggles[Unit]
                        on = (Command == 'On')
                        SendCommandTuya(DeviceID, code, on)
                        UpdateDomoticz(DeviceID, Unit, on, int(on), 0, source='command')
                    elif Unit == 10 and Command == 'Set Level':
                        mode = Devices[DeviceID].Units[Unit].Options['LevelNames'].split('|')
                        SendCommandTuya(DeviceID, 'nightvision_mode', mode[int(Level / 10)])
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Unit == 12 and Command == 'Set Level':
                        SendCommandTuya(DeviceID, 'ipc_siren_volume', Level)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Unit == 13 and Command == 'Set Level':
                        SendCommandTuya(DeviceID, 'ipc_siren_duration', Level)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Unit == 14 and Command == 'Set Level':
                        mode = Devices[DeviceID].Units[Unit].Options['LevelNames'].split('|')
                        SendCommandTuya(DeviceID, 'motion_sensitivity', mode[int(Level / 10)])
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Unit == 15 and Command == 'Set Level':
                        mode = Devices[DeviceID].Units[Unit].Options['LevelNames'].split('|')
                        SendCommandTuya(DeviceID, 'event_linkage', mode[int(Level / 10)])
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Unit == 16 and Command == 'Set Level':
                        mode = Devices[DeviceID].Units[Unit].Options['LevelNames'].split('|')
                        SendCommandTuya(DeviceID, 'record_mode', mode[int(Level / 10)])
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Unit == 17 and Command == 'Set Level':
                        mode = Devices[DeviceID].Units[Unit].Options['LevelNames'].split('|')
                        SendCommandTuya(DeviceID, 'siren_sound', mode[int(Level / 10)])
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Unit == 18 and Command == 'Set Level':
                        mode = Devices[DeviceID].Units[Unit].Options['LevelNames'].split('|')
                        SendCommandTuya(DeviceID, 'decibel_sensitivity', mode[int(Level / 10)])
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Unit == 19 and Command == 'Set Level':
                        mode = Devices[DeviceID].Units[Unit].Options['LevelNames'].split('|')
                        SendCommandTuya(DeviceID, 'basic_anti_flicker', mode[int(Level / 10)])
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Unit == 20 and Command == 'Set Level':
                        SendCommandTuya(DeviceID, 'basic_device_volume', Level)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    # Unit 21 is sensor-only; no command handling needed
                if dev_type == 'fan':
                    if Command == 'Off' and Unit == 1:
                        SendCommandTuya(DeviceID, 'switch', False)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Command == 'On' and Unit == 1:
                        SendCommandTuya(DeviceID, 'switch', True)
                        UpdateDomoticz(DeviceID, Unit, True, 1, 0, source='command')
                    elif Command == 'Set Level' and Unit == 2:
                        mode = Devices[DeviceID].Units[Unit].Options['LevelNames'].split('|')
                        SendCommandTuya(DeviceID, 'mode', mode[int(Level / 10)])
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Command == 'Set Level' and Unit == 3:
                        mode = Devices[DeviceID].Units[Unit].Options['LevelNames'].split('|')
                        SendCommandTuya(DeviceID, 'fan_speed', int(mode[int(Level / 10)]))
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Command == 'Set Level' and Unit  == 4:
                        SendCommandTuya(DeviceID, 'set_temp', Level)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    if Command == 'Off' and Unit == 7:
                        SendCommandTuya(DeviceID, 'light', False)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Command == 'On' and Unit == 7:
                        SendCommandTuya(DeviceID, 'light', True)
                        UpdateDomoticz(DeviceID, Unit, True, 1, 0, source='command')
                    if Command == 'Off' and Unit == 8:
                        SendCommandTuya(DeviceID, 'RH_switch', False)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Command == 'On' and Unit == 8:
                        SendCommandTuya(DeviceID, 'RH_switch', True)
                        UpdateDomoticz(DeviceID, Unit, True, 1, 0, source='command')
                    if Command == 'Off' and Unit == 11:
                        SendCommandTuya(DeviceID, 'anion', False)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Command == 'On' and Unit == 11:
                        SendCommandTuya(DeviceID, 'anion', True)
                        UpdateDomoticz(DeviceID, Unit, True, 1, 0, source='command')
                    if Command == 'Off' and Unit == 12:
                        SendCommandTuya(DeviceID, 'free_cooling', False)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Command == 'On' and Unit == 12:
                        SendCommandTuya(DeviceID, 'free_cooling', True)
                        UpdateDomoticz(DeviceID, Unit, True, 1, 0, source='command')
                    if Command == 'Off' and Unit == 13:
                        SendCommandTuya(DeviceID, 'powerful', False)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Command == 'On' and Unit == 13:
                        SendCommandTuya(DeviceID, 'powerful', True)
                        UpdateDomoticz(DeviceID, Unit, True, 1, 0, source='command')

                if dev_type == 'fanlight':
                    if Command == 'Off' and Unit == 2:
                        SendCommandTuya(DeviceID, 'fan_switch', False)
                        UpdateDomoticz(DeviceID, 2, False, 0, 0, source='command')
                    elif Command == 'On' and Unit == 2:
                        SendCommandTuya(DeviceID, 'fan_switch', True)
                        UpdateDomoticz(DeviceID, 2, True, 1, 0, source='command')
                    elif Command == 'Set Level' and Unit == 3:
                        mode = Devices[DeviceID].Units[Unit].Options['LevelNames'].split('|')
                        SendCommandTuya(DeviceID, 'fan_speed', int(mode[int(Level / 10)]))
                        UpdateDomoticz(DeviceID, 3, Level, 1, 0, source='command')
                    elif Command == 'Set Level' and Unit == 4:
                        mode = Devices[DeviceID].Units[Unit].Options['LevelNames'].split('|')
                        SendCommandTuya(DeviceID, 'fan_direction', mode[int(Level / 10)])
                        UpdateDomoticz(DeviceID, 4, Level, 1, 0, source='command')

                if dev_type == 'powermeter' and searchCode('switch', function):
                    if Command == 'Off':
                        SendCommandTuya(DeviceID, 'switch', False)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Command == 'On':
                        SendCommandTuya(DeviceID, 'switch', True)
                        UpdateDomoticz(DeviceID, Unit, True, 1, 0, source='command')

                if dev_type == 'powermeter' and searchCode('switch_1', function):
                    if Command == 'Off':
                        SendCommandTuya(DeviceID, 'switch_1', False)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Command == 'On':
                        SendCommandTuya(DeviceID, 'switch_1', True)
                        UpdateDomoticz(DeviceID, Unit, True, 1, 0, source='command')

                if dev_type == 'siren':
                    if Command == 'Off':
                        SendCommandTuya(DeviceID, 'AlarmSwitch', False)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Command == 'On':
                        SendCommandTuya(DeviceID, 'AlarmSwitch', True)
                        UpdateDomoticz(DeviceID, Unit, True, 1, 0, source='command')
                    elif Command == 'Set Level' and Unit == 2:
                        mode = Devices[DeviceID].Units[Unit].Options['LevelNames'].split('|')
                        SendCommandTuya(DeviceID, 'Alarmtype', mode[int(Level / 10)])
                        UpdateDomoticz(DeviceID, 2, Level, 1, 0, source='command')
                    elif Command == 'Set Level' and Unit == 3:
                        mode = Devices[DeviceID].Units[Unit].Options['LevelNames'].split('|')
                        SendCommandTuya(DeviceID, 'Alarmtype', mode[int(Level / 10)])
                        UpdateDomoticz(DeviceID, 3, Level, 1, 0, source='command')
                    # Other Type of alarm with same code
                    if Command == 'Off' and Unit == 1:
                        SendCommandTuya(DeviceID, 'muffling', False)
                        UpdateDomoticz(DeviceID, 1, False, 0, 0, source='command')
                    elif Command == 'On' and Unit == 1:
                        SendCommandTuya(DeviceID, 'muffling', True)
                        UpdateDomoticz(DeviceID, 1, True, 1, 0, source='command')
                    elif Command == 'Set Level' and Unit == 2:
                        mode = Devices[DeviceID].Units[Unit].Options['LevelNames'].split('|')
                        SendCommandTuya(DeviceID, 'alarm_state', mode[int(Level / 10)])
                        UpdateDomoticz(DeviceID, 2, Level, 1, 0, source='command')
                    elif Command == 'Set Level' and Unit == 3:
                        mode = Devices[DeviceID].Units[Unit].Options['LevelNames'].split('|')
                        SendCommandTuya(DeviceID, 'alarm_volume', mode[int(Level / 10)])
                        UpdateDomoticz(DeviceID, 3, Level, 1, 0, source='command')

                if dev_type == 'pirlight':
                    if Command == 'Off' and Unit == 2:
                        SendCommandTuya(DeviceID, 'switch_pir', False)
                        UpdateDomoticz(DeviceID, 2, False, 0, 0, source='command')
                    elif Command == 'On' and Unit == 2:
                        SendCommandTuya(DeviceID, 'switch_pir', True)
                        UpdateDomoticz(DeviceID, 2, True, 1, 0, source='command')
                    elif Command == 'Set Level' and Unit == 3:
                        mode = Devices[DeviceID].Units[Unit].Options['LevelNames'].split('|')
                        SendCommandTuya(DeviceID, 'device_mode', mode[int(Level / 10)])
                        UpdateDomoticz(DeviceID, 3, Level, 1, 0, source='command')
                    elif Command == 'Set Level' and Unit == 4:
                        mode = Devices[DeviceID].Units[Unit].Options['LevelNames'].split('|')
                        SendCommandTuya(DeviceID, 'pir_sensitivity', mode[int(Level / 10)])
                        UpdateDomoticz(DeviceID, 4, Level, 1, 0, source='command')

                if dev_type == 'garagedooropener':
                    if Command == 'Off' and Unit == 1:
                        SendCommandTuya(DeviceID, 'switch_1', False)
                        UpdateDomoticz(DeviceID, 1, False, 0, 0, source='command')
                    elif Command == 'On' and Unit == 1:
                        SendCommandTuya(DeviceID, 'switch_1', True)
                        UpdateDomoticz(DeviceID, 1, True, 1, 0, source='command')

                if dev_type == 'feeder':
                    if Command == 'Off' and Unit == 5:
                        SendCommandTuya(DeviceID, 'light', False)
                        UpdateDomoticz(DeviceID, 5, False, 0, 0, source='command')
                    elif Command == 'On' and Unit == 5:
                        SendCommandTuya(DeviceID, 'light', True)
                        UpdateDomoticz(DeviceID, 5, True, 1, 0, source='command')
                    elif Command == 'Set Level' and Unit == 1:
                        mode = Devices[DeviceID].Units[Unit].Options['LevelNames'].split('|')
                        SendCommandTuya(DeviceID, 'manual_feed', int(mode[int(Level / 10)]))
                        UpdateDomoticz(DeviceID, 1, Level, 1, 0, source='command')

                if dev_type == 'irrigation':
                    if searchCode('switch_1', function):
                        switch = 'switch_1'
                    else:
                        switch = 'switch'
                    if Command == 'Off' and Unit == 1:
                        SendCommandTuya(DeviceID, switch, False)
                        UpdateDomoticz(DeviceID, 1, False, 0, 0, source='command')
                    elif Command == 'On' and Unit == 1:
                        SendCommandTuya(DeviceID, switch, True)
                        UpdateDomoticz(DeviceID, 1, True, 1, 0, source='command')
                    area_codes = {3: 'areaone', 4: 'areatwo', 5: 'areathree', 6: 'areafour', 7: 'areafive', 8: 'areasix'}
                    if Unit in area_codes and Command in ('On', 'Off'):
                        on = (Command == 'On')
                        SendCommandTuya(DeviceID, area_codes[Unit], on)
                        UpdateDomoticz(DeviceID, Unit, on, int(on), 0, source='command')
                if dev_type == 'starlight':
                    if Command == 'Off' and Unit == 1:
                        SendCommandTuya(DeviceID, 'switch_led', False)
                        SendCommandTuya(DeviceID, 'colour_switch', False)
                        UpdateDomoticz(DeviceID, 1, False, 0, 0, source='command')
                        UpdateDomoticz(DeviceID, 2, False, 0, 0, source='command')
                    elif Command == 'On' and Unit == 1:
                        SendCommandTuya(DeviceID, 'switch_led', True)
                        SendCommandTuya(DeviceID, 'colour_switch', True)
                        UpdateDomoticz(DeviceID, 1, True, 1, 0, source='command')
                        UpdateDomoticz(DeviceID, 2, True, 1, 0, source='command')
                    elif Command == 'Set Level' and Unit == 1:
                        Color = Devices[DeviceID].Units[1].Color
                        colour_code = 'colour_data_v2' if searchCode('colour_data_v2', function) else 'colour_data'
                        if Color == '':
                            Color ={'b':255,'cw':0,'g':255,'m':3,'r':255,'t':0,'ww':0}
                        h, s, v = rgb_to_hsv_v2(int(Color['r']), int(Color['g']), int(Color['b']))
                        hvs = {'h':h, 's':s, 'v':Level * 10}
                        SendCommandTuya(DeviceID, colour_code, hvs)
                        SendCommandTuya(DeviceID, 'colour_switch', True)
                        UpdateDomoticz(DeviceID, 1, json.dumps(Color), 1, 0, source='command')
                    elif Command == 'Set Color' and Unit == 1:
                        colour_code = 'colour_data_v2' if searchCode('colour_data_v2', function) else 'colour_data'
                        h, s, v = rgb_to_hsv_v2(int(Color['r']), int(Color['g']), int(Color['b']))
                        hvs = {'h':h, 's':s, 'v':Level * 10}
                        SendCommandTuya(DeviceID, colour_code, hvs)
                        SendCommandTuya(DeviceID, 'colour_switch', True)
                        UpdateDomoticz(DeviceID, 1, json.dumps(Color), 1, 0, source='command')
                    if Command == 'Off' and Unit == 2:
                        SendCommandTuya(DeviceID, 'colour_switch', False)
                        UpdateDomoticz(DeviceID, 2, False, 0, 0, source='command')
                        UpdateDomoticz(DeviceID, 1, False, 0, 0, source='command')
                    elif Command == 'On' and Unit == 2:
                        SendCommandTuya(DeviceID, 'colour_switch', True)
                        UpdateDomoticz(DeviceID, 2, True, 1, 0, source='command')
                        UpdateDomoticz(DeviceID, 1, True, 1, 0, source='command')
                    if Command == 'Off' and Unit == 3:
                        SendCommandTuya(DeviceID, 'laser_switch', False)
                        UpdateDomoticz(DeviceID, 3, False, 0, 0, source='command')
                    elif Command == 'On' and Unit == 3:
                        SendCommandTuya(DeviceID, 'laser_switch', True)
                        UpdateDomoticz(DeviceID, 3, True, 1, 0, source='command')
                    elif Command == 'Set Level' and Unit == 3:
                        SendCommandTuya(DeviceID, 'laser_switch', True)
                        SendCommandTuya(DeviceID, 'laser_bright', 21.25 + ((Level / 100) * 78.75)) # 21.25 + ((Level / 100) * 78.75) ) * 10
                        UpdateDomoticz(DeviceID, 3, True, 1, 0, source='command')
                        UpdateDomoticz(DeviceID, 3, Level, 1, 0, source='command')
                    if Command == 'Off' and Unit == 4:
                        SendCommandTuya(DeviceID, 'fan_switch', False)
                        UpdateDomoticz(DeviceID, 4, False, 0, 0, source='command')
                    elif Command == 'On' and Unit == 4:
                        SendCommandTuya(DeviceID, 'fan_switch', True)
                        UpdateDomoticz(DeviceID, 4, True, 1, 0, source='command')
                    elif Command == 'Set Level' and Unit == 4:
                        SendCommandTuya(DeviceID, 'fan_switch', True)
                        SendCommandTuya(DeviceID, 'fan_speed', Level)
                        UpdateDomoticz(DeviceID, 4, True, 1, 0, source='command')
                        UpdateDomoticz(DeviceID, 4, Level, 1, 0, source='command')

                if dev_type == 'smartlock':
                    if searchCode('lock_motor_state', function):
                        if Command == 'Off' and Unit == 1:
                            SendCommandTuya(DeviceID, 'lock_motor_state', False)
                            UpdateDomoticz(DeviceID, 1, 10, 0, 0, source='command')
                        elif Command == 'On' and Unit == 1:
                            SendCommandTuya(DeviceID, 'lock_motor_state', True)
                            UpdateDomoticz(DeviceID, 1, 0, 1, 0, source='command')
                    elif searchCode('rtc_lock', function):
                        if Command == 'Off' and Unit == 1:
                            SendCommandTuya(DeviceID, 'rtc_lock', 0)
                            UpdateDomoticz(DeviceID, 1, 10, 0, 0, source='command')
                        elif Command == 'On' and Unit == 1:
                            SendCommandTuya(DeviceID, 'rtc_lock', 1)
                            UpdateDomoticz(DeviceID, 1, 0, 1, 0, source='command')
                    else:
                        if Command == 'Off' and Unit == 1:
                            SendCommandTuya(DeviceID, 'switch', False)
                            UpdateDomoticz(DeviceID, 1, 10, 0, 0, source='command')
                        elif Command == 'On' and Unit == 1:
                            SendCommandTuya(DeviceID, 'switch', True)
                            UpdateDomoticz(DeviceID, 1, 0, 1, 0, source='command')

                if dev_type == 'dehumidifier':
                    if Command == 'Off' and Unit == 1:
                        SendCommandTuya(DeviceID, 'switch', False)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Command == 'On' and Unit == 1:
                        SendCommandTuya(DeviceID, 'switch', True)
                        UpdateDomoticz(DeviceID, Unit, True, 1, 0, source='command')
                    elif Command == 'Set Level' and Unit == 2:
                        if searchCode('dehumidify_set_value', function):
                            SendCommandTuya(DeviceID, 'dehumidify_set_value', Level)
                        elif searchCode('dehumidify_set_enum', function):
                            # Enum DP expects the selected value as string (e.g. "50"), not a numeric level.
                            SendCommandTuya(DeviceID, 'dehumidify_set_enum', str(int(Level)))
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Command == 'Set Level' and Unit == 3:
                        mode = Devices[DeviceID].Units[Unit].Options['LevelNames'].split('|')
                        SendCommandTuya(DeviceID, 'fan_speed_enum', mode[int(Level / 10)])
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Command == 'Set Level' and Unit == 4:
                        mode = Devices[DeviceID].Units[Unit].Options['LevelNames'].split('|')
                        SendCommandTuya(DeviceID, 'mode', mode[int(Level / 10)])
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    dehumidifier_toggles = {9: 'child_lock', 10: 'anion', 11: 'filter_reset', 13: 'runtime_total_reset'}
                    if Unit in dehumidifier_toggles and Command in ('On', 'Off'):
                        code = dehumidifier_toggles[Unit]
                        on = (Command == 'On')
                        SendCommandTuya(DeviceID, code, on)
                        UpdateDomoticz(DeviceID, Unit, on, int(on), 0, source='command')

                if dev_type == 'vacuum':
                    if Command == 'Off' and Unit == 1:
                        # Support both power_go (old) and switch_go (Redkey R10)
                        if searchCode('switch_go', properties[DeviceID]['functions']):
                            SendCommandTuya(DeviceID, 'switch_go', False)
                        else:
                            SendCommandTuya(DeviceID, 'power_go', False)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Command == 'On' and Unit == 1:
                        # Support both power_go (old) and switch_go (Redkey R10)
                        if searchCode('switch_go', properties[DeviceID]['functions']):
                            SendCommandTuya(DeviceID, 'switch_go', True)
                        else:
                            SendCommandTuya(DeviceID, 'power_go', True)
                        UpdateDomoticz(DeviceID, Unit, True, 1, 0, source='command')
                    elif Command == 'Set Level' and Unit == 3:
                        mode = Devices[DeviceID].Units[Unit].Options['LevelNames'].split('|')
                        SendCommandTuya(DeviceID, 'mode', mode[int(Level / 10)])
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Command == 'Set Level' and Unit == 4:
                        mode = Devices[DeviceID].Units[Unit].Options['LevelNames'].split('|')
                        SendCommandTuya(DeviceID, 'suction', mode[int(Level / 10)])
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Command == 'Set Level' and Unit == 5:
                        mode = Devices[DeviceID].Units[Unit].Options['LevelNames'].split('|')
                        SendCommandTuya(DeviceID, 'cistern', mode[int(Level / 10)])
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Command == 'Off' and Unit == 13:
                        SendCommandTuya(DeviceID, 'pause', False)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Command == 'On' and Unit == 13:
                        SendCommandTuya(DeviceID, 'pause', True)
                        UpdateDomoticz(DeviceID, Unit, True, 1, 0, source='command')
                    elif Command == 'Off' and Unit == 14:
                        SendCommandTuya(DeviceID, 'seek', False)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Command == 'On' and Unit == 14:
                        SendCommandTuya(DeviceID, 'seek', True)
                        UpdateDomoticz(DeviceID, Unit, True, 1, 0, source='command')
                    elif Command == 'Off' and Unit == 15:
                        SendCommandTuya(DeviceID, 'dust_collection_switch', False)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Command == 'On' and Unit == 15:
                        SendCommandTuya(DeviceID, 'dust_collection_switch', True)
                        UpdateDomoticz(DeviceID, Unit, True, 1, 0, source='command')
                    elif Command == 'Off' and Unit == 16:
                        SendCommandTuya(DeviceID, 'cruise_switch', False)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Command == 'On' and Unit == 16:
                        SendCommandTuya(DeviceID, 'cruise_switch', True)
                        UpdateDomoticz(DeviceID, Unit, True, 1, 0, source='command')
                    elif Command == 'Off' and Unit == 17:
                        SendCommandTuya(DeviceID, 'fan_boost_switch', False)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Command == 'On' and Unit == 17:
                        SendCommandTuya(DeviceID, 'fan_boost_switch', True)
                        UpdateDomoticz(DeviceID, Unit, True, 1, 0, source='command')

                if dev_type == 'purifier':
                    if Command == 'Off' and Unit == 1:
                        SendCommandTuya(DeviceID, 'switch', False)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Command == 'On' and Unit == 1:
                        SendCommandTuya(DeviceID, 'switch', True)
                        UpdateDomoticz(DeviceID, Unit, True, 1, 0, source='command')
                    elif Command == 'Set Level' and Unit == 3:
                        mode = Devices[DeviceID].Units[Unit].Options['LevelNames'].split('|')
                        SendCommandTuya(DeviceID, 'mode', mode[int(Level / 10)])
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Command == 'Set Level' and Unit == 4:
                        mode = Devices[DeviceID].Units[Unit].Options['LevelNames'].split('|')
                        SendCommandTuya(DeviceID, 'speed', mode[int(Level / 10)])
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')

                if dev_type == 'smartkettle':
                    if Command == 'Off' and Unit == 1:
                        SendCommandTuya(DeviceID, 'start', False)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Command == 'On' and Unit == 1:
                        SendCommandTuya(DeviceID, 'start', True)
                        UpdateDomoticz(DeviceID, Unit, True, 1, 0, source='command')
                    elif Command == 'Set Level' and Unit  == 4:
                        SendCommandTuya(DeviceID, 'cook_temperature', Level)
                        UpdateDomoticz(DeviceID, 4, Level, 1, 0, source='command')

                if dev_type == 'mower':
                    if Command == 'Set Level' and Unit == 1:
                        mode = Devices[DeviceID].Units[Unit].Options['LevelNames'].split('|')
                        SendCommandTuya(DeviceID, 'MachineControlCmd', mode[int(Level / 10)])
                        UpdateDomoticz(DeviceID, 1, Level, 1, 0, source='command')
                    if Command == 'Off' and Unit == 2:
                        SendCommandTuya(DeviceID, 'MachineRainMode', False)
                        UpdateDomoticz(DeviceID, 2, False, 0, 0, source='command')
                    elif Command == 'On' and Unit == 2:
                        SendCommandTuya(DeviceID, 'MachineRainMode', True)
                        UpdateDomoticz(DeviceID, 2, True, 1, 0, source='command')
                    if Command == 'Set Level' and Unit == 6:
                        mode = Devices[DeviceID].Units[Unit].Options['LevelNames'].split('|')
                        SendCommandTuya(DeviceID, 'MachineWorkMode', mode[int(Level / 10)])
                        UpdateDomoticz(DeviceID, 6, Level, 1, 0, source='command')

                if dev_type == 'human_presence':
                    if Command == 'Set Level' and Unit == 2:
                        mode = Devices[DeviceID].Units[Unit].Options['LevelNames'].split('|')
                        SendCommandTuya(DeviceID, 'sensitivity', mode[int(Level / 10)])
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Command == 'Set Level' and Unit  == 3:
                        SendCommandTuya(DeviceID, 'near_detection', Level)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')
                    elif Command == 'Set Level' and Unit  == 4:
                        SendCommandTuya(DeviceID, 'far_detection', Level)
                        UpdateDomoticz(DeviceID, Unit, Level, 1, 0, source='command')

                if dev_type == 'evcharger':
                    if searchCode('switch', function):
                        if Command == 'Off':
                            SendCommandTuya(DeviceID, 'switch', False)
                            UpdateDomoticz(DeviceID, Unit, False, 0, 0, source='command')
                        elif Command == 'On':
                            SendCommandTuya(DeviceID, 'switch', True)
                            UpdateDomoticz(DeviceID, Unit, True, 1, 0, source='command')

                # if dev_type == 'infrared_ac':
                #     if Command == 'Off' and Unit == 1:
                #         SendCommandTuya(DeviceID, 'PowerOff', 'PowerOff')
                #         UpdateDomoticz(DeviceID, 1, False, 0, 0, source='command')
                #     elif Command == 'On' and Unit == 1:
                #         SendCommandTuya(DeviceID, 'PowerOn', 'PowerOn')
                #         UpdateDomoticz(DeviceID, 1, True, 1, 0, source='command')
                #     elif Command == 'Set Level' and Unit  == 2:
                #         SendCommandTuya(DeviceID, 'T', Level)
                #         UpdateDomoticz(DeviceID, 2, Level, 1, 0, source='command')
                #     elif Command == 'Set Level' and Unit == 3:
                #         mode = Devices[DeviceID].Units[Unit].Options['LevelNames'].split('|')
                #         SendCommandTuya(DeviceID, 'M', mode[int(Level / 10)])
                #         UpdateDomoticz(DeviceID, 3, Level, 1, 0, source='command')
                #     elif Command == 'Set Level' and Unit == 4:
                #         mode = Devices[DeviceID].Units[Unit].Options['LevelNames'].split('|')
                #         SendCommandTuya(DeviceID, 'F', mode[int(Level / 10)])
                #         UpdateDomoticz(DeviceID, 4, Level, 1, 0, source='command')

        except Exception as e:
            Error(device=DeviceID, name=dev_name, event="command", message=f"onCommand ERROR: {str(e)}")
    def onNotification(self, Name, Subject, Text, Status, Priority, Sound, ImageFile):
        Log(event="notification", message=f"Notification: {Name}, {Subject}, {Text}, {Status}, {Priority}, {Sound}, {ImageFile}")

    def onDeviceRemoved(self, DeviceID, Unit):
        Log(event="device", message='onDeviceDeleted called')

    def onDisconnect(self, Connection):
        Log(event="disconnect", message='onDisconnect called')

    def onHeartbeat(self):
        Debug(event="heartbeat", message='onHeartbeat called')
        _usage_tick()
        if Devices:
            def _run_poll(do_cloud):
                if not _handle_lock.acquire(blocking=False):
                    Debug(event='debug', message='onHeartbeat: poll already running, skipping this cycle')
                    return
                try:
                    onHandleThread(False, True)
                    if do_cloud:
                        onHandleThread(False, False)
                finally:
                    _handle_lock.release()

            do_cloud = (time.time() - last_update >= synctime and not fulllocal)
            Debug(event='debug', message=f"Heartbeat check for sync {time.time() - last_update} >= {synctime} and fulllocal={fulllocal}")
            threading.Thread(target=_run_poll, args=(do_cloud,), daemon=True).start()

global _plugin
_plugin = BasePlugin()

def onStart():
    global _plugin
    _plugin.onStart()

def onStop():
    global _plugin
    _plugin.onStop()

def onConnect(Connection, Status, Description):
    global _plugin
    _plugin.onConnect(Connection, Status, Description)

def onMessage(Connection, Data):
    global _plugin
    _plugin.onMessage(Connection, Data)

def onCommand(DeviceID, Unit, Command, Level, Color):
    global _plugin
    _plugin.onCommand(DeviceID, Unit, Command, Level, Color)

def onNotification(Name, Subject, Text, Status, Priority, Sound, ImageFile):
    global _plugin
    _plugin.onNotification(Name, Subject, Text, Status, Priority, Sound, ImageFile)

def onDisconnect(Connection):
    global _plugin
    _plugin.onDisconnect(Connection)

def onHeartbeat():
    global _plugin
    _plugin.onHeartbeat()

def _log_local_scan_results(localtuya, devs, label, elapsed=None, scan_error=None):
    """Log a clear, actionable overview of a local (UDP broadcast) IP scan:
    which devices were found locally (with IP + protocol version), which
    known WiFi devices were NOT found (with likely reasons), and which
    devices are correctly skipped because they are Zigbee (never reachable
    via a local Tuya UDP scan -- they go through a Zigbee gateway instead).

    This replaces the old behaviour of only logging the devices that WERE
    found, which gave no information at all about why a device ended up
    being controlled via cloud fallback instead of locally.

    'scan_error' is passed in when the scan itself raised an exception, so
    this function can still log a useful per-device breakdown (everything
    will show as "not found") plus a diagnosis of the scan failure itself.
    """
    duration_str = f" in {elapsed:.1f}s" if elapsed is not None else ""

    if scan_error is not None:
        err_text = str(scan_error)
        err_type = type(scan_error).__name__
        hint = None
        if isinstance(scan_error, PermissionError) or 'permission' in err_text.lower():
            hint = "the process does not have permission to open a UDP broadcast/listen socket (try running Domoticz with sufficient network privileges, or check SELinux/AppArmor restrictions)"
        elif isinstance(scan_error, OSError) and ('address already in use' in err_text.lower() or 'errno 98' in err_text.lower()):
            hint = "UDP port 6666/6667/6668 is already in use by another process on this host (another TinyTUYA/Tuya tool running at the same time?)"
        elif isinstance(scan_error, OSError):
            hint = "a network/socket error occurred -- check that this host has a working network interface and that UDP broadcast is not blocked by the OS firewall"
        elif isinstance(scan_error, TimeoutError) or 'timed out' in err_text.lower() or 'timeout' in err_text.lower():
            hint = "the scan timed out without any response -- check that this host is on the same subnet/VLAN as the Tuya devices, since UDP broadcast does not cross routers/VLANs, and that UDP ports 6666/6667/6668 are not blocked by a firewall"
        Error(event="ip-scan", message=f"{label} failed{duration_str}: [{err_type}] {err_text}")
        if hint:
            Error(event="ip-scan", message=f"{label}: likely cause -- {hint}")
        Error(event="ip-scan", message=f"{label}: falling back to Tuya Cloud control for all devices until the next scan succeeds.")
        localtuya = localtuya or {}

    found_count = len(localtuya)

    found_entries = []
    not_found_entries = []
    zigbee_skipped = []

    matched_ids = set()
    for dev in devs:
        dev_id = dev.get('id')
        dev_name = dev.get('name', 'Unknown')
        dev_product_name = dev.get('product_name', 'Unknown')
        connect_type = dev.get('connect_type', 'wifi')
        protocol = dev.get('protocol', 'wifi')
        is_zigbee = 'zigbee' in str(connect_type).lower() or 'zigbee' in str(protocol).lower()

        if is_zigbee:
            zigbee_skipped.append(f"{dev_name} ({dev_id})")
            continue

        dev_info = localtuya.get(dev_id)
        if dev_info:
            matched_ids.add(dev_id)
            ip = dev_info.get('ip', 'unknown IP')
            version = dev_info.get('version', 'unknown')
            found_entries.append(f"{dev_name} ({dev_id}) at {ip} [protocol v{version}]")
        else:
            if dev_id not in orphaned_devices:
                not_found_entries.append(f"{dev_name} ({dev_id})")

    # Devices the scan found on the network but that don't match any known
    # ID for this Tuya account/hardware instance -- without this, the
    # top-line "found N device(s)" count (based on the raw scan result)
    # would not add up with the itemized list below it (which only covers
    # devices linked to this account), which is confusing.
    unmatched_entries = []
    ignored_found = []
    for dev_id, dev_info in localtuya.items():
        if str(dev_id).lower() in ignored_devices:
            ignored_found.append(dev_id)
            continue
        if dev_id not in matched_ids:
            ip = dev_info.get('ip', 'unknown IP')
            version = dev_info.get('version', 'unknown')
            unmatched_entries.append(f"{dev_id} at {ip} [protocol v{version}]")

    # Ignored devices are still visible to a UDP scan, but the user asked the
    # plugin to leave them alone, so they must not appear as "UNLINKED" (that
    # message is for IDs the account does not know at all).
    found_count -= len(ignored_found)

    if unmatched_entries:
        Log(event="ip-scan", message=f"{label} completed{duration_str}: found {found_count} device(s) on the local network ({len(found_entries)} linked to this account, {len(unmatched_entries)} not linked to this account)")
    else:
        Log(event="ip-scan", message=f"{label} completed{duration_str}: found {found_count} device(s) on the local network")

    if found_entries:
        for entry in found_entries:
            Log(event="ip-scan", message=f"  - OK, found locally: {entry}")

    if unmatched_entries:
        Log(event="ip-scan", message=f"{label}: {len(unmatched_entries)} device(s) found locally that are not linked to this Tuya account/hardware instance (e.g. belong to another Tuya account, or their ID changed after a re-pair/reset):")
        for entry in unmatched_entries:
            Log(event="ip-scan", message=f"  - UNLINKED: {entry}")

    if not_found_entries:
        Log(event="ip-scan", message=f"{label}: {len(not_found_entries)} WiFi device(s) known to the Tuya account were NOT found by the local scan (will use Tuya Cloud instead):")
        for entry in not_found_entries:
            Log(event="ip-scan", message=f"  - NOT FOUND: {entry}")
        Log(event="ip-scan", message=f"{label}: a device is typically not found when it is powered off/offline, when it sits on a different subnet/VLAN than this Domoticz host (UDP broadcast does not cross routers), when 'Local network control' is disabled for it in the Tuya app, or when a firewall blocks UDP ports 6666/6667/6668. This is expected for devices that are simply offline right now.")

    if zigbee_skipped:
        Debug(event="ip-scan", message=f"{label}: {len(zigbee_skipped)} Zigbee device(s) correctly skipped (not reachable via local Tuya UDP scan): {', '.join(zigbee_skipped)}")

    if ignored_found:
        Debug(event="ip-scan", message=f"{label}: {len(ignored_found)} ignored device(s) found locally and left alone: {', '.join(sorted(ignored_found))}")

    if not localtuya and not_found_entries and not found_entries:
        Error(event="ip-scan", message=f"{label}: zero devices found on the local network at all. If this keeps happening for every scan, it usually points to a network-level problem rather than devices being offline: UDP ports 6666/6667/6668 blocked by a firewall on this host, Domoticz running in a Docker/VM network namespace that does not receive broadcast traffic, or this host being on a different subnet/VLAN than the Tuya devices.")

def colour_data_layout_v2(dev_id, function):
    """Determine whether this device's colour value uses the v2 format
    (HHHH SSSS VVVV, s/v 0..1000) instead of the v1 format
    (RR GG BB HHHH SS VV, s/v 0..255).

    The DP name is not reliable here: the Smart Led Strip (issue #237)
    reports the v2 format on the `colour_data` DP. We therefore also look at
    the value that is actually reported:
      - 6 bytes hex            -> v2
      - 7 bytes hex            -> v1
      - JSON with s/v > 255    -> v2
    As a last resort we fall back to the schema information
    (`colour_data_v2`, or a bright_value with max >= 1000)."""
    if function:
        for item in function:
            if item.get('code') == 'colour_data_v2':
                return True
            if item.get('code') == 'colour_data':
                try:
                    values = json.loads(item.get('values') or '{}')
                except Exception:
                    values = {}
                v_info = values.get('v')
                if isinstance(v_info, dict) and int(v_info.get('max', 255)) >= 1000:
                    return True
            if item.get('code') in ('bright_value', 'bright_value_v2', 'bright_value_1', 'bright_value_2'):
                try:
                    values = json.loads(item.get('values') or '{}')
                    if int(values.get('max', 0)) >= 1000:
                        return True
                except Exception:
                    pass

    if dev_id is not None:
        result_map = globals().get('result') or {}
        for item in (result_map.get(dev_id) or []):
            if item.get('code') not in ('colour_data', 'colour_data_v2'):
                continue
            raw = item.get('value')
            if isinstance(raw, str):
                if raw.startswith('{'):
                    try:
                        parsed = json.loads(raw)
                        s = int(parsed.get('s', 0) or 0)
                        v = int(parsed.get('v', 0) or 0)
                        return s > 255 or v > 255
                    except Exception:
                        pass
                else:
                    try:
                        n = len(bytes.fromhex(raw))
                    except ValueError:
                        n = 0
                    if n == 6:
                        return True
                    if n == 7:
                        return False
    return False

def _colour_hs_from_raw(raw):
    """Extract h and s from a Tuya colour_data value (JSON or hex), so that
    'v' can be changed without losing the chosen colour.
    Returns (h, s) or None."""
    if isinstance(raw, dict):
        h = raw.get('h')
        s = raw.get('s')
        if h is None or s is None:
            return None
        return int(h), int(s)
    if not isinstance(raw, str):
        return None
    if raw.startswith('{'):
        try:
            parsed = json.loads(raw)
        except Exception:
            return None
        return _colour_hs_from_raw(parsed)
    try:
        data = bytes.fromhex(raw)
    except ValueError:
        return None
    if len(data) == 6:
        return int.from_bytes(data[0:2], 'big'), int.from_bytes(data[2:4], 'big')
    if len(data) == 7:
        return int.from_bytes(data[3:5], 'big'), data[5]
    return None

def _colour_hs_close(a, b, hue_tolerance=3, sat_tolerance=12):
    """True when two (h, s) pairs represent the same colour.

    `decode_colour_data()` converts H/S to RGB at full brightness; converting
    RGB back to HSV loses a few units of saturation (224/978 -> 224/976).
    For a brightness-only change that difference is invisible, but it does
    make the plugin send a slightly different `colour_data`/`control_data`
    than the device reports itself. This tolerance lets the plugin reuse the
    *raw* H/S from the device so the payload stays exactly the same
    (issue #237)."""
    if a is None or b is None:
        return False
    try:
        ah, as_ = int(a[0]), int(a[1])
        bh, bs = int(b[0]), int(b[1])
    except (TypeError, ValueError, IndexError):
        return False
    return abs(ah - bh) <= hue_tolerance and abs(as_ - bs) <= sat_tolerance

def colour_data_brightness_pct(raw_cd):
    """Extract the brightness (v) from a Tuya colour_data value and return it
    as a percentage 0..100. Supports all three forms:
      - cloud JSON string:  '{"h":..,"s":..,"v":..}'
      - local v1 hex:       RR GG BB 00 HHHH SS VV (7 bytes, V on byte 6)
      - local v2 hex:       HHHH SSSS VVVV         (6 bytes, V on bytes 4-5)
    Returns None when the value cannot be interpreted."""
    if raw_cd is None:
        return None
    if isinstance(raw_cd, dict):
        v = raw_cd.get('v')
        if v is None:
            return None
        v = int(v)
        return round(100 * v / (1000 if v > 255 else 255))
    if not isinstance(raw_cd, str):
        return None
    if raw_cd.startswith('{'):
        try:
            parsed = json.loads(raw_cd)
        except Exception:
            return None
        return colour_data_brightness_pct(parsed)
    try:
        data = bytes.fromhex(raw_cd)
    except ValueError:
        return None
    if len(data) == 7:
        # v1: RR GG BB 00 HHHH SS VV  -> V = data[6]
        return round(100 * data[6] / 255)
    if len(data) == 6:
        # v2: HHHH SSSS VVVV          -> V = data[4:6]
        return round(100 * int.from_bytes(data[4:6], 'big') / 1000)
    return None

def control_data_payload(h=0, s=0, v=0, bright=0, temperature=0, change_mode=0):
    """Build the payload for the Tuya `control_data` DP (DP 28).

    Format (Tuya Generic Light Bulb Template, "Adjustment"):
        0      change mode (0 = direct, 1 = gradient)
        1111   H, 0-360
        2222   S, 0-1000
        3333   V, 0-1000
        4444   B (white brightness), 0-1000
        5555   T (colour temperature), 0-1000
    All hexadecimal, 21 characters in total, for example
    `011112222333344445555`."""
    def _clamp(value, maximum):
        try:
            return max(0, min(maximum, int(round(float(value)))))
        except (TypeError, ValueError):
            return 0
    return "{:01x}{:04x}{:04x}{:04x}{:04x}{:04x}".format(
        _clamp(change_mode, 1),
        _clamp(h, 360),
        _clamp(s, 1000),
        _clamp(v, 1000),
        _clamp(bright, 1000),
        _clamp(temperature, 1000),
    )

def uses_control_data(function):
    """True for lamps that expect colour/brightness via `control_data`.

    The Smart Led Strip from issue #237 does report `colour_data`, but does
    not apply a `colour_data` command. This firmware has no
    `bright_value`/`bright_value_v2`; the actual control runs via
    `control_data`. We only send `control_data` for those devices, so lamps
    with their own brightness DP keep their existing path."""
    if not function:
        return False
    if not searchCode('control_data', function):
        return False
    if searchCode('bright_value', function) or searchCode('bright_value_v2', function):
        return False
    return searchCode('colour_data', function) or searchCode('colour_data_v2', function)

def send_light_state(dev_id, function, switch, work_mode, h, s, v,
                     bright=0, temperature=0):
    """Send colour/brightness to a lamp.

    `colour_data` is always sent: that is also the source from which the
    plugin reads the brightness back. For devices with a `control_data` DP
    and no brightness DP of their own (the Smart Led Strip from issue #237)
    the same state then also goes via `control_data`, because that firmware
    reports a `colour_data` command but does not apply it.
    `v`, `bright` and `temperature` use the DP's 0-1000 scale."""
    colour_code = 'colour_data_v2' if searchCode('colour_data_v2', function) else 'colour_data'

    if uses_control_data(function):
        # Send everything in one 'DP instruction': this firmware only applies
        # a colour when switch, work mode and colour arrive together, and this
        # avoids several separate TCP connections for one colour choice.
        commands = []
        if switch:
            commands.append((switch, True))
        if work_mode and searchCode('work_mode', function):
            commands.append(('work_mode', work_mode))

        # Build `colour_data` and `control_data` from exactly the same h/s/v.
        # That way the log line can prove both DPs carry the same colour, and
        # a brightness-only change can reproduce the value the device reported
        # itself byte for byte (issue #237).
        packed_colour = None
        if searchCode(colour_code, function):
            packed_colour = _pack_colour_value(dev_id, function, h, s, v)[0]
            commands.append((colour_code, packed_colour))

        payload = control_data_payload(h=h, s=s, v=v, bright=bright,
                                       temperature=temperature)
        Debug(device=dev_id, event='command',
              message=f"control_data payload: {payload} "
                      f"(colour_data={packed_colour}, h={h} s={s} v={v} "
                      f"bright={bright} temp={temperature} mode={work_mode})")
        commands.append(('control_data', payload))
        SendCommandsTuya(dev_id, commands)
        return

    if switch:
        SendCommandTuya(dev_id, switch, True)
    if work_mode and searchCode('work_mode', function):
        SendCommandTuya(dev_id, 'work_mode', work_mode)
    if searchCode(colour_code, function):
        SendCommandTuya(dev_id, colour_code, {'h': h, 's': s, 'v': v})

def onHandleThread(startup, local, target_dev_id=None, force_cloud=False):
    global tuya, devs, properties, dps_map, result, product_id, TuyaError
    global last_update, last_ip_scan, localtuya, testdata
    global cloud_status_cache, cloud_status_time, cloud_attempt_time
    global FunctionProperties, StatusProperties, ResultValue, dev_type, line
    global synctime, ip_scan_interval

    try:
        # INIT (startup only)
        if startup and not local:
            Log(event="startup", message='Initializing Tuya plugin')

            last_update = 0
            last_ip_scan = 0

            devs = []
            snap = []
            ResultValue = []
            properties = {}
            dps_map = {}
            result = {}
            localtuya = {}
            cloud_status_cache = {}
            cloud_status_time = {}
            cloud_attempt_time = {}
            online = True
            TuyaError = None
            line = 0

            try:
                synctime = int(Parameters.get('Mode3') or 900)
            except (ValueError, TypeError):
                synctime = 900
            try:
                ip_scan_interval = int(Parameters.get('Mode4') or 86400)
            except (ValueError, TypeError):
                ip_scan_interval = 86400

            if not fulllocal:
                # Cloud init
                Log(event='cloud-init', message='Cloud mode: fetching device data from Tuya cloud')
                if 'tuya' not in globals():
                    try:
                        tuya = tinytuya.Cloud(
                            apiRegion=Parameters['Mode1'],
                            apiKey=Parameters['Username'],
                            apiSecret=Parameters['Password'],
                            apiDeviceID=Parameters['Mode2']
                        )
                        # The constructor already fetched a token (one request);
                        # every request after this is counted by the wrapper
                        _usage_count('api')
                        _count_cloud_calls(tuya)
                    except Exception as e:
                        Error(event="cloud-init", message=f"Tuya initialization failed: {e}")
                        return

                # Stop script immediately if Tuya reports an error
                if hasattr(tuya, 'error') and tuya.error:
                    error_msg = tuya.error.get('Payload', tuya.error)
                    Error(event="cloud-init", message=f"Tuya API error: {error_msg}")
                    return

                tuya.use_old_device_list = True
                tuya.new_sign_algorithm = True

                # Fetch devices
                devs = None
                last_error = None
                for attempt in range(4):
                    try:
                        result_devs = tuya.getdevices()
                        # On failure tinytuya returns an error dict like
                        # {"Error": "...", "Err": "...", "Payload": ...}
                        # instead of raising, so detect and retry on that too.
                        if isinstance(result_devs, dict):
                            last_error = result_devs.get('Payload', result_devs.get('Error', result_devs))
                            Error(event="cloud-init", message=f"Tuya cloud returned an error (attempt {attempt + 1}/4), retrying... ({last_error})")
                            time.sleep(1)
                            continue
                        if result_devs:
                            devs = result_devs
                            break
                    except Exception as e:
                        last_error = e
                        Error(event="cloud-init", message=f"getdevices() raised an exception (attempt {attempt + 1}/4), retrying... ({e})")
                        time.sleep(1)

                if not devs:
                    raise Exception(f'No device data returned from Tuya cloud: {last_error}')

                Log(event="cloud-init", message=f'Successfully fetched {len(devs)} device(s) from Tuya cloud')
                devs = _drop_ignored_devices(devs)
                for dev in devs:
                    Log(event="cloud-init", message=f"  - Device: {dev.get('name', 'Unknown')} (ID: {dev.get('id', 'Unknown')})")

                # Fetch schemas
                for dev in devs:
                    dev_id = dev.get('id')
                    dev_name = dev.get('name', 'Unknown')

                    try:
                        props = tuya.getproperties(dev_id).get('result', {})
                        if not isinstance(props, dict):
                            props = {}
                        props.setdefault('functions', [])
                        props.setdefault('status', [])
                        # getproperties() does not always include category/product info;
                        # keep the device-list metadata as fallback so type checks stay correct.
                        if not props.get('category') and dev.get('category'):
                            props['category'] = dev.get('category')
                        if not props.get('product_id') and dev.get('product_id'):
                            props['product_id'] = dev.get('product_id')
                        if not props.get('product_name') and dev.get('product_name'):
                            props['product_name'] = dev.get('product_name')
                        properties[dev_id] = props

                        result[dev_id] = tuya.getstatus(dev_id).get('result', {})

                        dps_map.setdefault(dev_id, {'by_code': {}, 'by_id': {}})
                        schema = tuya.getdps(dev_id)
                        if isinstance(schema, dict) and schema.get('success'):
                            result_obj = schema.get('result') or {}
                            for f in (result_obj.get('status') or []):
                                code = f.get('code')
                                dp_id = f.get('dp_id')
                                if code is None or dp_id is None:
                                    continue
                                dps_map[dev_id]['by_code'][code] = dp_id
                                dps_map[dev_id]['by_id'][dp_id] = code
                        # The device model names the DPs getdps leaves out, so a local status no longer
                        # arrives with dp_ids the plugin has to drop as unknown
                        for dp_id, code in DeviceModelMapping(dev_id).items():
                            if dp_id not in dps_map[dev_id]['by_id']:
                                Debug(event='debug', message=f"Device model adds dp_id {dp_id} = {code} for {dev_name} ({dev_id})")
                                dps_map[dev_id]['by_id'][dp_id] = code
                                dps_map[dev_id]['by_code'].setdefault(code, dp_id)
                        Debug(event='debug', message=f"Fetched properties for {dev_name} ({dev_id}): {len(properties.get(dev_id, {}).get('functions', []))} functions, {len(properties.get(dev_id, {}).get('status', []))} status items")
                    except Exception as e:
                        Error(event='error', message=f"Failed to fetch properties for {dev_name} ({dev_id}): {e}")
            elif fulllocal:
                Log(event='fulllocal', message='Full local mode: loading device data from files')
                with open(Parameters['HomeFolder'] + '/tuya-raw.json') as dFile:
                    raw = json.load(dFile)

                devs = raw.get('result', [])
                devs = _drop_ignored_devices(devs)
                Debug(event='debug', message=f"Loading {len(devs)} devices from tuya-raw.json")

                with open(Parameters['HomeFolder'] + '/snapshot.json') as eFile:
                    raw = json.load(eFile)
                snap = raw.get('devices', [])

                for dev in devs:
                    dev_id = dev['id']

                    if not dev.get('mapping'):
                        Error(event='error', message=f"!! Warning Mapping data is missing for {dev.get('name', 'Unknown')} ({dev_id}) !!")
                        continue

                    # ensure properties entry exists
                    properties.setdefault(dev_id, {'functions': [], 'status': []})
                    localtuya.setdefault(dev_id, {})

                    # fix mismatched fieldsproperties
                    dev['results'] = dev['status']
                    dev.pop('status', None)
                    dev['key'] = dev['local_key']
                    dev.pop('local_key', None)
                    for snap_dev in snap:
                        if snap_dev.get('id') == dev_id:
                            dev['ip'] = snap_dev.get('ip', dev.get('ip', '127.0.0.1'))
                            dev['version'] = snap_dev.get('ver', '3.3')
                            break
                    # mapping => functions/status
                    schema_list = []
                    for item in dev.get('mapping', {}).values():
                        raw_values = item.get('values', {})

                        if isinstance(raw_values, str):
                            # values is already JSON-string → normalize first
                            try:
                                raw_values = json.loads(raw_values)
                            except json.JSONDecodeError:
                                raw_values = {}

                        values_json = json.dumps(
                            raw_values,
                            ensure_ascii=False,
                            separators=(',', ':')
                        )

                        schema_list.append({
                            'code': item['code'],
                            'desc': values_json,
                            'name': '',
                            'type': item['type'],
                            'values': values_json
                        })
                    properties[dev_id] = dev

                    properties[dev_id]['functions'] = schema_list
                    properties[dev_id]['status'] = schema_list
                    dev['functions'] = schema_list
                    dev['status'] = schema_list

                    # DPS map (offline replacement for tuya.getdps)
                    dps_map.setdefault(dev_id, {'by_code': {}, 'by_id': {}})
                    for dp_id, item in dev.get('mapping', {}).items():
                        dp_id = int(dp_id)
                        code = item['code']
                        dps_map[dev_id]['by_code'][code] = dp_id
                        dps_map[dev_id]['by_id'][dp_id] = code

                    # remove unused fields
                    dev.pop('mapping', None)

                    # status values
                    result[dev_id] = dev['results']

                    localtuya[dev_id] = dev

                    # Debug(event='debug', message=f"Convert {json.dumps(devs, indent=2)}")
                    # Debug(event='debug', message=f"Localtuya {localtuya}")
                    # Debug(event='debug', message=f"Loaded device {dev} from snapshot")
                    # Debug(event='debug', message=f"Loaded device {dev_id} with properties {properties[dev_id]} and result {result[dev_id]}")

            # Active testdata loop
            if testdata:
                tuya = DomoticzEx.Log
                # Devices
                with open(Parameters['HomeFolder'] + '/debug_devices.json') as dFile:
                    devs = json.load(dFile)
                devs = _drop_ignored_devices(devs)

                # Functies / status
                properties = {}

                with open(Parameters['HomeFolder'] + '/debug_functions.json') as fFile:
                    raw_functions = json.load(fFile)

                # One fixture schema can only describe one device. Only the
                # devices that actually have a matching schema take part in
                # the testdata run, so a leftover fixture can never build
                # another device type's units on this device (issue #232/#236).
                schema_map = _testdata_schema_map(devs, raw_functions)
                devs = [dev for dev in devs if dev.get('id') in schema_map]

                for dev in devs:
                    dev_id = dev['id']
                    properties[dev_id] = schema_map[dev_id]

                    if not properties[dev_id].get('functions'):
                        Error(event='error', message=f"!! Warning Functions data is missing for {dev.get('name', 'Unknown')} ({dev_id}) !!")

                    if not properties[dev_id].get('status'):
                        Error(event='error', message=f"!! Warning Status data is missing for {dev.get('name', 'Unknown')} ({dev_id}) !!")
            # Initial local scan
            if not testdata and not fulllocal:
                scan_start = time.time()
                try:
                    Log(event='ip-scan', message='Initial Tuya IP scan, Please wait...')
                    localtuya = tinytuya.deviceScan(verbose=False, maxretry=None, byID=True)
                    last_ip_scan = time.time()
                    _log_local_scan_results(localtuya, devs, 'Initial Tuya IP scan', elapsed=time.time() - scan_start)
                except Exception as e:
                    localtuya = {}
                    _log_local_scan_results(localtuya, devs, 'Initial Tuya IP scan', elapsed=time.time() - scan_start, scan_error=e)

        # Periodic IP scan
        if (not startup and not testdata and ip_scan_interval > 0 and time.time() - last_ip_scan > ip_scan_interval) and not fulllocal :
            scan_start = time.time()
            try:
                Log(event='ip-scan', message='Periodic Tuya IP scan, Please wait...')
                localtuya = tinytuya.deviceScan(verbose=False, maxretry=None, byID=True)
                last_ip_scan = time.time()
                _log_local_scan_results(localtuya, devs, 'Periodic Tuya IP scan', elapsed=time.time() - scan_start)
            except Exception as e:
                _log_local_scan_results(localtuya, devs, 'Periodic Tuya IP scan', elapsed=time.time() - scan_start, scan_error=e)

        # Keep a LAN connection open to every device the scan found
        if local and not testdata and not fulllocal:
            start_local_listeners()

        # Proactive ping loop for battery WiFi devices to wake them up
        if local and not testdata and not fulllocal:
            for dev in (devs or []):
                dev_id = dev.get('id')
                if not dev_id:
                    continue

                # A device with an open connection is awake and reporting, nothing to wake up
                if dev_id in local_listeners and local_listeners[dev_id].connected:
                    continue

                # Check if WiFi device and has battery
                connect_type = dev.get('connect_type', 'wifi')
                protocol = dev.get('protocol', 'wifi')
                if 'zigbee' in str(connect_type).lower() or 'zigbee' in str(protocol).lower():
                    continue

                # Check battery status
                StatusProperties = properties.get(dev_id, {}).get('status', [])
                if not is_battery_device(StatusProperties):
                    continue

                # Try to ping battery device
                if dev_id in localtuya and localtuya[dev_id].get('ip', '') != '':
                    try:
                        Debug(event='debug', message=f"Pinging battery device {dev.get('name', 'Unknown')} ({dev_id}) at {localtuya[dev_id].get('ip')}")
                        d = tinytuya.Device(
                            dev_id,
                            localtuya[dev_id].get('ip'),
                            dev.get('key', ''),
                            version=localtuya[dev_id].get('version', '3.3')
                        )
                        d.socketRetryLimit = 1
                        d.socketRetryDelay = 1
                        if hasattr(d, 'set_socketTimeout'):
                            d.set_socketTimeout(2)

                        # Send ping
                        ping_result = d.status()
                        if isinstance(ping_result, dict) and ping_result:
                            _log_local_message(dev_id, 'status reply to wake-up ping', ping_result)
                            if ping_result and isinstance(ping_result, dict) and 'dps' in ping_result:
                                Log(event='log', message=f"Battery device {dev.get('name', 'Unknown')} ({dev_id}) responded - woken up successfully")
                                MergeLocalDps(dev_id, ping_result['dps'], result.get(dev_id) or [])
                        else:
                            Debug(event='debug', message=f"Battery device {dev.get('name', 'Unknown')} ({dev_id}) no valid response")
                    except Exception as e:
                        Debug(event='debug', message=f"Ping to battery device {dev.get('name', 'Unknown')} ({dev_id}) failed: {e}")

        # Main loop

        for dev in devs:
            if dev.get('id') in orphaned_devices:
                continue
            # When triggered by a Pulsar push event, only process that one
            # device instead of the full device list -- everything below
            # this point is untouched, so the realtime path always agrees
            # exactly with the regular poll path.
            if target_dev_id and dev.get('id') != target_dev_id:
                continue

            # Zigbee filtering - only support WiFi devices
            connect_type = dev.get('connect_type', 'wifi')
            protocol = dev.get('protocol', 'wifi')
            if 'zigbee' in str(connect_type).lower() or 'zigbee' in str(protocol).lower():
                Error(event='error', message=f"!! Device '{dev.get('name', 'Unknown')}' ({dev.get('id', 'Unknown')}) is Zigbee - NOT SUPPORTED. Only WiFi devices are supported.")
                continue

            # Default values (offline-safe)
            t = 0
            reading_dev = dev.get('id')
            StatusProperties   = properties.get(dev['id'], {}).get('status', [])
            FunctionProperties = properties.get(dev['id'], {}).get('functions', [])
            ResultValue        = result.get(dev['id'], [])
            product_id         = getConfigItem(dev['id'], 'product_id') or dev.get('product_id') or ''
            category           = properties.get(dev['id'], {}).get('category') or dev.get('category') or 'unknown'
            dev_name           = dev.get('name', 'Unknown Device')
            dev_product_name   = properties.get(dev['id'], {}).get('product_name') or dev.get('product_name', 'Unknown Device')
            dev_type           = DeviceType(category, product_id, dev_product_name)
            dev_id             = dev.get('id', 'Unknown ID')
            is_ir_device       = dev_type in ('smartir', 'infrared', 'infrared_ac')
            online             = False
            now = time.time()

            if isinstance(StatusProperties, str):
                StatusProperties = json.loads(StatusProperties)
            if isinstance(FunctionProperties, str):
                FunctionProperties = json.loads(FunctionProperties)
            if isinstance(ResultValue, str):
                ResultValue = json.loads(ResultValue)

            # A device that Domoticz no longer has any unit for (deleted in
            # Setup > Devices) cannot be read or updated. Skip it before the
            # LAN/cloud read so it does not keep costing cloud calls or spam
            # "Device read failed". Only during normal polling: on startup the
            # creation block below may still (re)create its units.
            if not startup and _skip_removed_in_domoticz(dev_id):
                continue

            # LOCAL FIRST
            try:
                if is_ir_device:
                    # IR controllers have no local status to read. Keep whatever
                    # the cloud last gave them; do not touch the LAN.
                    Debug(event='debug', message=f"IR device {dev['name']} id {dev['id']}: skipping local status, IR controllers have no local state")
                    ResultValue, online = CloudFallback(dev_id, dev['name'], now)

                elif testdata:
                    Debug(event='debug', message=f"Testdata mode: loading status for device {dev['name']} id {dev['id']}")
                    with open(Parameters['HomeFolder'] + '/debug_result.json') as rFile:
                        rData = json.load(rFile)
                        ResultValue = rData['result']
                        t = rData['t']
                    online = True
                elif local:
                    listener = local_listeners.get(dev_id)
                    if listener is not None and listener.connected:
                        Debug(event='debug', message=f"Local connection to device {dev['name']} id {dev['id']} is open, using what it reported")
                        ResultValue = MergeLocalDps(dev_id, listener.values(), ResultValue)
                        online = True

                    elif dev_id in localtuya and localtuya[dev_id].get('ip', '') != '':
                        Debug(event='debug', message=f"Local connection to device {dev['name']} id {dev['id']} using IP {localtuya[dev_id].get('ip', 'unknown')} and version {localtuya[dev_id].get('version', 'unknown')}")
                        # If this device recently failed to answer, give it a
                        # UDP nudge first: the first connect after a failure
                        # has a high chance of hitting the TCP listener while
                        # it is still closed.
                        if _local_failures.get(dev_id, {}).get('errors'):
                            _wake_device(dev_id)
                        d = tinytuya.Device(dev_id, localtuya[dev_id].get('ip'), dev['key'], version=localtuya.get(dev_id, {}).get('version', '3.3'))
                        d.socketRetryLimit = 1
                        d.socketRetryDelay = 1
                        status = d.status()
                        if isinstance(status, dict) and status:
                            _log_local_message(dev_id, 'status reply, single query', status)
                        if status and isinstance(status, dict) and 'dps' in status and 'Error' not in status and 'Err' not in status:
                            online = True
                            ResultValue = MergeLocalDps(dev_id, status['dps'], ResultValue)
                        else:
                            Debug(event='debug', message=f"[LOCAL] No valid status for device {dev['name']} id {dev['id']}, falling back to cloud")
                            # Fall back to cloud instead of online=False. This is
                            # specifically for protocol 3.4 devices to show correct
                            # online/offline status. Rate-limited by CloudFallback()
                            # so a device with no local connection is not read on
                            # every heartbeat.
                            ResultValue, online = CloudFallback(dev_id, dev['name'], now)

                    else:
                        # No local option: fall back to cloud, otherwise the device
                        # will incorrectly stay on TimedOut=1 (was the behavior
                        # before this branch). This is specifically for protocol
                        # 3.4 devices to show correct online/offline status.
                        # Rate-limited by CloudFallback() so a device with no
                        # local connection is not read on every heartbeat.
                        Debug(event='debug', message=f"No local connection possible for {dev['name']} id {dev['id']}, falling back to cloud")
                        ResultValue, online = CloudFallback(dev_id, dev['name'], now)

                elif ((not local and not startup) or (not fulllocal)):
                    # Do not move the global poll clock for a targeted single-device read
                    # (Pulsar/refresh); only a regular full poll defines the poll schedule.
                    if not target_dev_id:
                        last_update = time.time()
                    if LocalCovered(dev_id, dev['name']) == []:
                        # The open local connection already has everything this device's units read
                        ResultValue = result.get(dev_id) or []
                        online = True
                    else:
                        last_cloud = cloud_status_time.get(dev_id, 0)
                        last_attempt = cloud_attempt_time.get(dev_id, 0)
                        last_seen = last_attempt or last_cloud
                        # Targeted cloud reads (Pulsar/refresh) are rate-limited per device.
                        # This prevents "chatty" sensors (e.g. heaters reporting temperature
                        # often) from consuming cloud credits with one API call per push.
                        # Manual RefreshDevice() uses force_cloud=True to bypass this.
                        if (not force_cloud) and target_dev_id and (now - last_seen < synctime):
                            held = result.get(dev_id)
                            if not isinstance(held, list):
                                held = []
                            Debug(device=dev_id, name=dev_name, event="cloud poll",
                                  message=f"skipped: {int(now - last_seen)}s since last cloud read/attempt, interval is {synctime}s (holding last value)")
                            ResultValue = held
                            online = True
                        else:
                            Debug(event='debug', message=f"Cloud connection to device {dev['name']} id {dev['id']} synctime {now - last_seen}")
                            # Record attempt before the call so failed calls still respect the interval.
                            cloud_attempt_time[dev_id] = now
                            try:
                                cloud = tuya.getstatus(dev_id)
                                cloud_status = _valid_cloud_status(cloud)
                                if cloud_status is None:
                                    Debug(device=dev_id, name=dev_name, event="cloud poll",
                                          message=f"API error/empty response {cloud}")
                                    online = False
                                    # Do not update last-success timestamp or cached result:
                                    # keep last good readings. Attempt timestamp prevents a retry storm.
                                    ResultValue = result.get(dev_id) or []
                                    if not isinstance(ResultValue, list):
                                        ResultValue = []
                                else:
                                    online = True
                                    cloud_status_time[dev_id] = now
                                    # Merge fresh cloud values into the cache so partial DP lists
                                    # and local-only entries are preserved.
                                    ResultValue = _merge_cloud_status(dev_id, cloud_status)
                                    _cloud_orphan_candidates.pop(dev_id, None)
                            except Exception as e:
                                online = False
                                _note_cloud_error(dev_id, dev['name'], e)
                                # Keep last good readings on transient exceptions.
                                ResultValue = result.get(dev_id) or []
                                if not isinstance(ResultValue, list):
                                    ResultValue = []
                else:
                    Debug(event='debug', message=f"Skipping status fetch for device {dev['name']} id {dev['id']} in full local mode")
                    online = False

                # Debug(event='debug', message=f"Device {dev["name"]} is online = {online}')
                # Debug(event='debug', message=f"Device {dev["name"]} id {dev["id"]} FunctionProperties={properties[dev["id"]]["functions"]}')
                # Debug(event='debug', message=f"Device {dev["name"]} id {dev["id"]} StatusProperties={properties[dev["id"]]["status"]}')
                # Debug(event='debug', message=f"Device {dev["name"]} id {dev["id"]} ResultValue={result[dev["id"]]}')
                # Debug(event='debug', message=f"Device {dev["name"]} id {dev["id"]} DPSMap={dps_map[dev_id]}')

            except Exception as err:
                # Device unreachable fallback
                ResultValue = []
                Error(event='error', message=f"Error line {sys.exc_info()[-1].tb_lineno}")
                Debug(event='debug', message=f"handleThread: {err} line {sys.exc_info()[-1].tb_lineno}")

            # Create devices
            if startup:
                # if not Devices and ba:
                #     Log(event='handle', message='Device data not initialized, skipping onHandleThread')
                #     return
                try:
                    deviceinfo = localtuya.get(dev_id, {'ip': '127.0.0.1', 'version': 'unknown'})
                    product_id = getConfigItem(dev_id, 'product_id') or ''
                    if dev_type in ('light', 'fanlight', 'pirlight') and createDevice(dev_id, 1):
                        main_subtype = 4  # Default subtype for RGBWW

                        if (searchCode('switch_led', StatusProperties) or searchCode('led_switch', StatusProperties)) and searchCode('work_mode', StatusProperties) and (searchCode('colour_data', StatusProperties) or searchCode('colour_data_v2', StatusProperties)) and (searchCode('temp_value', StatusProperties) or searchCode('temp_value_v2', StatusProperties)) and (searchCode('bright_value', StatusProperties) or searchCode('bright_value_v2', StatusProperties)):
                            Log(event='create', message='Create device Light RGBWW')
                            DomoticzEx.Unit(Name=dev['name'], DeviceID=dev_id, Unit=1, Type=241, Subtype=4, Switchtype=7, Used=1).Create()
                            main_subtype = 4
                        elif (searchCode('switch_led', StatusProperties) or searchCode('led_switch', StatusProperties)) and 'dc' == str(properties[dev_id]['category']) and searchCode('work_mode', StatusProperties) and (searchCode('colour_data', StatusProperties) or searchCode('colour_data_v2', StatusProperties)):
                            Log(event='create', message='Create device Light Stringlight')
                            DomoticzEx.Unit(Name=dev['name'], DeviceID=dev_id, Unit=1, Type=241, Subtype=4, Switchtype=7, Used=1).Create()
                            main_subtype = 4
                        elif (searchCode('switch_led', StatusProperties) or searchCode('led_switch', StatusProperties)) and searchCode('work_mode', StatusProperties) and (searchCode('colour_data', StatusProperties) or searchCode('colour_data_v2', StatusProperties)) and (not searchCode('temp_value', StatusProperties) or not searchCode('temp_value_v2', StatusProperties)) and (searchCode('bright_value', StatusProperties) or searchCode('bright_value_v2', StatusProperties)):
                            Log(event='create', message='Create device Light RGBW')
                            DomoticzEx.Unit(Name=dev['name'], DeviceID=dev_id, Unit=1, Type=241, Subtype=1, Switchtype=7, Used=1).Create()
                            main_subtype = 1
                        elif (searchCode('switch_led', StatusProperties) or searchCode('led_switch', StatusProperties)) and searchCode('work_mode', StatusProperties) and (searchCode('colour_data', StatusProperties) or searchCode('colour_data_v2', StatusProperties)) and not (searchCode('temp_value', StatusProperties) or searchCode('temp_value_v2', StatusProperties)) and not (searchCode('bright_value', StatusProperties) or searchCode('bright_value_v2', StatusProperties)):
                            Log(event='create', message='Create device Light RGB (no brightness)')
                            DomoticzEx.Unit(Name=dev['name'], DeviceID=dev_id, Unit=1, Type=241, Subtype=2, Switchtype=7, Used=1).Create()
                            main_subtype = 2
                        elif (searchCode('switch_led', StatusProperties) or searchCode('led_switch', StatusProperties)) and not searchCode('work_mode', StatusProperties) and (searchCode('colour_data', StatusProperties) or searchCode('colour_data_v2', StatusProperties)) and (not searchCode('temp_value', StatusProperties) or not searchCode('temp_value_v2', StatusProperties)) and (searchCode('bright_value', StatusProperties) or searchCode('bright_value_v2', StatusProperties)):
                            Log(event='create', message='Create device Light RGB')
                            DomoticzEx.Unit(Name=dev['name'], DeviceID=dev_id, Unit=1, Type=241, Subtype=2, Switchtype=7, Used=1).Create()
                            main_subtype = 2
                        elif (searchCode('switch_led', StatusProperties) or searchCode('led_switch', StatusProperties)) and searchCode('work_mode', StatusProperties) and not (searchCode('colour_data', StatusProperties) or searchCode('colour_data_v2', StatusProperties)) and (searchCode('temp_value', StatusProperties) or searchCode('temp_value_v2', StatusProperties)) and (searchCode('bright_value', StatusProperties) or searchCode('bright_value_v2', StatusProperties)):
                            Log(event='create', message='Create device Light WWCW')
                            DomoticzEx.Unit(Name=dev['name'], DeviceID=dev_id, Unit=1, Type=241, Subtype=8, Switchtype=7, Used=1).Create()
                            main_subtype = 8
                        elif (searchCode('switch_led', StatusProperties) or searchCode('led_switch', StatusProperties)) and not searchCode('work_mode', StatusProperties) and not (searchCode('colour_data', StatusProperties) or searchCode('colour_data_v2', StatusProperties)) and (not searchCode('temp_value', StatusProperties) or not searchCode('temp_value_v2', StatusProperties)) and (searchCode('bright_value', StatusProperties) or searchCode('bright_value_v2', StatusProperties)):
                            Log(event='create', message='Create device Light Dimmer')
                            DomoticzEx.Unit(Name=dev['name'], DeviceID=dev_id, Unit=1, Type=241, Subtype=3, Switchtype=7, Used=1).Create()
                            main_subtype = 3
                        elif (searchCode('switch_led', StatusProperties) or searchCode('led_switch', StatusProperties)) and not searchCode('work_mode', StatusProperties) and not (searchCode('colour_data', StatusProperties) or searchCode('colour_data_v2', StatusProperties)) and (not searchCode('temp_value', StatusProperties) or not searchCode('temp_value_v2', StatusProperties)) and (not searchCode('bright_value', StatusProperties) or not searchCode('bright_value_v2', StatusProperties)):
                            Log(event='create', message='Create device Light On/Off')
                            DomoticzEx.Unit(Name=dev['name'], DeviceID=dev_id, Unit=1, Type=244, Subtype=73, Switchtype=7, Used=1).Create()
                            main_subtype = 73
                        elif (searchCode('switch_led', StatusProperties) or searchCode('led_switch', StatusProperties)):
                            Log(event='create', message='Create device Light On/Off (Unknown Light Device)')
                            DomoticzEx.Unit(Name=f"{dev['name']} (Unknown Light Device)", DeviceID=dev_id, Unit=1, Type=244, Subtype=73, Switchtype=7, Used=1).Create()
                            main_subtype = 73
                        # elif not (searchCode('switch_led', StatusProperties) or searchCode('led_switch', StatusProperties)):
                        #     deleteDevice(dev_id,1)

                    # Multi-LED support for draw_tool (4Lights)
                    if searchCode('led_number_set', StatusProperties):
                        led_count = StatusDeviceTuya('led_number_set')
                        white_type = detect_white_channel_type(dev_id)
                        Log(event='log', message=f"Multi-LED: Detected {led_count} LEDs, type: {white_type}")

                        # Create or update devices for each LED
                        for i in range(1, led_count + 1):
                            # Calculate unit number (starting from 11 to avoid conflicts with main device at unit 1)
                            unit_number = 10 + i

                            # Check if device already exists
                            if createDevice(dev_id, unit_number):
                                # Create new device for this LED
                                Log(event='log', message=f'Create device LED {i} of {led_count}, type: {white_type}')

                                # Use same type/subtype as main device
                                if main_subtype == 73:  # On/Off type
                                    DomoticzEx.Unit(
                                        Name=f"{dev['name']} LED {i}",
                                        DeviceID=dev_id,
                                        Unit=unit_number,
                                        Type=244,
                                        Subtype=main_subtype,
                                        Switchtype=7,
                                        Used=1
                                    ).Create()
                                else:  # Light types (RGB, RGBW, etc.)
                                    DomoticzEx.Unit(
                                        Name=f"{dev['name']} LED {i}",
                                        DeviceID=dev_id,
                                        Unit=unit_number,
                                        Type=241,
                                        Subtype=main_subtype,
                                        Switchtype=7,
                                        Used=1
                                    ).Create()

                        Log(event='log', message=f"Multi-LED: Created {led_count} LED devices starting from unit 11, type: {white_type}")

                    if dev_type == 'dimmer':
                        if  createDevice(dev_id, 1) and searchCode('switch_led_1', FunctionProperties) and not searchCode('switch_led_2', FunctionProperties):
                            Log(event='create', message='Create device Dimmer')
                            DomoticzEx.Unit(Name=dev['name'], DeviceID=dev_id, Unit=1, Type=241, Subtype=3, Switchtype=7, Used=1).Create()
                        # elif not createDevice(dev_id, 1) and not searchCode('switch_led_1', FunctionProperties) and not searchCode('switch_led_2', FunctionProperties):
                        #     deleteDevice(dev_id,1)
                        if searchCode('switch_led_2', FunctionProperties):
                            if createDevice(dev_id, 1):
                                DomoticzEx.Unit(Name=f"{dev['name']} (Dimmer 1)", DeviceID=dev_id, Unit=1, Type=241, Subtype=3, Switchtype=7, Used=1).Create()
                            # elif not createDevice(dev_id, 1) and not searchCode('switch_led_1', FunctionProperties):
                            #     deleteDevice(dev_id,1)
                            if createDevice(dev_id, 2):
                                DomoticzEx.Unit(Name=f"{dev['name']} (Dimmer 2)", DeviceID=dev_id, Unit=2, Type=241, Subtype=3, Switchtype=7, Used=1).Create()
                            # elif not createDevice(dev_id, 2) and not searchCode('switch_led_2', FunctionProperties):
                            #     deleteDevice(dev_id,2)

                    if dev_type in ('switch', 'switch/sensor'):
                        # A leftover Text placeholder on Unit 1 (created by an
                        # older plugin version for a device it did not know
                        # yet) blocks createDevice(dev_id, 1) forever, so the
                        # real switch is never created. Convert it in place.
                        if not searchCode('switch_2', FunctionProperties) and (searchCode('switch_1', FunctionProperties) or searchCode('switch', FunctionProperties) or searchCode('switch_on', FunctionProperties)):
                            repairTextPlaceholder(dev_id, 1, dev['name'])
                        if  createDevice(dev_id, 1) and (searchCode('switch_1', FunctionProperties) or searchCode('switch', FunctionProperties) or searchCode('switch_on', FunctionProperties)) and not searchCode('switch_2', FunctionProperties):
                            Log(event='create', message='Create device Switch')
                            DomoticzEx.Unit(Name=dev['name'], DeviceID=dev_id, Unit=1, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if searchCode('switch_2', FunctionProperties):
                            Log(event='create', message='Create device Switch')
                            if createDevice(dev_id, 1):
                                DomoticzEx.Unit(Name=f"{dev['name']} (Switch 1)", DeviceID=dev_id, Unit=1, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                            if createDevice(dev_id, 2):
                                DomoticzEx.Unit(Name=f"{dev['name']} (Switch 2)", DeviceID=dev_id, Unit=2, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        for unit in range(3, 10):
                            if createDevice(dev_id, unit) and searchCode(f"switch_{unit}", FunctionProperties):
                                DomoticzEx.Unit(Name=f"{dev['name']} (Switch {unit})", DeviceID=dev_id, Unit=unit, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev_id, 11) and ((searchCode('cur_current', StatusProperties) and get_unit('cur_current', StatusProperties) == 'A') or searchCode('phase_a', StatusProperties)):
                            DomoticzEx.Unit(Name=f"{dev['name']} (A)", DeviceID=dev_id, Unit=11, Type=243, Subtype=23, Used=1).Create()
                        if createDevice(dev_id, 12) and (searchCode('cur_power', StatusProperties) or searchCode('phase_a', StatusProperties)):
                            DomoticzEx.Unit(Name=f"{dev['name']} (W)", DeviceID=dev_id, Unit=12, Type=248, Subtype=1, Used=1).Create()
                        if createDevice(dev_id, 13) and (searchCode('cur_voltage', StatusProperties) or searchCode('phase_a', StatusProperties)):
                            DomoticzEx.Unit(Name=f"{dev['name']} (V)", DeviceID=dev_id, Unit=13, Type=243, Subtype=8, Used=1).Create()
                        if createDevice(dev_id, 14) and (searchCode('cur_power', StatusProperties) or searchCode('phase_a', StatusProperties)):
                            DomoticzEx.Unit(Name=f"{dev['name']} (kWh)", DeviceID=dev_id, Unit=14, Type=243, Subtype=29, Used=1).Create()
                            #UpdateDomoticz(dev_id, 14, '0;0', 0, 0, 1)
                        if createDevice(dev_id, 15) and (searchCode('cur_current', StatusProperties) and get_unit('cur_current', StatusProperties) == 'mA' or searchCode('leakage_current', StatusProperties)):
                            options = {}
                            options['Custom'] = '1;mA'
                            DomoticzEx.Unit(Name=f"{dev['name']} (mA)", DeviceID=dev_id, Unit=15, Type=243, Subtype=31, Options=options, Used=1).Create()
                        if createDevice(dev_id, 16) and searchCode('temp_current', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Temperature)", DeviceID=dev_id, Unit=16, Type=80, Subtype=5, Used=1).Create()
                        if createDevice(dev_id, 17) and (searchCode('out_power', StatusProperties) or searchCode('phase_a', StatusProperties)):
                            DomoticzEx.Unit(Name=f"{dev['name']} outpower (W)", DeviceID=dev_id, Unit=17, Type=248, Subtype=1, Used=1).Create()
                        if createDevice(dev_id, 18) and (searchCode('out_power', StatusProperties) or searchCode('phase_a', StatusProperties)):
                            DomoticzEx.Unit(Name=f"{dev['name']} outpower (kWh)", DeviceID=dev_id, Unit=18, Type=243, Subtype=29, Used=1).Create()
                        if createDevice(dev_id, 19) and (searchCode('power_a', StatusProperties)):
                            DomoticzEx.Unit(Name=f"{dev['name']} Reverse A(kWh)", DeviceID=dev_id, Unit=19, Type=243, Subtype=29, Used=1).Create()
                        if createDevice(dev_id, 20) and (searchCode('power_a', StatusProperties)):
                            DomoticzEx.Unit(Name=f"{dev['name']} Forward A(kWh)", DeviceID=dev_id, Unit=20, Type=243, Subtype=29, Used=1).Create()
                        if createDevice(dev_id, 21) and (searchCode('power_b', StatusProperties)):
                            DomoticzEx.Unit(Name=f"{dev['name']} Reverse B(kWh)", DeviceID=dev_id, Unit=21, Type=243, Subtype=29, Used=1).Create()
                        if createDevice(dev_id, 22) and (searchCode('power_b', StatusProperties)):
                            DomoticzEx.Unit(Name=f"{dev['name']} Forward B(kWh)", DeviceID=dev_id, Unit=22, Type=243, Subtype=29, Used=1).Create()
                        if createDevice(dev_id, 23) and searchCode('add_ele', StatusProperties):
                            # Real lifetime energy counter reported by the device
                            # itself (add_ele). Created inactive on purpose: Unit 14
                            # integrates cur_power over time and existing users have
                            # history/scripts on it. Enable it in Setup -> Devices
                            # when you want to compare both counters.
                            Log(event='create', message='Create device kWh total')
                            DomoticzEx.Unit(Name=f"{dev['name']} (kWh total)", DeviceID=dev_id, Unit=23, Type=243, Subtype=29, Used=0).Create()
                        if (searchCode('switch_led', FunctionProperties) and searchCode('work_mode', FunctionProperties) and searchCode('colour_data', FunctionProperties) and createDevice(dev_id, 2)):
                            Log(event='create', message='Create device Socket RGB LED')
                            DomoticzEx.Unit(Name=f"{dev['name']} (LED)", DeviceID=dev_id, Unit=2, Type=241, Subtype=1, Switchtype=7, Used=1).Create()

                    if dev_type == 'cover' and createDevice(dev_id, 1):
                        Log(event='create', message='Create device Cover')
                        if searchCode('position', StatusProperties) or searchCode('percent_control', FunctionProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Switch 1)", DeviceID=dev_id, Unit=1, Type=244, Subtype=73, Switchtype=21, Used=1).Create()
                        elif searchCode('control', FunctionProperties) or searchCode('mach_operate', FunctionProperties) or searchCode('status', FunctionProperties):
                            DomoticzEx.Unit(Name=dev['name'], DeviceID=dev_id, Unit=1, Type=244, Subtype=73, Switchtype=14, Used=1).Create()
                        else:
                            DomoticzEx.Unit(Name=dev['name'], DeviceID=dev_id, Unit=1, Type=244, Subtype=73, Switchtype=14, Used=1).Create()
                        if searchCode('position_2', StatusProperties) or searchCode('percent_control_2', FunctionProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Switch 2)", DeviceID=dev_id, Unit=2, Type=244, Subtype=73, Switchtype=21, Used=1).Create()

                    if dev_type == 'smartheatpump':
                        if createDevice(dev_id, 1) and searchCode('switch', FunctionProperties):
                            Log(event='create', message='Create device Smartheatpump')
                            DomoticzEx.Unit(Name=f"{dev['name']} (On/Off)", DeviceID=dev_id, Unit=1, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev_id, 2) and searchCode('intemp', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (INtemp)", DeviceID=dev_id, Unit=2, Type=80, Subtype=5, Used=1).Create()
                        if createDevice(dev_id, 3) and searchCode('outtemp', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (OUTtemp)", DeviceID=dev_id, Unit=3, Type=80, Subtype=5, Used=1).Create()
                        if createDevice(dev_id, 4) and searchCode('whjtemp', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (AMBtemp)", DeviceID=dev_id, Unit=4, Type=80, Subtype=5, Used=1).Create()
                        if createDevice(dev_id, 5) and searchCode('cmptemp', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (COMPRtemp)", DeviceID=dev_id, Unit=5, Type=80, Subtype=5, Used=1).Create()
                        if createDevice(dev_id, 6) and searchCode('wttemp', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (DHWtemp)", DeviceID=dev_id, Unit=6, Type=80, Subtype=5, Used=1).Create()
                        if createDevice(dev_id, 7) and searchCode('hqtemp', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (rGAStemp)", DeviceID=dev_id, Unit=7, Type=80, Subtype=5, Used=1).Create()
                        if createDevice(dev_id, 8) and searchCode('cmp_act_frep', StatusProperties):
                            options = {}
                            options['Custom'] = '1;Hz'
                            DomoticzEx.Unit(Name=f"{dev['name']} (COMPfrq)", DeviceID=dev_id, Unit=8, Type=243, Subtype=31, Options=options, Used=1).Create()
                        if createDevice(dev_id, 9) and searchCode('cmp_cur', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (COMPRcur)", DeviceID=dev_id, Unit=9, Type=243, Subtype=23, Used=1).Create()
                        if createDevice(dev_id, 10) and searchCode('dc_fan_speed', StatusProperties):
                            options = {}
                            options['Custom'] = '1;Speed'
                            DomoticzEx.Unit(Name=f"{dev['name']} (FANspeed)", DeviceID=dev_id, Unit=10, Type=243, Subtype=31, Options=options, Used=1).Create()
                        if createDevice(dev_id, 11) and searchCode('ach_stemp', StatusProperties):
                            for item in StatusProperties:
                                temp = 'ach_stemp'
                                if item['code'] == temp:
                                    the_values = json.loads(item['values'])
                                    options = {}
                                    options['ValueStep'] = get_scale(StatusProperties, temp, the_values['step'])
                                    options['ValueMin'] = get_scale(StatusProperties, temp, the_values['min'])
                                    options['ValueMax'] = get_scale(StatusProperties, temp, the_values['max'])
                                    options['ValueUnit'] = the_values['unit']
                            DomoticzEx.Unit(Name=f"{dev['name']} (HEATtemp)", DeviceID=dev_id, Unit=11, Type=242, Subtype=1, Options=options, Used=1).Create()
                        if createDevice(dev_id, 12) and searchCode('wth_stemp', StatusProperties):
                            for item in StatusProperties:
                                temp = 'wth_stemp'
                                if item['code'] == temp:
                                    the_values = json.loads(item['values'])
                                    options = {}
                                    options['ValueStep'] = get_scale(StatusProperties, temp, the_values['step'])
                                    options['ValueMin'] = get_scale(StatusProperties, temp, the_values['min'])
                                    options['ValueMax'] = get_scale(StatusProperties, temp, the_values['max'])
                                    options['ValueUnit'] = the_values['unit']
                            DomoticzEx.Unit(Name=f"{dev['name']} (DHWtemp)", DeviceID=dev_id, Unit=12, Type=242, Subtype=1, Options=options, Used=1).Create()
                        if createDevice(dev_id, 13) and searchCode('aircond_temp_diff', StatusProperties):
                            for item in StatusProperties:
                                temp = 'aircond_temp_diff'
                                if item['code'] == temp:
                                    the_values = json.loads(item['values'])
                                    options = {}
                                    options['ValueStep'] = get_scale(StatusProperties, temp, the_values['step'])
                                    options['ValueMin'] = get_scale(StatusProperties, temp, the_values['min'])
                                    options['ValueMax'] = get_scale(StatusProperties, temp, the_values['max'])
                                    options['ValueUnit'] = the_values['unit']
                            DomoticzEx.Unit(Name=f"{dev['name']} (HE/COtemp-diff)", DeviceID=dev_id, Unit=13, Type=242, Subtype=1, Options=options, Used=1).Create()
                        if createDevice(dev_id, 14) and searchCode('wth_temp_diff', StatusProperties):
                            for item in StatusProperties:
                                temp = 'wth_temp_diff'
                                if item['code'] == temp:
                                    the_values = json.loads(item['values'])
                                    options = {}
                                    options['ValueStep'] = get_scale(StatusProperties, temp, the_values['step'])
                                    options['ValueMin'] = get_scale(StatusProperties, temp, the_values['min'])
                                    options['ValueMax'] = get_scale(StatusProperties, temp, the_values['max'])
                                    options['ValueUnit'] = the_values['unit']
                            DomoticzEx.Unit(Name=f"{dev['name']} (DHWtemp-diff)", DeviceID=dev_id, Unit=14, Type=242, Subtype=1, Options=options, Used=1).Create()
                        if createDevice(dev_id, 15) and searchCode('acc_stemp', StatusProperties):
                            for item in StatusProperties:
                                temp = 'acc_stemp'
                                if item['code'] == temp:
                                    the_values = json.loads(item['values'])
                                    options = {}
                                    options['ValueStep'] = get_scale(StatusProperties, temp, the_values['step'])
                                    options['ValueMin'] = get_scale(StatusProperties, temp, the_values['min'])
                                    options['ValueMax'] = get_scale(StatusProperties, temp, the_values['max'])
                                    options['ValueUnit'] = the_values['unit']
                            DomoticzEx.Unit(Name=f"{dev['name']} (ACCtemp)", DeviceID=dev_id, Unit=15, Type=242, Subtype=1, Options=options, Used=1).Create()
                        if createDevice(dev_id, 16) and searchCode('mode', FunctionProperties):
                            for item in FunctionProperties:
                                if item['code'] == 'mode':
                                    the_values = json.loads(item['values'])
                                    mode = ['off']
                                    if item['type'] == 'Bitmap':
                                        mode.extend(the_values['label'])
                                    else:
                                        mode.extend(the_values['range'])
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                            DomoticzEx.Unit(Name=f"{dev['name']} (Mode)", DeviceID=dev_id, Unit=16, Type=244, Subtype=62, Switchtype=18, Options=options, Image=9, Used=1).Create()
                        if createDevice(dev_id, 17) and searchCode('work_mode', FunctionProperties):
                            for item in FunctionProperties:
                                if item['code'] == 'work_mode':
                                    the_values = json.loads(item['values'])
                                    mode = ['off']
                                    if item['type'] == 'Bitmap':
                                        mode.extend(the_values['label'])
                                    else:
                                        mode.extend(the_values['range'])
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                            DomoticzEx.Unit(Name=f"{dev['name']} (WorkMode)", DeviceID=dev_id, Unit=17, Type=244, Subtype=62, Switchtype=18, Options=options, Image=9, Used=1).Create()
                        if not(createDevice(dev_id, 18)):
                        # if createDevice(dev_id, 18) and searchCode('temp_current', StatusProperties):
                            # DomoticzEx.Unit(Name=dev['name'] + ' (Temperature)', DeviceID=dev_id, Unit=18, Type=80, Subtype=5, Used=1).Create()
                            Devices[dev_id].Unit['18'].delete()
                        if createDevice(dev_id, 19) and searchCode('temp_set', FunctionProperties):
                            for item in FunctionProperties:
                                temp = 'temp_set'
                                if item['code'] == temp:
                                    the_values = json.loads(item['values'])
                                    options = {}
                                    options['ValueStep'] = get_scale(StatusProperties, temp, the_values['step'])
                                    options['ValueMin'] = get_scale(StatusProperties, temp, the_values['min'])
                                    options['ValueMax'] = get_scale(StatusProperties, temp, the_values['max'])
                                    options['ValueUnit'] = the_values['unit']
                            DomoticzEx.Unit(Name=f"{dev['name']} (Thermostat)", DeviceID=dev_id, Unit=19, Type=242, Subtype=1, Options=options, Used=1).Create()
                        if not(createDevice(dev_id, 20)):
                        # if createDevice(dev_id, 20) and searchCode('water_set', FunctionProperties):
                            # for item in FunctionProperties:
                            #     temp = 'water_set'
                            #     if item['code'] == temp:
                            #         the_values = json.loads(item['values'])
                            #         options = {}
                            #         options['ValueStep'] = get_scale(StatusProperties, temp, the_values['step'])
                            #         options['ValueMin'] = get_scale(StatusProperties, temp, the_values['min'])
                            #         options['ValueMax'] = get_scale(StatusProperties, temp, the_values['max'])
                            #         options['ValueUnit'] = the_values['unit']
                            # DomoticzEx.Unit(Name=dev['name'] + ' (Water Thermostat)', DeviceID=dev_id, Unit=20, Type=242, Subtype=1, Options=options, Used=1).Create()
                            Devices[dev_id].Unit['20'].delete()
                        if createDevice(dev_id, 21) and searchCode('temp_top', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Temp Top)", DeviceID=dev_id, Unit=21, Type=80, Subtype=5, Used=1).Create()
                        if createDevice(dev_id, 22) and searchCode('temp_bottom', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Temp Bottom)", DeviceID=dev_id, Unit=22, Type=80, Subtype=5, Used=1).Create()
                        if createDevice(dev_id, 23) and searchCode('switch', FunctionProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Defrost)", DeviceID=dev_id, Unit=23, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev_id, 24) and searchCode('water_flow', StatusProperties):
                            options = {}
                            options['Custom'] = '1;L/Min'
                            DomoticzEx.Unit(Name=f"{dev['name']} (L/Min)", DeviceID=dev_id, Unit=24, Type=243, Subtype=31, Options=options, Used=1).Create()

                    if dev_type == 'thermostat' or dev_type == 'heater' or dev_type == 'heatpump':
                        temp = searchCode('temp_current', StatusProperties) or searchCode('upper_temp', StatusProperties) or searchCode('c_temperature', StatusProperties) or searchCode('TempCurrent', StatusProperties)
                        hum = searchCode('humidity_current', StatusProperties)
                        if createDevice(dev_id, 1):
                            Log(event='create', message='Create device Thermostat/heater/heatpump')
                            if searchCode('switch', FunctionProperties) or searchCode('switch_1', FunctionProperties) or searchCode('Power', FunctionProperties) or searchCode('infared_switch', FunctionProperties):
                                DomoticzEx.Unit(Name=f"{dev['name']} (Power)", DeviceID=dev_id, Unit=1, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                            else:
                                DomoticzEx.Unit(Name=f"{dev['name']} (Power)", DeviceID=dev_id, Unit=1, Type=244, Subtype=73, Switchtype=0, Image=9, Used=0).Create()
                        if createDevice(dev_id, 2) and temp:
                            DomoticzEx.Unit(Name=f"{dev['name']} (Temperature)", DeviceID=dev_id, Unit=2, Type=80, Subtype=5, Used=0 if hum else 1).Create()
                        if createDevice(dev_id, 3) and (searchCode('set_temp', FunctionProperties) or searchCode('temp_set', FunctionProperties) or searchCode('temperature_c', FunctionProperties) or searchCode('TempSet', FunctionProperties) or searchCode('target_temp', FunctionProperties)):
                            if searchCode('temp_set', FunctionProperties):
                                temp = 'temp_set'
                            elif searchCode('set_temp', FunctionProperties):
                                temp = 'set_temp'
                            elif searchCode('temperature_c', FunctionProperties):
                                temp = 'temperature_c'
                            elif searchCode('TempSet', FunctionProperties):
                                temp = 'TempSet'
                            elif searchCode('target_temp', FunctionProperties):
                                temp = 'target_temp'
                            for item in StatusProperties:
                                if item['code'] == temp:
                                    the_values = json.loads(item['values'])
                                    options = {}
                                    options['ValueStep'] = get_scale(StatusProperties, temp, the_values['step'])
                                    options['ValueMin'] = get_scale(StatusProperties, temp, the_values['min'])
                                    options['ValueMax'] = get_scale(StatusProperties, temp, the_values['max'])
                                    options['ValueUnit'] = the_values['unit']
                            DomoticzEx.Unit(Name=f"{dev['name']} (Thermostat)", DeviceID=dev_id, Unit=3, Type=242, Subtype=1, Options=options, Used=1).Create()
                        if createDevice(dev_id, 4) and (searchCode('mode', StatusProperties) or searchCode('Mode', StatusProperties)) and product_id != 'al8g1qdamyu5cfcc':
                            if dev_type == 'thermostat':
                                image = 16
                            elif dev_type == 'heater':
                                image = 15
                            else:
                                image = 7
                            for item in StatusProperties:
                                if searchCode('Mode', StatusProperties):
                                    mode = 'Mode'
                                else:
                                    mode = 'mode'
                                if item['code'] == mode:
                                    the_values = json.loads(item['values'])
                                    mode_list = []

                                    # Determine the off/standby mode
                                    if item['type'] == 'Bitmap':
                                        mode_list.extend(the_values['label'])
                                    else:
                                        mode_list.extend(the_values['range'])

                                    # Priority list for off/standby modes (from high to low priority)
                                    standby_options = ['standby', 'off', 'none', 'close', 'stop', 'idle', 'sleep', 'auto_off']

                                    # Determine the best off/standby mode
                                    standby_mode = 'off'  # Default fallback
                                    for option in standby_options:
                                        if option in mode_list:
                                            standby_mode = option
                                            break

                                    # Build the final list with standby/off mode first
                                    mode_final = [standby_mode]

                                    # Add the rest of the modes, but filter out 'standby' or 'off' if already present
                                    for mode_item in mode_list:
                                        if mode_item not in ['off', 'standby']:
                                            mode_final.append(mode_item)

                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode_final)
                                    setConfigItem(f"{dev_id}-4", {'mode': mode_final})
                                    options['SelectorStyle'] = '0' if len(mode_final) < 5 else '1'
                            DomoticzEx.Unit(Name=f"{dev['name']} (Mode)", DeviceID=dev_id, Unit=4, Type=244, Subtype=62, Switchtype=18, Options=options, Image=image, Used=1).Create()
                        if createDevice(dev_id, 5) and searchCode('window_check', FunctionProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Window check)", DeviceID=dev_id, Unit=5, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev_id, 6) and searchCode('child_lock', FunctionProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Child lock)", DeviceID=dev_id, Unit=6, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev_id, 7) and searchCode('eco', FunctionProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Eco)", DeviceID=dev_id, Unit=7, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        # elif not createDevice(dev_id, 7) and not searchCode('Eco', FunctionProperties):
                        #     deleteDevice(dev_id,7)
                        if createDevice(dev_id, 8) and searchCode('temp_floor', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Temperature)", DeviceID=dev_id, Unit=8, Type=80, Subtype=5, Used=1).Create()
                        if createDevice(dev_id, 9) and (searchCode('windspeed', StatusProperties) or searchCode('fan_level', StatusProperties) or searchCode('fan_speed_enum', StatusProperties)):
                            if searchCode('fan_level', StatusProperties):
                                wind = 'fan_level'
                            elif searchCode('fan_speed_enum', StatusProperties):
                                wind = 'fan_speed_enum'
                            else:
                                wind = 'windspeed'
                            for item in StatusProperties:
                                if item['code'] == wind:
                                    the_values = json.loads(item['values'])
                                    mode = ['off']
                                    if item['type'] == 'Bitmap':
                                        mode.extend(the_values['label'])
                                    else:
                                        mode.extend(the_values['range'])
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                                    DomoticzEx.Unit(Name=f"{dev['name']} ({wind.capitalize().replace('_', ' ')})", DeviceID=dev_id, Unit=9, Type=244, Subtype=62, Switchtype=18, Options=options, Image=7, Used=1).Create()
                        if createDevice(dev_id, 10) and hum:
                            DomoticzEx.Unit(Name=f"{dev['name']} (Humidity)", DeviceID=dev_id, Unit=10, Type=81, Subtype=1, Used=0).Create()
                        if createDevice(dev_id, 11) and ((searchCode('cur_current', StatusProperties) and get_unit('cur_current', StatusProperties) == 'A') or searchCode('phase_a', StatusProperties)):
                            DomoticzEx.Unit(Name=f"{dev['name']} (A)", DeviceID=dev_id, Unit=11, Type=243, Subtype=23, Used=1).Create()
                        if createDevice(dev_id, 12) and (searchCode('cur_power', StatusProperties) or searchCode('phase_a', StatusProperties) or searchCode('average_power', StatusProperties)):
                            DomoticzEx.Unit(Name=f"{dev['name']} (W)", DeviceID=dev_id, Unit=12, Type=248, Subtype=1, Used=1).Create()
                        if createDevice(dev_id, 13) and (searchCode('cur_voltage', StatusProperties) or searchCode('phase_a', StatusProperties)):
                            DomoticzEx.Unit(Name=f"{dev['name']} (V)", DeviceID=dev_id, Unit=13, Type=243, Subtype=8, Used=1).Create()
                        if createDevice(dev_id, 14) and (searchCode('cur_power', StatusProperties) or searchCode('phase_a', StatusProperties) or searchCode('average_power', StatusProperties)):
                            DomoticzEx.Unit(Name=f"{dev['name']} (kWh)", DeviceID=dev_id, Unit=14, Type=243, Subtype=29, Used=1).Create()
                            #UpdateDomoticz(dev_id, 14, '0;0', 0, 0, 1)
                        if createDevice(dev_id, 15) and (searchCode('cur_current', StatusProperties) and get_unit('cur_current', StatusProperties) == 'mA' or searchCode('leakage_current', StatusProperties)):
                            options = {}
                            options['Custom'] = '1;mA'
                            DomoticzEx.Unit(Name=f"{dev['name']} (mA)", DeviceID=dev_id, Unit=15, Type=243, Subtype=31, Options=options, Used=1).Create()
                        if createDevice(dev_id, 16) and temp and hum:
                            DomoticzEx.Unit(Name=f"{dev['name']} (Temperature + Humidity)", DeviceID=dev_id, Unit=16, Type=82, Subtype=5, Used=1).Create()
                        if createDevice(dev_id, 17) and searchCode('anti_bother', FunctionProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Anti bother)", DeviceID=dev_id, Unit=17, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev_id, 18) and searchCode('fault', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Fault)", DeviceID=dev_id, Unit=18, Type=243, Subtype=19, Image=13, Used=1).Create()
                        if createDevice(dev_id, 19) and searchCode('light', FunctionProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Display)", DeviceID=dev_id, Unit=19, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev_id, 20) and searchCode('baiye', FunctionProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Louver)", DeviceID=dev_id, Unit=20, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev_id, 21) and searchCode('openwindow', FunctionProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Open window detection)", DeviceID=dev_id, Unit=21, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev_id, 22) and searchCode('level', FunctionProperties):
                            for item in FunctionProperties:
                                if item['code'] == 'level':
                                    the_values = json.loads(item['values'])
                                    raw_modes = list(the_values.get('range') or the_values.get('label') or [])
                                    standby = 'off'
                                    for cand in ('off', 'standby', 'none', 'idle'):
                                        if cand in [m.lower() for m in raw_modes]:
                                            standby = cand
                                            break
                                    mode = [standby] + [m for m in raw_modes
                                                        if m.lower() not in ('off', 'standby', 'none', 'idle')]
                                    options = {
                                        'LevelOffHidden': 'false',
                                        'LevelActions': '',
                                        'LevelNames': '|'.join(mode),
                                        'SelectorStyle': '0',
                                    }
                                    setConfigItem(f"{dev_id}-22", {'mode': mode})
                                    DomoticzEx.Unit(Name=f"{dev['name']} (Level)", DeviceID=dev_id, Unit=22, Type=244, Subtype=62, Switchtype=18, Options=options, Image=9, Used=1).Create()
                                    break
                        # if createDevice(dev_id, 23) and searchCode('countdown', FunctionProperties):
                        #     for item in FunctionProperties:
                        #         if item['code'] == 'countdown':
                        #             the_values = json.loads(item['values'])
                        #             raw = the_values.get('range') or the_values.get('label') or []
                        #             mode = [str(m) for m in raw] or [str(n) for n in range(0, 25)]
                        #             options = {
                        #                 'LevelOffHidden': 'false',
                        #                 'LevelActions': '',
                        #                 'LevelNames': '|'.join(mode),
                        #                 'SelectorStyle': '0',
                        #             }
                        #             setConfigItem(f"{dev_id}-23", {'mode': mode})
                        #             DomoticzEx.Unit(Name=f"{dev['name']} (Countdown)", DeviceID=dev_id, Unit=23, Type=244, Subtype=62, Switchtype=18, Options=options, Image=9, Used=1).Create()
                        #             break
                        for unit, code, label in ((30, 'turbo', 'Turbo'), (31, 'quiet', 'Quiet'),
                                                  (32, 'sleep', 'Sleep'), (33, 'energy_save', 'Energy save'),
                                                  (34, 'healthy', 'Health'), (35, 'light', 'Display light'),
                                                  # Solar (PV hybrid) air conditioner extras, category 'kt'
                                                  (50, 'anion', 'Anion'), (51, 'heat', 'Heat'), (52, 'mute', 'Mute'),
                                                  (53, 'wind_horizontal', 'Swing horizontal'), (54, 'wind_vertical', 'Swing vertical'),
                                                  (55, 'ac_limiter', 'AC limiter')):
                            if createDevice(dev_id, unit) and searchCode(code, FunctionProperties):
                                DomoticzEx.Unit(Name=f"{dev['name']} ({label})", DeviceID=dev_id, Unit=unit, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        # Solar (PV hybrid) air conditioner power readings (DPs ac_input/pv_input in W,
                        # total_power/saving_energy in Wh, pv_percentage in %). Units 40-46 are kept clear of
                        # the cur_power based units 11-15.
                        if createDevice(dev_id, 40) and searchCode('ac_input', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Grid W)", DeviceID=dev_id, Unit=40, Type=248, Subtype=1, Used=1).Create()
                        if createDevice(dev_id, 41) and searchCode('pv_input', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (PV W)", DeviceID=dev_id, Unit=41, Type=248, Subtype=1, Used=1).Create()
                        if createDevice(dev_id, 42) and searchCode('total_power', StatusProperties) and searchCode('ac_input', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (kWh total)", DeviceID=dev_id, Unit=42, Type=243, Subtype=29, Used=1).Create()
                        if createDevice(dev_id, 43) and searchCode('saving_energy', StatusProperties) and searchCode('pv_input', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (kWh PV saved)", DeviceID=dev_id, Unit=43, Type=243, Subtype=29, Used=1).Create()
                        if createDevice(dev_id, 44) and searchCode('pv_percentage', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (PV share)", DeviceID=dev_id, Unit=44, Type=243, Subtype=6, Used=1).Create()
                        if createDevice(dev_id, 46) and searchCode('status', StatusProperties) and searchCode('pv_input', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Operation)", DeviceID=dev_id, Unit=46, Type=243, Subtype=19, Used=1).Create()
                    if dev_type in ('sensor', 'switch/sensor'):
                        temp = searchCode('va_temperature', StatusProperties) or searchCode('temp_current', StatusProperties) or searchCode('local_temp', StatusProperties) or searchCode('Tin', StatusProperties) or searchCode('temp_indoor', StatusProperties)
                        hum = searchCode('va_humidity', StatusProperties) or searchCode('humidity_value', StatusProperties) or searchCode('local_hum', StatusProperties) or searchCode('humidity', StatusProperties) or searchCode('Hin', StatusProperties)
                        if createDevice(dev_id, 1) and temp:
                            Log(event='log', message='Create Sensor device')
                            DomoticzEx.Unit(Name=f"{dev['name']} (Temperature)", DeviceID=dev_id, Unit=1, Type=80, Subtype=5, Used=0 if hum else 1).Create()
                        if createDevice(dev_id, 2) and hum:
                            DomoticzEx.Unit(Name=f"{dev['name']} (Humidity)", DeviceID=dev_id, Unit=2, Type=81, Subtype=1, Used=0).Create()
                        if createDevice(dev_id, 3) and temp and hum:
                            DomoticzEx.Unit(Name=f"{dev['name']} (Temperature + Humidity)", DeviceID=dev_id, Unit=3, Type=82, Subtype=5, Used=1).Create()
                        if createDevice(dev_id, 4) and searchCode('co2_value', StatusProperties):
                            options = {}
                            options['Custom'] = '1;ppm'
                            DomoticzEx.Unit(Name=f"{dev['name']} (CO2)", DeviceID=dev_id, Unit=4, Type=243, Subtype=31, Options=options, Used=1).Create()
                        if createDevice(dev_id, 5) and searchCode('air_quality_index', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Index)", DeviceID=dev_id, Unit=5, Type=243, Subtype=22, Used=1).Create()
                        if createDevice(dev_id, 6) and searchCode('ch2o_value', StatusProperties):
                            options = {}
                            options['Custom'] = '1;mg/m3'
                            DomoticzEx.Unit(Name=f"{dev['name']} (CH2O)", DeviceID=dev_id, Unit=6, Type=243, Subtype=31, Options=options, Used=1).Create()
                        if createDevice(dev_id, 7) and searchCode('voc_value', StatusProperties):
                            options = {}
                            options['Custom'] = '1;mg/m3'
                            DomoticzEx.Unit(Name=f"{dev['name']} (VOC)", DeviceID=dev_id, Unit=7, Type=243, Subtype=31, Options=options, Used=1).Create()
                        if createDevice(dev_id, 8) and searchCode('pm25_value', StatusProperties):
                            options = {}
                            options['Custom'] = '1;µg/m3'
                            DomoticzEx.Unit(Name=f"{dev['name']} (PM2.5)", DeviceID=dev_id, Unit=8, Type=243, Subtype=31, Options=options, Used=1).Create()
                        if createDevice(dev_id, 9) and searchCode('pm10', StatusProperties):
                            options = {}
                            options['Custom'] = '1;µg/m3'
                            DomoticzEx.Unit(Name=f"{dev['name']} (PM10)", DeviceID=dev_id, Unit=9, Type=243, Subtype=31, Options=options, Used=1).Create()
                        if createDevice(dev_id, 10) and searchCode('bright_value', StatusProperties):
                            options = {}
                            options['Custom'] = '1;lux'
                            DomoticzEx.Unit(Name=f"{dev['name']} (Lux)", DeviceID=dev_id, Unit=10, Type=243, Subtype=31, Options=options, Image=19, Used=1).Create()
                        if createDevice(dev_id, 11) and searchCode('switch', FunctionProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Switch)", DeviceID=dev_id, Unit=11, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev_id, 12) and searchCode('ph_current', StatusProperties):
                            options = {}
                            options['Custom'] = '1;pH'
                            DomoticzEx.Unit(Name=f"{dev['name']} (pH)", DeviceID=dev_id, Unit=12, Type=243, Subtype=31, Options=options, Image=9, Used=1).Create()
                        if createDevice(dev_id, 13) and searchCode('pro_current', StatusProperties):
                            options = {}
                            options['Custom'] = '1;kPa'
                            DomoticzEx.Unit(Name=f"{dev['name']} (kPa)", DeviceID=dev_id, Unit=13, Type=243, Subtype=31, Options=options, Image=9, Used=1).Create()
                        if createDevice(dev_id, 14) and searchCode('orp_current', StatusProperties):
                            options = {}
                            options['Custom'] = '1;ORP'
                            DomoticzEx.Unit(Name=f"{dev['name']} (ORP)", DeviceID=dev_id, Unit=14, Type=243, Subtype=31, Options=options, Image=9, Used=1).Create()
                        if createDevice(dev_id, 15) and searchCode('ph_warn_min', FunctionProperties):
                            for item in FunctionProperties:
                                temp = 'ph_warn_min'
                                if item['code'] == temp:
                                    the_values = json.loads(item['values'])
                                    options = {}
                                    options['ValueStep'] = get_scale(StatusProperties, temp, the_values['step'])
                                    options['ValueMin'] = get_scale(StatusProperties, temp, the_values['min'])
                                    options['ValueMax'] = get_scale(StatusProperties, temp, the_values['max'])
                                    options['ValueUnit'] = the_values['unit']
                            DomoticzEx.Unit(Name=f"{dev['name']} (Min pH)", DeviceID=dev_id, Unit=15, Type=242, Subtype=1, Options=options, Image=13, Used=1).Create()
                        if createDevice(dev_id, 16) and searchCode('ph_warn_max', FunctionProperties):
                            for item in FunctionProperties:
                                temp = 'ph_warn_max'
                                if item['code'] == temp:
                                    the_values = json.loads(item['values'])
                                    options = {}
                                    options['ValueStep'] = get_scale(StatusProperties, temp, the_values['step'])
                                    options['ValueMin'] = get_scale(StatusProperties, temp, the_values['min'])
                                    options['ValueMax'] = get_scale(StatusProperties, temp, the_values['max'])
                                    options['ValueUnit'] = the_values['unit']
                            DomoticzEx.Unit(Name=f"{dev['name']} (Max pH)", DeviceID=dev_id, Unit=16, Type=242, Subtype=1, Options=options, Image=13, Used=1).Create()
                        if createDevice(dev_id, 17) and searchCode('pro_warn_min', FunctionProperties):
                            for item in FunctionProperties:
                                temp = 'pro_warn_min'
                                if item['code'] == temp:
                                    the_values = json.loads(item['values'])
                                    options = {}
                                    options['ValueStep'] = get_scale(StatusProperties, temp, the_values['step'])
                                    options['ValueMin'] = get_scale(StatusProperties, temp, the_values['min'])
                                    options['ValueMax'] = get_scale(StatusProperties, temp, the_values['max'])
                                    options['ValueUnit'] = the_values['unit']
                            DomoticzEx.Unit(Name=f"{dev['name']} (Min kPa)", DeviceID=dev_id, Unit=17, Type=242, Subtype=1, Options=options, Image=13, Used=1).Create()
                        if createDevice(dev_id, 18) and searchCode('pro_warn_max', FunctionProperties):
                            for item in FunctionProperties:
                                temp = 'pro_warn_max'
                                if item['code'] == temp:
                                    the_values = json.loads(item['values'])
                                    options = {}
                                    options['ValueStep'] = get_scale(StatusProperties, temp, the_values['step'])
                                    options['ValueMin'] = get_scale(StatusProperties, temp, the_values['min'])
                                    options['ValueMax'] = get_scale(StatusProperties, temp, the_values['max'])
                                    options['ValueUnit'] = the_values['unit']
                            DomoticzEx.Unit(Name=f"{dev['name']} (Max kPa)", DeviceID=dev_id, Unit=18, Type=242, Subtype=1, Options=options, Image=13, Used=1).Create()
                        if createDevice(dev_id, 19) and searchCode('orp_warn_min', FunctionProperties):
                            for item in FunctionProperties:
                                temp = 'orp_warn_min'
                                if item['code'] == temp:
                                    the_values = json.loads(item['values'])
                                    options = {}
                                    options['ValueStep'] = get_scale(StatusProperties, temp, the_values['step'])
                                    options['ValueMin'] = get_scale(StatusProperties, temp, the_values['min'])
                                    options['ValueMax'] = get_scale(StatusProperties, temp, the_values['max'])
                                    options['ValueUnit'] = the_values['unit']
                            DomoticzEx.Unit(Name=f"{dev['name']} (Min ORP)", DeviceID=dev_id, Unit=19, Type=242, Subtype=1, Options=options, Image=13, Used=1).Create()
                        if createDevice(dev_id, 20) and searchCode('orp_warn_max', FunctionProperties):
                            for item in FunctionProperties:
                                temp = 'orp_warn_max'
                                if item['code'] == temp:
                                    the_values = json.loads(item['values'])
                                    options = {}
                                    options['ValueStep'] = get_scale(StatusProperties, temp, the_values['step'])
                                    options['ValueMin'] = get_scale(StatusProperties, temp, the_values['min'])
                                    options['ValueMax'] = get_scale(StatusProperties, temp, the_values['max'])
                                    options['ValueUnit'] = the_values['unit']
                            DomoticzEx.Unit(Name=f"{dev['name']} (Max ORP)", DeviceID=dev_id, Unit=20, Type=242, Subtype=1, Options=options, Image=13, Used=1).Create()
                        if createDevice(dev_id, 21) and (searchCode('sub1_temp', StatusProperties) or searchCode('ToutCh1', StatusProperties)):
                            DomoticzEx.Unit(Name=f"{dev['name']}_ext1 (Temperature)", DeviceID=dev_id, Unit=21, Type=80, Subtype=5, Used=0).Create()
                        if createDevice(dev_id, 22) and (searchCode('sub1_hum', StatusProperties) or searchCode('HoutCh1', StatusProperties)):
                            DomoticzEx.Unit(Name=f"{dev['name']}_ext1 (Humidity)", DeviceID=dev_id, Unit=22, Type=81, Subtype=1, Used=0).Create()
                        if createDevice(dev_id, 23) and ((searchCode('sub1_temp', StatusProperties) and searchCode('sub1_hum', StatusProperties)) or (searchCode('ToutCh1', StatusProperties) and searchCode('HoutCh1', StatusProperties))):
                            DomoticzEx.Unit(Name=f"{dev['name']}_ext1 (Temperature + Humidity)", DeviceID=dev_id, Unit=23, Type=82, Subtype=5, Used=1).Create()
                        if createDevice(dev_id, 24) and searchCode('temp_warn_min', FunctionProperties):
                            for item in FunctionProperties:
                                temp = 'temp_warn_min'
                                if item['code'] == temp:
                                    the_values = json.loads(item['values'])
                                    options = {}
                                    options['ValueStep'] = get_scale(StatusProperties, temp, the_values['step'])
                                    options['ValueMin'] = get_scale(StatusProperties, temp, the_values['min'])
                                    options['ValueMax'] = get_scale(StatusProperties, temp, the_values['max'])
                                    options['ValueUnit'] = the_values['unit']
                            DomoticzEx.Unit(Name=f"{dev['name']} (Min Temp)", DeviceID=dev_id, Unit=24, Type=242, Subtype=1, Options=options, Image=13, Used=1).Create()
                        if createDevice(dev_id, 25) and searchCode('temp_warn_max', FunctionProperties):
                            for item in FunctionProperties:
                                temp = 'temp_warn_max'
                                if item['code'] == temp:
                                    the_values = json.loads(item['values'])
                                    options = {}
                                    options['ValueStep'] = get_scale(StatusProperties, temp, the_values['step'])
                                    options['ValueMin'] = get_scale(StatusProperties, temp, the_values['min'])
                                    options['ValueMax'] = get_scale(StatusProperties, temp, the_values['max'])
                                    options['ValueUnit'] = the_values['unit']
                            DomoticzEx.Unit(Name=f"{dev['name']} (Max Temp)", DeviceID=dev_id, Unit=25, Type=242, Subtype=1, Options=options, Image=13, Used=1).Create()
                        if createDevice(dev_id, 31) and (searchCode('sub2_temp', StatusProperties) or searchCode('ToutCh2', StatusProperties)):
                            DomoticzEx.Unit(Name=f"{dev['name']}_ext2 (Temperature)", DeviceID=dev_id, Unit=31, Type=80, Subtype=5, Used=0).Create()
                        if createDevice(dev_id, 32) and (searchCode('sub2_hum', StatusProperties) or searchCode('HoutCh2', StatusProperties)):
                            DomoticzEx.Unit(Name=f"{dev['name']}_ext2 (Humidity)", DeviceID=dev_id, Unit=32, Type=81, Subtype=1, Used=0).Create()
                        if createDevice(dev_id, 33) and ((searchCode('sub2_temp', StatusProperties) and searchCode('sub2_hum', StatusProperties)) or (searchCode('ToutCh2', StatusProperties) and searchCode('HoutCh2', StatusProperties))):
                            DomoticzEx.Unit(Name=f"{dev['name']}_ext2 (Temperature + Humidity)", DeviceID=dev_id, Unit=33, Type=82, Subtype=5, Used=1).Create()
                        if createDevice(dev_id, 41) and (searchCode('sub3_temp', StatusProperties) or searchCode('ToutCh3', StatusProperties)):
                            DomoticzEx.Unit(Name=f"{dev['name']}_ext3 (Temperature)", DeviceID=dev_id, Unit=41, Type=80, Subtype=5, Used=0).Create()
                        if createDevice(dev_id, 42) and (searchCode('sub3_hum', StatusProperties) or searchCode('HoutCh3', StatusProperties)):
                            DomoticzEx.Unit(Name=f"{dev['name']}_ext3 (Humidity)", DeviceID=dev_id, Unit=42, Type=81, Subtype=1, Used=0).Create()
                        if createDevice(dev_id, 43) and ((searchCode('sub3_temp', StatusProperties) and searchCode('sub3_hum', StatusProperties)) or (searchCode('ToutCh3', StatusProperties) and searchCode('HoutCh3', StatusProperties))):
                            DomoticzEx.Unit(Name=f"{dev['name']}_ext3 (Temperature + Humidity)", DeviceID=dev_id, Unit=43, Type=82, Subtype=5, Used=1).Create()
                        if createDevice(dev_id, 44) and searchCode('temp_current_2', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Temperature 2)", DeviceID=dev_id, Unit=44, Type=80, Subtype=5, Used=1).Create()
                        if createDevice(dev_id, 45) and searchCode('cook_temperature', FunctionProperties):
                            for item in FunctionProperties:
                                temp = 'cook_temperature'
                                if item['code'] == temp:
                                    the_values = json.loads(item['values'])
                                    options = {}
                                    options['ValueStep'] = get_scale(StatusProperties, temp, the_values['step'])
                                    options['ValueMin'] = get_scale(StatusProperties, temp, the_values['min'])
                                    options['ValueMax'] = get_scale(StatusProperties, temp, the_values['max'])
                                    options['ValueUnit'] = the_values['unit']
                            DomoticzEx.Unit(Name=f"{dev['name']} (Cook temperature)", DeviceID=dev_id, Unit=45, Type=242, Subtype=1, Options=options, Used=1).Create()
                        if createDevice(dev_id, 46) and searchCode('cook_temperature_2', FunctionProperties):
                            for item in FunctionProperties:
                                temp = 'cook_temperature_2'
                                if item['code'] == temp:
                                    the_values = json.loads(item['values'])
                                    options = {}
                                    options['ValueStep'] = get_scale(StatusProperties, temp, the_values['step'])
                                    options['ValueMin'] = get_scale(StatusProperties, temp, the_values['min'])
                                    options['ValueMax'] = get_scale(StatusProperties, temp, the_values['max'])
                                    options['ValueUnit'] = the_values['unit']
                            DomoticzEx.Unit(Name=f"{dev['name']} (Cook temperature 2)", DeviceID=dev_id, Unit=46, Type=242, Subtype=1, Options=options, Used=1).Create()
                        if createDevice(dev_id, 47) and searchCode('atmosphere', StatusProperties):
                            options = {}
                            options['Custom'] = '1;inHg'
                            DomoticzEx.Unit(Name=f"{dev['name']} (inHg)", DeviceID=dev_id, Unit=47, Type=243, Subtype=31, Options=options, Image=19, Used=1).Create()
                        if createDevice(dev_id, 48) and (searchCode('pir', StatusProperties) or searchCode('pir_state', StatusProperties)):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Pir)", DeviceID=dev_id, Unit=48, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev_id, 49) and searchCode('temper_alarm', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Temper alarm)", DeviceID=dev_id, Unit=49, Type=244, Subtype=73, Switchtype=0, Image=13, Used=1).Create()
                        if createDevice(dev_id, 50) and searchCode('co_status', StatusProperties):
                            for item in StatusProperties:
                                if item['code'] == 'co_status':
                                    the_values = json.loads(item['values'])
                                    mode = ['off']
                                    if item['type'] == 'Bitmap':
                                        mode.extend(the_values['label'])
                                    else:
                                        mode.extend(the_values['range'])
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                            DomoticzEx.Unit(Name=f"{dev['name']} (CO status)", DeviceID=dev_id, Unit=50, Type=244, Subtype=62, Switchtype=18, Options=options, Used=1).Create()
                        if createDevice(dev_id, 51) and searchCode('checking_result', StatusProperties):
                            for item in StatusProperties:
                                if item['code'] == 'checking_result':
                                    the_values = json.loads(item['values'])
                                    mode = ['off']
                                    if item['type'] == 'Bitmap':
                                        mode.extend(the_values['label'])
                                    else:
                                        mode.extend(the_values['range'])
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                            DomoticzEx.Unit(Name=f"{dev['name']} (Checking result)", DeviceID=dev_id, Unit=51, Type=244, Subtype=62, Switchtype=18, Options=options, Used=1).Create()
                        for channel in range(1, 8): # Unit 51, 54, 57, 60, 63, 66, 69
                            temp = searchCode(f"ch{channel}_temp", ResultValue)
                            hum = searchCode(f"ch{channel}_humi", ResultValue)
                            unit_base = 50 + (channel * 3)
                            current_temp = StatusDeviceTuya(f"ch{channel}_temp") if temp else None
                            current_hum = StatusDeviceTuya(f"ch{channel}_humi") if hum else None
                            temp_valid = temp and current_temp is not None and current_temp != -40
                            hum_valid = hum and current_hum is not None and current_hum != 0
                            if createDevice(dev_id, unit_base - 2) and temp_valid:
                                Log(event='log', message=f"Create Temperature Sensor device for channel {channel}")
                                DomoticzEx.Unit(Name=f"{dev['name']} (CH{channel} Temperature)", DeviceID=dev_id, Unit=unit_base - 2, Type=80, Subtype=5, Used=0 if hum_valid else 1).Create()
                            if createDevice(dev_id, unit_base - 1) and hum_valid:
                                Log(event='log', message=f"Create Humidity Sensor device for channel {channel}")
                                DomoticzEx.Unit(Name=f"{dev['name']} (CH{channel} Humidity)", DeviceID=dev_id, Unit=unit_base - 1, Type=81, Subtype=1, Used=0).Create()
                            if createDevice(dev_id, unit_base) and temp_valid and hum_valid:
                                Log(event='log', message=f"Create Combined Sensor device for channel {channel}")
                                DomoticzEx.Unit(Name=f"{dev['name']} (CH{channel} Temperature + Humidity)", DeviceID=dev_id, Unit=unit_base, Type=82, Subtype=5, Used=1).Create()
                        # if createDevice(dev_id, 47) and searchCode('alarm_switch', FunctionProperties):
                        #     DomoticzEx.Unit(Name=dev['name'] + ' (Alarm)', DeviceID=dev_id, Unit=47, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev['id'], 72) and (searchCode('liquid_state', StatusProperties)):
                            DomoticzEx.Unit(Name=f"{dev['name']} (State)", DeviceID=dev['id'], Unit=72, Type=243, Subtype=22, Switchtype=0, Image=11, Used=1).Create()
                        if createDevice(dev['id'], 73) and (searchCode('liquid_level_percent', StatusProperties)):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Percent)", DeviceID=dev['id'], Unit=73, Type=243, Subtype=6, Switchtype=0, Image=11, Used=1).Create()
                        if createDevice(dev['id'], 74) and (searchCode('liquid_depth', StatusProperties)):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Depth)", DeviceID=dev['id'], Unit=74, Type=243, Subtype=27, Switchtype=0, Image=11, Used=1).Create()
                        if createDevice(dev['id'], 75) and searchCode('atmospheric_pressture', StatusProperties):
                            DomoticzEx.Unit(Name=dev['name'] + ' (Pressure)', DeviceID=dev['id'], Unit=75, Type=243, Subtype=26, Used=1).Create()
                        if createDevice(dev['id'], 76) and searchCode('rain_24h', StatusProperties):
                            DomoticzEx.Unit(Name=dev['name'] + ' (Rain)', DeviceID=dev['id'], Unit=76, Type=85, Subtype=1, Used=1).Create()

                    if dev_type in ('smartir') and dev_id not in str(Devices):
                        Log(event='log', message=f"Infrared device (not supported): {dev['name']} ({dev_id})")
                        Error(event='error', message=f"Device '{dev['name']}' is an infrared controller (category 'wnykq'). Infrared devices are not yet supported by this plugin - they require complex IR code learning and transmission capabilities that are beyond the current scope.")
                        DomoticzEx.Unit(Name=dev['name'] + ' (NOT SUPPORTED)', DeviceID=dev_id, Unit=1, Type=243, Subtype=19, Used=0).Create()
                        UpdateDomoticz(dev_id, 1, 'Infrared devices are not supported - requires IR code learning and transmission capabilities', 0, 0)

                    if dev_type == 'doorbell':
                        if createDevice(dev['id'], 1) and searchCode('doorbell_active', StatusProperties):
                            Log(event='create', message='Create device Doorbell')
                            #DomoticzEx.Unit(Name=dev['name'], DeviceID=dev['id'], Unit=1, Type=243, Subtype=19, Used=1).Create()
                            DomoticzEx.Unit(Name=dev['name'], DeviceID=dev['id'], Unit=1, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create() # Switchtype=1 is doorbell
                        if createDevice(dev['id'], 2) and searchCode('floodlight_switch', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Light switch)", DeviceID=dev['id'], Unit=2, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev['id'], 3) and searchCode('motion_switch', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Motion switch)", DeviceID=dev['id'], Unit=3, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev['id'], 4) and searchCode('basic_indicator', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Indicator)", DeviceID=dev['id'], Unit=4, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev['id'], 5) and searchCode('decibel_switch', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Decibel)", DeviceID=dev['id'], Unit=5, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev['id'], 6) and searchCode('basic_private', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Private)", DeviceID=dev['id'], Unit=6, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev['id'], 7) and searchCode('motion_tracking', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Motion tracking)", DeviceID=dev['id'], Unit=7, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev['id'], 8) and searchCode('motion_area_switch', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Motion area switch)", DeviceID=dev['id'], Unit=8, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev['id'], 9) and searchCode('siren_switch', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Siren)", DeviceID=dev['id'], Unit=9, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev['id'], 10) and searchCode('nightvision_mode', StatusProperties):
                            for item in StatusProperties:
                                if item['code'] == 'nightvision_mode':
                                    the_values = json.loads(item['values'])
                                    mode = ['off']
                                    if item['type'] == 'Bitmap':
                                        mode.extend(the_values.get('label'))
                                    else:
                                        mode.extend(the_values.get('range'))
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                            DomoticzEx.Unit(Name=f"{dev['name']} (Night vision mode)", DeviceID=dev['id'], Unit=10, Type=244, Subtype=62, Switchtype=18, Options=options, Image=9, Used=1).Create()
                        if createDevice(dev['id'], 11) and searchCode('floodlight_switch', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Floodlight)", DeviceID=dev['id'], Unit=11, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev['id'], 12) and searchCode('ipc_siren_volume', FunctionProperties):
                            for item in FunctionProperties:
                                temp = 'ipc_siren_volume'
                                if item['code'] == temp:
                                    the_values = json.loads(item['values'])
                                    options = {}
                                    options['ValueStep'] = get_scale(StatusProperties, temp, the_values.get('step'))
                                    options['ValueMin'] = get_scale(StatusProperties, temp, the_values.get('min'))
                                    options['ValueMax'] = get_scale(StatusProperties, temp, the_values.get('max'))
                                    options['ValueUnit'] = the_values.get('unit')
                            DomoticzEx.Unit(Name=f"{dev['name']} (Siren Volume)", DeviceID=dev['id'], Unit=12, Type=242, Subtype=1, Options=options, Image=8, Used=1).Create()
                        if createDevice(dev['id'], 13) and searchCode('ipc_siren_duration', FunctionProperties):
                            for item in FunctionProperties:
                                temp = 'ipc_siren_duration'
                                if item['code'] == temp:
                                    the_values = json.loads(item['values'])
                                    options = {}
                                    options['ValueStep'] = get_scale(StatusProperties, temp, the_values.get('step'))
                                    options['ValueMin'] = get_scale(StatusProperties, temp, the_values.get('min'))
                                    options['ValueMax'] = get_scale(StatusProperties, temp, the_values.get('max'))
                                    options['ValueUnit'] = the_values.get('unit')
                            DomoticzEx.Unit(Name=f"{dev['name']} (Siren Duration)", DeviceID=dev['id'], Unit=13, Type=242, Subtype=1, Options=options, Image=21, Used=1).Create()

                    if dev_type == 'camera':
                        # Unit 1: OSD (on-screen timestamp)
                        if createDevice(dev_id, 1) and searchCode('basic_osd', StatusProperties):
                            Log(event='create', message='Create device Camera (OSD)')
                            DomoticzEx.Unit(Name=f"{dev['name']} (OSD)", DeviceID=dev_id, Unit=1,
                                            Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        # Unit 2: floodlight_switch
                        if createDevice(dev_id, 2) and searchCode('floodlight_switch', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Floodlight)", DeviceID=dev_id, Unit=2,
                                            Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        # Unit 3: motion_switch (setting: detection on/off)
                        if createDevice(dev_id, 3) and searchCode('motion_switch', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Motion detect)", DeviceID=dev_id, Unit=3,
                                            Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        # Unit 4: basic_flip (rotate image 180°)
                        if createDevice(dev_id, 4) and searchCode('basic_flip', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Flip)", DeviceID=dev_id, Unit=4,
                                            Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        # Unit 5: decibel_switch
                        if createDevice(dev_id, 5) and searchCode('decibel_switch', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Decibel)", DeviceID=dev_id, Unit=5,
                                            Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        # Unit 6: basic_private (privacy mode)
                        if createDevice(dev_id, 6) and searchCode('basic_private', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Private)", DeviceID=dev_id, Unit=6,
                                            Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        # Unit 7: ipc_auto_siren
                        if createDevice(dev_id, 7) and searchCode('ipc_auto_siren', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Auto siren)", DeviceID=dev_id, Unit=7,
                                            Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        # Unit 8: record_switch
                        if createDevice(dev_id, 8) and searchCode('record_switch', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Record)", DeviceID=dev_id, Unit=8,
                                            Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        # Unit 9: siren_switch
                        if createDevice(dev_id, 9) and searchCode('siren_switch', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Siren)", DeviceID=dev_id, Unit=9,
                                            Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        # Unit 10: nightvision_mode (selector)
                        if createDevice(dev_id, 10) and searchCode('nightvision_mode', StatusProperties):
                            for item in StatusProperties:
                                if item['code'] == 'nightvision_mode':
                                    the_values = json.loads(item['values'])
                                    mode = ['off']
                                    if item['type'] == 'Bitmap':
                                        mode.extend(the_values.get('label', []))
                                    else:
                                        mode.extend(the_values.get('range', []))
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                            DomoticzEx.Unit(Name=f"{dev['name']} (Night vision)", DeviceID=dev_id, Unit=10,
                                            Type=244, Subtype=62, Switchtype=18, Options=options, Image=9, Used=1).Create()
                        # Unit 11: humanoid_filter
                        if createDevice(dev_id, 11) and searchCode('humanoid_filter', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Humanoid filter)", DeviceID=dev_id, Unit=11,
                                            Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        # Unit 12: ipc_siren_volume
                        if createDevice(dev_id, 12) and searchCode('ipc_siren_volume', FunctionProperties):
                            for item in FunctionProperties:
                                if item['code'] == 'ipc_siren_volume':
                                    the_values = json.loads(item['values'])
                                    options = {}
                                    options['ValueStep'] = get_scale(StatusProperties, 'ipc_siren_volume', the_values.get('step'))
                                    options['ValueMin']  = get_scale(StatusProperties, 'ipc_siren_volume', the_values.get('min'))
                                    options['ValueMax']  = get_scale(StatusProperties, 'ipc_siren_volume', the_values.get('max'))
                                    options['ValueUnit'] = the_values.get('unit')
                            DomoticzEx.Unit(Name=f"{dev['name']} (Siren volume)", DeviceID=dev_id, Unit=12,
                                            Type=242, Subtype=1, Options=options, Image=8, Used=1).Create()
                        # Unit 13: ipc_siren_duration
                        if createDevice(dev_id, 13) and searchCode('ipc_siren_duration', FunctionProperties):
                            for item in FunctionProperties:
                                if item['code'] == 'ipc_siren_duration':
                                    the_values = json.loads(item['values'])
                                    options = {}
                                    options['ValueStep'] = get_scale(StatusProperties, 'ipc_siren_duration', the_values.get('step'))
                                    options['ValueMin']  = get_scale(StatusProperties, 'ipc_siren_duration', the_values.get('min'))
                                    options['ValueMax']  = get_scale(StatusProperties, 'ipc_siren_duration', the_values.get('max'))
                                    options['ValueUnit'] = the_values.get('unit')
                            DomoticzEx.Unit(Name=f"{dev['name']} (Siren duration)", DeviceID=dev_id, Unit=13,
                                            Type=242, Subtype=1, Options=options, Image=21, Used=1).Create()
                        # Unit 14: motion_sensitivity (selector 0/1/2)
                        if createDevice(dev_id, 14) and searchCode('motion_sensitivity', StatusProperties):
                            for item in StatusProperties:
                                if item['code'] == 'motion_sensitivity':
                                    the_values = json.loads(item['values'])
                                    mode = ['off']
                                    if item['type'] == 'Bitmap':
                                        mode.extend(the_values.get('label', []))
                                    else:
                                        mode.extend(the_values.get('range', []))
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                            DomoticzEx.Unit(Name=f"{dev['name']} (Motion sensitivity)", DeviceID=dev_id, Unit=14,
                                            Type=244, Subtype=62, Switchtype=18, Options=options, Image=9, Used=1).Create()
                        # Unit 15: event_linkage (selector motion/human/audio)
                        if createDevice(dev_id, 15) and searchCode('event_linkage', StatusProperties):
                            for item in StatusProperties:
                                if item['code'] == 'event_linkage':
                                    the_values = json.loads(item['values'])
                                    mode = ['off']
                                    if item['type'] == 'Bitmap':
                                        mode.extend(the_values.get('label', []))
                                    else:
                                        mode.extend(the_values.get('range', []))
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                            DomoticzEx.Unit(Name=f"{dev['name']} (Event linkage)", DeviceID=dev_id, Unit=15,
                                            Type=244, Subtype=62, Switchtype=18, Options=options, Image=9, Used=1).Create()
                        # Unit 16: record_mode (selector 1/2)
                        if createDevice(dev_id, 16) and searchCode('record_mode', StatusProperties):
                            for item in StatusProperties:
                                if item['code'] == 'record_mode':
                                    the_values = json.loads(item['values'])
                                    mode = ['off']
                                    if item['type'] == 'Bitmap':
                                        mode.extend(the_values.get('label', []))
                                    else:
                                        mode.extend(the_values.get('range', []))
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                            DomoticzEx.Unit(Name=f"{dev['name']} (Record mode)", DeviceID=dev_id, Unit=16,
                                            Type=244, Subtype=62, Switchtype=18, Options=options, Image=9, Used=1).Create()
                        # Unit 17: siren_sound (selector item_1..item_9)
                        if createDevice(dev_id, 17) and searchCode('siren_sound', StatusProperties):
                            for item in StatusProperties:
                                if item['code'] == 'siren_sound':
                                    the_values = json.loads(item['values'])
                                    mode = ['off']
                                    if item['type'] == 'Bitmap':
                                        mode.extend(the_values.get('label', []))
                                    else:
                                        mode.extend(the_values.get('range', []))
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                            DomoticzEx.Unit(Name=f"{dev['name']} (Siren sound)", DeviceID=dev_id, Unit=17,
                                            Type=244, Subtype=62, Switchtype=18, Options=options, Image=8, Used=1).Create()
                        # Unit 18: decibel_sensitivity (selector 0/1)
                        if createDevice(dev_id, 18) and searchCode('decibel_sensitivity', StatusProperties):
                            for item in StatusProperties:
                                if item['code'] == 'decibel_sensitivity':
                                    the_values = json.loads(item['values'])
                                    mode = ['off']
                                    if item['type'] == 'Bitmap':
                                        mode.extend(the_values.get('label', []))
                                    else:
                                        mode.extend(the_values.get('range', []))
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                            DomoticzEx.Unit(Name=f"{dev['name']} (Decibel sensitivity)", DeviceID=dev_id, Unit=18,
                                            Type=244, Subtype=62, Switchtype=18, Options=options, Image=9, Used=1).Create()
                        # Unit 19: basic_anti_flicker (selector 0/1/2)
                        if createDevice(dev_id, 19) and searchCode('basic_anti_flicker', StatusProperties):
                            for item in StatusProperties:
                                if item['code'] == 'basic_anti_flicker':
                                    the_values = json.loads(item['values'])
                                    mode = ['off']
                                    if item['type'] == 'Bitmap':
                                        mode.extend(the_values.get('label', []))
                                    else:
                                        mode.extend(the_values.get('range', []))
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                            DomoticzEx.Unit(Name=f"{dev['name']} (Anti flicker)", DeviceID=dev_id, Unit=19,
                                            Type=244, Subtype=62, Switchtype=18, Options=options, Image=9, Used=1).Create()
                        # Unit 20: basic_device_volume
                        if createDevice(dev_id, 20) and searchCode('basic_device_volume', FunctionProperties):
                            for item in FunctionProperties:
                                if item['code'] == 'basic_device_volume':
                                    the_values = json.loads(item['values'])
                                    options = {}
                                    options['ValueStep'] = get_scale(StatusProperties, 'basic_device_volume', the_values.get('step'))
                                    options['ValueMin']  = get_scale(StatusProperties, 'basic_device_volume', the_values.get('min'))
                                    options['ValueMax']  = get_scale(StatusProperties, 'basic_device_volume', the_values.get('max'))
                                    options['ValueUnit'] = the_values.get('unit')
                            DomoticzEx.Unit(Name=f"{dev['name']} (Volume)", DeviceID=dev_id, Unit=20,
                                            Type=242, Subtype=1, Options=options, Image=8, Used=1).Create()
                        # Unit 21: motion event sensor (Switchtype=8 = Motion Sensor).
                        # Pulses to On via _camera_motion_check() when the Raw DP
                        # 'movement_detect_pic' changes; auto-resets after 15 s.
                        if createDevice(dev_id, 21) and searchCode('movement_detect_pic', StatusProperties):
                            Log(event='create', message='Create device Camera (Motion)')
                            DomoticzEx.Unit(Name=f"{dev['name']} (Motion)", DeviceID=dev_id, Unit=21,
                                            Type=244, Subtype=73, Switchtype=8, Image=9, Used=1).Create()

                    if dev_type == 'fan':
                        if createDevice(dev_id, 1) and searchCode('switch', FunctionProperties):
                            Log(event='create', message='Create device Fan')
                            DomoticzEx.Unit(Name=dev['name'], DeviceID=dev_id, Unit=1, Type=244, Subtype=73, Switchtype=0, Image=7, Used=1).Create()
                        if createDevice(dev_id, 2) and searchCode('mode', FunctionProperties):
                            for item in FunctionProperties:
                                if item['code'] == 'mode':
                                    the_values = json.loads(item['values'])
                                    mode = ['off']
                                    if item['type'] == 'Bitmap':
                                        mode.extend(the_values['label'])
                                    else:
                                        mode.extend(the_values['range'])
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                            DomoticzEx.Unit(Name=f"{dev['name']} (Mode)", DeviceID=dev_id, Unit=2, Type=244, Subtype=62, Switchtype=18, Options=options, Image=7, Used=1).Create()
                        if createDevice(dev_id, 3) and searchCode('fan_speed', FunctionProperties):
                            for item in FunctionProperties:
                                if item['code'] == 'fan_speed':
                                    the_values = json.loads(item['values'])
                                    mode = ['0']
                                    for num in range(the_values['min'],the_values['max'] + 1):
                                        mode.extend([str(num)])
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                            DomoticzEx.Unit(Name=f"{dev['name']} (Fan Speed)", DeviceID=dev_id, Unit=3, Type=244, Subtype=62, Switchtype=18, Options=options, Image=7, Used=1).Create()
                        if createDevice(dev_id, 4) and searchCode('temp_set', FunctionProperties):
                            for item in FunctionProperties:
                                temp = 'temp_set'
                                if item['code'] == temp:
                                    the_values = json.loads(item['values'])
                                    options = {}
                                    options['ValueStep'] = get_scale(StatusProperties, temp, the_values['step'])
                                    options['ValueMin'] = get_scale(StatusProperties, temp, the_values['min'])
                                    options['ValueMax'] = get_scale(StatusProperties, temp, the_values['max'])
                                    options['ValueUnit'] = the_values['unit']
                            DomoticzEx.Unit(Name=f"{dev['name']} (Thermostat)", DeviceID=dev_id, Unit=4, Type=242, Subtype=1, Options=options, Used=1).Create()
                        if createDevice(dev_id, 5) and searchCode('temp_current', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Temperature)", DeviceID=dev_id, Unit=5, Type=80, Subtype=5, Used=1).Create()
                        if createDevice(dev_id, 6) and searchCode('fault', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Fault)", DeviceID=dev_id, Unit=6, Type=243, Subtype=19, Image=13, Used=1).Create()
                        if createDevice(dev_id, 7) and searchCode('light', FunctionProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Light)", DeviceID=dev_id, Unit=7, Type=244, Subtype=73, Switchtype=0, Image=7, Used=1).Create()
                        if createDevice(dev_id, 8) and searchCode('switch', FunctionProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (RH Switch)", DeviceID=dev_id, Unit=8, Type=244, Subtype=73, Switchtype=0, Image=7, Used=1).Create()
                        if createDevice(dev_id, 9) and (searchCode('RH_threshold', StatusProperties)):
                            options = {}
                            options['Custom'] = '1;RH'
                            DomoticzEx.Unit(Name=f"{dev['name']} (RH Threshold)", DeviceID=dev_id, Unit=9, Type=243, Subtype=31, Options=options, Used=1).Create()
                        if createDevice(dev_id, 10) and (searchCode('RH_value', StatusProperties)):
                            options = {}
                            options['Custom'] = '1;RH'
                            DomoticzEx.Unit(Name=f"{dev['name']} (RH Value)", DeviceID=dev_id, Unit=10, Type=243, Subtype=31, Options=options, Used=1).Create()
                        if createDevice(dev_id, 11) and searchCode('anion', FunctionProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Anion)", DeviceID=dev_id, Unit=11, Type=244, Subtype=73, Switchtype=0, Image=7, Used=1).Create()
                        if createDevice(dev_id, 12) and searchCode('free_cooling', FunctionProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Free Cooling)", DeviceID=dev_id, Unit=12, Type=244, Subtype=73, Switchtype=0, Image=7, Used=1).Create()
                        if createDevice(dev_id, 13) and searchCode('powerful', FunctionProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Powerful)", DeviceID=dev_id, Unit=13, Type=244, Subtype=73, Switchtype=0, Image=7, Used=1).Create()

                    if dev_type == 'fanlight':
                        if createDevice(dev_id, 2) and searchCode('fan_switch', FunctionProperties):
                            Log(event='create', message='Create device Fanlight')
                            DomoticzEx.Unit(Name=f"{dev['name']} (Fan Power)", DeviceID=dev_id, Unit=2, Type=244, Subtype=73, Switchtype=0, Image=7, Used=1).Create()
                        if createDevice(dev_id, 3) and searchCode('fan_speed', FunctionProperties):
                            for item in FunctionProperties:
                                if item['code'] == 'fan_speed':
                                    the_values = json.loads(item['values'])
                                    mode = ['0']
                                    for num in range(the_values['min'],the_values['max'] + 1):
                                        mode.extend([str(num)])
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                            DomoticzEx.Unit(Name=f"{dev['name']} (Fan Speed)", DeviceID=dev_id, Unit=3, Type=244, Subtype=62, Switchtype=18, Options=options, Image=7, Used=1).Create()
                        if createDevice(dev_id, 4) and searchCode('fan_direction', FunctionProperties):
                            for item in FunctionProperties:
                                if item['code'] == 'fan_direction':
                                    the_values = json.loads(item['values'])
                                    mode = ['off']
                                    if item['type'] == 'Bitmap':
                                        mode.extend(the_values['label'])
                                    else:
                                        mode.extend(the_values['range'])
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                            DomoticzEx.Unit(Name=f"{dev['name']} (Fan Direction)", DeviceID=dev_id, Unit=4, Type=244, Subtype=62, Switchtype=18, Options=options, Image=7, Used=1).Create()

                    if dev_type == 'siren':
                        if createDevice(dev_id, 1) and searchCode('AlarmSwitch', FunctionProperties):
                            Log(event='create', message='Create device Siren')
                            DomoticzEx.Unit(Name=dev['name'], DeviceID=dev_id, Unit=1, Type=244, Subtype=73, Switchtype=0, Image=13, Used=1).Create()
                        if createDevice(dev_id, 2) and searchCode('Alarmtype', FunctionProperties):
                            for item in FunctionProperties:
                                if item['code'] == 'Alarmtype':
                                    the_values = json.loads(item['values'])
                                    mode = ['off']
                                    if item['type'] == 'Bitmap':
                                        mode.extend(the_values['label'])
                                    else:
                                        mode.extend(the_values['range'])
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                            DomoticzEx.Unit(Name=f"{dev['name']} (Alarmtype)", DeviceID=dev_id, Unit=2, Type=244, Subtype=62, Switchtype=18, Options=options, Image=8, Used=1).Create()
                        if createDevice(dev_id, 3) and searchCode('AlarmPeriod', FunctionProperties):
                            for item in FunctionProperties:
                                if item['code'] == 'AlarmPeriod':
                                    the_values = json.loads(item['values'])
                                    mode = []
                                    for num in range(the_values['min'],the_values['max'] + 1):
                                        mode.extend([str(num)])
                                    options = {}
                                    options['LevelOffHidden'] = 'false'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                            DomoticzEx.Unit(Name=f"{dev['name']} (AlarmPeriod)", DeviceID=dev_id, Unit=3, Type=244, Subtype=62, Switchtype=18, Options=options, Image=9, Used=1).Create()
                        # Other type of alarm with same code
                        if createDevice(dev_id, 1) and searchCode('muffling', FunctionProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Muffling)", DeviceID=dev_id, Unit=1, Type=244, Subtype=73, Switchtype=0, Image=8, Used=1).Create()
                        if createDevice(dev_id, 2) and searchCode('alarm_state', FunctionProperties):
                            Log(event='create', message='Create device Siren')
                            for item in FunctionProperties:
                                if item['code'] == 'alarm_state':
                                    the_values = json.loads(item['values'])
                                    mode = ['off']
                                    if item['type'] == 'Bitmap':
                                        mode.extend(the_values['label'])
                                    else:
                                        mode.extend(the_values['range'])
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                            DomoticzEx.Unit(Name=f"{dev['name']} (State)", DeviceID=dev_id, Unit=2, Type=244, Subtype=62, Switchtype=18, Options=options, Image=9, Used=1).Create()
                        if createDevice(dev_id, 3) and searchCode('alarm_volume', FunctionProperties):
                            for item in FunctionProperties:
                                if item['code'] == 'alarm_volume':
                                    the_values = json.loads(item['values'])
                                    mode = ['off']
                                    if item['type'] == 'Bitmap':
                                        mode.extend(the_values['label'])
                                    else:
                                        mode.extend(the_values['range'])
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                            DomoticzEx.Unit(Name=f"{dev['name']} (Volume)", DeviceID=dev_id, Unit=3, Type=244, Subtype=62, Switchtype=18, Options=options, Image=8, Used=1).Create()

                    if dev_type == 'powermeter' and searchCode('Current', StatusProperties):
                        if createDevice(dev_id, 1) :
                            Log(event='log', message='Create Powermeter')
                            DomoticzEx.Unit(Name=f"{dev['name']} (3P A)", DeviceID=dev_id, Unit=1, Type=89, Subtype=1, Used=1).Create()
                        if createDevice(dev_id, 2) and searchCode('Current', StatusProperties):
                            options = {}
                            options['Custom'] = '1;Hz'
                            DomoticzEx.Unit(Name=f"{dev['name']} (Hz)", DeviceID=dev_id, Unit=2, Type=243, Subtype=31, Options=options, Used=1).Create()
                        if createDevice(dev_id, 3) and searchCode('Temperature', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Temperature)", DeviceID=dev_id, Unit=3, Type=80, Subtype=5, Used=1).Create()
                        if createDevice(dev_id, 4) and searchCode('Current', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (A)", DeviceID=dev_id, Unit=4, Type=243, Subtype=23, Used=1).Create()
                        if createDevice(dev_id, 5) and searchCode('ActivePower', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (kWh)", DeviceID=dev_id, Unit=5, Type=243, Subtype=29, Used=1).Create()
                        if createDevice(dev_id, 11) and searchCode('ActivePowerA', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} L1 (V)", DeviceID=dev_id, Unit=11, Type=243, Subtype=8, Used=1).Create()
                        if createDevice(dev_id, 12) and searchCode('ActivePowerA', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} L1 (kWh)", DeviceID=dev_id, Unit=12, Type=243, Subtype=29, Used=1).Create()
                        if createDevice(dev_id, 21) and searchCode('ActivePowerB', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} L2 (V)", DeviceID=dev_id, Unit=21, Type=243, Subtype=8, Used=1).Create()
                        if createDevice(dev_id, 22) and searchCode('ActivePowerB', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} L2 (kWh)", DeviceID=dev_id, Unit=22, Type=243, Subtype=29, Used=1).Create()
                        if createDevice(dev_id, 31) and searchCode('ActivePowerC', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} L3 (V)", DeviceID=dev_id, Unit=31, Type=243, Subtype=8, Used=1).Create()
                        if createDevice(dev_id, 32) and searchCode('ActivePowerC', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} L3 (kWh)", DeviceID=dev_id, Unit=32, Type=243, Subtype=29, Used=1).Create()

                    if dev_type == 'powermeter' and searchCode('phase_a', StatusProperties):
                        if createDevice(dev_id, 1):
                            Log(event='log', message='Create Powermeter')
                            DomoticzEx.Unit(Name=f"{dev['name']} A (A)", DeviceID=dev_id, Unit=1, Type=243, Subtype=23, Used=1).Create()
                        if createDevice(dev_id, 2) and searchCode('phase_a', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} A (W)", DeviceID=dev_id, Unit=2, Type=248, Subtype=1, Used=1).Create()
                        if createDevice(dev_id, 3) and searchCode('phase_a', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} A (V)", DeviceID=dev_id, Unit=3, Type=243, Subtype=8, Used=1).Create()
                        if createDevice(dev_id, 4) and searchCode('phase_a', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} A (kWh)", DeviceID=dev_id, Unit=4, Type=243, Subtype=29, Used=1).Create()
                        if  createDevice(dev_id, 5) and searchCode('switch', StatusProperties):
                            DomoticzEx.Unit(Name=dev['name'], DeviceID=dev_id, Unit=5, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev_id, 6) and searchCode('fault', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Fault)", DeviceID=dev_id, Unit=6, Type=243, Subtype=19, Image=13, Used=1).Create()

                    if dev_type == 'powermeter' and searchCode('phase_b', StatusProperties):
                        if createDevice(dev_id, 11):
                            Log(event='log', message='Create Powermeter')
                            DomoticzEx.Unit(Name=f"{dev['name']} B (A)", DeviceID=dev_id, Unit=11, Type=243, Subtype=23, Used=1).Create()
                        if createDevice(dev_id, 12) and searchCode('phase_b', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} B (W)", DeviceID=dev_id, Unit=12, Type=248, Subtype=1, Used=1).Create()
                        if createDevice(dev_id, 13) and searchCode('phase_b', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} B (V)", DeviceID=dev_id, Unit=13, Type=243, Subtype=8, Used=1).Create()
                        if createDevice(dev_id, 14) and searchCode('phase_b', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} B (kWh)", DeviceID=dev_id, Unit=14, Type=243, Subtype=29, Used=1).Create()

                    if dev_type == 'powermeter' and searchCode('phase_c', StatusProperties):
                        if createDevice(dev_id, 21):
                            Log(event='log', message='Create Powermeter')
                            DomoticzEx.Unit(Name=f"{dev['name']} C (A)", DeviceID=dev_id, Unit=21, Type=243, Subtype=23, Used=1).Create()
                        if createDevice(dev_id, 22) and searchCode('phase_c', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} C (W)", DeviceID=dev_id, Unit=22, Type=248, Subtype=1, Used=1).Create()
                        if createDevice(dev_id, 23) and searchCode('phasSe_c', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} C (V)", DeviceID=dev_id, Unit=23, Type=243, Subtype=8, Used=1).Create()
                        if createDevice(dev_id, 24) and searchCode('phase_c', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} C (kWh)", DeviceID=dev_id, Unit=24, Type=243, Subtype=29, Used=1).Create()

                    if dev_type == 'powermeter' and (searchCode('direction_a', StatusProperties) or searchCode('power_direction_a', StatusProperties)):
                        if createDevice(dev_id, 1) and (searchCode('voltage_a', StatusProperties) or searchCode('f_ac_v', StatusProperties)):
                            Log(event='log', message='Create Powermeter')
                            DomoticzEx.Unit(Name=f"{dev['name']} (V)", DeviceID=dev_id, Unit=1, Type=243, Subtype=8, Used=1).Create()
                        if createDevice(dev_id, 2) and (searchCode('freq', StatusProperties) or searchCode('f_ac_line_freq', StatusProperties)):
                            options = {}
                            options['Custom'] = '1;Hz'
                            DomoticzEx.Unit(Name=f"{dev['name']} (Hz)", DeviceID=dev_id, Unit=2, Type=243, Subtype=31, Options=options, Used=1).Create()
                        if createDevice(dev_id, 3) and searchCode('total_power', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} Total (W)", DeviceID=dev_id, Unit=3, Type=243, Subtype=29, Used=1).Create()
                        if createDevice(dev_id, 11) and searchCode('power_a', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} A (W)", DeviceID=dev_id, Unit=11, Type=248, Subtype=1, Used=1).Create()
                        if createDevice(dev_id, 12) and searchCode('current_a', StatusProperties):
                            options = {}
                            options['Custom'] = '1;mA'
                            DomoticzEx.Unit(Name=f"{dev['name']} A (mA)", DeviceID=dev_id, Unit=12, Type=243, Subtype=31, Options=options, Used=1).Create()
                        if createDevice(dev_id, 13) and searchCode('direction_a', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} A (Direction)", DeviceID=dev_id, Unit=13, Type=243, Subtype=19, Used=1).Create()
                        if createDevice(dev_id, 14) and (searchCode('energy_forword_a', StatusProperties) or searchCode('forward_energy_a', StatusProperties)):
                            # DomoticzEx.Unit(Name=dev['name'] + ' A Forward (kWh)', DeviceID=dev_id, Unit=14, Type=243, Subtype=29, Used=1).Create()
                            options = {}
                            options['Custom'] = '1;kWh'
                            DomoticzEx.Unit(Name=f"{dev['name']} A Forward (kWh)", DeviceID=dev_id, Unit=14, Type=243, Subtype=31, Options=options, Used=1).Create()
                        if createDevice(dev_id, 15) and (searchCode('energy_reverse_a', StatusProperties) or searchCode('reverse_energy_a', StatusProperties)):
                            # DomoticzEx.Unit(Name=dev['name'] + ' A Reverse (kWh)', DeviceID=dev_id, Unit=15, Type=243, Subtype=29, Used=1).Create()
                            options = {}
                            options['Custom'] = '1;kWh'
                            DomoticzEx.Unit(Name=f"{dev['name']} A Reverse (kWh)", DeviceID=dev_id, Unit=15, Type=243, Subtype=31, Options=options, Used=1).Create()
                        if createDevice(dev_id, 21) and searchCode('power_b', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} B (W)", DeviceID=dev_id, Unit=21, Type=248, Subtype=1, Used=1).Create()
                        if createDevice(dev_id, 22) and searchCode('current_b', StatusProperties):
                            options = {}
                            options['Custom'] = '1;mA'
                            DomoticzEx.Unit(Name=f"{dev['name']} B (mA)", DeviceID=dev_id, Unit=22, Type=243, Subtype=31, Options=options, Used=1).Create()
                        if createDevice(dev_id, 23) and searchCode('direction_b', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} B (Direction)", DeviceID=dev_id, Unit=23, Type=243, Subtype=19, Used=1).Create()
                        if createDevice(dev_id, 24) and (searchCode('energy_forword_b', StatusProperties) or searchCode('forward_energy_b', StatusProperties)):
                            # DomoticzEx.Unit(Name=dev['name'] + ' B Forward (kWh)', DeviceID=dev_id, Unit=24, Type=243, Subtype=29, Used=1).Create()
                            options = {}
                            options['Custom'] = '1;kWh'
                            DomoticzEx.Unit(Name=f"{dev['name']} B Forward (kWh)", DeviceID=dev_id, Unit=24, Type=243, Subtype=31, Options=options, Used=1).Create()
                        if createDevice(dev_id, 25) and (searchCode('energy_reverse_b', StatusProperties) or searchCode('reverse_energy_b', StatusProperties)):
                            # DomoticzEx.Unit(Name=dev['name'] + ' B Reverse (kWh)', DeviceID=dev_id, Unit=25, Type=243, Subtype=29, Used=1).Create()
                            options = {}
                            options['Custom'] = '1;kWh'
                            DomoticzEx.Unit(Name=f"{dev['name']} B Reverse (kWh)", DeviceID=dev_id, Unit=25, Type=243, Subtype=31, Options=options, Used=1).Create()

                    if dev_type == 'powermeter' and (searchCode('switch_1', StatusProperties) or searchCode('switch', StatusProperties)) and not searchCode('phase_a', StatusProperties):
                        if  createDevice(dev_id, 1) and (searchCode('switch_1', StatusProperties) or searchCode('switch', StatusProperties)):
                            Log(event='log', message='Create Powermeter')
                            DomoticzEx.Unit(Name=dev['name'], DeviceID=dev_id, Unit=1, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev_id, 2) and searchCode('cur_current', StatusProperties):
                            options = {}
                            options['Custom'] = '1;mA'
                            DomoticzEx.Unit(Name=f"{dev['name']} (mA)", DeviceID=dev_id, Unit=2, Type=243, Subtype=31, Options=options, Used=1).Create()
                        if createDevice(dev_id, 3) and searchCode('cur_power', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (kWh)", DeviceID=dev_id, Unit=3, Type=243, Subtype=29, Used=1).Create()
                        if createDevice(dev_id, 4) and searchCode('cur_voltage', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (V)", DeviceID=dev_id, Unit=4, Type=243, Subtype=8, Used=1).Create()
                        if createDevice(dev_id, 5) and searchCode('fault', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Fault)", DeviceID=dev_id, Unit=5, Type=243, Subtype=19, Image=13, Used=1).Create()

                    if dev_type == 'gateway':
                        if createDevice(dev_id, 1):
                            Log(event='create', message='Create device Gateway')
                            if searchCode('master_state', StatusProperties):
                                DomoticzEx.Unit(Name=dev['name'], DeviceID=dev_id, Unit=1, Type=243, Subtype=19, Used=1).Create()
                            else:
                                DomoticzEx.Unit(Name=dev['name'], DeviceID=dev_id, Unit=1, Type=243, Subtype=19, Used=0).Create()

                    if dev_type == 'doorcontact':
                        if createDevice(dev_id, 1):
                            Log(event='create', message='Create device Doorcontact')
                            DomoticzEx.Unit(Name=dev['name'], DeviceID=dev_id, Unit=1, Type=244, Subtype=73, Switchtype=11, Used=1).Create()

                    if dev_type == 'pirlight':
                        if createDevice(dev_id, 2) and searchCode('switch_pir', FunctionProperties):
                            Log(event='create', message='Create device Pirlight')
                            DomoticzEx.Unit(Name=f"{dev['name']} (Pir State)", DeviceID=dev_id, Unit=2, Type=244, Subtype=73, Switchtype=8, Image=9, Used=1).Create()
                        if createDevice(dev_id, 3) and searchCode('device_mode', FunctionProperties):
                            for item in FunctionProperties:
                                if item['code'] == 'device_mode':
                                    the_values = json.loads(item['values'])
                                    mode = ['off']
                                    if item['type'] == 'Bitmap':
                                        mode.extend(the_values['label'])
                                    else:
                                        mode.extend(the_values['range'])
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                            DomoticzEx.Unit(Name=f"{dev['name']} (Mode)", DeviceID=dev_id, Unit=3, Type=244, Subtype=62, Switchtype=18, Options=options, Image=9, Used=1).Create()
                        if createDevice(dev_id, 4) and searchCode('pir_sensitivity', FunctionProperties):
                            for item in FunctionProperties:
                                if item['code'] == 'pir_sensitivity':
                                    the_values = json.loads(item['values'])
                                    mode = ['off']
                                    if item['type'] == 'Bitmap':
                                        mode.extend(the_values['label'])
                                    else:
                                        mode.extend(the_values['range'])
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                            DomoticzEx.Unit(Name=f"{dev['name']} (Sensitivity)", DeviceID=dev_id, Unit=4, Type=244, Subtype=62, Switchtype=18, Options=options, Image=9, Used=1).Create()

                    if dev_type == 'smokedetector':
                        if createDevice(dev_id, 1):
                            Log(event='create', message='Create device Smokedetector')
                            DomoticzEx.Unit(Name=dev['name'], DeviceID=dev_id, Unit=1, Type=244, Subtype=73, Switchtype=5, Used=1).Create()
                            DomoticzEx.Unit(Name=f"{dev['name']} (Alarm)", DeviceID=dev_id, Unit=2, Type=243, Subtype=19, Used=1).Create()

                    if dev_type == 'garagedooropener':
                        if createDevice(dev_id, 1) and searchCode('switch_1', FunctionProperties):
                            Log(event='create', message='Create device Garage door opener')
                            DomoticzEx.Unit(Name=dev['name'], DeviceID=dev_id, Unit=1, Type=244, Subtype=73, Switchtype=5, Used=1).Create()
                        if createDevice(dev_id, 2) and searchCode('doorcontact_state', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Contact state)", DeviceID=dev_id, Unit=2, Type=244, Subtype=73, Switchtype=11, Used=1).Create()
                        if createDevice(dev_id, 3) and searchCode('door_control_1', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (State)", DeviceID=dev_id, Unit=3, Type=244, Subtype=73, Switchtype=11, Used=1).Create()

                    if dev_type == 'feeder':
                        if createDevice(dev_id, 1) and searchCode('manual_feed', FunctionProperties):
                            Log(event='create', message='Create device Feeder')
                            for item in FunctionProperties:
                                if item['code'] == 'manual_feed':
                                    the_values = json.loads(item['values'])
                                    mode = ['0']
                                    for num in range(the_values['min'],the_values['max'] + 1):
                                        mode.extend([str(num)])
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                            DomoticzEx.Unit(Name=f"{dev['name']} (Manual)", DeviceID=dev_id, Unit=1, Type=244, Subtype=62, Switchtype=18, Options=options, Image=7, Used=1).Create()
                        if createDevice(dev_id, 2) and searchCode('feed_state', StatusProperties):
                            for item in StatusProperties:
                                if item['code'] == 'feed_state':
                                    the_values = json.loads(item['values'])
                                    mode = ['off']
                                    if item['type'] == 'Bitmap':
                                        mode.extend(the_values['label'])
                                    else:
                                        mode.extend(the_values['range'])
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                            DomoticzEx.Unit(Name=f"{dev['name']} (Status)", DeviceID=dev_id, Unit=2, Type=244, Subtype=62, Switchtype=18, Options=options, Image=9, Used=1).Create()
                        if createDevice(dev_id, 3) and searchCode('feed_report', StatusProperties):
                            for item in StatusProperties:
                                if item['code'] == 'feed_report':
                                    the_values = json.loads(item['values'])
                                    mode = ['0']
                                    for num in range(the_values['min'],the_values['max'] + 1):
                                        mode.extend([str(num)])
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                            DomoticzEx.Unit(Name=f"{dev['name']} (Report)", DeviceID=dev_id, Unit=3, Type=244, Subtype=62, Switchtype=18, Options=options, Image=7, Used=1).Create()
                        if createDevice(dev_id, 5) and searchCode('light', FunctionProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Light)", DeviceID=dev_id, Unit=5, Type=244, Subtype=73, Switchtype=0, Used=1).Create()

                    if dev_type == 'waterleak':
                        if createDevice(dev_id, 1):
                            Log(event='create', message='Create device water leak sesor')
                            DomoticzEx.Unit(Name=dev['name'], DeviceID=dev_id, Unit=1, Type=243, Subtype=22, Switchtype=0, Image=11, Used=1).Create()

                    if dev_type == 'presence':
                        if createDevice(dev_id, 1):
                            Log(event='create', message='Create device PIR sensor')
                            DomoticzEx.Unit(Name=dev['name'], DeviceID=dev_id, Unit=1, Type=244, Subtype=73, Switchtype=0, Used=1).Create()

                    if dev_type == 'irrigation':
                        multizone = searchCode('switch_2', FunctionProperties) or searchCode('switch_2', StatusProperties)
                        if multizone:
                            # Multi-zone controller: units 1-4 are zones switch_1 ... switch_4
                            for unit in range(1, 5):
                                if createDevice(dev['id'], unit) and (searchCode('switch_' + str(unit), FunctionProperties) or searchCode('switch_' + str(unit), StatusProperties)):
                                    DomoticzEx.Unit(Name=dev['name'] + ' (Zone ' + str(unit) + ')', DeviceID=dev['id'], Unit=unit, Type=244, Subtype=73, Switchtype=0, Image=22, Used=1).Create()
                        elif createDevice(dev['id'], 1) and (searchCode('switch', FunctionProperties) or searchCode('switch_1', FunctionProperties)):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Power)", DeviceID=dev['id'], Unit=1, Type=244, Subtype=73, Switchtype=0, Image=22, Used=1).Create()
                        if createDevice(dev_id, 2) and searchCode('work_state', StatusProperties):
                            for item in StatusProperties:
                                if item['code'] == 'work_state':
                                    the_values = json.loads(item['values'])
                                    mode = ['off']
                                    if item['type'] == 'Bitmap':
                                        mode.extend(the_values['label'])
                                    else:
                                        mode.extend(the_values['range'])
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                            DomoticzEx.Unit(Name=f"{dev['name']} (Status)", DeviceID=dev_id, Unit=2, Type=244, Subtype=62, Switchtype=18, Options=options, Image=22, Used=1).Create()
                        if createDevice(dev_id, 3) and searchCode('areaone', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Area One)", DeviceID=dev_id, Unit=3, Type=244, Subtype=73, Switchtype=0, Image=22, Used=1).Create()
                        if createDevice(dev_id, 4) and searchCode('areatwo', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Area Two)", DeviceID=dev_id, Unit=4, Type=244, Subtype=73, Switchtype=0, Image=22, Used=1).Create()
                        if createDevice(dev_id, 5) and searchCode('areathree', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Area Three)", DeviceID=dev_id, Unit=5, Type=244, Subtype=73, Switchtype=0, Image=22, Used=1).Create()
                        if createDevice(dev_id, 6) and searchCode('areafour', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Area Four)", DeviceID=dev_id, Unit=6, Type=244, Subtype=73, Switchtype=0, Image=22, Used=1).Create()
                        if createDevice(dev_id, 7) and searchCode('areafive', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Area Five)", DeviceID=dev_id, Unit=7, Type=244, Subtype=73, Switchtype=0, Image=22, Used=1).Create()
                        if createDevice(dev_id, 8) and searchCode('areasix', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Area Six)", DeviceID=dev_id, Unit=8, Type=244, Subtype=73, Switchtype=0, Image=22, Used=1).Create()

                    if dev_type == 'wswitch':
                        # if createDevice(dev_id, 1) and searchCode('switch1_value', StatusProperties):
                        #     DomoticzEx.Unit(Name=dev['name'] + ' single click (Switch 1)', DeviceID=dev_id, Unit=11, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        #     DomoticzEx.Unit(Name=dev['name'] + ' double click (Switch 1)', DeviceID=dev_id, Unit=12, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        #     DomoticzEx.Unit(Name=dev['name'] + ' long press (Switch 1)', DeviceID=dev_id, Unit=13, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        for x in range(1, 10):
                            if createDevice(dev_id, x) and searchCode(f"switch{x}_value", StatusProperties):
                                for item in StatusProperties:
                                    if item['code'] == f"switch{x}_value":
                                        the_values = json.loads(item['values'])
                                        mode = ['off']
                                        if item['type'] == 'Bitmap':
                                            mode.extend(the_values['label'])
                                        else:
                                            mode.extend(the_values['range'])
                                        options = {}
                                        options['LevelOffHidden'] = 'true'
                                        options['LevelActions'] = ''
                                        options['LevelNames'] = '|'.join(mode)
                                        options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                                DomoticzEx.Unit(Name=f"{dev['name']} (Switch {x})", DeviceID=dev_id, Unit=x, Type=244, Subtype=62, Switchtype=18, Options=options, Image=9, Used=1).Create()
                            if createDevice(dev_id, x) and searchCode(f"switch_type_{x}", StatusProperties):
                                for item in StatusProperties:
                                    if item['code'] == f"switch_type_{x}":
                                        the_values = json.loads(item['values'])
                                        mode = ['off']
                                        if item['type'] == 'Bitmap':
                                            mode.extend(the_values['label'])
                                        else:
                                            mode.extend(the_values['range'])
                                        options = {}
                                        options['LevelOffHidden'] = 'true'
                                        options['LevelActions'] = ''
                                        options['LevelNames'] = '|'.join(mode)
                                        options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                                DomoticzEx.Unit(Name=f"{dev['name']} (Switch {x})", DeviceID=dev_id, Unit=x, Type=244, Subtype=62, Switchtype=18, Options=options, Image=9, Used=1).Create()
                            if createDevice(dev_id, x) and searchCode(f"switch_mode{x}", StatusProperties):
                                for item in StatusProperties:
                                    if item['code'] == f"switch_mode{x}":
                                        the_values = json.loads(item['values'])
                                        mode = ['off']
                                        if item['type'] == 'Bitmap':
                                            mode.extend(the_values['label'])
                                        else:
                                            mode.extend(the_values['range'])
                                        options = {}
                                        options['LevelOffHidden'] = 'true'
                                        options['LevelActions'] = ''
                                        options['LevelNames'] = '|'.join(mode)
                                        options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                                DomoticzEx.Unit(Name=f"{dev['name']} (Switch {x})", DeviceID=dev_id, Unit=x, Type=244, Subtype=62, Switchtype=18, Options=options, Image=9, Used=1).Create()

                    if dev_type == 'starlight':
                        if createDevice(dev_id, 1) and searchCode('switch_led', FunctionProperties):
                            Log(event='create', message='Create device Starlight')
                            DomoticzEx.Unit(Name=dev['name'], DeviceID=dev_id, Unit=1, Type=241, Subtype=2, Switchtype=7, Used=1).Create()
                        if createDevice(dev_id, 2) and searchCode('colour_switch', FunctionProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Colour)", DeviceID=dev_id, Unit=2, Type=244, Subtype=73, Switchtype=0, Used=1).Create()
                        if createDevice(dev_id, 3) and searchCode('laser_switch', FunctionProperties) and searchCode('laser_bright', FunctionProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Laser)", DeviceID=dev_id, Unit=3, Type=241, Subtype=3, Switchtype=7, Used=1).Create()
                        if createDevice(dev_id, 4) and searchCode('fan_switch', FunctionProperties) and searchCode('fan_speed', FunctionProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Fan)", DeviceID=dev_id, Unit=4, Type=241, Subtype=3, Switchtype=7, Image=7, Used=1).Create()

                    if dev_type == 'smartlock':
                        if createDevice(dev_id, 1) and (searchCode('lock_motor_state', StatusProperties) or searchCode('rtc_lock', StatusProperties) or searchCode('closed_opened', StatusProperties) or searchCode('closed_opened_kit', StatusProperties)):
                            Log(event='create', message='Create device smart lock')
                            DomoticzEx.Unit(Name=f"{dev['name']} (State)", DeviceID=dev_id, Unit=1, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev_id, 2) and (searchCode('alarm_lock', StatusProperties) or searchCode('lock_alarm_kit', StatusProperties)):
                            alarm_code = 'alarm_lock' if searchCode('alarm_lock', StatusProperties) else 'lock_alarm_kit'
                            options = {}
                            options['LevelOffHidden'] = 'true'
                            options['LevelActions'] = ''
                            options['LevelNames'] = 'off|alarm'
                            options['SelectorStyle'] = '0'
                            for item in StatusProperties:
                                if item['code'] == alarm_code:
                                    try:
                                        the_values = json.loads(item.get('values') or '{}')
                                    except Exception:
                                        the_values = {}
                                    mode = ['off']
                                    if item.get('type') == 'Bitmap':
                                        mode.extend(the_values.get('label', []))
                                    elif isinstance(the_values, dict):
                                        mode.extend(the_values.get('range', []))
                                    if len(mode) > 1:
                                        options['LevelNames'] = '|'.join(mode)
                                        options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                                    break
                            DomoticzEx.Unit(Name=f"{dev['name']} (Status)", DeviceID=dev_id, Unit=2, Type=244, Subtype=62, Switchtype=18, Options=options, Image=13, Used=1).Create()
                        for unit, codes, label in ((3, ('unlock_ble',), 'BLE'), (4, ('unlock_card', 'unlock_card_kit'), 'Card'), (5, ('unlock_fingerprint', 'unlock_fingerprint_kit'), 'Fingerprint'),
                            (6, ('unlock_password', 'unlock_password_kit'), 'Password'), (7, ('unlock_app', 'unlock_phone_remote_kit'), 'App'), (8, ('unlock_key',), 'Key'), (9, ('unlock_face',), 'Face'), (10, ('unlock_hand',), 'Hand'),
                            (11, ('unlock_temporary', 'unlock_temporary_kit'), 'Temporary')):
                            if createDevice(dev_id, unit) and any(searchCode(code, StatusProperties) for code in codes):
                                DomoticzEx.Unit(Name=f"{dev['name']} ({label})", DeviceID=dev_id, Unit=unit,
                                                Type=244, Subtype=73, Switchtype=11, Used=1).Create()

                    if dev_type == 'aromatherapy':
                        Log(event='create', message='Create device Aromatherapy')
                        if createDevice(dev_id, 1) and searchCode('Power', FunctionProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']}", DeviceID=dev_id, Unit=1, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev_id, 2) and searchCode('Light', FunctionProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Light)", DeviceID=dev_id, Unit=2, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev_id, 3) and searchCode('lightmode', FunctionProperties):
                            for item in FunctionProperties:
                                if item['code'] == 'lightmode':
                                    the_values = json.loads(item['values'])
                                    mode = ['off']
                                    if item['type'] == 'Bitmap':
                                        mode.extend(the_values['label'])
                                    else:
                                        mode.extend(the_values['range'])
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                            DomoticzEx.Unit(Name=f"{dev['name']} (Lightmode)", DeviceID=dev_id, Unit=3, Type=244, Subtype=62, Switchtype=18, Options=options, Image=9, Used=1).Create()
                        if createDevice(dev_id, 4) and searchCode('dp_mist_grade', FunctionProperties):
                            for item in FunctionProperties:
                                if item['code'] == 'dp_mist_grade':
                                    the_values = json.loads(item['values'])
                                    mode = ['off']
                                    if item['type'] == 'Bitmap':
                                        mode.extend(the_values['label'])
                                    else:
                                        mode.extend(the_values['range'])
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                            DomoticzEx.Unit(Name=f"{dev['name']} (Mist grade)", DeviceID=dev_id, Unit=4, Type=244, Subtype=62, Switchtype=18, Options=options, Image=9, Used=1).Create()
                        if createDevice(dev_id, 5) and searchCode('work_mode', FunctionProperties):
                            for item in FunctionProperties:
                                if item['code'] == 'work_mode':
                                    the_values = json.loads(item['values'])
                                    mode = ['off']
                                    if item['type'] == 'Bitmap':
                                        mode.extend(the_values['label'])
                                    else:
                                        mode.extend(the_values['range'])
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                            DomoticzEx.Unit(Name=f"{dev['name']} (Scene)", DeviceID=dev_id, Unit=5, Type=244, Subtype=62, Switchtype=18, Options=options, Image=9, Used=1).Create()
                        if createDevice(dev_id, 6) and searchCode('colour_data', FunctionProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (RGB)", DeviceID=dev_id, Unit=6, Type=241, Subtype=4, Switchtype=7, Used=1).Create()

                    if dev_type == 'dehumidifier':
                        if createDevice(dev_id, 1) and searchCode('switch', FunctionProperties):
                            Log(event='create', message='Create device Dehumidifier')
                            DomoticzEx.Unit(Name=dev['name'], DeviceID=dev_id, Unit=1, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev_id, 2) and (searchCode('dehumidify_set_value', FunctionProperties) or searchCode('dehumidify_set_enum', FunctionProperties)):
                            if searchCode('dehumidify_set_value', FunctionProperties):
                                for item in FunctionProperties:
                                    if item['code'] == 'dehumidify_set_value':
                                        the_values = json.loads(item['values'])
                                        options = {'ValueStep':the_values['step'], 'ValueMin':the_values['min'], 'ValueMax':the_values['max'], 'ValueUnit':'%'}
                                DomoticzEx.Unit(Name=f"{dev['name']} (dehumidify)", DeviceID=dev_id, Unit=2, Type=242, Subtype=1, Options=options, Image=9, Used=1).Create()
                            elif searchCode('dehumidify_set_enum', FunctionProperties):
                                for item in FunctionProperties:
                                    if item['code'] == 'dehumidify_set_enum':
                                        the_values = json.loads(item['values'])
                                        range_vals = the_values.get('range', [])
                                        # Vibrix DryFlow20 Pro uses 'range' instead of 'step/min/max'
                                        if 'step' in the_values:
                                            step = the_values['step']
                                        else:
                                            if len(range_vals) >= 2:
                                                try:
                                                    step = int(range_vals[1]) - int(range_vals[0])
                                                except ValueError:
                                                    step = 5
                                            else:
                                                step = 5
                                        if 'min' in the_values and 'max' in the_values:
                                            vmin = the_values['min']
                                            vmax = the_values['max']
                                        elif range_vals:
                                            vmin = range_vals[0]
                                            vmax = range_vals[-1]
                                        else:
                                            vmin, vmax = 0, 100
                                        options = {'ValueStep': step, 'ValueMin': int(vmin), 'ValueMax': int(vmax), 'ValueUnit': '%'}
                                DomoticzEx.Unit(Name=f"{dev['name']} (dehumidify)", DeviceID=dev_id, Unit=2, Type=242, Subtype=1, Options=options, Image=9, Used=1).Create()
                        if createDevice(dev_id, 3) and searchCode('fan_speed_enum', StatusProperties):
                            for item in StatusProperties:
                                if item['code'] == 'fan_speed_enum':
                                    the_values = json.loads(item['values'])
                                    mode = ['off']
                                    if item['type'] == 'Bitmap':
                                        mode.extend(the_values['label'])
                                    else:
                                        mode.extend(the_values['range'])
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                            DomoticzEx.Unit(Name=f"{dev['name']} (fan speed)", DeviceID=dev_id, Unit=3, Type=244, Subtype=62, Switchtype=18, Options=options, Image=7, Used=1).Create()
                        if createDevice(dev_id, 4) and searchCode('mode', StatusProperties):
                            for item in StatusProperties:
                                if item['code'] == 'mode':
                                    the_values = json.loads(item['values'])
                                    mode = ['off']
                                    if item['type'] == 'Bitmap':
                                        mode.extend(the_values['label'])
                                    else:
                                        mode.extend(the_values['range'])
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                                    DomoticzEx.Unit(Name=f"{dev['name']} (Fan)", DeviceID=dev_id, Unit=4, Type=244, Subtype=62, Switchtype=18, Options=options, Image=7, Used=1).Create()
                        if createDevice(dev_id, 5) and searchCode('fault', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Fault)", DeviceID=dev_id, Unit=5, Type=243, Subtype=19, Image=13, Used=1).Create()
                        if createDevice(dev_id, 6) and (searchCode('temp_indoor', StatusProperties)):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Temperature)", DeviceID=dev_id, Unit=6, Type=80, Subtype=5, Used=0).Create()
                        if createDevice(dev_id, 7) and (searchCode('humidity_indoor', StatusProperties)):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Humidity)", DeviceID=dev_id, Unit=7, Type=81, Subtype=1, Used=0).Create()
                        if createDevice(dev_id, 8) and ((searchCode('temp_indoor', StatusProperties) and searchCode('humidity_indoor', StatusProperties))):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Temperature + Humidity)", DeviceID=dev_id, Unit=8, Type=82, Subtype=5, Used=1).Create()
                        if createDevice(dev_id, 9) and searchCode('child_lock', FunctionProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Child lock)", DeviceID=dev_id, Unit=9, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev_id, 10) and (searchCode('anion', FunctionProperties) or searchCode('anion', StatusProperties)):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Anion)", DeviceID=dev_id, Unit=10, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev_id, 11) and searchCode('filter_reset', FunctionProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Filter reset)", DeviceID=dev_id, Unit=11, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev_id, 12) and searchCode('filter_life', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Filter life)", DeviceID=dev_id, Unit=12, Type=243, Subtype=6, Used=1).Create()
                        if createDevice(dev_id, 13) and searchCode('runtime_total_reset', FunctionProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Runtime total Reset)", DeviceID=dev_id, Unit=13, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev_id, 14) and searchCode('type_of_equipment', StatusProperties):
                            options = {}
                            options['Custom'] = '1;Hour'
                            DomoticzEx.Unit(Name=f"{dev['name']} (Runtime)", DeviceID=dev_id, Unit=14, Type=243, Subtype=31, Options=options, Used=1).Create()

                    if dev_type == 'infrared_ac':
                        if createDevice(dev_id, 1):
                            Log(event='create', message='Create device Infrared AC')
                            DomoticzEx.Unit(Name=f"{dev['name']} (Power)", DeviceID=dev_id, Unit=1, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev_id, 2) and searchCode('temp', StatusProperties):
                                DomoticzEx.Unit(Name=f"{dev['name']} (Thermostat)", DeviceID=dev_id, Unit=2, Type=242, Subtype=1, Used=1).Create()
                        if createDevice(dev_id, 3) and searchCode('mode', StatusProperties):
                            for item in StatusProperties:
                                if item['code'] == 'mode':
                                    the_values = json.loads(item['values'])
                                    mode = ['0']
                                    for num in range(the_values['min'],the_values['max'] + 1):
                                        mode.extend([str(num)])
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                                    DomoticzEx.Unit(Name=f"{dev['name']} (Mode)", DeviceID=dev_id, Unit=3, Type=244, Subtype=62, Switchtype=18, Options=options, Used=1).Create()
                        if createDevice(dev_id, 4) and searchCode('wind', StatusProperties):
                            for item in StatusProperties:
                                if item['code'] == 'wind':
                                    the_values = json.loads(item['values'])
                                    mode = ['0']
                                    for num in range(the_values['min'],the_values['max'] + 1):
                                        mode.extend([str(num)])
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                                    DomoticzEx.Unit(Name=f"{dev['name']} (Fan)", DeviceID=dev_id, Unit=4, Type=244, Subtype=62, Switchtype=18, Options=options, Image=7, Used=1).Create()
                        # if createDevice(dev_id, 5) and searchCode('anion', FunctionProperties):
                        #     DomoticzEx.Unit(Name=f"{dev['name']} (anion)", DeviceID=dev_id, Unit=5, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        # if createDevice(dev_id, 6) and (searchCode('temp_indoor', StatusProperties)):
                        #     DomoticzEx.Unit(Name=f"{dev['name']} (Temperature)", DeviceID=dev_id, Unit=6, Type=80, Subtype=5, Used=0).Create()
                        # if createDevice(dev_id, 7) and (searchCode('humidity_indoor', StatusProperties)):
                        #     DomoticzEx.Unit(Name=f"{dev['name']} (Humidity)", DeviceID=dev_id, Unit=7, Type=81, Subtype=1, Used=0).Create()
                        # if createDevice(dev_id, 8) and ((searchCode('temp_indoor', StatusProperties) and searchCode('humidity_indoor', StatusProperties))):
                        #     DomoticzEx.Unit(Name=f"{dev['name']} (Temperature + Humidity)", DeviceID=dev_id, Unit=8, Type=82, Subtype=5, Used=1).Create()

                    if dev_type == 'vacuum':
                        # Support both power_go (old) and switch_go (Redkey R10)
                        if createDevice(dev_id, 1) and (searchCode('power_go', FunctionProperties) or searchCode('switch_go', FunctionProperties)):
                            Log(event='create', message='Create device Robot vacuum')
                            DomoticzEx.Unit(Name=f"{dev['name']} Running", DeviceID=dev_id, Unit=1, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev_id, 2) and searchCode('switch_charge', FunctionProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Charge)", DeviceID=dev_id, Unit=2, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev_id, 3) and searchCode('mode', FunctionProperties):
                            for item in FunctionProperties:
                                if item['code'] == 'mode':
                                    the_values = json.loads(item['values'])
                                    mode = ['off']
                                    if item['type'] == 'Bitmap':
                                        mode.extend(the_values['label'])
                                    else:
                                        mode.extend(the_values['range'])
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                            DomoticzEx.Unit(Name=f"{dev['name']} (Mode)", DeviceID=dev_id, Unit=3, Type=244, Subtype=62, Switchtype=18, Options=options, Used=1).Create() #Image=7,
                        if createDevice(dev_id, 4) and searchCode('suction', FunctionProperties):
                            for item in FunctionProperties:
                                if item['code'] == 'suction':
                                    the_values = json.loads(item['values'])
                                    mode = ['off']
                                    if item['type'] == 'Bitmap':
                                        mode.extend(the_values['label'])
                                    else:
                                        mode.extend(the_values['range'])
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                            DomoticzEx.Unit(Name=f"{dev['name']} (Suction)", DeviceID=dev_id, Unit=4, Type=244, Subtype=62, Switchtype=18, Options=options, Used=1).Create()
                        if createDevice(dev_id, 5) and searchCode('cistern', FunctionProperties):
                            for item in FunctionProperties:
                                if item['code'] == 'cistern':
                                    the_values = json.loads(item['values'])
                                    mode = ['off']
                                    if item['type'] == 'Bitmap':
                                        mode.extend(the_values['label'])
                                    else:
                                        mode.extend(the_values['range'])
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                            DomoticzEx.Unit(Name=f"{dev['name']} (Cistern)", DeviceID=dev_id, Unit=5, Type=244, Subtype=62, Switchtype=18, Options=options, Used=1).Create()
                        if createDevice(dev_id, 6) and (searchCode('status', StatusProperties) or searchCode('status', FunctionProperties)):
                            # For Redkey R10, status is an Enum with many values
                            if searchCode('status', FunctionProperties):
                                for item in FunctionProperties:
                                    if item['code'] == 'status':
                                        the_values = json.loads(item['values'])
                                        mode = []
                                        if item['type'] == 'Bitmap':
                                            mode.extend(the_values['label'])
                                        else:
                                            mode.extend(the_values['range'])
                                        options = {}
                                        options['LevelOffHidden'] = 'true'
                                        options['LevelActions'] = ''
                                        options['LevelNames'] = '|'.join(mode)
                                        options['SelectorStyle'] = '1' if len(mode) >= 5 else '0'
                                        DomoticzEx.Unit(Name=f"{dev['name']} (Status)", DeviceID=dev_id, Unit=6, Type=244, Subtype=62, Switchtype=18, Options=options, Used=1).Create()
                            else:
                                DomoticzEx.Unit(Name=f"{dev['name']} (Status)", DeviceID=dev_id, Unit=6, Type=243, Subtype=19, Used=1).Create()
                        if createDevice(dev_id, 7) and searchCode('electricity_left', StatusProperties):
                                DomoticzEx.Unit(Name=f"{dev['name']} (Electricity left)", DeviceID=dev_id, Unit=7, Type=243, Subtype=6, Used=1).Create()
                        if createDevice(dev_id, 8) and (searchCode('edge_brush', StatusProperties) or searchCode('edge_brush_life', StatusProperties)):
                            options = {}
                            options['Custom'] = '1;Hour'
                            DomoticzEx.Unit(Name=f"{dev['name']} (Edge brush)", DeviceID=dev_id, Unit=8, Type=243, Subtype=31, Options=options, Used=1).Create()
                        if createDevice(dev_id, 9) and (searchCode('roll_brush', StatusProperties) or searchCode('roll_brush_life', StatusProperties)):
                            options = {}
                            options['Custom'] = '1;Hour'
                            DomoticzEx.Unit(Name=f"{dev['name']} (Roll brush)", DeviceID=dev_id, Unit=9, Type=243, Subtype=31, Options=options, Used=1).Create()
                        if createDevice(dev_id, 10) and (searchCode('filter', StatusProperties) or searchCode('filter_life', StatusProperties)):
                            options = {}
                            options['Custom'] = '1;Hour'
                            DomoticzEx.Unit(Name=f"{dev['name']} (Filter)", DeviceID=dev_id, Unit=10, Type=243, Subtype=31, Options=options, Used=1).Create()
                        if createDevice(dev_id, 11) and (searchCode('rag_life', StatusProperties)):
                            options = {}
                            options['Custom'] = '1;Hour'
                            DomoticzEx.Unit(Name=f"{dev['name']} (Rag brush)", DeviceID=dev_id, Unit=11, Type=243, Subtype=31, Options=options, Used=1).Create()
                        if createDevice(dev_id, 12) and searchCode('fault', StatusProperties):
                                DomoticzEx.Unit(Name=f"{dev['name']} (Fault)", DeviceID=dev_id, Unit=12, Type=243, Subtype=19, Image=13, Used=1).Create()
                        if createDevice(dev_id, 13) and searchCode('pause', FunctionProperties):
                                DomoticzEx.Unit(Name=f"{dev['name']} (Pause)", DeviceID=dev_id, Unit=13, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev_id, 14) and searchCode('seek', FunctionProperties):
                                DomoticzEx.Unit(Name=f"{dev['name']} (Seek)", DeviceID=dev_id, Unit=14, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev_id, 15) and searchCode('dust_collection_switch', FunctionProperties):
                                DomoticzEx.Unit(Name=f"{dev['name']} (Dust collection)", DeviceID=dev_id, Unit=15, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev_id, 16) and searchCode('cruise_switch', FunctionProperties):
                                DomoticzEx.Unit(Name=f"{dev['name']} (Cruise)", DeviceID=dev_id, Unit=16, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev_id, 17) and searchCode('fan_boost_switch', FunctionProperties):
                                DomoticzEx.Unit(Name=f"{dev['name']} (Fan boost)", DeviceID=dev_id, Unit=17, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()

                    if dev_type == 'multifunctionalarm':
                        if createDevice(dev_id, 1):
                            Log(event='log', message=f"Multifunction alarm: {dev['name']}")
                            DomoticzEx.Unit(Name=dev['name'], DeviceID=dev_id, Unit=1, Type=243, Subtype=19, Used=0).Create()
                            UpdateDomoticz(dev_id, 1, 'update wait', 0, 0)

                    if dev_type == 'purifier':
                        if createDevice(dev_id, 1) and searchCode('switch', FunctionProperties):
                            Log(event='log', message='Create purifier device')
                            DomoticzEx.Unit(Name=dev['name'], DeviceID=dev_id, Unit=1, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev_id, 2) and searchCode('pm25', StatusProperties):
                            options = {}
                            options['Custom'] = '1;µg/m3'
                            DomoticzEx.Unit(Name=f"{dev['name']} (PM2.5)", DeviceID=dev_id, Unit=2, Type=243, Subtype=31, Options=options, Used=1).Create()
                        if createDevice(dev_id, 3) and searchCode('mode', StatusProperties):
                            for item in StatusProperties:
                                if item['code'] == 'mode':
                                    the_values = json.loads(item['values'])
                                    mode = ['off']
                                    if item['type'] == 'Bitmap':
                                        mode.extend(the_values['label'])
                                    else:
                                        mode.extend(the_values['range'])
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                            DomoticzEx.Unit(Name=f"{dev['name']} (mode)", DeviceID=dev_id, Unit=3, Type=244, Subtype=62, Switchtype=18, Options=options, Image=9, Used=1).Create()
                        if createDevice(dev_id, 4) and searchCode('speed', StatusProperties):
                            for item in StatusProperties:
                                if item['code'] == 'speed':
                                    the_values = json.loads(item['values'])
                                    mode = ['off']
                                    if item['type'] == 'Bitmap':
                                        mode.extend(the_values['label'])
                                    else:
                                        mode.extend(the_values['range'])
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                            DomoticzEx.Unit(Name=f"{dev['name']} (speed)", DeviceID=dev_id, Unit=4, Type=244, Subtype=62, Switchtype=18, Options=options, Image=7, Used=1).Create()
                        if createDevice(dev_id, 5) and searchCode('filter', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Filter)", DeviceID=dev_id, Unit=5, Type=243, Subtype=6, Used=1).Create()
                        if createDevice(dev_id, 6) and searchCode('air_quality', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Index)", DeviceID=dev_id, Unit=6, Type=243, Subtype=19, Used=1).Create()

                    if dev_type == 'smartkettle':
                        if createDevice(dev_id, 1) and searchCode('start', StatusProperties):
                            Log(event='create', message='Create device Smart Kettle')
                            DomoticzEx.Unit(Name=f"{dev['name']} (Start)", DeviceID=dev_id, Unit=1, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev_id, 2) and searchCode('status', StatusProperties):
                            for item in StatusProperties:
                                if item['code'] == 'status':
                                    the_values = json.loads(item['values'])
                                    mode = ['off']
                                    if item['type'] == 'Bitmap':
                                        mode.extend(the_values['label'])
                                    else:
                                        mode.extend(the_values['range'])
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = 0
                            DomoticzEx.Unit(Name=f"{dev['name']} (Status)", DeviceID=dev_id, Unit=2, Type=244, Subtype=62, Switchtype=18, Options=options, Used=1).Create()
                        if createDevice(dev_id, 3) and (searchCode('temperature', StatusProperties)):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Temperature)", DeviceID=dev_id, Unit=3, Type=80, Subtype=5, Used=0).Create()
                        if createDevice(dev_id, 4) and (searchCode('cook_temperature', StatusProperties)):
                            # options={'ValueStep':'0.5', 'ValueMin':'-200', 'ValueMax':'200', 'ValueUnit':'°C'}
                            for item in StatusProperties:
                                temp = 'cook_temperature'
                                if item['code'] == temp:
                                    the_values = json.loads(item['values'])
                                    options = {}
                                    options['ValueStep'] = get_scale(StatusProperties, temp, the_values['step'])
                                    options['ValueMin'] = get_scale(StatusProperties, temp, the_values['min'])
                                    options['ValueMax'] = get_scale(StatusProperties, temp, the_values['max'])
                                    options['ValueUnit'] = the_values['unit']
                            DomoticzEx.Unit(Name=f"{dev['name']} (Cook Temperature)", DeviceID=dev_id, Unit=4, Type=242, Subtype=1, Options=options, Used=1).Create()
                        if createDevice(dev_id, 5) and searchCode('fault', StatusProperties):
                                DomoticzEx.Unit(Name=f"{dev['name']} (Fault)", DeviceID=dev_id, Unit=5, Type=243, Subtype=19, Image=13, Used=1).Create()

                    if dev_type == 'mower':
                        if createDevice(dev_id, 1) and searchCode('MachineControlCmd', FunctionProperties):
                            Log(event='create', message='Create device Smart Mower')
                            for item in FunctionProperties:
                                if item['code'] == 'MachineControlCmd':
                                    the_values = json.loads(item['values'])
                                    mode = ['off']
                                    if item['type'] == 'Bitmap':
                                        mode.extend(the_values['label'])
                                    else:
                                        mode.extend(the_values['range'])
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                            DomoticzEx.Unit(Name=f"{dev['name']} (Control)", DeviceID=dev_id, Unit=1, Type=244, Subtype=62, Switchtype=18, Options=options, Used=1).Create()
                        if createDevice(dev_id, 2) and searchCode('MachineRainMode', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Rain Mode)", DeviceID=dev_id, Unit=2, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev_id, 3) and searchCode('MachineStatus', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Status)", DeviceID=dev_id, Unit=3, Type=243, Subtype=19, Image=13, Used=1).Create()
                        if createDevice(dev_id, 4) and searchCode('MachineWarning', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Warnig)", DeviceID=dev_id, Unit=4, Type=243, Subtype=19, Image=13, Used=1).Create()
                        if createDevice(dev_id, 5) and searchCode('MachineError', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Error)", DeviceID=dev_id, Unit=5, Type=243, Subtype=19, Image=13, Used=1).Create()
                        if createDevice(dev_id, 6) and searchCode('MachineWorkMode', FunctionProperties):
                            for item in FunctionProperties:
                                if item['code'] == 'MachineWorkMode':
                                    the_values = json.loads(item['values'])
                                    mode = ['off']
                                    if item['type'] == 'Bitmap':
                                        mode.extend(the_values['label'])
                                    else:
                                        mode.extend(the_values['range'])
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                            DomoticzEx.Unit(Name=f"{dev['name']} (WorkMode)", DeviceID=dev_id, Unit=6, Type=244, Subtype=62, Switchtype=18, Options=options, Used=1).Create()

                    if dev_type == 'human_presence':
                        if createDevice(dev_id, 1) and searchCode('presence_state', StatusProperties):
                            Log(event='create', message='Create device Human presence sensor')
                            DomoticzEx.Unit(Name=f"{dev['name']} (Presence)", DeviceID=dev_id, Unit=1, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev_id, 2) and searchCode('sensitivity', FunctionProperties):
                            for item in FunctionProperties:
                                if item['code'] == 'sensitivity':
                                    the_values = json.loads(item['values'])
                                    mode = ['0']
                                    for num in range(the_values['min'],the_values['max'] + 1):
                                        mode.extend([str(num)])
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                            DomoticzEx.Unit(Name=f"{dev['name']} (Sensitivity)", DeviceID=dev_id, Unit=2, Type=244, Subtype=62, Switchtype=18, Options=options, Image=9, Used=1).Create()
                        if createDevice(dev_id, 3) and (searchCode('near_detection', StatusProperties)):
                            for item in StatusProperties:
                                temp = 'near_detection'
                                if item['code'] == temp:
                                    the_values = json.loads(item['values'])
                                    options = {}
                                    options['ValueStep'] = get_scale(StatusProperties, temp, the_values['step'])
                                    options['ValueMin'] = get_scale(StatusProperties, temp, the_values['min'])
                                    options['ValueMax'] = get_scale(StatusProperties, temp, the_values['max'])
                                    options['ValueUnit'] = the_values['unit']
                            DomoticzEx.Unit(Name=f"{dev['name']} (Near detection)", DeviceID=dev_id, Unit=3, Type=242, Subtype=1, Options=options, Image=9, Used=1).Create()
                        if createDevice(dev_id, 4) and (searchCode('far_detection', StatusProperties)):
                            for item in StatusProperties:
                                temp = 'far_detection'
                                if item['code'] == temp:
                                    the_values = json.loads(item['values'])
                                    options = {}
                                    options['ValueStep'] = get_scale(StatusProperties, temp, the_values['step'])
                                    options['ValueMin'] = get_scale(StatusProperties, temp, the_values['min'])
                                    options['ValueMax'] = get_scale(StatusProperties, temp, the_values['max'])
                                    options['ValueUnit'] = the_values['unit']
                            DomoticzEx.Unit(Name=f"{dev['name']} (Far detection)", DeviceID=dev_id, Unit=4, Type=242, Subtype=1, Options=options, Image=9, Used=1).Create()
                        if createDevice(dev_id, 5) and searchCode('checking_result', StatusProperties):
                                DomoticzEx.Unit(Name=f"{dev['name']} (Result)", DeviceID=dev_id, Unit=5, Type=243, Subtype=19, Used=1).Create()
                        if createDevice(dev_id, 6) and (searchCode('target_dis_closest', StatusProperties)):
                            for item in StatusProperties:
                                temp = 'target_dis_closest'
                                if item['code'] == temp:
                                    the_values = json.loads(item['values'])
                                    options = {}
                                    options['ValueStep'] = get_scale(StatusProperties, temp, the_values['step'])
                                    options['ValueMin'] = get_scale(StatusProperties, temp, the_values['min'])
                                    options['ValueMax'] = get_scale(StatusProperties, temp, the_values['max'])
                                    options['ValueUnit'] = the_values['unit']
                            DomoticzEx.Unit(Name=f"{dev['name']} (Target)", DeviceID=dev_id, Unit=6, Type=242, Subtype=1, Options=options, Image=9, Used=1).Create()
                        if createDevice(dev_id, 10) and searchCode('presence_state', StatusProperties):
                            for item in StatusProperties:
                                if item['code'] == 'presence_state':
                                    the_values = json.loads(item['values'])
                                    mode = []
                                    if item['type'] == 'Bitmap':
                                        mode.extend(the_values['label'])
                                    else:
                                        mode.extend(the_values['range'])
                                    options = {}
                                    options['LevelOffHidden'] = 'false'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                            DomoticzEx.Unit(Name=f"{dev['name']} (Presence state)", DeviceID=dev_id, Unit=10, Type=244, Subtype=62, Switchtype=18, Options=options, Image=9, Used=1).Create()

                    if dev_type == 'evcharger':
                        if createDevice(dev_id, 1) and searchCode('switch', StatusProperties):
                            Log(event='log', message='Create EVcharger')
                            DomoticzEx.Unit(Name=f"{dev['name']} (Power)", DeviceID=dev_id, Unit=1, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev_id, 2) and searchCode('work_state', StatusProperties):
                                DomoticzEx.Unit(Name=f"{dev['name']} (Work state)", DeviceID=dev_id, Unit=2, Type=243, Subtype=19, Used=1).Create()
                        if createDevice(dev_id, 3) and searchCode('temp_current', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Temperature)", DeviceID=dev_id, Unit=3, Type=80, Subtype=5, Used=1).Create()
                        if createDevice(dev_id, 4) and searchCode('power_total', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (W)", DeviceID=dev_id, Unit=4, Type=248, Subtype=1, Used=1).Create()
                        if createDevice(dev_id, 5) and searchCode('charge_cur_set', StatusProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (A)", DeviceID=dev_id, Unit=5, Type=243, Subtype=23, Used=1).Create()
                        # if createDevice(dev_id, 6) and searchCode('forward_energy_total', StatusProperties) :
                        #     DomoticzEx.Unit(Name=dev['name'] + ' (kWh)', DeviceID=dev_id, Unit=6, Type=243, Subtype=29, Used=1).Create()
                        if createDevice(dev_id, 6) and searchCode('forward_energy_total', StatusProperties) :
                            options = {}
                            options['Custom'] = '1;kWh'
                            DomoticzEx.Unit(Name=f"{dev['name']} (kWh)", DeviceID=dev_id, Unit=6, Type=243, Subtype=31, Options=options, Used=1).Create()
                        if createDevice(dev_id, 7) and searchCode('online_state', StatusProperties):
                                DomoticzEx.Unit(Name=f"{dev['name']} (Online state)", DeviceID=dev_id, Unit=7, Type=243, Subtype=19, Used=1).Create()
                        # if createDevice(dev_id, 8) and searchCode('fault', StatusProperties):
                        #         DomoticzEx.Unit(Name=dev['name'] + ' (Fault)', DeviceID=dev_id, Unit=8, Type=243, Subtype=19, Image=13, Used=1).Create()

                    if dev_type in ('light'):
                        if createDevice(dev_id, 1) and searchCode('Light', FunctionProperties) and searchCode('work_mode', FunctionProperties) and (searchCode('colour_data', FunctionProperties) or searchCode('colour_data_v2', FunctionProperties)):
                            Log(event='create', message='Create device Light RGBW')
                            DomoticzEx.Unit(Name=dev['name'], DeviceID=dev_id, Unit=1, Type=241, Subtype=1, Switchtype=7, Used=1).Create()
                        if createDevice(dev_id, 2) and searchCode('Power', FunctionProperties):
                            DomoticzEx.Unit(Name=f"{dev['name']} (Power)", DeviceID=dev_id, Unit=2, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
                        if createDevice(dev_id, 3) and searchCode('lightmode', FunctionProperties):
                            for item in FunctionProperties:
                                if item['code'] == 'lightmode':
                                    the_values = json.loads(item['values'])
                                    mode = ['off']
                                    if item['type'] == 'Bitmap':
                                        mode.extend(the_values['label'])
                                    else:
                                        mode.extend(the_values['range'])
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                            DomoticzEx.Unit(Name=f"{dev['name']} (Lightmode)", DeviceID=dev_id, Unit=3, Type=244, Subtype=62, Switchtype=18, Options=options, Image=9, Used=1).Create()
                        if createDevice(dev_id, 4) and searchCode('dp_mist_grade', FunctionProperties):
                            for item in FunctionProperties:
                                if item['code'] == 'dp_mist_grade':
                                    the_values = json.loads(item['values'])
                                    mode = ['off']
                                    if item['type'] == 'Bitmap':
                                        mode.extend(the_values['label'])
                                    else:
                                        mode.extend(the_values['range'])
                                    options = {}
                                    options['LevelOffHidden'] = 'true'
                                    options['LevelActions'] = ''
                                    options['LevelNames'] = '|'.join(mode)
                                    options['SelectorStyle'] = '0' if len(mode) < 5 else '1'
                            DomoticzEx.Unit(Name=f"{dev['name']} (Mist grade)", DeviceID=dev_id, Unit=4, Type=244, Subtype=62, Switchtype=18, Options=options, Image=9, Used=1).Create()

                    if dev_type == 'infrared':
                        if createDevice(dev_id, 1):
                            Log(event='log', message=f"Infrared device: {dev['name']}")
                            DomoticzEx.Unit(Name=dev['name'], DeviceID=dev_id, Unit=1, Type=243, Subtype=19, Used=0).Create()
                            UpdateDomoticz(dev_id, 1, 'Infrared devices are not yet able to be controlled by the plugin.', 0, 0)

                    if createDevice(dev_id, 1) and dev_id not in str(Devices):
                        Log(event='log', message=f"No controls found for device: {dev['name']}")
                        DomoticzEx.Unit(Name=f"{dev['name']} (Unknown Device)", DeviceID=dev_id, Unit=1, Type=243, Subtype=19, Used=1).Create()
                        UpdateDomoticz(dev_id, 1, 'This device is not recognized. Please run the debug_discovery with Python from the tools directory and create an issue report at https://github.com/Xenomes/Domoticz-TinyTUYA-Plugin/issues so that the device can be added.', 0, 0)

                except Exception:
                    Error(event='create', message="Domoticz blocks new devices. Enable 'Accept new Hardware Devices'.")
                    return

                setConfigItem(
                    dev_id,
                    {
                        'key': dev['key'],
                        'category': dev_type,
                        'mac': dev.get('mac', '00:00:00:00:00:00'),
                        'ip': deviceinfo.get('ip', '127.0.0.1'),
                        'product_id': dev['product_id'],
                        'version': deviceinfo.get('version', '3.3')
                    }
                )

            # After the creation block: a device that still has no unit is
            # gone from Domoticz (deleted in Setup > Devices) while Tuya still
            # reports it. Do not fall into the status blocks below, which all
            # assume Units[1] exists, and say once that it was removed.
            if _skip_removed_in_domoticz(dev_id):
                continue

            if Devices:
                battery = is_battery_device(StatusProperties)

                if not battery:
                    try:
                        if online and Devices[dev_id].TimedOut == 1:
                            UpdateDomoticz(dev_id, 1, '', 0, 0)
                        elif not online and Devices[dev_id].TimedOut == 0:
                            UpdateDomoticz(dev_id, 1, False, 0, 1)
                    except Exception:
                        Log(event='log', message=f"Device {dev_name} offline")
                else:
                    # Battery devices never timeout
                    if Devices[dev_id].TimedOut == 1:
                        UpdateDomoticz(dev_id, 1, True, 0, 0)
                if online:
                    try:
                        def update_bool_device(code, unit, value=None, invert=False):
                            # Check if the given code is present and device is valid
                            if not searchCode(code, StatusProperties) or not checkDevice(dev_id, unit):
                                return False
                            # Get the current status of the device
                            if value is None:
                                currentstatus = StatusDeviceTuya(code)
                                if currentstatus is None:
                                    return False
                            else:
                                actual = StatusDeviceTuya(code)
                                if actual is None:
                                    return False
                                currentstatus = False if value == actual else True
                            currentstatus = bool(currentstatus)
                            if invert:
                                currentstatus = not currentstatus
                            UpdateDomoticz(dev_id, unit, currentstatus, int(currentstatus), 0)
                            return True

                        def update_value_device(code, unit, codeunit=None):
                            # Check if the given code is present and device is valid
                            if not searchCode(code, StatusProperties) or not get_unit(code, StatusProperties) not in [codeunit, None] or not checkDevice(dev_id, unit):
                                return False
                            # Get the current value of the device
                            currentvalue = StatusDeviceTuya(code)
                            if currentvalue is None:
                                return False
                            if str(currentvalue) != str(Devices[dev_id].Units[unit].sValue):
                                UpdateDomoticz(dev_id, unit, currentvalue, 0, 0)
                            return True

                        def update_nvalue_device(code, unit, codeunit=None):
                            # Check if the given code is present and device is valid
                            if not searchCode(code, StatusProperties) or not get_unit(code, StatusProperties) not in [codeunit, None] or not checkDevice(dev_id, unit):
                                return False
                            # Get the current value of the device
                            value = StatusDeviceTuya(code)
                            if value is None:
                                return False
                            if isinstance(value, (int, float)):
                                currentvalue = int(value)
                            else:
                                currentvalue = value
                            if str(currentvalue) != str(Devices[dev_id].Units[unit].nValue):
                                UpdateDomoticz(dev_id, unit, 0, currentvalue, 0)
                            return True

                        def update_dualvalue_device(code1, code2, unit):
                            # Check if the given code is present and device is valid
                            if not searchCode(code1, StatusProperties) or not searchCode(code2, StatusProperties) or not checkDevice(dev_id, unit):
                                return False
                            # Get the current value of the device
                            currentvalue1 = StatusDeviceTuya(code1)
                            currentvalue2 = StatusDeviceTuya(code2)
                            if currentvalue1 is None or currentvalue2 is None:
                                return False
                            currentdomo = Devices[dev_id].Units[unit].sValue
                            parts = currentdomo.split(';')
                            if len(parts) < 2 or str(currentvalue1) != str(parts[0]) or str(currentvalue2) != str(parts[1]):
                                UpdateDomoticz(dev_id, unit, f"{currentvalue1};{currentvalue2};0", 0, 0)
                            return True

                        def update_power_device(code, unit):
                            # Check if the given code is present and device is valid
                            if not searchCode(code, StatusProperties) or not checkDevice(dev_id, unit):
                                return False
                            # Get the power value of the device
                            currentpower = StatusDeviceTuya(code)
                            if currentpower is None:
                                return False
                            lastupdate = (int(time.time()) - int(time.mktime(time.strptime(Devices[dev_id].Units[unit].LastUpdate, '%Y-%m-%d %H:%M:%S'))))
                            lastvalue = Devices[dev_id].Units[unit].sValue if len(Devices[dev_id].Units[unit].sValue) > 0 else '0;0'
                            # Calculating the Power Difference in an time interval
                            try:
                                last_total = float(lastvalue.split(';')[1])
                            except Exception:
                                last_total = 0.0
                            UpdateDomoticz(dev_id, unit, f"{currentpower};{last_total + ((float(currentpower)) * (lastupdate / 3600))}", 0, 0, 1)
                            return True

                        def update_select_device(code, unit):
                            if not searchCode(code, StatusProperties) or not checkDevice(dev_id, unit):
                                return False
                            currentmode = StatusDeviceTuya(code)
                            if currentmode is None:
                                return False
                            mode = getConfigItem(f"{dev_id}-{unit}", 'mode')
                            if mode is None or mode == {}:
                                for item in StatusProperties:
                                    if item['code'] == code:
                                        the_values = json.loads(item['values'])
                                        mode = ['off']
                                        if item['type'] == 'Bitmap':
                                            mode.extend(the_values['label'])
                                        else:
                                            mode.extend(the_values['range'])
                                        setConfigItem(f"{dev_id}-{unit}", {'mode': mode})
                                        break
                            try:
                                new_value = mode.index(str(currentmode)) * 10
                            except Exception:
                                mode.append(currentmode)
                                Devices[dev_id].Units[unit].Options = {'LevelNames': '|'.join(mode)}
                                setConfigItem(f"{dev_id}-{unit}", {'mode': mode})
                                Devices[dev_id].Units[unit].Update(UpdateOptions=True)
                                new_value = mode.index(str(currentmode)) * 10
                            if str(new_value) != str(Devices[dev_id].Units[unit].sValue):
                                UpdateDomoticz(dev_id, unit, int(new_value), 1, 0)
                            return True

                        def update_selectnum_device(code, unit):
                            # Check if the given code is present and device is valid
                            if not searchCode(code, StatusProperties) or not checkDevice(dev_id, unit):
                                return False
                            # Get the current mode of the device
                            current = StatusDeviceTuya(code)
                            if str(current) != str(Devices[dev_id].Units[unit].sValue):
                                UpdateDomoticz(dev_id, unit, current, 1, 0)
                            return True

                        def update_level_device(code, unit, level_mapping):
                            # Validate code, unit, and device
                            if not searchCode(code, StatusProperties) or not checkDevice(dev_id, unit):
                                return False
                            # Get current level code from Tuya
                            currentlevel = StatusDeviceTuya(code)
                            # Map Tuya level to Domoticz level
                            level = level_mapping.get(currentlevel)
                            if level is None:
                                return False
                            # Update only if changed
                            if str(currentlevel) != str(Devices[dev_id].Units[unit].sValue):
                                UpdateDomoticz(dev_id, unit, str(currentlevel), level, 0)
                            return True

                        def update_text_device(code, unit):
                            # Check if the given code is present and device is valid
                            if not searchCode(code, StatusProperties) or not checkDevice(dev_id, unit):
                                return False
                            # Get the current mode of the device
                            value = StatusDeviceTuya(code)
                            if value is None:
                                return False
                            currentmode = str(value).replace('_', ' ').capitalize()
                            # Loop through StatusProperties to set the mode
                            for item in StatusProperties:
                                if item['code'] == code:
                                    try:
                                        the_values = json.loads(item.get('values') or '{}')
                                    except Exception:
                                        the_values = {}
                                    mode = ['No fault']
                                    if item.get('type') == 'Bitmap':
                                        mode.extend(the_values.get('label', []))
                                    else:
                                        mode.extend(the_values.get('range', []))
                                    if isinstance(value, int) and 0 <= value < len(mode):
                                        currentmode = str(mode[value]).replace('_', ' ').capitalize()
                                    break
                            # Only update if the new value differs from the current value
                            if str(currentmode) != str(Devices[dev_id].Units[unit].sValue):
                                UpdateDomoticz(dev_id, unit, str(currentmode), 1, 0)
                            return True

                        def battery_device():
                            # Battery_device
                            if searchCode('battery_state', StatusProperties) or searchCode('battery', StatusProperties) or searchCode('va_battery', StatusProperties) or searchCode('battery_percentage', StatusProperties):
                                if searchCode('battery_state', StatusProperties):
                                    if StatusDeviceTuya('battery_state') == 'high':
                                        currentbattery = 100
                                    if StatusDeviceTuya('battery_state') == 'middle':
                                        currentbattery = 50
                                    if StatusDeviceTuya('battery_state') == 'low':
                                        currentbattery = 5
                                if searchCode('BatteryStatus', StatusProperties):
                                    if int(StatusDeviceTuya('BatteryStatus')) == 1:
                                        currentbattery = 100
                                    elif int(StatusDeviceTuya('BatteryStatus')) == 2:
                                        currentbattery = 50
                                    elif int(StatusDeviceTuya('BatteryStatus')) == 3:
                                        currentbattery = 5
                                    else:
                                        currentbattery = 100
                                if searchCode('battery', StatusProperties):
                                    currentbattery = StatusDeviceTuya('battery') * 10
                                if searchCode('va_battery', StatusProperties):
                                    currentbattery = StatusDeviceTuya('va_battery')
                                if searchCode('battery_percentage', StatusProperties):
                                    currentbattery = StatusDeviceTuya('battery_percentage')
                                if searchCode('residual_electricity', StatusProperties):
                                    currentbattery = StatusDeviceTuya('residual_electricity')
                                for unit in Devices[dev_id].Units:
                                    if str(currentbattery) != str(Devices[dev_id].Units[unit].BatteryLevel):
                                        Devices[dev_id].Units[unit].BatteryLevel = currentbattery
                                        Devices[dev_id].Units[unit].Update()
                            return
                        # status DomoticzEx
                        try:
                            sValue = Devices[dev_id].Units[1].sValue
                            nValue = Devices[dev_id].Units[1].nValue
                        except Exception:
                            pass

                        if dev_type in ('switch', 'switch/sensor'):
                            if update_bool_device('switch_1', 1):
                                pass
                            elif update_bool_device('switch', 1):
                                pass
                            elif update_bool_device('switch_on', 1):
                                pass

                            if checkDevice(dev_id, 2) and searchCode('switch_led', StatusProperties):
                                led_on = bool(StatusDeviceTuya('switch_led'))
                                led_bright = None
                                if searchCode('bright_value', StatusProperties):
                                    led_bright = brightness_to_pct(StatusProperties, 'bright_value', int(StatusDeviceTuya('bright_value')))
                                if led_bright is None:
                                    led_bright = 100
                                led_svalue = str(led_bright) if led_on else '0'
                                if str(Devices[dev_id].Units[2].sValue) != led_svalue:
                                    UpdateDomoticz(dev_id, 2, led_svalue, int(led_on), 0)
                                if led_on and searchCode('colour_data', StatusProperties):
                                    cdata = decode_colour_data(StatusDeviceTuya('colour_data'))
                                    if cdata is not None:
                                        color_str = json.dumps(cdata)
                                        if str(Devices[dev_id].Units[2].Color) != color_str:
                                            UpdateDomoticz(dev_id, 2, color_str, 1, 0)

                            for switch_number in range(2, 10):
                                update_bool_device(f"switch_{switch_number}", switch_number)
                            if update_value_device('cur_current', 15, 'mA'):
                                pass
                            elif update_value_device('cur_current', 11):
                                pass
                            update_value_device('cur_power', 12)
                            update_value_device('cur_voltage', 13)
                            update_power_device('cur_power', 14)
                            # Lifetime counter from the device itself, next to the
                            # integrated Unit 14. nValue stays 0 because this unit
                            # only reports the total, not the current power.
                            if searchCode('add_ele', StatusProperties) and checkDevice(dev_id, 23):
                                add_ele = StatusDeviceTuya('add_ele')
                                if add_ele is not None:
                                    UpdateDomoticz(dev_id, 23, f"0;{add_ele}", 0, 0)
                            if searchCode('phase_a', StatusProperties):
                                base64_string = StatusDeviceTuya('phase_a')
                                # Decode base64 string
                                decoded_data = base64.b64decode(base64_string)
                                # Extract voltage, current, and power data
                                currentvoltage = int.from_bytes(decoded_data[:2], byteorder='big') * 0.1
                                currentcurrent = int.from_bytes(decoded_data[2:5], byteorder='big') * 0.001
                                currentpower = int.from_bytes(decoded_data[5:8], byteorder='big')
                                UpdateDomoticz(dev_id, 11, str(currentcurrent), 0, 0)
                                UpdateDomoticz(dev_id, 12, str(currentpower), 0, 0)
                                UpdateDomoticz(dev_id, 13, str(currentvoltage), 0, 0)
                                lastupdate = (int(time.time()) - int(time.mktime(time.strptime(Devices[dev_id].Units[14].LastUpdate, '%Y-%m-%d %H:%M:%S'))))
                                lastvalue = Devices[dev_id].Units[14].sValue if len(Devices[dev_id].Units[14].sValue) > 0 else '0;0'
                                currentEle = StatusDeviceTuya('add_ele')
                            update_value_device('leakage_current', 15)
                            update_value_device('temp_current', 16)
                            update_power_device('out_power', 17)
                            update_power_device('out_power', 18)
                            if searchCode('power_a', StatusProperties):
                                powerA = StatusDeviceTuya('power_a')
                                dirA = StatusDeviceTuya('direction_a')
                                if dirA == 'REVERSE':
                                    lastupdate = (int(time.time()) - int(time.mktime(time.strptime(Devices[dev_id].Units[19].LastUpdate, '%Y-%m-%d %H:%M:%S'))))
                                    lastvalue = Devices[dev_id].Units[19].sValue if len(Devices[dev_id].Units[19].sValue) > 0 else '0;0'
                                    lastvalueR = Devices[dev_id].Units[20].sValue if len(Devices[dev_id].Units[20].sValue) > 0 else '0;0'
                                    UpdateDomoticz(dev_id, 19, f"{powerA};{float(lastvalue.split(';')[1]) + ((powerA) * (lastupdate / 3600))}", 0, 0, 1)
                                    UpdateDomoticz(dev_id, 20, f"0;{float(lastvalueR.split(';')[1])}", 0, 0, 1)
                                if dirA == 'FORWARD':
                                    lastupdate = (int(time.time()) - int(time.mktime(time.strptime(Devices[dev_id].Units[20].LastUpdate, '%Y-%m-%d %H:%M:%S'))))
                                    lastvalue = Devices[dev_id].Units[20].sValue if len(Devices[dev_id].Units[20].sValue) > 0 else '0;0'
                                    lastvalueR = Devices[dev_id].Units[19].sValue if len(Devices[dev_id].Units[19].sValue) > 0 else '0;0'
                                    UpdateDomoticz(dev_id, 20, f"{powerA};{float(lastvalue.split(';')[1]) + ((powerA) * (lastupdate / 3600))}", 0, 0, 1)
                                    UpdateDomoticz(dev_id, 19, f"0;{float(lastvalueR.split(';')[1])}", 0, 0, 1)
                            if searchCode('power_b', StatusProperties):
                                powerB = StatusDeviceTuya('power_b')
                                dirB = StatusDeviceTuya('direction_b')
                                if dirB == 'REVERSE':
                                    lastupdate = (int(time.time()) - int(time.mktime(time.strptime(Devices[dev_id].Units[21].LastUpdate, '%Y-%m-%d %H:%M:%S'))))
                                    lastvalue = Devices[dev_id].Units[21].sValue if len(Devices[dev_id].Units[21].sValue) > 0 else '0;0'
                                    lastvalueR = Devices[dev_id].Units[22].sValue if len(Devices[dev_id].Units[22].sValue) > 0 else '0;0'
                                    UpdateDomoticz(dev_id, 21, f"{powerB};{float(lastvalue.split(';')[1]) + ((powerB) * (lastupdate / 3600))}", 0, 0, 1)
                                    UpdateDomoticz(dev_id, 22, f"0;{float(lastvalueR.split(';')[1])}", 0, 0, 1)
                                if dirB == 'FORWARD':
                                    lastupdate = (int(time.time()) - int(time.mktime(time.strptime(Devices[dev_id].Units[22].LastUpdate, '%Y-%m-%d %H:%M:%S'))))
                                    lastvalue = Devices[dev_id].Units[22].sValue if len(Devices[dev_id].Units[22].sValue) > 0 else '0;0'
                                    lastvalueR = Devices[dev_id].Units[21].sValue if len(Devices[dev_id].Units[21].sValue) > 0 else '0;0'
                                    UpdateDomoticz(dev_id, 22, f"{powerB};{float(lastvalue.split(';')[1]) + ((powerB) * (lastupdate / 3600))}", 0, 0, 1)
                                    UpdateDomoticz(dev_id, 21, f"0;{float(lastvalueR.split(';')[1])}", 0, 0, 1)
                            battery_device()

                        if dev_type == 'dimmer':
                            if searchCode('switch_led_1', StatusProperties):
                                currentstatus = StatusDeviceTuya('switch_led_1')
                                currentdim = brightness_to_pct(StatusProperties, 'bright_value_1', int(StatusDeviceTuya('bright_value_1')))
                                if bool(currentstatus) == False or currentdim == 0:
                                    UpdateDomoticz(dev_id, 1, False, 0, 0)
                                elif bool(currentstatus) == True and  currentdim > 0 and str(currentdim) != str(Devices[dev_id].Units[1].sValue):
                                    UpdateDomoticz(dev_id, 1, currentdim, 1, 0)

                            if searchCode('switch_led_2', StatusProperties):
                                currentstatus = StatusDeviceTuya('switch_led_2')
                                currentdim = brightness_to_pct(StatusProperties, 'bright_value_2', int(StatusDeviceTuya('bright_value_2')))
                                if bool(currentstatus) == False or currentdim == 0:
                                    UpdateDomoticz(dev_id, 2, False, 0, 0)
                                elif bool(currentstatus) == True and currentdim > 0 and str(currentdim) != str(Devices[dev_id].Units[2].sValue):
                                    UpdateDomoticz(dev_id, 2, currentdim, 1, 0)

                        if dev_type in ('light','fanlight'):
                            unit = Devices[dev_id].Units[1]
                            if searchCode('switch_led', StatusProperties):
                                currentstatus = bool(StatusDeviceTuya('switch_led'))
                            else:
                                currentstatus = bool(StatusDeviceTuya('led_switch'))
                            nval = 1 if currentstatus else 0
                            work_mode = StatusDeviceTuya('work_mode') if searchCode('work_mode', StatusProperties) else 'white'

                            color_dict = None
                            dimtuya = 100

                            # RGB strip without its own white DP (issue #237):
                            # even in 'white' mode `colour_data` is the only real
                            # colour source, so always decode it. Some firmware
                            # reports 'white' while a colour is actually active.
                            rgb_only = (
                                not searchCode('temp_value', StatusProperties)
                                and not searchCode('temp_value_v2', StatusProperties)
                                and (searchCode('colour_data', StatusProperties)
                                     or searchCode('colour_data_v2', StatusProperties))
                            )

                            if work_mode == 'colour' or (work_mode == 'white' and rgb_only):
                                raw_cd = StatusDeviceTuya('colour_data')
                                if raw_cd is None:
                                    raw_cd = StatusDeviceTuya('colour_data_v2')
                                cdata = decode_colour_data(raw_cd)
                                if cdata is not None:
                                    color_dict = cdata
                                    hs = _colour_hs_from_raw(raw_cd)
                                    if hs is not None:
                                        Debug(device=dev_id, event='colour',
                                              message=f"colour_data {raw_cd} -> "
                                                      f"h={hs[0]} s={hs[1]} "
                                                      f"rgb={cdata['r']},{cdata['g']},{cdata['b']} "
                                                      f"(work_mode={work_mode})")

                            elif work_mode == 'white':
                                temp = StatusDeviceTuya('temp_value')
                                temp_is_v2 = False
                                if temp is None:
                                    temp = StatusDeviceTuya('temp_value_v2')
                                    temp_is_v2 = True
                                if temp is not None:
                                    raw_temp = int(temp)
                                    # Inverse of temp_value_scale(): Tuya 0=warm, Domoticz 255=warm
                                    #raw_max = 1000 if raw_temp > 255 else 255         # this means that if domoticz starts with the bulb set to a value <255, a max of 255 would be assumed. But that does not have to be the case
                                    raw_max = 1000 if temp_is_v2 == True else 255
                                    t = round((raw_max - raw_temp) * 255 / raw_max)
                                    t = min(255, max(0, t))
                                    color_dict = {'m': 2, 'r': 0, 'g': 0, 'b': 0, 't': t, 'cw': 0, 'ww': 0}
                                if searchCode('bright_value_v2', StatusProperties):
                                    dimtuya = brightness_to_pct(StatusProperties, 'bright_value_v2', int(StatusDeviceTuya('bright_value_v2')))
                                elif searchCode('bright_value', StatusProperties):
                                    dimtuya = brightness_to_pct(StatusProperties, 'bright_value', int(StatusDeviceTuya('bright_value')))

                            else:
                                # scene / music / unknown: brightness only, no colour
                                if searchCode('bright_value_v2', StatusProperties):
                                    dimtuya = brightness_to_pct(StatusProperties, 'bright_value_v2', int(StatusDeviceTuya('bright_value_v2')))
                                elif searchCode('bright_value', StatusProperties):
                                    dimtuya = brightness_to_pct(StatusProperties, 'bright_value', int(StatusDeviceTuya('bright_value')))

                            if (not searchCode('bright_value', StatusProperties)
                                    and not searchCode('bright_value_v2', StatusProperties)
                                    and (searchCode('colour_data', StatusProperties) or searchCode('colour_data_v2', StatusProperties))):
                                # No brightness DP of its own: the brightness is
                                # the 'v' of colour_data, also in white/scene mode
                                # (issue #237).
                                raw_cd_bright = StatusDeviceTuya('colour_data')
                                if raw_cd_bright is None:
                                    raw_cd_bright = StatusDeviceTuya('colour_data_v2')
                                pct = colour_data_brightness_pct(raw_cd_bright)
                                if pct is not None:
                                    dimtuya = pct

                            # Write brightness first, then colour, so the colour write never clobbers sValue.
                            svalue = str(dimtuya) if currentstatus else '0'
                            if str(unit.sValue) != svalue or unit.nValue != nval:
                                UpdateDomoticz(dev_id, 1, svalue, nval, 0)

                            if color_dict is not None:
                                color_str = json.dumps(color_dict)
                                if str(unit.Color) != color_str:
                                    UpdateDomoticz(dev_id, 1, color_str, nval, 0)
                            if searchCode('Power', StatusProperties):
                                currentstatus = StatusDeviceTuya('Power')
                                UpdateDomoticz(dev_id, 2, bool(currentstatus), int(bool(currentstatus)), 0)
                            if searchCode('lightmode', StatusProperties):
                                currentmode = StatusDeviceTuya('lightmode')
                                for item in FunctionProperties:
                                    if item['code'] == 'lightmode':
                                        the_values = json.loads(item['values'])
                                        mode = ['off']
                                        if item['type'] == 'Bitmap':
                                            mode.extend(the_values['label'])
                                        else:
                                            mode.extend(the_values['range'])
                                if str(mode.index(str(currentmode)) * 10) != str(Devices[dev_id].Units[3].sValue):
                                    UpdateDomoticz(dev_id, 3, int(mode.index(str(currentmode)) * 10), 1, 0)

                            if searchCode('dp_mist_grade', StatusProperties):
                                currentmode = StatusDeviceTuya('dp_mist_grade')
                                for item in FunctionProperties:
                                    if item['code'] == 'dp_mist_grade':
                                        the_values = json.loads(item['values'])
                                        mode = ['off']
                                        if item['type'] == 'Bitmap':
                                            mode.extend(the_values['label'])
                                        else:
                                            mode.extend(the_values['range'])
                                if str(mode.index(str(currentmode)) * 10) != str(Devices[dev_id].Units[4].sValue):
                                    UpdateDomoticz(dev_id, 4, int(mode.index(str(currentmode)) * 10), 1, 0)

                        if dev_type == 'cover':
                            if searchCode('position', StatusProperties) or searchCode('percent_control', StatusProperties):
                                if searchCode('position', StatusProperties):
                                    currentposition = StatusDeviceTuya('position')
                                elif searchCode('percent_control', StatusProperties):
                                    currentposition = StatusDeviceTuya('percent_control')
                                if str(currentposition) == '0':
                                    UpdateDomoticz(dev_id, 1, currentposition, 0, 0)
                                if str(currentposition) == '100':
                                    UpdateDomoticz(dev_id, 1, currentposition, 1, 0)
                                if str(currentposition) != str(Devices[dev_id].Units[1].sValue):
                                    UpdateDomoticz(dev_id, 1, currentposition, 2, 0)
                            elif searchCode('mach_operate', StatusProperties):
                                currentstatus = StatusDeviceTuya('control')
                                if currentstatus == 'close':
                                    UpdateDomoticz(dev_id, 1, 'ZZ', 0, 0)
                                elif currentstatus == 'open':
                                    UpdateDomoticz(dev_id, 1, 'FZ', 1, 0)
                                elif currentstatus == 'stop':
                                    UpdateDomoticz(dev_id, 1, 'STOP', 1, 0)
                            elif searchCode('control', StatusProperties):
                                currentstatus = StatusDeviceTuya('control')
                                if currentstatus == 'close':
                                    UpdateDomoticz(dev_id, 1, 'Open', 0, 0)
                                elif currentstatus == 'open':
                                    UpdateDomoticz(dev_id, 1, 'Close', 1, 0)
                                elif currentstatus == 'stop':
                                    UpdateDomoticz(dev_id, 1, 'Stop', 1, 0)
                            elif searchCode('status', StatusProperties):
                                currentstatus = StatusDeviceTuya('status')
                                if currentstatus == '1':
                                    UpdateDomoticz(dev_id, 1, 'Open', 1, 0)
                                elif currentstatus == '2':
                                    UpdateDomoticz(dev_id, 1, 'Close', 0, 0)
                                elif currentstatus == '3':
                                    UpdateDomoticz(dev_id, 1, 'Stop', 1, 0)
                            if searchCode('position_2', StatusProperties) or searchCode('percent_control_2', StatusProperties):
                                if searchCode('position_2', StatusProperties):
                                    currentposition = StatusDeviceTuya('position_2')
                                elif searchCode('percent_control_2', StatusProperties):
                                    currentposition = StatusDeviceTuya('percent_control_2')
                                if str(currentposition) == '0':
                                    UpdateDomoticz(dev_id, 2, currentposition, 0, 0)
                                if str(currentposition) == '100':
                                    UpdateDomoticz(dev_id, 2, currentposition, 1, 0)
                                if str(currentposition) != str(Devices[dev_id].Units[2].sValue):
                                    UpdateDomoticz(dev_id, 2, currentposition, 2, 0)
                            elif searchCode('mach_operate_2', StatusProperties):
                                currentstatus = StatusDeviceTuya('control_2')
                                if currentstatus == 'close':
                                    UpdateDomoticz(dev_id, 2, 'ZZ', 0, 0)
                                elif currentstatus == 'open':
                                    UpdateDomoticz(dev_id, 2, 'FZ', 1, 0)
                                elif currentstatus == 'stop':
                                    UpdateDomoticz(dev_id, 2, 'STOP', 1, 0)
                            elif searchCode('control_2', StatusProperties):
                                currentstatus = StatusDeviceTuya('control_2')
                                if currentstatus == 'close':
                                    UpdateDomoticz(dev_id, 2, 'Open', 0, 0)
                                elif currentstatus == 'open':
                                    UpdateDomoticz(dev_id, 2, 'Close', 1, 0)
                                elif currentstatus == 'stop':
                                    UpdateDomoticz(dev_id, 2, 'Stop', 1, 0)

                        if dev_type == 'smartheatpump':
                            update_value_device('intemp', 2)
                            update_value_device('outtemp', 3)
                            update_value_device('whjtemp', 4)
                            update_value_device('cmptemp', 5)
                            update_value_device('wttemp', 6)
                            update_value_device('hqtemp', 7)
                            update_value_device('cmp_act_frep', 8)
                            update_value_device('cmp_cur', 9)
                            update_value_device('dc_fan_speed', 10)
                            update_value_device('ach_stemp', 11)
                            update_value_device('wth_stemp', 12)
                            update_value_device('aircond_temp_diff', 13)
                            update_value_device('wth_temp_diff', 14)
                            update_value_device('acc_stemp', 15)
                            update_select_device('mode', 16)
                            update_select_device('work_mode', 17)
                            # update_value_device('temp_current', 18)
                            update_value_device('temp_set', 19)
                            # update_value_device('water_set', 20)
                            update_value_device('temp_top', 21)
                            update_value_device('temp_bottom',22)
                            update_bool_device('compressor_state',23)
                            update_value_device('water_flow',24)

                        if dev_type == 'thermostat' or dev_type == 'heater' or dev_type == 'heatpump':
                            if update_bool_device('switch', 1):
                                pass
                            elif update_bool_device('switch_1', 1):
                                pass
                            elif update_bool_device('Power', 1):
                                pass
                            if update_bool_device('infared_switch', 1):
                                pass
                            if update_value_device('temp_current', 2):
                                pass
                            elif update_value_device('upper_temp', 2):
                                pass
                            elif update_value_device('c_temperature', 2):
                                pass
                            elif update_value_device('TempCurrent', 2):
                                pass
                            if update_value_device('temp_set', 3):
                                pass
                            elif update_value_device('set_temp', 3):
                                pass
                            elif update_value_device('temperature_c', 3):
                                pass
                            elif update_value_device('TempSet', 3):
                                pass
                            elif update_value_device('target_temp', 3):
                                pass
                            if update_select_device('running_mode', 4):
                                pass
                            elif update_select_device('work_mode', 4):
                                pass
                            elif update_select_device('Mode', 4):
                                pass
                            elif update_select_device('mode', 4):
                                pass
                            update_bool_device('window_check', 5)
                            update_bool_device('child_lock', 6)
                            update_bool_device('eco', 7)
                            update_value_device('temp_floor', 8)
                            if update_select_device('windspeed', 9):
                                pass
                            elif update_select_device('fan_level', 9):
                                pass
                            elif update_select_device('fan_speed_enum', 9):
                                pass
                            update_nvalue_device('humidity_current', 10)
                            if update_value_device('currentcurrent', 15, 'mA'):
                                pass
                            elif update_value_device('currentcurrent', 11):
                                pass
                            if update_value_device('cur_power',12):
                                pass
                            elif update_value_device('average_power', 12):
                                pass
                            update_value_device('cur_voltage', 13)
                            if update_power_device('cur_power', 14):
                                pass
                            elif update_power_device('average_power', 14):
                                pass
                            update_dualvalue_device('temp_current', 'humidity_current', 16)
                            update_bool_device('anti_bother', 17)
                            # 'light' is used by several device types (aromatherapy lamp, etc.)
                            # On this heater family (issue #232) the display/light DP is inverted:
                            # true = display off, false = display on.
                            light_inverted = (dev_type == 'heater' and str(product_id) == 'j13qydx3msgu6vnq')
                            update_bool_device('light', 19, invert=light_inverted)
                            update_bool_device('baiye', 20)
                            update_bool_device('openwindow', 21)
                            update_select_device('level', 22)
                            # update_selectnum_device('countdown', 23)
                            for unit, code in ((30, 'turbo'), (31, 'quiet'), (32, 'sleep'), (33, 'energy_save'), (34, 'healthy'), (35, 'light'),
                                               (50, 'anion'), (51, 'heat'), (52, 'mute'), (53, 'wind_horizontal'), (54, 'wind_vertical'), (55, 'ac_limiter')):
                                update_bool_device(code, unit, invert=(code == 'light' and light_inverted))
                            # Solar (PV hybrid) air conditioner power readings. Counter units use the
                            # "power;Wh" format of Type 243/29 with the device's own Wh counters.
                            update_value_device('ac_input', 40)
                            update_value_device('pv_input', 41)
                            if searchCode('total_power', StatusProperties) and searchCode('ac_input', StatusProperties) and checkDevice(dev_id, 42):
                                _w, _wh = StatusDeviceTuya('ac_input'), StatusDeviceTuya('total_power')
                                if _w is not None and _wh is not None:
                                    UpdateDomoticz(dev_id, 42, f"{_w};{_wh}", 0, 0)
                            if searchCode('saving_energy', StatusProperties) and searchCode('pv_input', StatusProperties) and checkDevice(dev_id, 43):
                                _w, _wh = StatusDeviceTuya('pv_input'), StatusDeviceTuya('saving_energy')
                                if _w is not None and _wh is not None:
                                    UpdateDomoticz(dev_id, 43, f"{_w};{_wh}", 0, 0)
                            update_nvalue_device('pv_percentage', 44)
                            update_text_device('status', 46)
                            update_text_device('fault',18)
                            battery_device()

                        if dev_type in ('sensor', 'switch/sensor'):
                            if update_value_device('va_temperature', 1):
                                pass
                            elif update_value_device('temp_current', 1):
                                pass
                            elif update_value_device('local_temp', 1):
                                pass
                            elif update_value_device('Tin', 1):
                                pass
                            elif update_value_device('temp_indoor', 1):
                                pass
                            if update_nvalue_device('va_humidity', 2):
                                pass
                            elif update_nvalue_device('humidity_value', 2):
                                pass
                            elif update_nvalue_device('local_hum', 2):
                                pass
                            elif update_nvalue_device('humidity', 2):
                                pass
                            elif update_nvalue_device('Hin', 2):
                                pass
                            if update_dualvalue_device('va_temperature','va_humidity', 3):
                                pass
                            elif update_dualvalue_device('va_temperature','humidity_value', 3):
                                pass
                            elif update_dualvalue_device('temp_current','humidity', 3):
                                pass
                            elif update_dualvalue_device('temp_current','humidity_value', 3):
                                pass
                            elif update_dualvalue_device('local_temp','local_hum', 3):
                                pass
                            elif update_dualvalue_device('Tin','Hin', 3):
                                pass
                            update_value_device('co2_value', 4)
                            # update_value_device('air_quality_index', 5)
                            update_level_device('air_quality_index', 5, {"level_1": 1, "level_2": 2, "level_3": 4})
                            update_value_device('ch2o_value', 6)
                            update_value_device('voc_value', 7)
                            update_value_device('pm25_value', 8)
                            update_value_device('pm10', 9)
                            update_value_device('bright_value', 10)
                            update_bool_device('switch', 11)
                            update_value_device('ph_current', 12)
                            update_value_device('pro_current', 13)
                            update_value_device('orp_current', 14)
                            update_value_device('ph_warn_min', 15)
                            update_value_device('ph_warn_max', 16)
                            update_value_device('pro_warn_min', 17)
                            update_value_device('pro_warn_max', 18)
                            update_value_device('orp_warn_min', 19)
                            update_value_device('orp_warn_max', 20)
                            if update_value_device('sub1_temp', 21):
                                pass
                            elif update_value_device('ToutCh1', 21):
                                pass
                            if update_nvalue_device('sub1_hum', 22):
                                pass
                            elif update_value_device('HoutCh1', 22):
                                pass
                            if update_dualvalue_device('sub1_temp', 'sub1_hum', 23):
                                pass
                            elif update_dualvalue_device('ToutCh1', 'HoutCh1', 23):
                                pass
                            update_value_device('temp_warn_min', 24)
                            update_value_device('temp_warn_max', 25)
                            if update_value_device('sub2_temp', 31):
                                pass
                            elif update_value_device('ToutCh2', 31):
                                pass
                            if update_nvalue_device('sub2_hum', 32):
                                pass
                            elif update_value_device('HoutCh2', 32):
                                pass
                            if update_dualvalue_device('sub2_temp', 'sub2_hum', 33):
                                pass
                            elif update_dualvalue_device('ToutCh2', 'HoutCh2', 33):
                                pass
                            if update_value_device('sub3_temp', 41):
                                pass
                            elif update_value_device('ToutCh3', 41):
                                pass
                            if update_nvalue_device('sub3_hum', 42):
                                pass
                            elif update_value_device('HoutCh3', 42):
                                pass
                            if update_dualvalue_device('sub3_temp', 'sub3_hum', 43):
                                pass
                            elif update_dualvalue_device('ToutCh3', 'HoutCh3', 43):
                                pass
                            update_value_device('temp_current_2', 44)
                            update_value_device('cook_temperature', 45)
                            update_value_device('cook_temperature_2', 46)
                            update_value_device('atmosphere', 47)
                            update_value_device('temp_current_2', 44)
                            update_bool_device('pir', 48, 'none')
                            update_bool_device('pir_state', 48, 'none')
                            update_bool_device('temper_alarm', 49)
                            update_select_device('co_status', 50)
                            update_select_device('checking_result', 51)
                            for channel in range(1, 8):
                                unit_base = 50 + (channel * 3)  # Unit 51 => 71
                                if update_value_device(f"ch{channel}_temp", unit_base - 2):
                                    pass
                                if update_nvalue_device(f"ch{channel}_humi", unit_base - 1):
                                    pass
                                if update_dualvalue_device(f"ch{channel}_temp", f"ch{channel}_humi", unit_base):
                                    pass
                            update_level_device('liquid_state', 72, {"normal": 1, "lower_alarm": 4, "upper_alarm": 4})
                            update_value_device('liquid_level_percent', 73)
                            update_value_device('liquid_depth', 74)
                            battery_device()

                        # Weather station support (wind, barometer and rain)
                        if searchCode('Wing_direction', ResultValue) and searchCode('windspeed_avg', ResultValue):
                            # The wind direction is not part of the standard instruction set: it has no
                            # schema entry and a cloud status never carries it, it only arrives over the
                            # LAN. Hence WeatherValue() instead of StatusDeviceTuya(), and hence the unit
                            # is created here, with the first value, instead of in the startup block.
                            # The chill field takes the feels-like temperature, which is what the station
                            # display shows: qxj stations keep windchill_index at a stale value whenever
                            # the index does not apply, at warm or calm weather.
                            chill_code = 'feellike_temp' if searchCode('feellike_temp', ResultValue) else 'windchill_index'
                            outdoor = searchCode('temp_current_external', ResultValue) and searchCode(chill_code, ResultValue)
                            if createDevice(dev['id'], 77):
                                Log(event='create', message='Create Wind device')
                                DomoticzEx.Unit(Name=dev['name'] + ' (Wind)', DeviceID=dev['id'], Unit=77, Type=86, Subtype=4 if outdoor else 1, Used=1).Create()
                            bearing, direction = WindDirection(WeatherValue('Wing_direction', ResultValue))
                            if direction:
                                # Domoticz wants 0.1 m/s, the station reports km/h
                                speed = round(WeatherValue('windspeed_avg', ResultValue) / 0.36)
                                gust = round(WeatherValue('windspeed_gust', ResultValue) / 0.36) if searchCode('windspeed_gust', ResultValue) else speed
                                temp = WeatherValue('temp_current_external', ResultValue) if outdoor else 0
                                chill = WeatherValue(chill_code, ResultValue) if outdoor else 0
                                UpdateDomoticz(dev['id'], 77, f'{bearing or 0};{direction};{speed};{gust};{temp};{chill}', 0, 0)
                        if searchCode('atmospheric_pressture', ResultValue):
                            # Barometer: hPa;forecast, 5 = unknown (qxj stations report no forecast)
                            UpdateDomoticz(dev['id'], 75, str(StatusDeviceTuya('atmospheric_pressture')) + ';5', 0, 0)
                        if searchCode('rain_24h', ResultValue) and checkDevice(dev['id'], 76):
                            # Rain: rate in 0.01 mm/h and a counter that must only grow. rain_24h is the rain since
                            # midnight, so the counter gains what it gained since the last reading; a drop means the
                            # station reset it (midnight or reboot) and all of it is new
                            today = StatusDeviceTuya('rain_24h')
                            previous = getConfigItem(dev['id'] + ':rain', 'rain_24h') or 0
                            counter = Devices[dev['id']].Units[76].sValue.split(';')
                            total = float(counter[1]) if len(counter) > 1 and counter[1] else 0.0
                            total = round(total + (today - previous if today >= previous else today), 1)
                            rate = int(round(StatusDeviceTuya('rain_rate') * 100)) if searchCode('rain_rate', ResultValue) else 0
                            if today != previous:
                                setConfigItem(dev['id'] + ':rain', {'rain_24h': today})
                            UpdateDomoticz(dev['id'], 76, f'{rate};{total}', 0, 0)

                        if dev_type == 'doorbell':
                            for unit, code in ((1, 'doorbell_active'), (2, 'floodlight_switch'), (3, 'motion_switch'), (4, 'basic_indicator'), (5, 'decibel_switch'), (6, 'basic_private'), (7, 'motion_tracking'), (8, 'motion_area_switch'), (9, 'siren_switch'), (11, 'floodlight_switch')):
                                update_bool_device(code, unit)
                            update_select_device('nightvision_mode', 10)
                            update_value_device('ipc_siren_volume', 12)
                            update_value_device('ipc_siren_duration', 13)

                        if dev_type == 'camera':
                            for unit, code in ((1, 'basic_osd'), (2, 'floodlight_switch'), (3, 'motion_switch'),
                                               (4, 'basic_flip'), (5, 'decibel_switch'), (6, 'basic_private'),
                                               (7, 'ipc_auto_siren'), (8, 'record_switch'), (9, 'siren_switch'),
                                               (11, 'humanoid_filter')):
                                update_bool_device(code, unit)
                            update_select_device('nightvision_mode', 10)
                            update_value_device('ipc_siren_volume', 12)
                            update_value_device('ipc_siren_duration', 13)
                            update_select_device('motion_sensitivity', 14)
                            update_select_device('event_linkage', 15)
                            update_select_device('record_mode', 16)
                            update_select_device('siren_sound', 17)
                            update_select_device('decibel_sensitivity', 18)
                            update_select_device('basic_anti_flicker', 19)
                            update_value_device('basic_device_volume', 20)
                            # Motion event: only fires when movement_detect_pic
                            # actually changed since the last time it was seen.
                            # This is the fallback for when Pulsar is not
                            # available; on a normal setup the Pulsar fast path
                            # already handled the same event and this is a no-op.
                            if searchCode('movement_detect_pic', StatusProperties):
                                _camera_motion_check(dev_id, StatusDeviceTuya('movement_detect_pic'), source='poll')

                        if dev_type == 'fan':
                            update_bool_device('switch', 1)
                            update_select_device('mode', 2)
                            update_selectnum_device('fan_speed', 3)
                            update_value_device('temp_set', 4)
                            update_value_device('temp_current', 5)
                            update_text_device('fault', 6)
                            update_bool_device('light', 7)
                            update_bool_device('RH_switch', 8)
                            update_value_device('RH_threshold', 9)
                            update_value_device('RH_value', 10)
                            update_bool_device('anion', 11)
                            update_bool_device('free_cooling', 12)
                            update_bool_device('powerful', 13)

                        if dev_type == 'fanlight':
                            update_bool_device('fan_switch', 2)
                            update_selectnum_device('fan_speed', 3)
                            update_select_device('fan_direction', 4)

                        if dev_type == 'siren':
                            update_bool_device('AlarmSwitch', 1)
                            if update_select_device('Alarmtype', 2):
                                pass
                            elif update_select_device('alarm_state', 2):
                                pass
                            if update_selectnum_device('AlarmPeriod', 3):
                                pass
                            elif update_selectnum_device('alarm_volume', 3):
                                pass
                            battery_device()

                        if dev_type == 'powermeter':
                            update_power_device('CurrentA', 1)
                            update_power_device('CurrentB', 1)
                            update_power_device('CurrentC', 1)
                            update_value_device('Frequency', 2)
                            update_value_device('Temperature', 3)
                            update_value_device('Current', 4)
                            update_power_device('ActivePower', 5)
                            update_value_device('VoltageA', 11)
                            update_power_device('ActivePowerA', 12)
                            update_value_device('VoltageB', 21)
                            update_power_device('ActivePowerB', 22)
                            update_value_device('VoltageC', 31)
                            update_power_device('ActivePowerC', 32)
                            if searchCode('phase_a', StatusProperties):
                                base64_string = StatusDeviceTuya('phase_a')
                                # Decode base64 string
                                decoded_data = base64.b64decode(base64_string)
                                # Extract voltage, current, and power data
                                currentvoltage = int.from_bytes(decoded_data[:2], byteorder='big') * 0.1
                                currentcurrent = int.from_bytes(decoded_data[2:5], byteorder='big') * 0.001
                                currentpower = int.from_bytes(decoded_data[5:8], byteorder='big')
                                leakagecurrent = StatusDeviceTuya('leakage_current')
                                if product_id == 'ze8faryrxr0glqnn':
                                    if str(int.from_bytes(decoded_data[2:5], byteorder='big'))[-1:] == '1':
                                        currentcurrent = 0 - currentcurrent
                                        currentpower = 0 - currentpower
                                UpdateDomoticz(dev_id, 1, str(currentcurrent), 0, 0)
                                UpdateDomoticz(dev_id, 2, str(currentpower), 0, 0)
                                UpdateDomoticz(dev_id, 3, str(currentvoltage), 0, 0)
                                lastupdate = (int(time.time()) - int(time.mktime(time.strptime(Devices[dev_id].Units[4].LastUpdate, '%Y-%m-%d %H:%M:%S'))))
                                lastvalue = Devices[dev_id].Units[4].sValue if len(Devices[dev_id].Units[4].sValue) > 0 else '0;0'
                                UpdateDomoticz(dev_id, 4, f"{currentpower};{float(lastvalue.split(';')[1]) + ((currentpower) * (lastupdate / 3600))}", 0, 0, 1)
                            if searchCode('phase_b', StatusProperties):
                                base64_string = StatusDeviceTuya('phase_b')
                                # Decode base64 string
                                decoded_data = base64.b64decode(base64_string)
                                # Extract voltage, current, and power data
                                currentvoltage = int.from_bytes(decoded_data[:2], byteorder='big') * 0.1
                                currentcurrent = int.from_bytes(decoded_data[2:5], byteorder='big') * 0.001
                                currentpower = int.from_bytes(decoded_data[5:8], byteorder='big')
                                leakagecurrent = StatusDeviceTuya('leakage_current')
                                if product_id == 'ze8faryrxr0glqnn':
                                    if str(int.from_bytes(decoded_data[2:5], byteorder='big'))[-1:] == '1':
                                        currentcurrent = 0 - currentcurrent
                                        currentpower = 0 - currentpower
                                UpdateDomoticz(dev_id, 11, str(currentcurrent), 0, 0)
                                UpdateDomoticz(dev_id, 12, str(currentpower), 0, 0)
                                UpdateDomoticz(dev_id, 13, str(currentvoltage), 0, 0)
                                lastupdate = (int(time.time()) - int(time.mktime(time.strptime(Devices[dev_id].Units[4].LastUpdate, '%Y-%m-%d %H:%M:%S'))))
                                lastvalue = Devices[dev_id].Units[4].sValue if len(Devices[dev_id].Units[4].sValue) > 0 else '0;0'
                                UpdateDomoticz(dev_id, 14, f"{currentpower};{float(lastvalue.split(';')[1]) + ((currentpower) * (lastupdate / 3600))}", 0, 0, 1)
                            if searchCode('phase_c', StatusProperties):
                                base64_string = StatusDeviceTuya('phase_c')
                                # Decode base64 string
                                decoded_data = base64.b64decode(base64_string)
                                # Extract voltage, current, and power data
                                currentvoltage = int.from_bytes(decoded_data[:2], byteorder='big') * 0.1
                                currentcurrent = int.from_bytes(decoded_data[2:5], byteorder='big') * 0.001
                                currentpower = int.from_bytes(decoded_data[5:8], byteorder='big')
                                leakagecurrent = StatusDeviceTuya('leakage_current')
                                if product_id == 'ze8faryrxr0glqnn':
                                    if str(int.from_bytes(decoded_data[2:5], byteorder='big'))[-1:] == '1':
                                        currentcurrent = 0 - currentcurrent
                                        currentpower = 0 - currentpower
                                UpdateDomoticz(dev_id, 21, str(currentcurrent), 0, 0)
                                UpdateDomoticz(dev_id, 22, str(currentpower), 0, 0)
                                UpdateDomoticz(dev_id, 23, str(currentvoltage), 0, 0)
                                lastupdate = (int(time.time()) - int(time.mktime(time.strptime(Devices[dev_id].Units[4].LastUpdate, '%Y-%m-%d %H:%M:%S'))))
                                lastvalue = Devices[dev_id].Units[4].sValue if len(Devices[dev_id].Units[4].sValue) > 0 else '0;0'
                                UpdateDomoticz(dev_id, 24, f"{currentpower};{float(lastvalue.split(';')[1]) + ((currentpower) * (lastupdate / 3600))}", 0, 0, 1)
                            update_bool_device('switch', 5)
                            update_text_device('fault', 6)
                            # 2 phase Meter with reverse
                            update_value_device('voltage_a', 1)
                            update_value_device('freq', 2)
                            update_power_device('total_power', 3)
                            update_value_device('power_a', 11)
                            update_value_device('current_a', 12)
                            update_value_device('direction_a', 13)
                            update_value_device('energy_forword_a', 14)
                            update_value_device('energy_reverse_a', 15)
                            update_value_device('power_b', 21)
                            update_value_device('current_b', 22)
                            update_value_device('direction_b', 23)
                            update_value_device('energy_forword_b', 24)
                            update_value_device('energy_reserse_b', 25)

                        if dev_type == 'powermeter' and (searchCode('switch', StatusProperties) or searchCode('switch_1', StatusProperties)) and not searchCode('phase_a', StatusProperties):
                            if update_bool_device('switch', 1):
                                pass
                            elif update_bool_device('switch_1', 1):
                                pass
                            update_value_device('cur_current', 2)
                            update_power_device('cur_power', 3)
                            update_value_device('cur_voltage', 4)
                            update_text_device('fault', 5)

                        if dev_type == 'gateway':
                            if update_value_device('master_state', 1):
                                pass
                            else:
                                UpdateDomoticz(dev_id, 1, 'Gateway only', 0, 0)

                        if dev_type == 'doorcontact':
                            update_bool_device('doorcontact_state', 1)
                            battery_device()

                        if dev_type == 'pirlight':
                            update_bool_device('switch_pir', 2)
                            update_select_device('device_mode', 3)
                            update_select_device('pir_sensitivity', 4)

                        if dev_type == 'smokedetector':
                            if update_bool_device('smoke_sensor_status', 2, 'normal'):
                                pass
                            elif update_bool_device('PIR', 2, 0):
                                pass
                            # if searchCode('smoke_sensor_status', StatusProperties):
                            #     currentstatus = StatusDeviceTuya('smoke_sensor_status')
                            #     if currentstatus == 'normal':
                            #         UpdateDomoticz(dev_id, 1, False, 0, 0)
                            #     elif currentstatus == 'alarm':
                            #         UpdateDomoticz(dev_id, 1, True, 1, 0)
                            #     UpdateDomoticz(dev_id, 2, currentstatus, 0, 0)
                            # if searchCode('PIR', StatusProperties):
                            #     currentstatus = StatusDeviceTuya('PIR')
                            #     if int(currentstatus) == 0:
                            #         UpdateDomoticz(dev_id, 1, False, 0, 0)
                            #     elif int(currentstatus) > 0:
                            #         UpdateDomoticz(dev_id, 1, True, 1, 0)
                            #     UpdateDomoticz(dev_id, 2, currentstatus, 0, 0)
                            battery_device()

                        if dev_type == 'garagedooropener':
                            update_bool_device('switch_1', 1)
                            update_bool_device('doorcontact_state', 2)
                            update_bool_device('door_control_1', 3)

                        if dev_type == 'feeder':
                            update_selectnum_device('manual_feed', 1)
                            update_select_device('feed_state', 2)
                            update_selectnum_device('feed_report', 3)
                            update_bool_device('light', 5)

                        if dev_type == 'aromatherapy':
                            # Main power switch of the humidifier.
                            if update_bool_device('Power', 1):
                                pass

                            # Light follows its own DP only. On this device the light can be
                            # switched on while the humidifier itself is off, so it must NOT be
                            # gated on Power.
                            if update_bool_device('Light', 2):
                                pass

                            # Selectors keep their last value so the setting stays visible.
                            if update_select_device('lightmode', 3):
                                pass
                            if update_select_device('dp_mist_grade', 4):
                                pass
                            if update_select_device('work_mode', 5):
                                pass

                            # RGB unit: colour_data may be a JSON dict or a hex string like
                            # 'DC0A00000200DC'. Decode it to RGB; nValue follows the Light
                            # state (the light can be on while Power is off).
                            if searchCode('colour_data', StatusProperties):
                                cdata = decode_colour_data(StatusDeviceTuya('colour_data'))
                                if cdata is not None:
                                    light_on = bool(StatusDeviceTuya('Light')) if searchCode('Light', StatusProperties) else False
                                    nval = 1 if light_on else 0
                                    svalue = json.dumps(cdata)
                                    if (str(Devices[dev_id].Units[6].sValue) != svalue
                                            or Devices[dev_id].Units[6].nValue != nval):
                                        UpdateDomoticz(dev_id, 6, svalue, nval, 0)

                        if dev_type == 'waterleak':
                            update_bool_device('watersensor_state', 1, 'normal')
                            battery_device()

                        if dev_type == 'irrigation':
                            multizone = searchCode('switch_2', ResultValue)
                            if multizone:
                                # Multi-zone controller: update zones 1-4 with switch_1..switch_4
                                for unit in range(1, 5):
                                    update_bool_device(f'switch_{unit}', unit)
                            else:
                                # Single zone controller
                                if update_bool_device('switch', 1):
                                    pass
                                elif update_bool_device('switch_1', 1):
                                    pass
                            update_select_device('work_state', 2)
                            if not multizone:
                                # Only update area controls for non-multi-zone devices
                                update_bool_device('areaone', 3)
                                update_bool_device('areatwo', 4)
                                update_bool_device('areathree', 5)
                                update_bool_device('areafour', 6)
                                update_bool_device('areafive', 7)
                                update_bool_device('areasix', 8)
                            battery_device()

                        if dev_type == 'wswitch':
                            for x in range(1, 4):
                                if update_select_device(f"switch{x}_value", x):
                                    pass
                                elif update_select_device(f"switch_type_{x}", x):
                                    pass
                                elif update_select_device(f"switch_mode{x}", x):
                                    pass
                            battery_device()

                        if dev_type == 'starlight':
                            update_bool_device('switch_led', 1)
                            colortuya = StatusDeviceTuya('colour_data')
                            if currentstatus == True:
                                tuyacolor = ast.literal_eval(StatusDeviceTuya('colour_data'))
                                Color = Devices[dev_id].Units[1].Color
                                if Color == '':
                                    Color = {'b':255,'cw':0,'g':255,'m':3,'r':255,'t':0,'ww':0}
                                h, s, v = tuyacolor['h'], tuyacolor['s'], tuyacolor['v']
                                r, g, b = hsv_to_rgb_v2(h, s, v)
                                colorupdate = {'b':b,'cw':0,'g':g,'m':3,'r':r,'t':0,'ww':0}
                                # {'b':0,'cw':0,'g':3,'m':3,'r':255,'t':0,'ww':0}
                                if (Color['r'] != r or Color['g'] != g or Color['b'] != b ):
                                    UpdateDomoticz(dev_id, 1, json.dumps(colorupdate), 1, 0)
                                    UpdateDomoticz(dev_id, 1, brightness_to_pct(StatusProperties, 'bright_value', int(v * 0.255)), 1, 0)
                            update_bool_device('colour_switch', 2)
                            if searchCode('laser_switch', StatusProperties):
                                currentstatus = StatusDeviceTuya('laser_switch')
                                currentdim = brightness_to_pct(StatusProperties, 'laser_bright', int(StatusDeviceTuya('laser_bright')))
                                if bool(currentstatus) == False or currentdim == 0:
                                    UpdateDomoticz(dev_id, 3, False, 0, 0)
                                elif bool(currentstatus) == True and currentdim > 0 and str(currentdim) != str(Devices[dev_id].Units[3].sValue):
                                    UpdateDomoticz(dev_id, 3, True, 1, 0)
                                    UpdateDomoticz(dev_id, 3, currentdim, 1, 0)
                            if searchCode('fan_switch', StatusProperties):
                                currentstatus = StatusDeviceTuya('fan_switch')
                                currentdim = brightness_to_pct(StatusProperties, 'fan_speed', int(StatusDeviceTuya('fan_speed')))
                                if bool(currentstatus) == False or currentdim == 0:
                                    UpdateDomoticz(dev_id, 4, False, 0, 0)
                                elif bool(currentstatus) == True and currentdim > 0 and str(currentdim) != str(Devices[dev_id].Units[4].sValue):
                                    UpdateDomoticz(dev_id, 4, True, 1, 0)
                                    UpdateDomoticz(dev_id, 4, currentdim, 1, 0)

                        if dev_type == 'smartlock':
                            lock_val = None
                            lock_code_used = None
                            for lock_code in ('lock_motor_state', 'rtc_lock', 'closed_opened', 'closed_opened_kit'):
                                # Only read codes this device actually reports. Probing every
                                # alias logs a "not found" line for each missing code on every
                                # poll, which drowns the real status changes (TF1 dump 240).
                                if not searchCode(lock_code, StatusProperties):
                                    continue
                                lock_val = StatusDeviceTuya(lock_code)
                                if lock_val is not None:
                                    lock_code_used = lock_code
                                    break
                            if lock_val is not None:
                                if lock_code_used in ('closed_opened', 'closed_opened_kit') and isinstance(lock_val, str):
                                    is_locked = _decode_closed_opened_kit(lock_val) if lock_code_used == 'closed_opened_kit' else None
                                    if is_locked is None:
                                        Debug(event='smartlock', message=f"Ignored unrecognised smartlock state payload {lock_code_used} = {lock_val!r} for {_device_name(dev_id)} ({dev_id})")
                                else:
                                    is_locked = bool(lock_val) if isinstance(lock_val, (int, float, bool)) else str(lock_val) not in ('0', 'false', 'False', 'open', 'unlocked')
                                if is_locked is not None:
                                    UpdateDomoticz(dev_id, 1, bool(not is_locked), int(not is_locked), 0)

                            if not update_select_device('alarm_lock', 2) and searchCode('lock_alarm_kit', StatusProperties):
                                alarm_val = StatusDeviceTuya('lock_alarm_kit')
                                if alarm_val is not None:
                                    UpdateDomoticz(dev_id, 2, '10' if str(alarm_val) not in ('', '0', 'False', 'false', 'None') else '0', 1, 0)

                            for unit, codes in ((3, ('unlock_ble',)), (4, ('unlock_card', 'unlock_card_kit')), (5, ('unlock_fingerprint', 'unlock_fingerprint_kit')), (6, ('unlock_password', 'unlock_password_kit')),
                                (7, ('unlock_app', 'unlock_phone_remote_kit')), (8, ('unlock_key',)), (9, ('unlock_face',)), (10, ('unlock_hand',)),
                                (11, ('unlock_temporary', 'unlock_temporary_kit'))):
                                for code in codes:
                                    if not searchCode(code, StatusProperties):
                                        continue
                                    val = StatusDeviceTuya(code)
                                    if val is not None:
                                        is_unlocked = str(val) not in ('', '0', 'False', 'false', 'None')
                                        UpdateDomoticz(dev_id, unit, bool(is_unlocked), int(is_unlocked), 0)
                                        break
                            battery_device()

                        if dev_type == 'dehumidifier':
                            update_bool_device('switch', 1)
                            if update_selectnum_device('dehumidify_set_value', 2):
                                pass
                            elif update_selectnum_device('dehumidify_set_enum', 2):
                                pass
                            update_select_device('fan_speed_enum', 3)
                            update_select_device('mode', 4)
                            update_value_device('fault', 5)
                            update_value_device('temp_indoor', 6)
                            update_nvalue_device('humidity_indoor', 7)
                            update_dualvalue_device('temp_indoor', 'humidity_indoor', 8)
                            update_bool_device('child_lock', 9)
                            update_bool_device('anion', 10)
                            update_bool_device('filter_reset', 11)
                            update_value_device('filter_life', 12)
                            update_bool_device('runtime_total_reset', 13)
                            update_value_device('type_of_equipment', 14)

                        if dev_type == 'vacuum':
                            # Support both old and new naming conventions (e.g., Redkey R10)
                            update_bool_device('power_go', 1)
                            update_bool_device('switch_go', 1)  # Redkey R10 uses switch_go
                            update_bool_device('switch_charge', 2)
                            update_select_device('mode', 3)
                            update_select_device('suction', 4)
                            update_select_device('cistern', 5)
                            # Redkey R10 status is an Enum (string values) in FunctionProperties
                            # Check which device type was created and use appropriate update method
                            if checkDevice(dev_id, 6):
                                if Devices[dev_id].Units[6].Type == 244:  # Selector device
                                    update_select_device('status', 6)
                                else:  # Text device
                                    # For text devices with Enum status, just show the string value directly
                                    if searchCode('status', StatusProperties) or searchCode('status', FunctionProperties):
                                        value = StatusDeviceTuya('status')
                                        if value is not None and str(value) != str(Devices[dev_id].Units[6].sValue):
                                            UpdateDomoticz(dev_id, 6, str(value).replace('_', ' ').capitalize(), 1, 0)
                            update_value_device('electricity_left', 7)
                            update_value_device('battery_percentage', 7)  # Redkey R10 uses battery_percentage
                            update_value_device('edge_brush', 8)
                            update_value_device('edge_brush_life', 8)  # Redkey R10 uses edge_brush_life
                            update_value_device('roll_brush', 9)
                            update_value_device('roll_brush_life', 9)  # Redkey R10 uses roll_brush_life
                            update_value_device('filter', 10)
                            update_value_device('filter_life', 10)  # Redkey R10 uses filter_life
                            update_value_device('rag_life', 11)  # Redkey R10 rag brush
                            update_text_device('fault', 12)
                            update_bool_device('pause', 13)
                            update_bool_device('seek', 14)
                            update_bool_device('dust_collection_switch', 15)
                            update_bool_device('cruise_switch', 16)
                            update_bool_device('fan_boost_switch', 17)
                            battery_device()

                        if dev_type == 'multifunctionalarm':
                            update_value_device('master_mode', 1)

                        if dev_type == 'purifier':
                            update_bool_device('switch', 1)
                            update_value_device('pm25', 2)
                            update_select_device('mode', 3)
                            update_select_device('speed', 4)
                            update_value_device('filter', 5)
                            update_value_device('air_quality', 6)

                        if dev_type == 'smartkettle':
                            update_bool_device('start', 1)
                            update_text_device('status', 2)
                            update_value_device('temperature', 3)
                            update_value_device('cook_temperature', 4)
                            update_text_device('fault', 5)

                        if dev_type == 'mower':
                            update_bool_device('MachineControlCmd', 1)
                            update_bool_device('MachineRainMode', 2)
                            update_select_device('MachineStatus', 3)
                            update_select_device('MachineWarning', 4)
                            update_select_device('MachineError', 5)
                            update_select_device('MachineWorkMode', 5)
                            battery_device()

                        if dev_type == 'human_presence':
                            update_bool_device('presence_state', 1, 'none')
                            update_selectnum_device('sensitivity', 2)
                            update_value_device('near_detection', 3)
                            update_value_device('far_detection', 4)
                            update_text_device('checking_result', 5)
                            update_value_device('target_dis_closest', 6)
                            update_select_device('presence_state', 10)

                        if dev_type == 'evcharger':
                            update_bool_device('switch', 1)
                            update_text_device('work_state', 2)
                            update_value_device('temp_current', 3)
                            update_value_device('power_total', 4)
                            update_value_device('charge_cur_set', 5)
                            update_value_device('forward_energy_total', 6)
                            update_text_device('online_state', 7)
                            # update_text_device('fault', 8)

                    except Exception as err:
                        # The outer line only says which unit update was running; the innermost frame says what broke
                        inner = traceback.extract_tb(err.__traceback__)[-1]
                        Error(event='error', message=f"Device read failed: {dev.get('name', 'Unknown')} ({dev_id}) line {sys.exc_info()[-1].tb_lineno}: {type(err).__name__}: {err} (in {inner.name}, line {inner.lineno})")
                        Debug(event='debug', message=f"handleThread: {err} line {sys.exc_info()[-1].tb_lineno}")

        # Orphaned devices: present in Domoticz for this hardware
        # instance, but no longer reported by Tuya at all. Mark them
        # inactive (Used=0) so they stop being polled, and remember
        # their IDs so no update path touches them again. Runs once
        # after the device loop, not per device.
        try:
            tuya_ids = {d.get('id') for d in devs}
            # A debug_devices.json fixture is a developer snapshot, not the
            # account's real device list: devices missing from it must not be
            # marked inactive, or a leftover fixture empties the dashboard.
            for existing_id in ([] if testdata else list(Devices)):
                if existing_id == USAGE_DEVICE_ID:
                    continue          # plugin's own credits device
                if str(existing_id).lower() in ignored_devices:
                    # Still in Domoticz, but its ID is in the user's ignore
                    # list: mark its units inactive once, with its own log
                    # line, and leave the device in place.
                    if existing_id not in orphaned_devices:
                        try:
                            existing_name = Devices[existing_id].Units[1].Name
                        except Exception:
                            existing_name = existing_id
                        orphaned_devices.add(existing_id)
                        _mark_ignored_device_inactive(existing_id, existing_name)
                    continue
                if existing_id in tuya_ids:
                    continue
                if not devs:
                    # No device list was loaded (cloud init failed, e.g. DNS
                    # down at startup, so devs is still the empty list set
                    # before the fetch). That says nothing about which devices
                    # Tuya reports; marking every unit inactive here would
                    # disable devices that are still reachable locally.
                    continue
                if existing_id in orphaned_devices:
                    continue          # already handled, do not repeat
                try:
                    existing_name = Devices[existing_id].Units[1].Name
                except Exception:
                    existing_name = existing_id
                orphaned_devices.add(existing_id)
                _mark_orphaned_device_inactive(existing_id, existing_name)
        except Exception as e:
            Error(event="startup",
                  message=f"Orphaned device scan failed: {e}")

    except Exception as e:
        Error(event='error', message=str(e))
        Error(event='error', message=traceback.format_exc())

# Generic helper functions
def DumpConfigToLog():
    for x in Parameters:
        if Parameters[x] == "":
            continue
        value = '<set>' if x in SENSITIVE_PARAMETERS else Parameters[x]
        Debug(event='config', message=f"'{x}':'{value}'")
    Debug(event='config', message=f"Device count: {len(Devices)}")
    for DeviceName in Devices:
        Device = Devices[DeviceName]
        Debug(event='config', message=f"Device Name:     '{getattr(Device, 'Name', Device.DeviceID)}'")
        Debug(event='config', message=f"--->Unit Count:      '{len(Device.Units)}'")
        for UnitNo in Device.Units:
            Unit = Device.Units[UnitNo]
            Debug(event='config', message=f"--->Unit:           {UnitNo}")
            Debug(event='config', message=f"--->Unit Name:     '{Unit.Name}'")
            Debug(event='config', message=f"--->Unit nValue:    {Unit.nValue}")
            Debug(event='config', message=f"--->Unit sValue:   '{Unit.sValue}'")
            Debug(event='config', message=f"--->Unit LastLevel: {Unit.LastLevel}")
    return

def WindDirection(raw):
    # qxj stations send the wind direction base64-encoded: 9 bytes, of which 1-3 are the name of the
    # direction ('NNW', 'C' for calm) and 5-6 the bearing in degrees, 0xFFFF when the station has none
    try:
        data = base64.b64decode(raw)
    except (ValueError, TypeError):
        return None, ''
    if len(data) < 7:
        return None, ''
    bearing = int.from_bytes(data[5:7], 'big')
    return (None if bearing == 0xFFFF else bearing), bytes(b for b in data[1:4] if b).decode('ascii', 'ignore')

def WeatherValue(code, values):
    # The scaled value when the cloud schema knows the DP, the raw one when it does not: a station can
    # report DPs that are not part of its instruction set, and those have no schema entry to scale against
    value = StatusDeviceTuya(code)
    return searchValue(code, values) if value is None else value

def DeviceModelMapping(dev_id):
    # DP id -> code from the device model. getdps() only returns the DPs of the
    # standard instruction set, while a device can send others over the LAN: a
    # qxj weather station, for example, reports its wind direction on a DP that
    # getdps() does not list, so a local status update cannot name that value.
    mapping = {}
    try:
        reply = tuya.cloudrequest('/v2.0/cloud/thing/%s/model' % dev_id)
        model = json.loads(reply['result']['model'])
        mapping = {
            int(p['abilityId']): p['code']
            for service in model.get('services', [])
            for p in service.get('properties', [])
        }
    except Exception as e:
        Debug(event='debug', message=f"No device model for {dev_id}: {e}")
    return mapping

# Select device type from category
def DeviceType(category, product_id=None, product_name=None):
    'convert category to device type'
    'https://github.com/tuya/tuya-home-assistant/wiki/Supported-Device-Category'
    resultdev = 'unknown'  # Initialize with default value

    # Specifieke product_id's eerst (overschrijft category)
    if product_id in {'tihpfl49x2ozdkab'}:  # OUTDOOR 4 LIGHTS RGBIC-W SMART SET
        resultdev = 'light'
    elif product_id in {'uoa3mayicscacseb', 'igtakqsfhbr7qsp7'}:
        resultdev = 'cover'
    elif product_id in {'chfpey4klfcp1ipl'}:
        resultdev = 'dimmer'
    elif product_id in {'p6sqiuesvhmhvv4f'}:
        resultdev = 'doorcontact'
    elif product_id in {'h3nrsprf7facufai'}:
        # XM Weather forecast mirror: the cloud gives it no usable category, so it is recognised by
        # product_id and handled as a temperature sensor (temp_indoor, see the sensor blocks)
        resultdev = 'sensor'
    elif category in {'kg', 'cz', 'pc', 'znjdq', 'szjqr', 'aqcz'}:
        resultdev = 'switch'
    elif category in {'tdq'}:
        resultdev = 'switch/sensor'
    # Special handling for category 'qt' which can be either smokedetector or curtain switch
    elif category in {'qt'}:
        # If product_name indicates it's a curtain switch, treat as cover
        if product_name and 'curtain' in str(product_name).lower():
            resultdev = 'cover'
            Debug(event='devicetype', message=f"Category 'qt' with product_name '{product_name}' detected as curtain switch (cover)")
        else:
            resultdev = 'smokedetector'
    elif category in {'dj', 'dd', 'dc', 'fwl', 'xdd', 'fwd', 'tyndj', 'tyd'}:
        resultdev = 'light'
    elif category in {'jsq'}:
        resultdev = 'aromatherapy'
    elif category in {'tgq', 'tgkg'}:
        resultdev = 'dimmer'
    elif category in {'cl', 'clkg', 'jdcljqr', 'mc'}:
        resultdev = 'cover'
    elif category in {'qn'}:
        resultdev = 'heater'
    elif category in {'wk', 'wkf', 'mjj', 'wkcz', 'kt','hwktwkq', 'ydkt', 'cjkg'}:
        resultdev = 'thermostat'
    elif category in {'wsdcg', 'co2bj', 'hjjcy', 'qxj', 'ldcg', 'swtz', 'zwjcy','pir','dgnbj','cobj', 'ywcgq'}:
        resultdev = 'sensor'
    elif category in {'rs'}:
        resultdev = 'heatpump'
    elif category in {'znrb'}:
        resultdev = 'smartheatpump'
    elif category in {'sp'}:
        resultdev = 'doorbell'
    elif category in {'fs'}:
        resultdev = 'fan'
    elif category in {'fsd'}:
        resultdev = 'fanlight'
    elif category in {'sgbj'}:
        resultdev = 'siren'
    elif category in {'wnykq'}:
        resultdev = 'smartir'  # Infrared devices - not fully supported
    elif category in {'zndb', 'dlq'}:
        resultdev = 'powermeter'
    elif category in {'wg2', 'wfcon'}:
        resultdev = 'gateway'
    elif category in {'mcs'}:
        resultdev = 'doorcontact'
    elif category in {'gyd'}:
        resultdev = 'pirlight'
    elif category in {'ywbj'}:
        resultdev = 'smokedetector'
    elif category in {'ckmkzq'}:
        resultdev = 'garagedooropener'
    elif category in {'cwwsq'}:
        resultdev = 'feeder'
    elif category in {'sj'}:
        resultdev = 'waterleak'
    elif category in {'sfkzq'}:
        resultdev = 'irrigation'
    elif category in {'wxkg'}:
        resultdev = 'wswitch'
    elif category in {'xktyd'}:
        resultdev = 'starlight'
    elif category in {'ms','jtmspro','mk'}:
        resultdev = 'smartlock'
    elif category in {'cs'}:
        resultdev = 'dehumidifier'
    elif category in {'sd'}:
        resultdev = 'vacuum'
    elif category in {'mal'}:
        resultdev = 'multifunctionalarm'
    elif category in {'kj'}:
        resultdev = 'purifier'
    elif category in {'bh'}:
        resultdev = 'smartkettle'
    elif category in {'gcj'}:
        resultdev = 'mower'
    elif category in {'hps'}:
        resultdev = 'human_presence'
    elif category in {'qccdz'}:
        resultdev = 'evcharger'
    elif category in {'cdsxj'}:
        resultdev = 'camera'
    elif category in {'infrared_ac'}:
        resultdev = 'infrared_ac'
    elif 'infrared_' in category: # keep it last
        resultdev = 'infrared'

    if resultdev == 'unknown' and product_name:
        pn = str(product_name).lower()
        if 'light' in pn or 'lamp' in pn or 'led' in pn or 'rgb' in pn:
            resultdev = 'light'
        elif 'heater' in pn:
            resultdev = 'heater'
        elif 'humidifier' in pn or 'aroma' in pn:
            resultdev = 'aromatherapy'

    Debug(event='devicetype', message=resultdev)
    return resultdev

def UpdateDomoticz(ID, Unit, sValue, nValue, TimedOut, AlwaysUpdate=0, source="poll"):
    if not checkDevice(ID, Unit):
        Debug(event='update', message=f"Device {ID} Unit {Unit} doesn't exist. Nothing to update")
        return

    unit = Devices[ID].Units[Unit]
    Name = Devices[ID].Units[Unit].Name

    # Detect color JSON in both string and dict form
    is_color = False
    if isinstance(sValue, dict):
        if 'm' in sValue:
            is_color = True
            sValue = json.dumps(sValue)
    elif isinstance(sValue, str):
        try:
            js = json.loads(sValue)
            if isinstance(js, dict) and 'm' in js:
                is_color = True
        except Exception:
            pass

    if is_color:
        # colour switch: sValue is the brightness number in Domoticz,
        # colour is the JSON. Do not clobber sValue with JSON.
        if str(unit.Color) == str(sValue) and not AlwaysUpdate:
            return
        unit.Color = str(sValue)
        unit.nValue = nValue
        Devices[ID].TimedOut = TimedOut
        #unit.Update(Log=True)
        unit.Update(UpdateProperties=True, Log=True)
        Log(event='update', message=f"[{source}] Update device: {Name} {ID} Unit:{Unit} Color:{sValue} nValue:{nValue} TimedOut={TimedOut}")
        return

    # Non-colour update (the existing path)
    if (
        str(unit.sValue) == str(sValue)
        and str(unit.nValue) == str(nValue)
        and str(Devices[ID].TimedOut) == str(TimedOut)
        and not AlwaysUpdate
    ):
        return

    if sValue is not None:
        unit.sValue = str(sValue)
        try:
            unit.LastLevel = int(float(sValue))
        except Exception:
            pass

    unit.nValue = nValue
    Devices[ID].TimedOut = TimedOut
    unit.Update(Log=True)

    Log(event='update', message=f"[{source}] Update device: {Name} {ID} Unit:{Unit} sValue:{sValue} nValue:{nValue} TimedOut={TimedOut}")

def StatusDeviceTuya(Function):
    if searchCode(Function, StatusProperties):
        found = [item for item in ResultValue if re.search(r'\b'+Function+r'\b', item.get('code', '')) != None]
        if not found:
            Debug(event='status', message=f"StatusDeviceTuya called {Function} has no result value")
            return None
        found = found[0]
        valueRaw = found['value']
        # Which codes a device's units read decides whether its local connection can stand in for
        # the cloud poll, see LocalCovered(). Only the poll loop sets reading_dev, so a call from
        # anywhere else is not counted against a device.
        if reading_dev:
            local_used.setdefault(reading_dev, set()).add(found['code'])
    else:
        Debug(event='status', message=f"StatusDeviceTuya called {Function} not found ")
        return None
    if isinstance(valueRaw, (int, float)):
        valueT = get_scale(StatusProperties, Function, valueRaw)
    else:
        valueT = valueRaw
    return valueT

def _resolve_command(function, command_name, status):
    """Find the real DP code and apply the scaling, without sending anything.

    Shared by `SendCommandTuya()` and `SendCommandsTuya()` so single and
    bundled commands send exactly the same value to the device.
    Returns (actual_function_name, actual_status)."""
    if isinstance(command_name, list):
        command_name = command_name[0] if command_name else ''

    actual_function_name = command_name
    actual_status = status

    # Find the matching code
    for item in function:
        code = item.get('code', '')
        if command_name == code:
            actual_function_name = code
            break
    else:
        for item in function:
            code = item.get('code', '')
            if code.startswith(f"{command_name}_") or command_name.startswith(f"{code}_"):
                actual_function_name = code
                break

    # Scaling (brightness, temp, numeric)
    if any(x in command_name for x in ['bright_value', 'bright_value_v2', 'bright_value_1', 'bright_value_2', 'laser_bright']):
        actual_status = pct_to_brightness(function, actual_function_name, status)
    elif any(x in command_name for x in ['temp_value', 'temp_value_v2']):
        actual_status = temp_value_scale(function, actual_function_name, status)
    elif isinstance(status, (int, float)) and not isinstance(status, bool):
        actual_status = set_scale(function, actual_function_name, status)

    return actual_function_name, actual_status

def _pack_colour_value(dev_id, function, h, s, v):
    """Convert h/s/v to the hex format the device expects for `colour_data`.
    Chooses v1 (RR GG BB HHHH SS VV) or v2 (HHHH SSSS VVVV) based on what the
    device reports, not on the DP name (issue #237).

    Returns (hex_value, v2_layout, r, g, b)."""
    h = int(h)
    s = int(s)
    v = int(v)

    # If the supplied s/v are already on the 0..1000 scale the device is v2
    # anyway, even when `result` is still empty. Devices that receive their
    # colour via `control_data` (issue #237) are always v2, even at a low
    # brightness where s/v happen to stay below 255.
    source_v2 = s > 255 or v > 255
    v2_layout = (colour_data_layout_v2(dev_id, function)
                 or uses_control_data(function)
                 or source_v2)

    h16 = min(0xFFFF, max(0, int(h)))
    if v2_layout:
        s16 = s if source_v2 else round(s * 1000 / 255)
        v16 = v if source_v2 else round(v * 1000 / 255)
        s16 = min(0xFFFF, max(0, int(s16)))
        v16 = min(0xFFFF, max(0, int(v16)))
        r, g, b = hsv_to_rgb_v2(h, s16, v16)
        hex_value = f"{h16:04x}{s16:04x}{v16:04x}"
    else:
        s8 = s if not source_v2 else round(s * 255 / 1000)
        v8 = v if not source_v2 else round(v * 255 / 1000)
        s8 = min(255, max(0, int(s8)))
        v8 = min(255, max(0, int(v8)))
        r, g, b = hsv_to_rgb(h, s8, v8)
        hex_value = f"{r:02x}{g:02x}{b:02x}{h16:04x}{s8:02x}{v8:02x}"

    return hex_value, v2_layout, r, g, b

def _merge_commands_into_result(dev_id, prepared):
    """Update the status cache with what was just sent.

    Without this, a poll that returns the old `result[dev_id]` because of
    rate limiting can immediately overwrite the colour/brightness that was
    just set (the same problem `_merge_pulsar_into_result()` solves for
    Pulsar). Only codes the device already reports are updated.
    """
    held = result.get(dev_id)
    if not isinstance(held, list):
        return
    values = {name: value for name, value in prepared}
    for item in held:
        code = item.get('code')
        if code in values:
            item['value'] = values[code]

def SendCommandsTuya(ID, commands):
    """Send several DPs to a device in one 'DP instruction'.

    Some firmware only applies a colour when switch, work mode and colour
    arrive in the same command. It also avoids opening a separate TCP
    connection for every DP. Used for lamps with a `control_data` DP
    (issue #237).

    `commands` is a list of (code, value) tuples. The value is scaled the
    same way as in `SendCommandTuya()`."""
    sendfunction = properties[ID]['functions']
    resolved = [_resolve_command(sendfunction, name, value) for name, value in commands]

    # Convert colour values to the flat hex format the device knows.
    prepared = []
    for name, value in resolved:
        if name in ('colour_data', 'colour_data_v2') and isinstance(value, dict) and 'h' in value:
            value = _pack_colour_value(ID, sendfunction,
                                       value.get('h', 0), value.get('s', 0), value.get('v', 0))[0]
        prepared.append((name, value))

    dev_name = next((d.get('name', 'Unknown') for d in devs if d.get('id') == ID), ID)
    cloud_payload = {'commands': [{'code': name, 'value': value} for name, value in prepared]}
    _merge_commands_into_result(ID, prepared)

    if ID in localtuya and ID in dps_map:
        by_code = dps_map[ID]['by_code']
        dps = {}
        missing = []
        for name, value in prepared:
            dp_id = by_code.get(name)
            if dp_id is None:
                missing.append(name)
            else:
                dps[str(dp_id)] = value

        if missing:
            Error(device=ID, event='command',
                  message=f"No dp_id for {', '.join(missing)}; command not sent ({dev_name})")
            return

        def _do_send():
            try:
                device_key = getConfigItem(ID, 'key')
                device_version = float(localtuya[ID].get('version', '3.3'))
                d = tinytuya.Device(ID, localtuya[ID]['ip'], device_key)
                d.set_version(device_version)
                d.socketRetryLimit = 1
                d.socketRetryDelay = 1
                if hasattr(d, 'set_socketTimeout'):
                    d.set_socketTimeout(3)
                elif hasattr(d, 'set_timeout'):
                    d.set_timeout(3)
                elif hasattr(d, 'socketTimeout'):
                    d.socketTimeout = 3
                if hasattr(d, 'set_socketPersistent'):
                    d.set_socketPersistent(False)

                if device_version == 3.1:
                    # v3.1 sends fire-and-forget: there is no reply to wait
                    # for, so an empty return is normal here.
                    d.set_multiple_values(dps, nowait=True)
                else:
                    result = d.set_multiple_values(dps)
                    if not result or 'Error' in result or 'Err' in result:
                        raise Exception(result)

                Log(event='command', message=f"[LOCAL] Commands sent: {dps} ({dev_name})")
                return

            except Exception as e:
                Debug(event='command', message=f"[LOCAL FAILED] {dev_name}, fallback to cloud: {e}")
                try:
                    if not testdata:
                        tuya.sendcommand(ID, cloud_payload, 'iot-03/devices/')
                    Log(event='command',
                        message=f"[CLOUD] Command sent to Tuya: {dev_name}, {cloud_payload}, iot-03/devices/")
                except Exception as ce:
                    Error(event='command', message=f"[CLOUD FAILED] {dev_name}: {ce}")

        threading.Thread(target=_do_send, daemon=True).start()
        Log(event='command', message=f"[LOCAL] Commands queued: {dps} ({dev_name})")
        return

    #------ FALLBACK: TUYA CLOUD------
    if not testdata:
        tuya.sendcommand(ID, cloud_payload, 'iot-03/devices/')

    Log(event='command',
        message=f"[CLOUD] Command sent to Tuya: {dev_name}, {cloud_payload}, iot-03/devices/")

def SendCommandTuya(ID, CommandName, Status):
    sendfunction = properties[ID]['functions']
    actual_function_name, actual_status = _resolve_command(sendfunction, CommandName, Status)

    Debug(event='command', message=f"SendCommand: {ID} | {actual_function_name} = {actual_status}")

    # Colour goes to the device and to the cloud as flat hex, not as a
    # {'h','s','v'} dict (issue #237).
    preview_status = actual_status
    if (actual_function_name in ('colour_data', 'colour_data_v2')
            and isinstance(actual_status, dict) and 'h' in actual_status):
        preview_status = _pack_colour_value(
            ID, sendfunction,
            actual_status.get('h', 0),
            actual_status.get('s', 0),
            actual_status.get('v', 0))[0]

    # Get device name from devs list for all logging
    dev_name = next((d.get('name', 'Unknown') for d in devs if d.get('id') == ID), ID)

    #------ LOCAL TINYTUYA (non-blocking) ------
    if ID in localtuya and ID in dps_map:
        # prepare some values for immediate logging
        try:
            dp_id_preview = dps_map[ID]['by_code'].get(actual_function_name)
        except:
            dp_id_preview = None

        # start background thread to avoid blocking Domoticz main loop
        def _do_send():
            # `cloud_status` is the value as it goes to the device and to the
            # cloud fallback. For colour that is the flat hex format, not the
            # {'h','s','v'} dict (issue #237).
            cloud_status = preview_status
            try:
                dp_id = dps_map[ID]['by_code'].get(actual_function_name)
                if dp_id is None:
                    raise Exception(
                        f"No dp_id for code '{actual_function_name}'. "
                        f"Check Tuya IoT Platform DP instructions/mapping for this device (device may be detected incorrectly)."
                    )

                device_key = getConfigItem(ID, 'key')
                device_version = float(localtuya[ID].get('version', '3.3'))
                device_category = getConfigItem(ID, 'category')
                is_cover = (device_category == 'cover')
                if is_cover:
                    d = tinytuya.CoverDevice(ID, localtuya[ID]['ip'], device_key)
                else:
                    d = tinytuya.Device(ID, localtuya[ID]['ip'], device_key)
                d.set_version(device_version)
                d.socketRetryLimit = 1
                d.socketRetryDelay = 1
                if hasattr(d, 'set_socketTimeout'):
                    d.set_socketTimeout(3)
                elif hasattr(d, 'set_timeout'):
                    d.set_timeout(3)
                elif hasattr(d, 'socketTimeout'):
                    d.socketTimeout = 3
                if hasattr(d, 'set_socketPersistent'):
                    d.set_socketPersistent(False)

                if is_cover and actual_function_name == 'control':
                    if actual_status == 'open':
                        d.open_cover()
                    elif actual_status == 'close':
                        d.close_cover()
                    elif actual_status == 'stop':
                        d.stop_cover()
                    else:
                        d.set_status(actual_status, int(dp_id))
                elif (actual_function_name in ('colour_data', 'colour_data_v2')
                        and isinstance(actual_status, dict) and 'h' in actual_status):
                    # Determine the format from what the device reports
                    # itself, not from the DP name: the Smart Led Strip
                    # (issue #237) uses the v2 format on `colour_data`.
                    hex_colour, v2_layout, r, g, b = _pack_colour_value(
                        ID, sendfunction,
                        actual_status.get('h', 0),
                        actual_status.get('s', 0),
                        actual_status.get('v', 0))

                    # The cloud fallback below expects the same flat value
                    # the device knows, not a {'h','s','v'} dict.
                    cloud_status = hex_colour

                    if hasattr(d, 'set_colour'):
                        # Tuya's own helper builds the packed format (only on BulbDevice)
                        if device_version == 3.1:
                            d.set_colour(r, g, b, nowait=True)
                        else:
                            d.set_colour(r, g, b)
                    else:
                        if device_version == 3.1:
                            d.set_status(hex_colour, int(dp_id), nowait=True)
                        else:
                            d.set_status(hex_colour, int(dp_id))

                    result = {'dps': {str(dp_id): 'sent'}}
                else:
                    # raw DP: status / mach_operate / position / percent_control / everything else
                    if device_version == 3.1:
                        d.set_status(actual_status, int(dp_id), nowait=True)
                        result = {'dps': {str(dp_id): actual_status}}
                    else:
                        result = d.set_status(actual_status, int(dp_id))
                if not is_cover or actual_function_name not in ('status', 'control', 'mach_operate'):
                    if not result or 'Error' in result or 'Err' in result:
                        raise Exception(result)

                Log(event='command', message=f"[LOCAL] Command sent: dp_id {dp_id} = {cloud_status} ({dev_name})")
                return

            except Exception as e:
                Debug(event='command', message=f"[LOCAL FAILED] {dev_name}, fallback to cloud: {e}")
                # FALLBACK TO CLOUD (still in background)
                try:
                    if actual_function_name in ('PowerOff', 'PowerOn'):
                        uri = 'devices/'
                    else:
                        uri = 'iot-03/devices/'

                    if not testdata:
                        tuya.sendcommand(
                            ID,
                            {'commands': [{'code': actual_function_name, 'value': cloud_status}]},
                            uri
                        )

                    Log(event='command', message=f"[CLOUD] Command sent to Tuya: {dev_name}, { {'commands': [{'code': actual_function_name, 'value': cloud_status}]} }, {uri}")
                except Exception as ce:
                    Error(event='command', message=f"[CLOUD FAILED] {dev_name}: {ce}")

        threading.Thread(target=_do_send, daemon=True).start()
        Log(event='command', message=f"[LOCAL] Command queued: dp_id {dp_id_preview} = {preview_status} ({dev_name})")
        return

    #------ FALLBACK: TUYA CLOUD------
    if actual_function_name in ('PowerOff', 'PowerOn'):
        uri = 'devices/'
    else:
        uri = 'iot-03/devices/'

    if not testdata:
        tuya.sendcommand(
            ID,
            {'commands': [{'code': actual_function_name, 'value': preview_status}]},
            uri
        )

    Log(event='command', message=f"[CLOUD] Command sent to Tuya: {dev_name}, { {'commands': [{'code': actual_function_name, 'value': preview_status}]} }, {uri}")

def pct_to_brightness(device_functions, actual_function_name, pct):
    if device_functions and actual_function_name:
        for item in device_functions:
            if item['code'] == actual_function_name:
                the_values = json.loads(item['values'])
                min_value = int(the_values.get('min', 0))
                max_value = int(the_values.get('max', 1000))
                # Debug(event='debug', message=round(min_value + (pct*(max_value - min_value)) / 100))
                return round(min_value + (pct*(max_value - min_value)) / 100)
    # Convert a percentage to a raw value 1% = 25 => 100% = 255
    return round(22.68 + (int(pct) * ((255 - 22.68) / 100)))

def brightness_to_pct(device_functions, actual_function_name, raw):
    if device_functions and actual_function_name:
        for item in device_functions:
            if item['code'] == actual_function_name:
                the_values = json.loads(item['values'])
                min_value = int(the_values.get('min', 0))
                max_value = int(the_values.get('max', 255))
                return round((100 / (max_value - min_value) * (int(raw) - min_value)))
    # Convert a percentage to a raw value 1% = 25 => 100% = 255
    return round((100 / (255 - 22.68) * (int(raw) - 22.68)))

def temp_value_scale(device_functions, actual_function_name, scaled):
    # this function is only ever called from SendCommandTuya and should convert from scale 0-255 to raw value. previous version was doing it the other way around
    if device_functions and actual_function_name:
        for item in device_functions:
            if item['code'] == actual_function_name:
                the_values = json.loads(item['values'])
                min_value = int(the_values.get('min', 0))
                max_value = int(the_values.get('max', 255))
                return round( max_value + (min_value - max_value) * (scaled / 255) )
    # Convert a percentage to a raw value 1% = 25 => 100% = 255
    return round((int(max_value - scaled)))   # what is this return statement doing? should probably be cleaned up

def set_scale(device_functions, actual_function_name, raw):
    scale = 0
    try:
        if device_functions and actual_function_name:
            for item in device_functions:
                if item['code'] == actual_function_name:
                    the_values = json.loads(item['values'])
                    scale = int(the_values.get('scale', 0))
                    # step = the_values.get('step', 0)
                    max = the_values.get('max', 0)
                    min = the_values.get('min', 0)
        if scale == 1:
            resultscale = int(raw * 10)
        elif scale == 2:
            resultscale = int(raw * 100)
        elif scale == 3:
            resultscale = int(raw * 1000)
        else:
            resultscale = int(raw)
        if product_id == 'IAYz2WK1th0cMLmL':
            resultscale = int(raw * 2)
        if resultscale > max:
            resultscale = int(max)
            Log(event='log', message='Value higher then maximum device')
        elif resultscale < min:
            resultscale = int(min)
            Log(event='log', message='Value lower then minium device')
    except Exception:
        resultscale = str(raw)
    return resultscale

def get_scale(device_functions, actual_function_name, raw):
    scale = 0
    # if actual_function_name == 'temp_current': actual_function_name = 'temp_set'
    try:
        if device_functions and actual_function_name:
            for item in device_functions:
                if item['code'] == actual_function_name:
                    the_values = json.loads(item['values'])
                    scale = the_values.get('scale', 0 )
                    # step = the_values.get('step', 0)
                    unit = the_values.get('unit', 0)
                    max = the_values.get('max', 0)
        if scale == 0:
            if unit == 'V' and len(str(max)) >= 4:
                resultscale = float(raw / 10)
            elif unit == 'W' and len(str(max)) >= 5:
                resultscale = float(raw / 10)
            else:
                resultscale = int(raw)
        elif scale == 1:
            resultscale = float(raw / 10)
        elif scale == 2:
            resultscale = float(raw / 100)
        elif scale == 3:
            resultscale  = float(raw / 1000)
        else:
            resultscale = int(raw)
        if product_id == 'IAYz2WK1th0cMLmL':
            resultscale = float(raw / 2)
        if product_id == 'g9m7honkxjweukvt' and actual_function_name == 'temp_current':
            resultscale = float(raw / 10)
        # ADDED: Tuya "kt" divides temp_current by 2 (half-degree scale)
        if product_id == '9xvzf8c0bg33eenj' and actual_function_name == 'temp_current':
            resultscale = float(raw / 2)
        if unit == 'm':
            resultscale = float(resultscale * 100)
    except Exception:
        resultscale = raw
        Debug(event='debug', message=f"Scale device:{actual_function_name} Value: {resultscale}")
    return resultscale

def get_unit(actual_function_name, device_functions):
    if device_functions and actual_function_name:
        for item in device_functions:
            if item['code'] == actual_function_name:
                the_values = json.loads(item['values'])
                resultunit = the_values.get('unit', 0)
    return resultunit

def rgb_to_hsv(r, g, b):
    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    h = int(h * 360)
    s = int(s * 255)
    v = int(v * 255)
    return h, s, v

def rgb_to_hsv_v2(r, g, b):
    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    h = int(h * 360)
    s = int(s * 1000)
    v = int(v * 1000)
    return h, s, v

def hsv_to_rgb(h, s, v):
    r, g, b = colorsys.hsv_to_rgb(h / 360, s / 255, v / 255)
    r = round(r * 255)
    g = round(g * 255)
    b = round(b * 255)
    return r, g, b

def hsv_to_rgb_v2(h, s, v):
    r, g, b = colorsys.hsv_to_rgb(h / 360, s / 1000, v / 1000)
    r = round(r * 255)
    g = round(g * 255)
    b = round(b * 255)
    return r, g, b

def decode_colour_data(raw):
    """Tuya colour values arrive in three shapes:
        - cloud colour_data / colour_data_v2 : JSON string '{"h":..,"s":..,"v":..}'
        - local colour_data                  : hex string, first 3 bytes are R, G, B
        - local colour_data_v2               : hex string, 6 bytes h(2) s(2) v(2), big-endian
    Returns a Domoticz colour dict, or None when the value cannot be interpreted."""
    if isinstance(raw, dict):
        return _hsv_to_domoticz(raw.get('h'), raw.get('s'), raw.get('v'))

    if not isinstance(raw, str):
        return None

    # Cloud form: JSON string
    if raw.startswith('{'):
        try:
            parsed = json.loads(raw)
        except Exception:
            return None
        return decode_colour_data(parsed)

    # Local form: hex string
    if len(raw) >= 6 and len(raw) % 2 == 0:
        try:
            data = bytes.fromhex(raw)
        except ValueError:
            return None
        if len(data) == 7:
            # v1: RR GG BB HHHH SS VV
            #   bytes 0-2: R, G, B (the dimmed version, only in case
            #              the lamp does not send h/s/v at all)
            #   bytes 3-4: h (16-bit big-endian)
            #   byte 5:    s
            #   byte 6:    v
            h = int.from_bytes(data[3:5], 'big')
            s = data[5]
            v = data[6]
            return _hsv_to_domoticz(h, s, v)
        if len(data) == 6:
            # v2: HHHH SSSS VVVV (big-endian)
            # Some devices report this format on the DP `colour_data`
            # (so not `colour_data_v2`), for example the Smart Led Strip
            # (product_id htvilqbp8xfctgke, issue #237). Therefore decode by
            # byte length, not by the DP name.
            h = int.from_bytes(data[0:2], 'big')
            s = int.from_bytes(data[2:4], 'big')
            v = int.from_bytes(data[4:6], 'big')
            return _hsv_to_domoticz(h, s, v)
        if len(data) == 3:
            # legacy colour_data: R, G, B
            r, g, b = data[0], data[1], data[2]
            return {'m': 3, 'r': r, 'g': g, 'b': b, 't': 0, 'cw': 0, 'ww': 0}

    return None

def _hsv_to_domoticz(h, s, v):
    """v1 uses s/v 0..255, v2 uses s/v 0..1000 -- pick the scale from the value.
    v (brightness) is NOT folded into the RGB: Domoticz has a separate slider
    for it. Otherwise the colour tile would be needlessly dark."""
    if h is None or s is None or v is None:
        return None
    h, s = int(h), int(s)
    if s > 255:
        r, g, b = hsv_to_rgb_v2(h, s, 1000)     # full v2 brightness
    else:
        r, g, b = hsv_to_rgb(h, s, 255)         # full v1 brightness
    return {'m': 3, 'r': r, 'g': g, 'b': b, 't': 0, 'cw': 0, 'ww': 0}

def find_steady_lightmode(function):
    for item in function or []:
        if item.get('code') != 'lightmode':
            continue
        try:
            the_values = json.loads(item['values'])
        except Exception:
            return None
        modes = []
        if item.get('type') == 'Bitmap':
            modes.extend(the_values.get('label', []))
        else:
            modes.extend(the_values.get('range', []))
        for cand in ('steady', 'static', 'normal', 'constant'):
            for m in modes:
                if str(m).lower() == cand:
                    return m
        # No named mode: the device uses numeric values. Mode 2 is
        # steady on the models seen so far.
        for m in modes:
            if str(m) == '2':
                return m
        if len(modes) > 2:
            return modes[2]
        return None
    return None

def get_draw_tool_max_value(DeviceID):
    """Detect the max value (255 or 1000) for draw_tool brightness from device result"""
    try:
        bright_value = StatusDeviceTuya('bright_value')
        if bright_value and int(bright_value) == 1000:
            return 1000

        result_data = StatusDeviceTuya('draw_tool')
        if result_data:
            decoded = decode_draw_tool_status(result_data, 1)
            if decoded:
                return 1000
        return 255
    except Exception:
        return 255

def detect_white_channel_type(DeviceID):
    """Detect if device supports RGBW or RGBWW based on bright_value and function properties"""
    try:
        # Try to get bright_value from properties if available
        dev_id = DeviceID
        if dev_id in properties:
            status_props = properties.get(dev_id, {}).get('status', [])
            for item in status_props:
                if item['code'] == 'bright_value':
                    the_values = json.loads(item['values'])
                    max_val = the_values.get('max', 255)
                    if max_val >= 1000:
                        return 'rgbw'  # max 1000 typically indicates RGBW/RGBWW support
        return 'rgb'
    except Exception:
        return 'rgb'

def send_draw_tool_command(DeviceID, led_index, r, g, b, brightness, max_value=255, white=None):
    white_type = detect_white_channel_type(DeviceID)

    # KSIX devices do not use a white channel in the frame; passing white
    # would push the generic encoder down the RGBW path.
    product_id = getConfigItem(DeviceID, 'product_id') or ''

    if white_type == 'rgbw' and white is None and product_id != 'tihpfl49x2ozdkab':
        white = brightness

    encoded_command = encode_draw_tool_command(
        led_index, r, g, b, brightness,
        max_value=max_value, white=white, product_id=product_id,
    )
    Log(event='draw-tool', message=f"Multi-LED: Attempting local send for LED {led_index}, type: {white_type}, product_id: {product_id}")
    if send_draw_tool_command_local(DeviceID, encoded_command):
        Log(event='draw-tool', message=f"Multi-LED: Local send succeeded for LED {led_index}")
        return True

    Log(event='draw-tool', message=f"Multi-LED: Local send failed, fallback to cloud for LED {led_index}")
    SendCommandTuya(DeviceID, 'draw_tool', encoded_command)
    return False

def send_draw_tool_command_local(DeviceID, encoded_command):
    try:
        device_ip = getConfigItem(DeviceID, 'ip')
        device_key = getConfigItem(DeviceID, 'key')
        device_version = getConfigItem(DeviceID, 'version')
        if not device_ip or not device_key:
            return False

        device = tinytuya.OutletDevice(str(DeviceID), str(device_ip), str(device_key))
        if device_version and device_version != 'unknown':
            try:
                device.set_version(float(device_version))
            except ValueError:
                device.set_version(3.3)
        else:
            device.set_version(3.3)

        payload_data = encoded_command
        payload = device.generate_payload(tinytuya.CONTROL, {'20': True, '21': 'colour', '59': payload_data})
        device._send_receive(payload)
        return True
    except Exception as e:
        Debug(event='draw-tool', message=f"Local draw_tool send failed for {DeviceID}: {e}")
        return False

def encode_draw_tool_command(led_index, r, g, b, brightness, max_value=255, white=None, product_id=None):
    """
    Encode draw_tool command for RGBIC linear lights.

    Two device families are supported:

    * KSIX BXOUTL1 (product_id 'tihpfl49x2ozdkab') — 4 (or 8) independent
      RGB spots. Two frame layouts:
        - broadcast (all spots, 9 bytes): 01 01 00 01 H S V 00 00
        - single spot (12 bytes):          01 02 01 00 H S V 00 00 81 00 SPOT
      The colour byte H is NOT a standard HSV hue: it uses the device's
      own lookup table (red=0x01, yellow=0x35, green=0x7B, blue=0xDF).

    * Generic RGBIC (all other devices) — 12-byte frames with HSV-style
      hue_hi/hue_lo. This is the original format and is kept unchanged.

    Parameters
    ----------
    led_index : int
        Spot index. 0-based for the KSIX family (0..3 for a 4-spot set,
        0..7 for a chained 8-spot set). For the generic family this is
        the raw index written into the last byte.
    r, g, b : int
        0..255 RGB values.
    brightness : int
        0..100, used as the V byte in the KSIX layout (and as part of the
        v-scaling in the generic layout).
    max_value : int
        255 or 1000, only used by the generic layout.
    white : int or None
        Only used by the generic layout for RGBW frames.
    product_id : str or None
        Tuya product_id. When it equals 'tihpfl49x2ozdkab', the KSIX
        layout is used. Otherwise the generic layout is used.
    """
    r = max(0, min(255, int(r)))
    g = max(0, min(255, int(g)))
    b = max(0, min(255, int(b)))
    brightness = max(0, min(100, int(brightness)))

    if product_id == 'tihpfl49x2ozdkab':
        return _encode_draw_tool_ksix(led_index, r, g, b, brightness)

    # --- Generic RGBIC layout (unchanged) ---
    h, s, v = rgb_to_hsv_v2(r, g, b)
    hue_hi = (h >> 8) & 0xFF
    hue_lo = h & 0xFF
    sat = max(0, min(100, int(round(s / 10))))
    brightness_hex = format(brightness, '02x')

    if white is not None:
        white = max(0, min(255, int(white)))
        white_hex = format(white, '02x')
        hex_string = f"010201{hue_hi:02x}{hue_lo:02x}{sat:02x}{brightness_hex}{white_hex}008100{led_index:02x}"
    else:
        hex_string = f"010201{hue_hi:02x}{hue_lo:02x}{sat:02x}{brightness_hex}00008100{led_index:02x}"

    Log(event='draw-tool', message=f"Draw Tool (generic): LED {led_index}, RGB({r},{g},{b}), Brightness {brightness}, White {white}, HSV({h},{s},{v}), Hex: {hex_string}")
    try:
        byte_data = bytes.fromhex(hex_string)
        encoded = base64.b64encode(byte_data).decode('utf-8')
        Log(event='draw-tool', message=f"Draw Tool (generic): Encoded command: {encoded}")
        return encoded
    except Exception as e:
        Debug(event='draw-tool', message=f"Error encoding draw_tool: {e}")
        return "AQIBAAAAAGQA"

# --- KSIX BXOUTL1 specific encoding ----------------------------------------

# Non-linear H lookup used by the KSIX BXOUTL1 firmware.
# These are the values the device itself reports for pure colours;
# intermediate hues are interpolated linearly between the anchors.
_KSIX_HUE_ANCHORS = [
    (0,   0x01),   # red
    (60,  0x35),   # yellow
    (120, 0x7B),   # green
    (240, 0xDF),   # blue
    (360, 0x01),   # wrap back to red
]

def _ksix_rgb_to_h(r, g, b):
    """Convert an RGB triplet to the KSIX H byte using the device's own
    non-linear lookup. Returns 0x01..0xDF (never 0x00, which is 'off')."""
    # Start from a conventional hue to decide *which* anchor segment we
    # are in, then interpolate the H byte between the two anchors.
    import colorsys as _cs
    hh, _, _ = _cs.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
    hh = hh * 360.0

    for i in range(len(_KSIX_HUE_ANCHORS) - 1):
        a_hue, a_val = _KSIX_HUE_ANCHORS[i]
        b_hue, b_val = _KSIX_HUE_ANCHORS[i + 1]
        if a_hue <= hh <= b_hue:
            span = b_hue - a_hue
            if span <= 0:
                return a_val
            t = (hh - a_hue) / span
            return int(round(a_val + (b_val - a_val) * t))
    return 0x01

def _ksix_sat_byte(r, g, b):
    """Saturation byte, 0..100 as the device expects."""
    import colorsys as _cs
    _, ss, _ = _cs.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
    return max(0, min(100, int(round(ss * 100))))

def _encode_draw_tool_ksix(led_index, r, g, b, brightness):
    """Build the draw_tool payload for the KSIX BXOUTL1.

    * led_index is None or negative -> broadcast frame (all spots).
    * led_index >= 0                -> single-spot frame.

    Brightness is the V byte, 1..100. 0 means "off".
    """
    h_byte = _ksix_rgb_to_h(r, g, b)
    s_byte = _ksix_sat_byte(r, g, b)
    v_byte = max(0, min(100, int(brightness)))

    if led_index is None or int(led_index) < 0:
        # Broadcast: 01 01 00 01 H S V 00 00
        hex_string = f"01010001{h_byte:02x}{s_byte:02x}{v_byte:02x}0000"
        frame = 'broadcast'
    else:
        spot = max(0, min(255, int(led_index)))
        # Single spot: 01 02 01 00 H S V 00 00 81 00 SPOT
        hex_string = f"01020100{h_byte:02x}{s_byte:02x}{v_byte:02x}00008100{spot:02x}"
        frame = f'spot {spot}'

    Log(event='draw-tool', message=(
        f"Draw Tool (KSIX, {frame}): RGB({r},{g},{b}) "
        f"H=0x{h_byte:02x} S={s_byte} V={v_byte} Hex: {hex_string}"
    ))

    try:
        byte_data = bytes.fromhex(hex_string)
        encoded = base64.b64encode(byte_data).decode('utf-8')
        Log(event='draw-tool', message=f"Draw Tool (KSIX): Encoded command: {encoded}")
        return encoded
    except Exception as e:
        Debug(event='draw-tool', message=f"Error encoding draw_tool (KSIX): {e}")
        return "AQEBAAAAAGQA"

def decode_draw_tool_status(base64_data, expected_led_count):
    result = {}
    try:
        byte_data = base64.b64decode(base64_data)
        data = bytes(byte_data)
        Debug(event='draw-tool', message=f"Draw_tool hex data: {data.hex()}")

        def hsv_to_led(hue, sat, brightness):
            r, g, b = hsv_to_rgb_v2(hue, sat * 10, brightness * 10)
            return {
                'on': brightness > 0,
                'brightness': brightness,
                'color': {'r': r, 'g': g, 'b': b}
            }

        if len(data) >= 12 and data[0] == 0x01 and data[1] == 0x02:
            # Per-LED frame (12 bytes each): 01 02 effect hue_hi hue_lo sat brightness white 00 81 00 spot
            for offset in range(0, len(data) - 11):
                if data[offset] != 0x01 or data[offset + 1] != 0x02:
                    continue
                if offset + 12 > len(data):
                    continue
                frame = data[offset:offset + 12]
                hue = (frame[3] << 8) | frame[4]
                sat = frame[5]
                brightness = frame[6]
                spot = frame[11]
                if spot not in result:
                    result[spot] = hsv_to_led(hue, sat, brightness)
        elif len(data) >= 9 and data[0] == 0x01 and data[1] == 0x01:
            # All-LED frame: 01 01 [effect] hue_hi hue_lo sat white brightness [trailing]
            hue = (data[3] << 8) | data[4]
            sat = data[5]
            b0, b1 = data[6], data[7]
            if b1 > 0:
                brightness, white = b1, b0
            else:
                brightness, white = b0, b1
            led_info = hsv_to_led(hue, sat, brightness)
            for spot in range(0, expected_led_count):
                if spot not in result:
                    result[spot] = dict(led_info)

    except Exception as e:
        Debug(event='draw-tool', message=f"Error decoding draw_tool data: {e}")

    return result

def get_led_color(device_id, unit_number):
    try:
        if device_id in Devices and unit_number in Devices[device_id].Units:
            s_value = Devices[device_id].Units[unit_number].sValue
            if s_value and ',' in s_value:
                parts = s_value.split(',')
                if len(parts) >= 3:
                    return {
                        'r': int(parts[0]),
                        'g': int(parts[1]),
                        'b': int(parts[2])
                    }
    except Exception as e:
        Debug(event='draw-tool', message=f"Error getting LED color: {e}")

    return {'r': 255, 'g': 255, 'b': 255}

def inv_pct(v):
    return 100 - v

def inv_val(v):
    return 255 - v

def rgb_temp(t,v):
    return int((t / 100) * v)

def temp_cw_ww(t):
    cw = t
    ww = 255 - t
    return cw, ww

def nextUnit(ID):
    unit = 1
    while unit in Devices[ID] and unit < 255:
        unit = unit + 1
    return unit

def checkDevice(Id, Unit):
    try:
        Devices[Id].Units[Unit]
        return True
    except Exception:
        return False

def searchCode(Item, Function):
    if searchCodeActualFunction(Item, Function) is None:
        return False
    return True

def searchValue(Item, Function):
    ActualItem = searchCodeActualFunction(Item, Function)
    if not ActualItem:
        return 0

    # JSON-string to object
    if isinstance(Function, str):
        try:
            Function = json.loads(Function)
        except json.JSONDecodeError:
            return 0

    for Elem in Function:
        if isinstance(Elem, dict) and str(ActualItem) == str(Elem.get('code')):
            return Elem.get('value', 0)

    return 0

def searchCodeActualFunction(Item, Function):
    if not Function:
        return None

    # JSON-string to object
    if isinstance(Function, str):
        try:
            Function = json.loads(Function)
        except json.JSONDecodeError:
            return None

    # Expected: list of dicts
    if isinstance(Function, list):
        for OneItem in Function:
            if isinstance(OneItem, dict) and str(Item) == str(OneItem.get('code')):
                return OneItem.get('code')

    return None

def createDevice(ID, Unit):
    if ID in Devices:
        if Unit in Devices[ID].Units:
            value = False
        else:
            value = True
    else:
        value = True
    return value

def repairTextPlaceholder(ID, Unit, Name=None, Type=244, SubType=73, SwitchType=0, Image=9):
    """Turn a leftover Text placeholder unit into the real unit, in place.

    Older plugin versions created a Type 243 / SubType 19 Text unit named
    "<name> (NOT SUPPORTED)" or "<name> (Unknown Device)" for a device they
    could not classify yet. Once the device is recognised, createDevice()
    sees that the unit already exists and the real unit (e.g. a switch) is
    never created: the plugin then writes the on/off state into the text
    sensor, which is why the tile shows "True" instead of being a switch.

    The unit is converted rather than deleted, so the unit number and IDX
    stay the same and existing scripts/history keep working. Only rows that
    are still a Text placeholder are touched; anything else is left alone.
    """
    try:
        if ID not in Devices or Unit not in Devices[ID].Units:
            return False
        unit = Devices[ID].Units[Unit]
        if int(getattr(unit, 'Type', 0)) != 243 or int(getattr(unit, 'SubType', 0)) != 19:
            return False
        old_name = str(getattr(unit, 'Name', ''))
        if not (old_name.endswith('(NOT SUPPORTED)') or old_name.endswith('(Unknown Device)')):
            return False
        unit.Name = Name or old_name
        unit.Type = Type
        unit.SubType = SubType
        unit.SwitchType = SwitchType
        unit.Image = Image
        unit.Used = 1
        # UpdateProperties=True persists Name/Used/Image; Type, SubType and
        # SwitchType are always persisted by Unit.Update() when changed.
        unit.Update(Log=False, UpdateProperties=True)
        Log(device=ID, unit=Unit, event='repair',
            message=f"converted stale text placeholder '{old_name}' into Type {Type}/{SubType} (Switchtype {SwitchType})")
        return True
    except Exception as e:
        Error(device=ID, unit=Unit, event='repair',
              message=f"could not convert stale text placeholder: {e}")
        return False

def deleteDevice(ID, Unit):
    if ID in Devices:
        try:
            name = Devices[ID].Units[Unit].Name
        except Exception:
            name = getattr(Devices[ID], 'Name', ID)
        Log(event='device', message=f"Deleting device '{name}' Unit {Unit}.")
        Devices[ID].Units[Unit].Delete()
    else:
        Debug(event='device', message=f"Device with ID {ID} not found. Cannot delete.")

# Track per-device cloud errors, so a device that Tuya no longer knows
# about can be marked orphaned without an extra getdevices() call.
_cloud_orphan_candidates = {}
CLOUD_ORPHAN_CONFIRM = 3        # number of consecutive "device not exist" before marking orphaned
CLOUD_ORPHAN_WINDOW = 900       # seconds; errors older than this are forgotten

def _note_cloud_error(dev_id, dev_name, exc):
    """A tuya.getstatus() call raised. If the error looks like 'device does
    not exist', count it. After CLOUD_ORPHAN_CONFIRM consecutive hits inside
    CLOUD_ORPHAN_WINDOW, mark the device orphaned. Any other error, or a
    successful call in between, clears the counter."""
    try:
        text = str(exc).lower()
        is_missing = any(marker in text for marker in (
            'device not exist',
            'device not found',
            'device does not exist',
            'permission deny',
            '1106',
            '2009',
        ))
        if not is_missing:
            # Not an orphan signal, forget any earlier counts for this device
            _cloud_orphan_candidates.pop(dev_id, None)
            return
        now = time.time()
        first_seen, count = _cloud_orphan_candidates.get(dev_id, (now, 0))
        if now - first_seen > CLOUD_ORPHAN_WINDOW:
            first_seen, count = now, 0
        count += 1
        _cloud_orphan_candidates[dev_id] = (first_seen, count)
        if count >= CLOUD_ORPHAN_CONFIRM and dev_id not in orphaned_devices:
            orphaned_devices.add(dev_id)
            _mark_orphaned_device_inactive(dev_id, dev_name)
    except Exception:
        pass

def _domoticz_units_missing(dev_id):
    """True when Domoticz still knows the device ID but has no unit for it.

    A device can be deleted in Setup > Devices while the Tuya account still
    reports it (or while a stale testdata dump still lists it). Domoticz
    then keeps a `Devices[dev_id]` entry with an empty `Units` dict, and
    every status block that starts from `Units[1]` raises `KeyError(1)`,
    which the outer handler turned into a `Device read failed` line on every
    heartbeat.

    Only an existing-but-empty entry counts as removed: a device Domoticz
    never knew is left alone so the creation path can still run.
    """
    try:
        if dev_id not in Devices:
            return False
        return not bool(Devices[dev_id].Units)
    except Exception:
        return False

def _skip_removed_in_domoticz(dev_id):
    """Skip a device that was removed in Domoticz but is still in Tuya.

    Returns True when the caller must skip the device. The reason is logged
    once with the `device removed` event tag, so a user recognises their own
    deletion instead of seeing `Device read failed` every poll.
    """
    if not _domoticz_units_missing(dev_id):
        return False
    if dev_id not in removed_in_domoticz:
        removed_in_domoticz.add(dev_id)
        hint = (" (testdata mode: the debug fixture still lists this device, "
                "so a plugin restart recreates its units)"
                if testdata else "")
        Log(device=dev_id, event="device removed",
            message="device was removed from Domoticz (all units deleted); "
                    "status updates skipped. Remove it from the Tuya app as "
                    "well, or restart the plugin so its units are created "
                    "again" + hint)
    return True

def _split_ignored_devices(raw):
    """Split the ignore list into a set of lower-cased device IDs.

    Comma, semicolon and whitespace all work as separators, so a user can
    paste IDs from the Tuya IoT platform with or without spaces, or put one
    ID per line."""
    return {part.lower()
            for part in re.split(r'[,;\s]+', (raw or '').strip())
            if part}

def _load_ignored_devices():
    """Read the Tuya device IDs the user asked the plugin to ignore.

    The ignore list lives in the hardware "Address" field: the plugin's six
    Mode fields are all taken (region, search ID, poll interval, rescan
    interval, refresh buttons, debug) and this Domoticz version only stores
    Mode1..Mode6 for plugin hardware. `Address` is unused by the plugin, is
    saved with the hardware row and is passed in as Parameters['Address'].
    """
    ids = _split_ignored_devices(Parameters.get('Address'))
    if ids:
        Log(event="ignore",
            message=f"{len(ids)} Tuya device ID(s) ignored on request: {', '.join(sorted(ids))}")
    return ids

def _drop_ignored_devices(devs):
    """Remove ignored device IDs from a freshly loaded device list.

    This runs immediately after the list is loaded (cloud, tuya-raw.json or
    testdata) and before any per-device getproperties/getstatus/getdps call,
    so an ignored device never costs an API call and never gets a Domoticz
    unit, a LAN listener or Pulsar handling.
    """
    if not ignored_devices or not devs:
        return devs
    kept = []
    dropped = []
    for dev in devs:
        dev_id = str(dev.get('id') or '').lower()
        if dev_id in ignored_devices:
            dropped.append(dev_id)
        else:
            kept.append(dev)
    if dropped:
        Log(event="ignore",
            message=f"ignoring {len(dropped)} device(s) from the ignore list: {', '.join(sorted(dropped))}")
    return kept

def _testdata_schema_map(devs, raw):
    """Return {dev_id: schema} for the devices listed in debug_devices.json.

    `debug_functions.json` holds ONE schema in its historical form
    `{"result": {...}}`, while `debug_devices.json` may list any number of
    devices. Giving that one schema to every listed device gives each of them
    the same category and DP list, so the creation block then builds the
    units of *that* device type for all of them. This is how a `dc` spotlight
    ended up with the aromatherapy units `(Light)`, `(Lightmode)`,
    `(Mist grade)`, `(Scene)` and `(RGB)` (issue #236) and how a `tdq`
    breaker ended up with the heater units `(Display)`, `(Louver)` and
    `(Level)` (issue #232).

    A single-schema fixture therefore belongs to exactly one device: the
    device whose category matches the schema, or the only device when the
    list holds a single entry. Devices it cannot describe are dropped from
    the testdata run instead of being created with a foreign template.

    A fixture that really needs several devices can be a map as well:
    `{"<dev_id>": {"result": {...}}}` or `{"<dev_id>": {"functions": [...],
    "status": [...]}}`. Every listed device then gets its own schema.
    """
    schemas = {}
    if not isinstance(raw, dict):
        return schemas

    if 'result' in raw:
        single = raw.get('result') or {}
        category = str(single.get('category') or '')
        target = None
        if len(devs) == 1:
            target = devs[0]
        else:
            for dev in devs:
                if category and str(dev.get('category') or '') == category:
                    target = dev
                    break
        if target is None and devs and not category:
            # Older fixtures have no category: keep them working with the
            # first (and normally only) listed device.
            target = devs[0]
        if target is None:
            if devs:
                Error(event='testdata', message=(
                    f"debug_functions.json holds a schema for category "
                    f"'{category}', but no device in debug_devices.json has "
                    f"that category: nothing to test. Fix the fixture so the "
                    f"device and its schema belong together."))
            return schemas
        schemas[target.get('id')] = single
        skipped = [dev for dev in devs if dev is not target]
        if skipped:
            Error(event='testdata', message=(
                f"debug_functions.json holds one schema (category "
                f"'{category or 'unknown'}'), so only "
                f"'{target.get('name')}' ({target.get('id')}) is used as "
                f"testdata; skipping {len(skipped)} other device(s) from "
                f"debug_devices.json. One fixture cannot describe them: "
                f"use a map of device ID -> schema to test more devices."))
        return schemas

    for dev_id, schema in raw.items():
        if isinstance(schema, dict) and 'result' in schema:
            schema = schema.get('result') or {}
        if isinstance(schema, dict) and (schema.get('functions') or schema.get('status')):
            schemas[dev_id] = schema
    return schemas

def _mark_units_inactive(dev_id, dev_name, event, reason):
    """Set Used=0 on every unit of a device and persist it to the database.

    The device is left in place (never deleted) so the user decides whether
    to remove it manually; its IDX, history and scripts keep working."""
    try:
        if dev_id not in Devices:
            return
        device = Devices[dev_id]
        marked = []
        for unit_no in list(device.Units):
            unit = device.Units[unit_no]
            if getattr(unit, 'Used', 1) == 0:
                continue
            unit.Used = 0
            # The Used flag (and Name, SignalLevel, BatteryLevel, Image,
            # Type, SubType, SwitchType, Description, colour) is only
            # persisted when UpdateProperties=True is passed to Update();
            # setting the attribute alone does not reach the database.
            unit.Update(Log=False, UpdateProperties=True)
            marked.append(str(unit_no))
        if marked:
            Log(device=dev_id, name=dev_name, event=event,
                message=f"{reason} (units: {', '.join(marked)})")
        else:
            Debug(device=dev_id, name=dev_name, event=event,
                  message=f"{reason}: already inactive in Domoticz, nothing to do")
    except Exception as e:
        Error(device=dev_id, name=dev_name, event=event,
              message=f"could not mark device inactive: {e}")

def _mark_orphaned_device_inactive(dev_id, dev_name):
    """A device exists in Domoticz for this hardware instance but Tuya no
    longer reports it (removed from the app, re-paired with a new ID, or
    factory reset). Mark every unit of the device as Unused so Domoticz
    stops showing it as active, and stop trying to update it from any
    source. The device is left in place (not deleted) so the user can
    decide whether to remove it manually."""
    _mark_units_inactive(dev_id, dev_name, "device removed",
                         "no longer reported by Tuya, marked inactive in Domoticz")

def _mark_ignored_device_inactive(dev_id, dev_name):
    """A device still exists in Domoticz but its ID is in the user's ignore
    list. Mark every unit as Unused (not deleted) so it stops being shown as
    an active sensor, with a dedicated log line so the user recognises their
    own ignore entry instead of an orphan report."""
    _mark_units_inactive(dev_id, dev_name, "device ignored",
                         "device ID is in the ignore list, marked inactive in Domoticz")


def UpdateDevice():
    templates = [
        {'name_suffix': ' (dehumidify)', 'unit': 2, 'dtype': 244, 'subtype': 62, 'switchtype': 18, 'image': 11},
        {'name_suffix': ' (dehumidify)', 'unit': 2, 'dtype': 242, 'subtype': 1, 'image': 11},
    ]

    def _matches_template(dev, tpl):
        try:
            if 'name_suffix' in tpl and not dev.Name.endswith(tpl['name_suffix']):
                return False
            if 'unit' in tpl and int(dev.Unit) != int(tpl['unit']):
                return False
            if 'dtype' in tpl and int(dev.Type) != int(tpl['dtype']):
                return False
            if 'subtype' in tpl and int(dev.SubType) != int(tpl['subtype']):
                return False
            if 'switchtype' in tpl and int(dev.SwitchType) != int(tpl['switchtype']):
                return False
            if 'image' in tpl and int(dev.Image) != int(tpl['image']):
                return False
            return True
        except Exception:
            return False
    for idx, dev in list(DomoticzEx.Devices.items()):
        for tpl in templates:
            if _matches_template(dev, tpl):
                Log(event='device', message=f"Removing device matching template: idx={idx} Name='{dev.Name}'")
                try:
                    DomoticzEx.Device(Unit=dev.Unit, DeviceID=dev.DeviceID).Delete()
                except Exception:
                    try:
                        DomoticzEx.Device(idx).Delete()
                    except Exception as e:
                        Error(event='device', message=f"Failed to remove device idx {idx}: {e}")
                break
    return

def is_battery_device(StatusProperties):
    """Check if device has battery-related properties with type safety."""
    if isinstance(StatusProperties, str):
        return any(code in StatusProperties.lower() for code in BATTERY_CODES)
    elif isinstance(StatusProperties, (dict, list)):
        return any(searchCode(code, StatusProperties) for code in BATTERY_CODES)
    return False

# Configuration Helpers
def getConfigItem(Key=None, Values=None):
    Value = {}
    try:
        Config = DomoticzEx.Configuration()
        if (Key != None):
            # Debug(event='config', message=Config[Key][Values])
            Value = Config[Key][Values]  # only return requested key if there was one
        else:
            Value = Config      # return the whole configuration if no key
    except KeyError:
        Value = {}
    except Exception as inst:
        Error(event='config', message=f"DomoticzEx.Configuration read failed: {inst}")
    return Value

def setConfigItem(Key=None, Value=None):
    Config = {}
    try:
        Config = DomoticzEx.Configuration()
        if (Key != None):
            Config[Key] = Value
        else:
            Config = Value  # set whole configuration if no key specified
        Config = DomoticzEx.Configuration(Config)
    except Exception as inst:
        Error(event='config', message=f"DomoticzEx.Configuration operation failed: {inst}")
    return Config

# Refresh button (Mode5): a push button on each listed device that reads just that device from the
# cloud on demand, e.g. from a dzVents script when the router sees the device talk to the cloud
REFRESH_UNIT = 200
# Sync names button: one per plugin, on the first device listed in Mode5. Pressing it renames the units
# of every device whose name was changed in the Tuya / Smart Life app
SYNC_NAMES_UNIT = 201
# The button does not describe the device it sits on, so its name does not follow the device name
SYNC_NAMES_NAME = 'Tuya: copy device names from app'

def CreateRefreshUnits():
    wanted = [dev_id.strip() for dev_id in (Parameters.get('Mode5') or '').split(',') if dev_id.strip()]
    if not wanted or 'devs' not in globals():
        return
    sync_holder = wanted[0]
    for dev in devs:
        if dev['id'] in wanted and dev['id'] in Devices and createDevice(dev['id'], REFRESH_UNIT):
            DomoticzEx.Unit(Name=dev['name'] + ' (Refresh)', DeviceID=dev['id'], Unit=REFRESH_UNIT, Type=244, Subtype=73, Switchtype=9, Used=1).Create()
        if dev['id'] == sync_holder and dev['id'] in Devices:
            if createDevice(dev['id'], SYNC_NAMES_UNIT):
                DomoticzEx.Unit(Name=SYNC_NAMES_NAME, DeviceID=dev['id'], Unit=SYNC_NAMES_UNIT, Type=244, Subtype=73, Switchtype=9, Used=1).Create()
            else:
                # Earlier versions named it '<device name> (Sync names)'
                unit = Devices[dev['id']].Units[SYNC_NAMES_UNIT]
                if str(unit.Name) != SYNC_NAMES_NAME:
                    unit.Name = SYNC_NAMES_NAME
                    unit.Update(Log=False, UpdateProperties=True)

_UNIT_SUFFIX = re.compile(r' \(([^()]*)\)$')

def _split_unit_name(name):
    """'AC salon (Grid W)' -> ('AC salon', ' (Grid W)'); a name without a suffix -> (name, '')."""
    m = _UNIT_SUFFIX.search(name)
    return (name[:m.start()], m.group(0)) if m else (name, '')

def SyncNames():
    """Copy device names changed in the Tuya app to the Domoticz units.

    The plugin names every unit '<device name> (<function>)'. The old device name is the base that
    most units of the device share. Only units that still carry that base are renamed; a unit
    whose name was edited by hand in Domoticz keeps it. Does one getdevices() call and changes
    nothing else.
    """
    if globals().get('TuyaError') is not None:
        Error(event='sync-names', message=TuyaError['Payload'])
        return
    if globals().get('tuya') is None or 'devs' not in globals():
        Error(event='sync-names', message='Sync names: Tuya Cloud is not initialised yet')
        return
    try:
        cloud = tuya.getdevices()
    except Exception as e:
        Error(event='sync-names', message=f"Sync names: getdevices() raised an exception ({e})")
        return
    if not isinstance(cloud, list) or not cloud:
        # On failure tinytuya returns an error dict instead of raising
        Error(event='sync-names', message=f"Sync names: Tuya cloud returned no device list ({cloud})")
        return
    # Same lock as the heartbeat poll, Pulsar and RefreshDevice
    if not _handle_lock.acquire(timeout=10):
        Error(event='sync-names', message='Sync names: poll busy, names not synchronised')
        return
    renamed = skipped = 0
    try:
        for cdev in cloud:
            dev_id, new_name = cdev.get('id'), cdev.get('name')
            if not dev_id or not new_name or dev_id not in Devices:
                continue
            units = Devices[dev_id].Units
            bases = {}
            for unit_no, unit in units.items():
                if unit_no == SYNC_NAMES_UNIT:
                    continue  # the button has its own fixed name
                base = _split_unit_name(str(unit.Name))[0]
                bases[base] = bases.get(base, 0) + 1
            old_base = max(bases, key=bases.get)
            for dev in devs:
                if dev['id'] == dev_id:
                    dev['name'] = new_name  # units created later get the new name too
            if old_base == new_name:
                continue
            for unit_no, unit in units.items():
                if unit_no == SYNC_NAMES_UNIT:
                    continue
                base, suffix = _split_unit_name(str(unit.Name))
                if base == new_name:
                    continue  # already has the new name, e.g. a button created after the rename
                if base != old_base:
                    skipped += 1
                    Log(device=dev_id, unit=unit_no, event='sync-names', message=f"kept '{unit.Name}': name was changed by hand")
                    continue
                old_unit_name = str(unit.Name)
                unit.Name = new_name + suffix
                unit.Update(Log=False, UpdateProperties=True)
                renamed += 1
                Log(device=dev_id, unit=unit_no, event='sync-names', message=f"renamed '{old_unit_name}' -> '{unit.Name}'")
    finally:
        _handle_lock.release()
    Log(event='sync-names', message=f"Sync names done: {renamed} unit(s) renamed, {skipped} kept")

def RefreshDevice(DeviceID):
    if DeviceID in orphaned_devices:
        Debug(event="refresh", message=f"Skipping refresh for orphaned device {DeviceID}")
        return
    if str(DeviceID).lower() in ignored_devices:
        Debug(event="refresh", message=f"Skipping refresh for ignored device {DeviceID}")
        return
    # The normal update path for one device only: 2 API calls instead of 2 per device, and the
    # regular polling clock (last_update) stays where it was
    global last_update
    if globals().get('TuyaError') is not None:
        Error(event='refresh', message=TuyaError['Payload'])
        return
    if globals().get('tuya') is None or 'devs' not in globals():
        Error(event='refresh', message='Refresh: Tuya Cloud is not initialised yet')
        return
    if not any(dev['id'] == DeviceID for dev in devs):
        Error(event='refresh', message='Refresh: device ' + str(DeviceID) + ' is not in the Tuya device list')
        return
    # Same lock as the heartbeat poll and Pulsar: a poll running in its own thread would otherwise
    # move last_update while this runs, and the restore below would undo that
    if not _handle_lock.acquire(timeout=10):
        Error(event='refresh', message='Refresh: poll busy, device ' + str(DeviceID) + ' not refreshed')
        return
    polled = last_update
    try:
        # target_dev_id limits the device loop to this device; devs must stay the full list, because the
        # orphan scan at the end of onHandleThread marks every Domoticz device missing from devs as Used=0
        onHandleThread(False, False, target_dev_id=DeviceID, force_cloud=True)
    finally:
        last_update = polled
        _handle_lock.release()

def version(ver):
    return tuple(map(int, (ver.split('.'))))

"""
Local-network protocol client for talking to Home Safety child devices.
No cloud, no account, no internet dependency: this opens a plain TCP
socket directly to the child phone's IP address on the home WiFi.
"""
import json
import socket

CHILD_PORT = 8743
TIMEOUT_SECONDS = 5


class ChildConnectionError(Exception):
    pass


def _send(ip: str, payload: dict) -> dict:
    try:
        with socket.create_connection((ip, CHILD_PORT), timeout=TIMEOUT_SECONDS) as sock:
            sock.sendall((json.dumps(payload) + "\n").encode("utf-8"))
            sock.settimeout(TIMEOUT_SECONDS)
            response_line = sock.makefile().readline()
            if not response_line:
                raise ChildConnectionError("No response from child device")
            return json.loads(response_line)
    except (socket.timeout, ConnectionRefusedError, OSError) as e:
        raise ChildConnectionError(f"Could not reach child device at {ip}: {e}")


def pair(ip: str, pairing_key: str, parent_id: str) -> dict:
    return _send(ip, {
        "command": "PAIR",
        "pairing_key": pairing_key,
        "parent_id": parent_id,
    })


def get_status(ip: str, pairing_key: str) -> dict:
    return _send(ip, {
        "command": "GET_STATUS",
        "pairing_key": pairing_key,
    })


def push_config(ip: str, pairing_key: str, app_rules: dict, time_limits: dict,
                 allowed_domains: list, parent_password: str = "",
                 browsing_filter_enabled: bool = True) -> dict:
    payload = {
        "command": "SET_CONFIG",
        "pairing_key": pairing_key,
        "app_rules": app_rules,
        "time_limits": time_limits,
        "allowed_domains": allowed_domains,
        "browsing_filter_enabled": browsing_filter_enabled,
    }
    if parent_password:
        payload["parent_password"] = parent_password
    return _send(ip, payload)


def set_protection(ip: str, pairing_key: str, uninstall_protection: bool = True,
                   hide_icon: bool = False) -> dict:
    """Parent-authorized protection controls; requires Android Device Owner provisioning."""
    return _send(ip, {
        "command": "SET_PROTECTION",
        "pairing_key": pairing_key,
        "uninstall_protection": uninstall_protection,
        "hide_icon": hide_icon,
    })


def get_apps(ip: str, pairing_key: str) -> dict:
    return _send(ip, {"command": "GET_APPS", "pairing_key": pairing_key})

def reset_pairing(ip: str, pairing_key: str, parent_id: str) -> dict:
    return _send(ip, {"command": "RESET_PAIRING", "pairing_key": pairing_key, "parent_id": parent_id})

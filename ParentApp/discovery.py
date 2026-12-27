"""
Finds Home Safety child phones on the home WiFi via mDNS (zeroconf),
matching the _homesafety._tcp service each child app advertises.
Requires: pip install zeroconf
"""
import socket
import time
from zeroconf import ServiceBrowser, Zeroconf

SERVICE_TYPE = "_homesafety._tcp.local."


class ChildDeviceListener:
    def __init__(self):
        self.found = {}  # name -> {"ip": ..., "port": ...}

    def add_service(self, zeroconf, service_type, name):
        info = zeroconf.get_service_info(service_type, name)
        if info and info.addresses:
            ip = socket.inet_ntoa(info.addresses[0])
            self.found[name] = {"ip": ip, "port": info.port}

    def remove_service(self, zeroconf, service_type, name):
        self.found.pop(name, None)

    def update_service(self, zeroconf, service_type, name):
        self.add_service(zeroconf, service_type, name)


def discover_child_devices(scan_seconds: float = 4.0) -> dict:
    zeroconf = Zeroconf()
    listener = ChildDeviceListener()
    ServiceBrowser(zeroconf, SERVICE_TYPE, listener)
    time.sleep(scan_seconds)
    zeroconf.close()
    return listener.found

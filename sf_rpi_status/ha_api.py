import time

_IPS_CACHE = {}
_IPS_CACHE_TS = 0.0
_IPS_CACHE_TTL = 300  # Poll Supervisor once every 5 minutes instead of every second

import os

base_url="http://supervisor/"
token = None
headers = None

def is_homeassistant_addon():
    return 'SUPERVISOR_TOKEN' in os.environ

def init():
    global headers, token
    if token is not None and headers is not None:
        return
    if is_homeassistant_addon():
        token = os.environ['SUPERVISOR_TOKEN']
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }

def get(endpoint):
    init()
    import requests
    url = f"{base_url}{endpoint}"
    r = requests.get(url, headers=headers)
    return r.json()

def set(endpoint, data=None):
    init()
    import requests
    url = f"{base_url}{endpoint}"
    r = requests.post(url, headers=headers, json=data)
    print(r)

def get_ips():
    global _IPS_CACHE, _IPS_CACHE_TS
    now = time.monotonic()
    if _IPS_CACHE and (now - _IPS_CACHE_TS) < _IPS_CACHE_TTL:
        return _IPS_CACHE

    try:
        # Keep your existing Supervisor /network/info request here
        data = request_supervisor("/network/info")
        interfaces = data.get("data", {}).get("interfaces", [])
        ips = {}
        for iface in interfaces:
            name = iface.get("interface")
            ipv4 = iface.get("ipv4", {}).get("address", [])
            if name and ipv4:
                ips[name] = ipv4[0].split("/")[0]
        if ips:
            _IPS_CACHE = ips
            _IPS_CACHE_TS = now
            return ips
    except Exception:
        pass

    # Back off even on error so Supervisor isn't hammered
    _IPS_CACHE_TS = now - (_IPS_CACHE_TTL - 30)
    return _IPS_CACHE

def get_network_connection_type():
    connection_type_map = {
        "ethernet": "Wired",
        "wireless": "Wireless",
    }
    connection_type = []
    data = get("network/info")
    interfaces = data["data"]["interfaces"]
    for interface in interfaces:
        if interface['connected']:
            connection_type.append(connection_type_map[interface['type']])
    return connection_type

def shutdown():
    '''shutdown homeassistant host'''
    set("host/shutdown")

def reboot():
    '''reboot homeassistant host'''
    set("host/reboot")

def restart_addon(addon_name=None):
    '''
    restart homeassistant addon
    
    Args:
        addon_name (str, optional): addon name. Defaults to None.
    '''
    if addon_name is None:
        addon_name = os.environ['HOSTNAME'].replace('-', '_')
    set(f"addons/{addon_name}/restart")

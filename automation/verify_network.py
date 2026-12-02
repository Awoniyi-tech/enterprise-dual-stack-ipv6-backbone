import telnetlib
import time
import requests
import sys

GNS3_URL = "http://127.0.0.1:3088/v2"
PROJECT_NAME = "HCIP_Adv_IPv6_Lab3"

def get_nodes():
    r = requests.get(f"{GNS3_URL}/projects")
    r.raise_for_status()
    project_id = None
    for p in r.json():
        if p['name'] == PROJECT_NAME:
            project_id = p['project_id']
            break
    if not project_id:
        print(f"Error: Project '{PROJECT_NAME}' not found.")
        sys.exit(1)
        
    r = requests.get(f"{GNS3_URL}/projects/{project_id}/nodes")
    r.raise_for_status()
    return {n['name']: (n.get('console_host', '127.0.0.1'), n.get('console')) for n in r.json() if n.get('console')}

def run_commands_on_node(name, host, port, cmd_list):
    print(f"\n=======================================================")
    print(f"               NODE: {name} ({host}:{port})")
    print(f"=======================================================")
    try:
        tn = telnetlib.Telnet(host, port, timeout=10)
        tn.write(b"\r\n")
        time.sleep(0.5)
        tn.write(b"terminal length 0\r\n")
        time.sleep(0.5)
        
        for cmd in cmd_list:
            print(f"\n>>> Running: {cmd}")
            tn.write(cmd.encode('ascii') + b"\r\n")
            time.sleep(1.2)
            output = tn.read_very_eager().decode('ascii', errors='ignore')
            print(output.strip())
            
        tn.close()
    except Exception as e:
        print(f"[-] Error communicating with {name}: {e}")

def main():
    print(f"=== Starting Comprehensive Live Verification for {PROJECT_NAME} ===")
    node_map = get_nodes()

    # 1. Verify Access OSPF and OSPFv3 on R1
    print("\n--- 1. Checking Access Layer OSPFv2 & OSPFv3 (R1) ---")
    if "R1" in node_map:
        host, port = node_map["R1"]
        run_commands_on_node("R1", host, port, [
            "show ip ospf neighbor",
            "show ipv6 ospf neighbor",
            "show ip route ospf",
            "show ipv6 route ospf"
        ])

    # 2. Verify IS-IS Multi-Topology and Redistribution on R2
    print("\n--- 2. Checking IS-IS Multi-Topology and Route Leaking (R2) ---")
    if "R2" in node_map:
        host, port = node_map["R2"]
        run_commands_on_node("R2", host, port, [
            "show isis neighbors",
            "show isis topology",
            "show isis topology ipv6",
            "show ip route isis",
            "show ipv6 route isis"
        ])

    # 3. Verify Route Reflector MP-BGP on R3
    print("\n--- 3. Checking MP-BGP Dual-Stack Route Reflector (R3) ---")
    if "R3" in node_map:
        host, port = node_map["R3"]
        run_commands_on_node("R3", host, port, [
            "show isis neighbors",
            "show ip bgp summary",
            "show bgp ipv6 unicast summary"
        ])

    # 4. Verify Branch 1 (S1) Dual-Stack Routing & Pings
    print("\n--- 4. Checking Branch 1 (S1) BGP Tables & End-to-End Pings ---")
    if "S1" in node_map:
        host, port = node_map["S1"]
        run_commands_on_node("S1", host, port, [
            "show ip bgp summary",
            "show bgp ipv6 unicast summary",
            "show ip bgp",
            "show bgp ipv6 unicast",
            "ping 10.0.2.1 source 10.0.1.1",
            "ping 2001:DB8::2 source 2001:DB8::1"
        ])

    # 5. Verify Branch 2 (S2) Dual-Stack Routing & Pings
    print("\n--- 5. Checking Branch 2 (S2) BGP Tables & End-to-End Pings ---")
    if "S2" in node_map:
        host, port = node_map["S2"]
        run_commands_on_node("S2", host, port, [
            "show ip bgp summary",
            "show bgp ipv6 unicast summary",
            "show ip bgp",
            "show bgp ipv6 unicast",
            "ping 10.0.1.1 source 10.0.2.1",
            "ping 2001:DB8::1 source 2001:DB8::2"
        ])

    print("\n=======================================================")
    print("      LIVE VERIFICATION EXECUTION COMPLETE")
    print("=======================================================")

if __name__ == "__main__":
    main()

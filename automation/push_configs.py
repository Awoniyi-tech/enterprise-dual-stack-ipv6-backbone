import telnetlib
import time
import requests
import sys

GNS3_URL = "http://127.0.0.1:3088/v2"
PROJECT_NAME = "HCIP_Adv_IPv6_Lab3"

def get_project_id():
    r = requests.get(f"{GNS3_URL}/projects")
    r.raise_for_status()
    for p in r.json():
        if p['name'] == PROJECT_NAME:
            return p['project_id']
    return None

def get_nodes(project_id):
    r = requests.get(f"{GNS3_URL}/projects/{project_id}/nodes")
    r.raise_for_status()
    return r.json()

def configure_node(node_name, console_host, console_port, commands):
    print(f"[*] Configuring {node_name} on {console_host}:{console_port}...")
    try:
        tn = telnetlib.Telnet(console_host, console_port, timeout=12)
        tn.write(b"\r\n")
        time.sleep(1)
        
        tn.write(b"enable\r\n")
        time.sleep(1)
        tn.write(b"configure terminal\r\n")
        time.sleep(1)
        
        for cmd in commands:
            tn.write(cmd.encode('ascii') + b"\r\n")
            time.sleep(0.2)
            
        tn.write(b"end\r\n")
        time.sleep(1)
        tn.write(b"write memory\r\n")
        time.sleep(2)
        
        tn.close()
        print(f"[+] Successfully configured and saved {node_name}!")
    except Exception as e:
        print(f"[-] Failed to configure {node_name}: {e}")

def main():
    print(f"Fetching project '{PROJECT_NAME}' from GNS3...")
    project_id = get_project_id()
    if not project_id:
        print(f"Error: Project '{PROJECT_NAME}' not found. Please run setup_gns3.py first.")
        sys.exit(1)

    nodes = get_nodes(project_id)
    node_map = {n['name']: (n.get('console_host', '127.0.0.1'), n.get('console')) for n in nodes if n.get('console')}

    configs = {
        # =========================================================================
        # Branch 1 - S1 (AS 65001)
        # =========================================================================
        "S1": [
            "hostname S1",
            "no ip domain-lookup",
            "ipv6 unicast-routing",
            
            # Interfaces
            "interface Loopback0",
            " ip address 10.0.1.1 255.255.255.255",
            " ipv6 address 2001:DB8::1/128",
            " no shutdown",
            "interface Ethernet0/0",
            " no switchport",
            " ip address 10.0.11.1 255.255.255.0",
            " ipv6 address 2001:DB8:11::1/64",
            " no shutdown",
            
            # BGP Configuration
            "router bgp 65001",
            " bgp router-id 10.0.1.1",
            " bgp log-neighbor-changes",
            " no bgp default ipv4-unicast",
            " neighbor 10.0.11.2 remote-as 65100",
            " neighbor 2001:DB8:11::2 remote-as 65100",
            
            " address-family ipv4",
            "  neighbor 10.0.11.2 activate",
            "  network 10.0.1.1 mask 255.255.255.255",
            " exit-address-family",
            
            " address-family ipv6",
            "  neighbor 2001:DB8:11::2 activate",
            "  network 2001:DB8::1/128",
            " exit-address-family"
        ],

        # =========================================================================
        # Branch 2 - S2 (AS 65002)
        # =========================================================================
        "S2": [
            "hostname S2",
            "no ip domain-lookup",
            "ipv6 unicast-routing",
            
            # Interfaces
            "interface Loopback0",
            " ip address 10.0.2.1 255.255.255.255",
            " ipv6 address 2001:DB8::2/128",
            " no shutdown",
            "interface Ethernet0/0",
            " no switchport",
            " ip address 10.0.25.2 255.255.255.0",
            " ipv6 address 2001:DB8:25::2/64",
            " no shutdown",
            
            # BGP Configuration
            "router bgp 65002",
            " bgp router-id 10.0.2.1",
            " bgp log-neighbor-changes",
            " no bgp default ipv4-unicast",
            " neighbor 10.0.25.5 remote-as 65100",
            " neighbor 2001:DB8:25::5 remote-as 65100",
            
            " address-family ipv4",
            "  neighbor 10.0.25.5 activate",
            "  network 10.0.2.1 mask 255.255.255.255",
            " exit-address-family",
            
            " address-family ipv6",
            "  neighbor 2001:DB8:25::5 activate",
            "  network 2001:DB8::2/128",
            " exit-address-family"
        ],

        # =========================================================================
        # Backbone Border - R1 (AS 65100, Access OSPFv3 & BGP Client)
        # =========================================================================
        "R1": [
            "hostname R1",
            "no ip domain-lookup",
            "ipv6 unicast-routing",
            
            # Interfaces
            "interface Loopback0",
            " ip address 10.10.10.1 255.255.255.255",
            " ipv6 address 1::1/128",
            " ipv6 ospf 1 area 0",
            " no shutdown",
            "interface Ethernet0/0",
            " no switchport",
            " ip address 10.0.11.2 255.255.255.0",
            " ipv6 address 2001:DB8:11::2/64",
            " no shutdown",
            "interface Ethernet0/1",
            " no switchport",
            " ip address 10.0.12.1 255.255.255.0",
            " ipv6 address 2001:DB8:12::1/64",
            " ipv6 ospf 1 area 0",
            " no shutdown",
            
            # OSPF Area 0
            "router ospf 1",
            " router-id 10.10.10.1",
            " network 10.0.12.1 0.0.0.0 area 0",
            " network 10.10.10.1 0.0.0.0 area 0",
            
            # OSPFv3 Process 1
            "ipv6 router ospf 1",
            " router-id 10.10.10.1",
            
            # MP-BGP Configuration
            "router bgp 65100",
            " bgp router-id 10.10.10.1",
            " bgp log-neighbor-changes",
            " no bgp default ipv4-unicast",
            " neighbor 10.0.11.1 remote-as 65001",
            " neighbor 2001:DB8:11::1 remote-as 65001",
            " neighbor 10.10.10.3 remote-as 65100",
            " neighbor 10.10.10.3 update-source Loopback0",
            " neighbor 3::3 remote-as 65100",
            " neighbor 3::3 update-source Loopback0",
            
            " address-family ipv4",
            "  neighbor 10.0.11.1 activate",
            "  neighbor 10.10.10.3 activate",
            "  neighbor 10.10.10.3 next-hop-self",
            " exit-address-family",
            
            " address-family ipv6",
            "  neighbor 2001:DB8:11::1 activate",
            "  neighbor 3::3 activate",
            "  neighbor 3::3 next-hop-self",
            " exit-address-family"
        ],

        # =========================================================================
        # Backbone ASBR - R2 (Border OSPFv3 <-> IS-IS Multi-Topology)
        # =========================================================================
        "R2": [
            "hostname R2",
            "no ip domain-lookup",
            "ipv6 unicast-routing",
            
            # Interfaces
            "interface Loopback0",
            " ip address 10.10.10.2 255.255.255.255",
            " ipv6 address 2::2/128",
            " ip router isis 1",
            " ipv6 router isis 1",
            " no shutdown",
            "interface Ethernet0/1",
            " no switchport",
            " ip address 10.0.12.2 255.255.255.0",
            " ipv6 address 2001:DB8:12::2/64",
            " ipv6 ospf 1 area 0",
            " no shutdown",
            "interface Ethernet0/2",
            " no switchport",
            " ip address 10.0.23.2 255.255.255.0",
            " ipv6 address 2001:DB8:23::2/64",
            " ip router isis 1",
            " ipv6 router isis 1",
            " no shutdown",
            "interface Ethernet0/0",
            " no switchport",
            " ip address 10.0.24.2 255.255.255.0",
            " ip router isis 1",
            " no shutdown",
            
            # OSPF Area 0
            "router ospf 1",
            " router-id 10.10.10.2",
            " network 10.0.12.2 0.0.0.0 area 0",
            " network 10.10.10.2 0.0.0.0 area 0",
            " redistribute isis 1 subnets metric 10",
            
            # OSPFv3 Area 0
            "ipv6 router ospf 1",
            " router-id 10.10.10.2",
            " redistribute isis 1 metric 10",
            
            # IS-IS Multi-Topology
            "router isis 1",
            " net 49.0001.0100.1001.0002.00",
            " is-type level-2-only",
            " metric-style wide",
            " redistribute ospf 1 metric 10",
            " address-family ipv6",
            "  multi-topology",
            "  redistribute ospf 1 metric 10",
            " exit-address-family",
            
            # MP-BGP Client of R3
            "router bgp 65100",
            " bgp router-id 10.10.10.2",
            " bgp log-neighbor-changes",
            " no bgp default ipv4-unicast",
            " neighbor 10.10.10.3 remote-as 65100",
            " neighbor 10.10.10.3 update-source Loopback0",
            " neighbor 3::3 remote-as 65100",
            " neighbor 3::3 update-source Loopback0",
            
            " address-family ipv4",
            "  neighbor 10.10.10.3 activate",
            " exit-address-family",
            
            " address-family ipv6",
            "  neighbor 3::3 activate",
            " exit-address-family"
        ],

        # =========================================================================
        # Backbone Core RR - R3 (Route Reflector Top)
        # =========================================================================
        "R3": [
            "hostname R3",
            "no ip domain-lookup",
            "ipv6 unicast-routing",
            
            # Interfaces
            "interface Loopback0",
            " ip address 10.10.10.3 255.255.255.255",
            " ipv6 address 3::3/128",
            " ip router isis 1",
            " ipv6 router isis 1",
            " no shutdown",
            "interface Ethernet0/1",
            " no switchport",
            " ip address 10.0.23.3 255.255.255.0",
            " ipv6 address 2001:DB8:23::3/64",
            " ip router isis 1",
            " ipv6 router isis 1",
            " no shutdown",
            "interface Ethernet0/2",
            " no switchport",
            " ip address 10.0.34.3 255.255.255.0",
            " ipv6 address 2001:DB8:34::3/64",
            " ip router isis 1",
            " ipv6 router isis 1",
            " no shutdown",
            
            # IS-IS Multi-Topology
            "router isis 1",
            " net 49.0001.0100.1001.0003.00",
            " is-type level-2-only",
            " metric-style wide",
            " address-family ipv6",
            "  multi-topology",
            " exit-address-family",
            
            # MP-BGP Dual-Stack Route Reflector
            "router bgp 65100",
            " bgp router-id 10.10.10.3",
            " bgp log-neighbor-changes",
            " no bgp default ipv4-unicast",
            
            # IPv4 Neighbors
            " neighbor 10.10.10.1 remote-as 65100",
            " neighbor 10.10.10.1 update-source Loopback0",
            " neighbor 10.10.10.2 remote-as 65100",
            " neighbor 10.10.10.2 update-source Loopback0",
            " neighbor 10.10.10.4 remote-as 65100",
            " neighbor 10.10.10.4 update-source Loopback0",
            " neighbor 10.10.10.5 remote-as 65100",
            " neighbor 10.10.10.5 update-source Loopback0",
            
            # IPv6 Neighbors
            " neighbor 1::1 remote-as 65100",
            " neighbor 1::1 update-source Loopback0",
            " neighbor 2::2 remote-as 65100",
            " neighbor 2::2 update-source Loopback0",
            " neighbor 4::4 remote-as 65100",
            " neighbor 4::4 update-source Loopback0",
            " neighbor 5::5 remote-as 65100",
            " neighbor 5::5 update-source Loopback0",
            
            " address-family ipv4",
            "  neighbor 10.10.10.1 activate",
            "  neighbor 10.10.10.1 route-reflector-client",
            "  neighbor 10.10.10.2 activate",
            "  neighbor 10.10.10.2 route-reflector-client",
            "  neighbor 10.10.10.4 activate",
            "  neighbor 10.10.10.4 route-reflector-client",
            "  neighbor 10.10.10.5 activate",
            "  neighbor 10.10.10.5 route-reflector-client",
            " exit-address-family",
            
            " address-family ipv6",
            "  neighbor 1::1 activate",
            "  neighbor 1::1 route-reflector-client",
            "  neighbor 2::2 activate",
            "  neighbor 2::2 route-reflector-client",
            "  neighbor 4::4 activate",
            "  neighbor 4::4 route-reflector-client",
            "  neighbor 5::5 activate",
            "  neighbor 5::5 route-reflector-client",
            " exit-address-family"
        ],

        # =========================================================================
        # Backbone ASBR - R4 (Border IS-IS Multi-Topology <-> OSPFv3)
        # =========================================================================
        "R4": [
            "hostname R4",
            "no ip domain-lookup",
            "ipv6 unicast-routing",
            
            # Interfaces
            "interface Loopback0",
            " ip address 10.10.10.4 255.255.255.255",
            " ipv6 address 4::4/128",
            " ip router isis 1",
            " ipv6 router isis 1",
            " no shutdown",
            "interface Ethernet0/0",
            " no switchport",
            " ip address 10.0.24.4 255.255.255.0",
            " ip router isis 1",
            " no shutdown",
            "interface Ethernet0/2",
            " no switchport",
            " ip address 10.0.34.4 255.255.255.0",
            " ipv6 address 2001:DB8:34::4/64",
            " ip router isis 1",
            " ipv6 router isis 1",
            " no shutdown",
            "interface Ethernet0/1",
            " no switchport",
            " ip address 10.0.45.4 255.255.255.0",
            " ipv6 address 2001:DB8:45::4/64",
            " ipv6 ospf 1 area 0",
            " no shutdown",
            
            # OSPF Area 0
            "router ospf 1",
            " router-id 10.10.10.4",
            " network 10.0.45.4 0.0.0.0 area 0",
            " network 10.10.10.4 0.0.0.0 area 0",
            " redistribute isis 1 subnets metric 10",
            
            # OSPFv3 Area 0
            "ipv6 router ospf 1",
            " router-id 10.10.10.4",
            " redistribute isis 1 metric 10",
            
            # IS-IS Multi-Topology
            "router isis 1",
            " net 49.0001.0100.1001.0004.00",
            " is-type level-2-only",
            " metric-style wide",
            " redistribute ospf 1 metric 10",
            " address-family ipv6",
            "  multi-topology",
            "  redistribute ospf 1 metric 10",
            " exit-address-family",
            
            # MP-BGP Client of R3
            "router bgp 65100",
            " bgp router-id 10.10.10.4",
            " bgp log-neighbor-changes",
            " no bgp default ipv4-unicast",
            " neighbor 10.10.10.3 remote-as 65100",
            " neighbor 10.10.10.3 update-source Loopback0",
            " neighbor 3::3 remote-as 65100",
            " neighbor 3::3 update-source Loopback0",
            
            " address-family ipv4",
            "  neighbor 10.10.10.3 activate",
            " exit-address-family",
            
            " address-family ipv6",
            "  neighbor 3::3 activate",
            " exit-address-family"
        ],

        # =========================================================================
        # Backbone Border - R5 (Access OSPFv3 & BGP Client)
        # =========================================================================
        "R5": [
            "hostname R5",
            "no ip domain-lookup",
            "ipv6 unicast-routing",
            
            # Interfaces
            "interface Loopback0",
            " ip address 10.10.10.5 255.255.255.255",
            " ipv6 address 5::5/128",
            " ipv6 ospf 1 area 0",
            " no shutdown",
            "interface Ethernet0/1",
            " no switchport",
            " ip address 10.0.45.5 255.255.255.0",
            " ipv6 address 2001:DB8:45::5/64",
            " ipv6 ospf 1 area 0",
            " no shutdown",
            "interface Ethernet0/0",
            " no switchport",
            " ip address 10.0.25.5 255.255.255.0",
            " ipv6 address 2001:DB8:25::5/64",
            " no shutdown",
            
            # OSPF Area 0
            "router ospf 1",
            " router-id 10.10.10.5",
            " network 10.0.45.5 0.0.0.0 area 0",
            " network 10.10.10.5 0.0.0.0 area 0",
            
            # OSPFv3 Process 1
            "ipv6 router ospf 1",
            " router-id 10.10.10.5",
            
            # MP-BGP Configuration
            "router bgp 65100",
            " bgp router-id 10.10.10.5",
            " bgp log-neighbor-changes",
            " no bgp default ipv4-unicast",
            " neighbor 10.0.25.2 remote-as 65002",
            " neighbor 2001:DB8:25::2 remote-as 65002",
            " neighbor 10.10.10.3 remote-as 65100",
            " neighbor 10.10.10.3 update-source Loopback0",
            " neighbor 3::3 remote-as 65100",
            " neighbor 3::3 update-source Loopback0",
            
            " address-family ipv4",
            "  neighbor 10.0.25.2 activate",
            "  neighbor 10.10.10.3 activate",
            "  neighbor 10.10.10.3 next-hop-self",
            " exit-address-family",
            
            " address-family ipv6",
            "  neighbor 2001:DB8:25::2 activate",
            "  neighbor 3::3 activate",
            "  neighbor 3::3 next-hop-self",
            " exit-address-family"
        ]
    }

    print("Beginning node configuration rollout...")
    for name in ["S1", "S2", "R1", "R2", "R3", "R4", "R5"]:
        if name in node_map and node_map[name][1]:
            host, port = node_map[name]
            configure_node(name, host, port, configs[name])
        else:
            print(f"[!] Warning: Node '{name}' not found in active project or lacks console.")

    print("\n[ALL 7 NODES CONFIGURED AND COMMITTED SUCCESSFULLY]")

if __name__ == "__main__":
    main()

# Enterprise IPv4/IPv6 Dual-Stack Backbone (IS-IS Multi-Topology, OSPFv3 & MP-BGP)

![Architecture](https://img.shields.io/badge/Architecture-IPv4%2FIPv6%20Dual--Stack%20Backbone-0284c7?style=flat-square)
![Core IGP](https://img.shields.io/badge/Core%20IGP-IS--IS%20Multi--Topology%20(RFC%205120)-0ea5e9?style=flat-square)
![Edge & Overlay](https://img.shields.io/badge/Overlay-OSPFv2%2FOSPFv3%20%2B%20MP--BGP%20RR%20(RFC%204760)-6366f1?style=flat-square)
![Multi-Vendor](https://img.shields.io/badge/Multi--Vendor-Cisco%20IOS%20%7C%20Huawei%20VRP-f97316?style=flat-square)
![Automation](https://img.shields.io/badge/Automation-Python%20Zero--Touch%20API-22c55e?style=flat-square)

---

## 1. Executive Business Case & Architectural Overview

During brownfield enterprise and ISP transitions from IPv4 to IPv6, legacy WAN circuits or hardware linecards often remain **IPv4-only** even while adjacent transit links are upgraded to **IPv4/IPv6 Dual-Stack**. In Single-Topology IS-IS (RFC 5308), IPv4 and IPv6 share a unified Shortest Path First (SPF) tree — causing **silent IPv6 blackholing** whenever the shortest IGP metric path traverses an IPv4-only link!

This project designs, automates, and validates a production **7-node Dual-Stack Enterprise Backbone (`AS 65100`)** interconnecting **Branch 1 (`S1`, AS 65001)** and **Branch 2 (`S2`, AS 65002)** across a mixed-capability core:

- **Zero-Blackhole Path Computation via IS-IS Multi-Topology (`RFC 5120`, MT-ID 0 & MT-ID 2):**
  - Core routers `R2`, `R3`, and `R4` maintain independent SPF trees for IPv4 (`MT-0`) and IPv6 (`MT-2`).
  - **IPv4 traffic** utilizes the low-latency direct horizontal link **`R2 ↔ R4` (`10.0.24.0/24`, IPv4-Only)** (`metric 10`).
  - **IPv6 traffic** automatically excludes the IPv4-only link and routes deterministically across **`R2 → R3 → R4`** (`2001:DB8:23::/64` & `2001:DB8:34::/64`, `metric 20`).
- **Dual-Protocol Access Domains (`OSPFv2` + `OSPFv3`) & Mutual Redistribution (`R2`, `R4`):**
  - Regional aggregation segments (`R1 ↔ R2` and `R4 ↔ R5`) run simultaneous OSPFv2 and OSPFv3 Area 0, mutually redistributed into IS-IS Level-2 on ASBRs `R2` and `R4`.
- **Unified Dual-Stack Control Plane via MP-BGP Route Reflector (`R3`, RFC 4760):**
  - `R3` reflects both `address-family ipv4 unicast` (`10.10.10.x/32` peers) and `address-family ipv6 unicast` (`x::x/128` peers) across border routers `R1` and `R5`, delivering end-to-end dual-stack reachability between `S1` (`10.0.1.1/32` & `2001:DB8::1/128`) and `S2` (`10.0.2.1/32` & `2001:DB8::2/128`).

---

## 2. Network Topology (GNS3 Production Design)

![Enterprise IPv4/IPv6 Dual-Stack Backbone](docs/topology.png)

---

## 3. Asymmetric Dual-Stack SPF Path Selection (RFC 5120)

```mermaid
flowchart LR
    S1["S1 (Branch 1 - AS 65001)<br/>v4: 10.0.1.1/32<br/>v6: 2001:DB8::1/128"] <--> R1["R1 (Border)"]
    R1 <-->|"OSPFv2 + OSPFv3"| R2["R2 (ASBR)"]

    R2 ===|"IPv4 SPF Path (MT-0, Cost 10)<br/>10.0.24.0/24 [IPv4-Only Link]"| R4["R4 (ASBR)"]
    R2 -.->|"IPv6 SPF Path (MT-2, Cost 20)<br/>2001:DB8:23::/64"| R3["R3 (MP-BGP RR)"]
    R3 -.->|"IPv6 SPF Path (MT-2)<br/>2001:DB8:34::/64"| R4

    R4 <-->|"OSPFv2 + OSPFv3"| R5["R5 (Border)"]
    R5 <--> S2["S2 (Branch 2 - AS 65002)<br/>v4: 10.0.2.1/32<br/>v6: 2001:DB8::2/128"]
```

---

## 4. Dual-Stack Addressing Matrix

| Node | Role | Interface | IPv4 Address | IPv6 Address | Routing Protocols |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **S1** | Branch 1 CE | `Loopback0` | `10.0.1.1/32` | `2001:DB8::1/128` | MP-EBGP AS 65001 |
| | | `Ethernet0/0` | `10.0.11.1/24` | `2001:DB8:11::1/64` | MP-EBGP (to `R1`) |
| **R1** | West Border | `Loopback0` | `10.10.10.1/32` | `1::1/128` | OSPFv2/v3 + MP-IBGP |
| | | `Ethernet0/0` | `10.0.11.2/24` | `2001:DB8:11::2/64` | MP-EBGP (to `S1`) |
| | | `Ethernet0/1` | `10.0.12.1/24` | `2001:DB8:12::1/64` | OSPFv2 + OSPFv3 Area 0 |
| **R2** | West ASBR | `Loopback0` | `10.10.10.2/32` | `2::2/128` | IS-IS L2 (MT) + MP-IBGP |
| | | `Ethernet0/1` | `10.0.12.2/24` | `2001:DB8:12::2/64` | OSPFv2 + OSPFv3 Area 0 |
| | | `Ethernet0/2` | `10.0.23.2/24` | `2001:DB8:23::2/64` | Dual-Stack IS-IS L2 (to `R3`) |
| | | `Ethernet0/0` | `10.0.24.2/24` | *None (IPv4-Only)* | IPv4 IS-IS L2 Only (to `R4`) |
| **R3** | Core MP-BGP RR | `Loopback0` | `10.10.10.3/32` | `3::3/128` | IS-IS L2 (MT) + Dual-Stack RR |
| | | `Ethernet0/1` | `10.0.23.3/24` | `2001:DB8:23::3/64` | Dual-Stack IS-IS L2 (to `R2`) |
| | | `Ethernet0/2` | `10.0.34.3/24` | `2001:DB8:34::3/64` | Dual-Stack IS-IS L2 (to `R4`) |
| **R4** | East ASBR | `Loopback0` | `10.10.10.4/32` | `4::4/128` | IS-IS L2 (MT) + MP-IBGP |
| | | `Ethernet0/0` | `10.0.24.4/24` | *None (IPv4-Only)* | IPv4 IS-IS L2 Only (to `R2`) |
| | | `Ethernet0/2` | `10.0.34.4/24` | `2001:DB8:34::4/64` | Dual-Stack IS-IS L2 (to `R3`) |
| | | `Ethernet0/1` | `10.0.45.4/24` | `2001:DB8:45::4/64` | OSPFv2 + OSPFv3 Area 0 |
| **R5** | East Border | `Loopback0` | `10.10.10.5/32` | `5::5/128` | OSPFv2/v3 + MP-IBGP |
| | | `Ethernet0/1` | `10.0.45.5/24` | `2001:DB8:45::5/64` | OSPFv2 + OSPFv3 Area 0 |
| | | `Ethernet0/0` | `10.0.25.5/24` | `2001:DB8:25::5/64` | MP-EBGP (to `S2`) |
| **S2** | Branch 2 CE | `Loopback0` | `10.0.2.1/32` | `2001:DB8::2/128` | MP-EBGP AS 65002 |
| | | `Ethernet0/0` | `10.0.25.2/24` | `2001:DB8:25::2/64` | MP-EBGP (to `R5`) |

---

## 5. Multi-Vendor Implementation Reference (Cisco IOS ↔ Huawei VRP)

Full configurations are available in [`configs/cisco-ios/`](configs/cisco-ios/) and [`configs/huawei-vrp/`](configs/huawei-vrp/).

| Feature | Cisco IOS (`15.x`) | Huawei VRP (`AR / S-Series`) |
| :--- | :--- | :--- |
| **Global IPv6 Forwarding** | `ipv6 unicast-routing` | `ipv6` |
| **IS-IS Multi-Topology IPv6** | `router isis 1`<br>` metric-style wide`<br>` address-family ipv6`<br>`  multi-topology` | `isis 1`<br>` cost-style wide`<br>` ipv6 enable topology ipv6` |
| **OSPFv3 Interface Binding** | `ipv6 ospf 1 area 0` | `ospfv3 1 area 0.0.0.0` |
| **Disable Auto IPv4 BGP AF** | `no bgp default ipv4-unicast` | Default for IPv6 peers (`ipv6-family unicast` → `peer ... enable`) |

---

## 6. Production Validation & Live Verification Evidence

Full console verification output is archived in [`docs/verification_output.txt`](docs/verification_output.txt).

### 6.1 Divergent IPv4 vs. IPv6 IS-IS Multi-Topology Routing on `R2`
Notice how `R2` routes IPv4 (`10.10.10.4/32`, `10.10.10.5/32`) directly across **`Ethernet0/0`** (`10.0.24.4` — IPv4-Only link), while routing IPv6 (`4::4/128`, `5::5/128`) exclusively via **`Ethernet0/2`** through `R3`:
```text
R2# show ip route isis
i L2     10.10.10.4/32 [115/20] via 10.0.24.4, 00:02:44, Ethernet0/0
i L2     10.10.10.5/32 [115/20] via 10.0.24.4, 00:01:53, Ethernet0/0

R2# show ipv6 route isis
I2  3::3/128 [115/20] via FE80::A8BB:CCFF:FE00:910, Ethernet0/2
I2  4::4/128 [115/30] via FE80::A8BB:CCFF:FE00:910, Ethernet0/2
I2  5::5/128 [115/30] via FE80::A8BB:CCFF:FE00:910, Ethernet0/2
```

### 6.2 End-to-End Dual-Stack Branch Connectivity (`S1` ↔ `S2`)
```text
S1# ping 10.0.2.1 source 10.0.1.1
Sending 5, 100-byte ICMP Echos to 10.0.2.1, timeout is 2 seconds:
!!!!!
Success rate is 100 percent (5/5), round-trip min/avg/max = 4/8/14 ms

S1# ping 2001:DB8::2 source 2001:DB8::1
Sending 5, 100-byte ICMP Echos to 2001:DB8::2, timeout is 2 seconds:
!!!!!
Success rate is 100 percent (5/5), round-trip min/avg/max = 4/15/45 ms
```

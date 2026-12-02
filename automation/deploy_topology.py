import requests
import time
import sys
import os

GNS3_URL = "http://127.0.0.1:3088/v2"
PROJECT_NAME = "HCIP_Adv_IPv6_Lab3"
CUSTOM_PROJECT_PATH = r"C:\Users\User\Desktop\LABO\Advanced Routing & Switching\LAB 3 IPv4 and IPv6 Dual Stack\HCIP_Adv_IPv6_Lab3"

def get_templates():
    r = requests.get(f"{GNS3_URL}/templates")
    r.raise_for_status()
    return r.json()

def create_project(name, custom_path=None):
    r = requests.get(f"{GNS3_URL}/projects")
    r.raise_for_status()
    for p in r.json():
        if p['name'] == name:
            project_id = p['project_id']
            requests.post(f"{GNS3_URL}/projects/{project_id}/open")
            # Clear existing links, nodes, drawings
            l_res = requests.get(f"{GNS3_URL}/projects/{project_id}/links")
            if l_res.status_code == 200:
                for lk in l_res.json():
                    requests.delete(f"{GNS3_URL}/projects/{project_id}/links/{lk['link_id']}")
            n_res = requests.get(f"{GNS3_URL}/projects/{project_id}/nodes")
            if n_res.status_code == 200:
                for nd in n_res.json():
                    requests.delete(f"{GNS3_URL}/projects/{project_id}/nodes/{nd['node_id']}")
            d_res = requests.get(f"{GNS3_URL}/projects/{project_id}/drawings")
            if d_res.status_code == 200:
                for dw in d_res.json():
                    requests.delete(f"{GNS3_URL}/projects/{project_id}/drawings/{dw['drawing_id']}")
            return project_id

    payload = {"name": name}
    if custom_path:
        payload["path"] = custom_path.replace("\\", "/")
    r = requests.post(f"{GNS3_URL}/projects", json=payload)
    r.raise_for_status()
    project_id = r.json()['project_id']
    requests.post(f"{GNS3_URL}/projects/{project_id}/open")
    return project_id

def create_node(project_id, name, template_id, x, y):
    data = {"name": name, "x": x, "y": y}
    r = requests.post(f"{GNS3_URL}/projects/{project_id}/templates/{template_id}", json=data)
    if r.status_code == 404:
        r = requests.post(f"{GNS3_URL}/projects/{project_id}/nodes", json={"name": name, "template_id": template_id, "x": x, "y": y})
    r.raise_for_status()
    return r.json()['node_id']

def create_link(project_id, node1_id, port1, node2_id, port2):
    def parse_port(port_str):
        adapter, port = map(int, port_str.split('/'))
        return adapter, port

    a1, p1 = parse_port(port1)
    a2, p2 = parse_port(port2)

    data = {
        "nodes": [
            {"node_id": node1_id, "adapter_number": a1, "port_number": p1},
            {"node_id": node2_id, "adapter_number": a2, "port_number": p2}
        ]
    }
    r = requests.post(f"{GNS3_URL}/projects/{project_id}/links", json=data)
    r.raise_for_status()

def add_label(project_id, text, x, y, font_size=11, color="#1e293b", bg_color=None):
    padding = 6
    char_width = font_size * 0.62
    width = int(len(text) * char_width + padding * 2)
    height = int(font_size * 1.8 + padding * 2)

    bg_rect = ""
    if bg_color:
        bg_rect = f'<rect width="{width}" height="{height}" fill="{bg_color}" rx="4" ry="4" stroke="#94a3b8" stroke-width="1" />'

    svg = (
        f'<svg width="{width}" height="{height}">'
        f'{bg_rect}'
        f'<text x="{padding}" y="{int(font_size * 1.25) + padding}" '
        f'font-family="Arial, sans-serif" font-size="{font_size}" font-weight="bold" fill="{color}">'
        f'{text}'
        f'</text></svg>'
    )
    data = {
        "x": int(x),
        "y": int(y),
        "z": 1,
        "svg": svg
    }
    requests.post(f"{GNS3_URL}/projects/{project_id}/drawings", json=data)

def add_box(project_id, x, y, width, height, stroke_color="#94a3b8", fill_color="none", fill_opacity="1.0", stroke_dash="6,4", stroke_width=2):
    svg = (
        f'<svg width="{width}" height="{height}">'
        f'<rect width="{width}" height="{height}" fill="{fill_color}" fill-opacity="{fill_opacity}" '
        f'stroke="{stroke_color}" stroke-width="{stroke_width}" stroke-dasharray="{stroke_dash}" rx="8" ry="8" />'
        f'</svg>'
    )
    data = {
        "x": int(x),
        "y": int(y),
        "z": 0,
        "svg": svg
    }
    requests.post(f"{GNS3_URL}/projects/{project_id}/drawings", json=data)

def main():
    print(f"Connecting to GNS3 at {GNS3_URL}...")
    try:
        templates = get_templates()
    except Exception as e:
        print(f"Error: Unable to connect to GNS3 ({e}). Please ensure GNS3 is running.")
        sys.exit(1)

    # Prioritize Cisco IOU L3 Router template
    l3_template_id = None
    for t in templates:
        if t.get('template_type') == 'iou' and ('l3' in t['name'].lower() or 'router' in t['name'].lower()):
            l3_template_id = t['template_id']
            print(f"Selected IOU Router template: {t['name']}")
            break

    if not l3_template_id:
        print("Error: No IOU L3 router template found in GNS3.")
        sys.exit(1)

    print(f"Creating project '{PROJECT_NAME}' in '{CUSTOM_PROJECT_PATH}'...")
    project_id = create_project(PROJECT_NAME, CUSTOM_PROJECT_PATH)
    print(f"Project ID: {project_id}")

    # Spawning 7 nodes strictly matching Huawei Figure 3-1:
    # Top Peak: R3 (RR)
    # Middle Line: R1 (Left Edge), R2 (Middle Left), R4 (Middle Right), R5 (Right Edge)
    # Bottom Line: S1 (Branch 1, below R1), S2 (Branch 2, below R5)
    print("Spawning nodes matching Figure 3-1 exactly...")
    r3_id = create_node(project_id, "R3", l3_template_id, 0, -160)
    r1_id = create_node(project_id, "R1", l3_template_id, -380, 0)
    r2_id = create_node(project_id, "R2", l3_template_id, -180, 0)
    r4_id = create_node(project_id, "R4", l3_template_id, 180, 0)
    r5_id = create_node(project_id, "R5", l3_template_id, 380, 0)
    s1_id = create_node(project_id, "S1", l3_template_id, -380, 180)
    s2_id = create_node(project_id, "S2", l3_template_id, 380, 180)

    # Cabling matching Figure 3-1 interconnects:
    print("Cabling devices...")
    # 1. S1 e0/0 <-> R1 e0/0 (2001:0DB8:11::/64 & 10.0.11.0/24 - EBGP Branch 1)
    create_link(project_id, s1_id, "0/0", r1_id, "0/0")

    # 2. R1 e0/1 <-> R2 e0/1 (2001:0DB8:12::/64 & 10.0.12.0/24 - OSPFv3 / OSPF Area 0)
    create_link(project_id, r1_id, "0/1", r2_id, "0/1")

    # 3. R2 e0/2 <-> R3 e0/1 (2001:0DB8:23::/64 & 10.0.23.0/24 - Dual-Stack IS-IS Level-2)
    create_link(project_id, r2_id, "0/2", r3_id, "0/1")

    # 4. R3 e0/2 <-> R4 e0/2 (2001:0DB8:34::/64 & 10.0.34.0/24 - Dual-Stack IS-IS Level-2)
    create_link(project_id, r3_id, "0/2", r4_id, "0/2")

    # 5. R2 e0/0 <-> R4 e0/0 (10.0.24.0/24 - IPv4 Only Link!)
    create_link(project_id, r2_id, "0/0", r4_id, "0/0")

    # 6. R4 e0/1 <-> R5 e0/1 (2001:0DB8:45::/64 & 10.0.45.0/24 - OSPFv3 / OSPF Area 0)
    create_link(project_id, r4_id, "0/1", r5_id, "0/1")

    # 7. R5 e0/0 <-> S2 e0/0 (2001:0DB8:25::/64 & 10.0.25.0/24 - EBGP Branch 2)
    create_link(project_id, r5_id, "0/0", s2_id, "0/0")

    # Canvas Visual Annotations & Regions (Matching Figure 3-1 100%)
    print("Drawing comprehensive topology labels, badges, and protocol boundary boxes...")

    # Main Title Banner
    add_label(project_id, "HCIP Lab 3: IPv4 and IPv6 Dual Stack (MP-BGP, IS-IS Multi-Topology, OSPFv3)", -380, -290, font_size=15, color="#0f172a", bg_color="#e2e8f0")

    # Outer IPv6 Banner (top-left)
    add_label(project_id, "IPv6", -470, -235, font_size=15, color="#0f172a")

    # Region 1: Backbone AS 65100 Outer Dashed Box (Enclosing R1, R2, R3, R4, R5)
    add_box(project_id, -450, -210, 900, 270, stroke_color="#64748b", fill_color="#f8fafc", fill_opacity="0.3", stroke_dash="6,4", stroke_width=2)
    add_label(project_id, "Backbone", -435, -200, font_size=12, color="#334155")
    add_label(project_id, "AS 65100", -435, -182, font_size=12, color="#334155")

    # Region 2: IPV6 ISIS Core Dashed Box (Enclosing R2, R3, R4)
    add_box(project_id, -240, -195, 480, 240, stroke_color="#06b6d4", fill_color="#ecfeff", fill_opacity="0.25", stroke_dash="6,4", stroke_width=2)
    add_label(project_id, "IPV6 ISIS", -40, 20, font_size=13, color="#dc2626")

    # Region 3: OSPFv3 Left Box (Between R1 and R2)
    add_box(project_id, -360, -35, 160, 75, stroke_color="#06b6d4", fill_color="#ecfeff", fill_opacity="0.25", stroke_dash="5,3", stroke_width=1.5)
    add_label(project_id, "OSPFv3", -310, 20, font_size=11, color="#dc2626")

    # Region 4: OSPFv3 Right Box (Between R4 and R5)
    add_box(project_id, 200, -35, 160, 75, stroke_color="#06b6d4", fill_color="#ecfeff", fill_opacity="0.25", stroke_dash="5,3", stroke_width=1.5)
    add_label(project_id, "OSPFv3", 250, 20, font_size=11, color="#dc2626")

    # Region 5: Branch 1 Dashed Box (Enclosing S1)
    add_box(project_id, -450, 130, 220, 110, stroke_color="#64748b", fill_color="#f8fafc", fill_opacity="0.3", stroke_dash="6,4", stroke_width=2)
    add_label(project_id, "Branch1", -330, 195, font_size=11, color="#334155")
    add_label(project_id, "AS 65001", -330, 212, font_size=11, color="#334155")

    # Region 6: Branch 2 Dashed Box (Enclosing S2)
    add_box(project_id, 230, 130, 220, 110, stroke_color="#64748b", fill_color="#f8fafc", fill_opacity="0.3", stroke_dash="6,4", stroke_width=2)
    add_label(project_id, "Branch2", 240, 195, font_size=11, color="#334155")
    add_label(project_id, "AS 65002", 240, 212, font_size=11, color="#334155")

    # R3 Route Reflector Badge
    add_label(project_id, "RR", -12, -195, font_size=13, color="#0284c7")

    # Middle Direct Link: IPV4 Only Highlighted Bar (Between R2 and R4)
    add_label(project_id, "   IPV4 Only   ", -52, -12, font_size=11, color="#000000", bg_color="#fef08a")

    # Device & Role Annotations (Loopbacks, Protocols)
    # S1 (Branch 1 Switch)
    add_label(project_id, "L0: 2001:0DB8::1/128", -330, 145, font_size=9, color="#1e40af")
    add_label(project_id, "10.0.1.1/32", -330, 162, font_size=9, color="#475569")
    add_label(project_id, "GE0/0/1 VLANIF 1: 2001:0DB8:11::1/64 (e0/0 .1)", -470, 105, font_size=8, color="#047857")

    # S2 (Branch 2 Switch)
    add_label(project_id, "L0: 2001:0DB8::2/128", 240, 145, font_size=9, color="#1e40af")
    add_label(project_id, "10.0.2.1/32", 240, 162, font_size=9, color="#475569")
    add_label(project_id, "GE0/0/5 VLANIF 1: 2001:0DB8:25::2/64 (e0/0 .2)", 240, 105, font_size=8, color="#047857")

    # R1 (Backbone Border Left)
    add_label(project_id, "R1 (OSPFv3 / BGP Client)", -470, -35, font_size=10, color="#1e40af")
    add_label(project_id, "Lo0: 1::1/128 | 10.10.10.1/32", -470, -18, font_size=8, color="#475569")
    add_label(project_id, "GE0/0/3: 2001:0DB8:11::2/64 (e0/0 .2)", -470, 30, font_size=8, color="#64748b")
    add_label(project_id, "GE0/0/2: 2001:0DB8:12::1/64 (e0/1 .1)", -355, -20, font_size=8, color="#64748b")

    # R2 (Border OSPFv3 <-> IS-IS)
    add_label(project_id, "R2 (ASBR / Multi-Topology)", -240, 45, font_size=10, color="#b45309")
    add_label(project_id, "Lo0: 2::2/128 | 10.10.10.2/32", -240, 60, font_size=8, color="#475569")
    add_label(project_id, "GE0/0/3: 2001:0DB8:12::2/64 (e0/1 .2)", -230, -20, font_size=8, color="#64748b")
    add_label(project_id, "GE0/0/2: 2001:0DB8:23::2/64 (e0/2 .2)", -190, -45, font_size=8, color="#64748b")
    add_label(project_id, "GE0/0/1: 10.0.24.2/24 (e0/0 .2)", -165, -12, font_size=8, color="#64748b")

    # R3 (Route Reflector Top)
    add_label(project_id, "R3 (Dual-Stack BGP RR)", 40, -180, font_size=10, color="#0284c7")
    add_label(project_id, "Lo0: 3::3/128 | 10.10.10.3/32", 40, -165, font_size=8, color="#475569")
    add_label(project_id, "GE0/0/3: 2001:0DB8:23::3/64 (e0/1 .3)", -130, -125, font_size=8, color="#64748b")
    add_label(project_id, "GE0/0/2: 2001:0DB8:34::3/64 (e0/2 .3)", 30, -125, font_size=8, color="#64748b")

    # R4 (Border IS-IS <-> OSPFv3)
    add_label(project_id, "R4 (ASBR / Multi-Topology)", 120, 45, font_size=10, color="#b45309")
    add_label(project_id, "Lo0: 4::4/128 | 10.10.10.4/32", 120, 60, font_size=8, color="#475569")
    add_label(project_id, "GE0/0/3: 2001:0DB8:34::4/64 (e0/2 .4)", 105, -45, font_size=8, color="#64748b")
    add_label(project_id, "GE0/0/1: 10.0.24.4/24 (e0/0 .4)", 65, -12, font_size=8, color="#64748b")
    add_label(project_id, "GE0/0/2: 2001:0DB8:45::4/64 (e0/1 .4)", 135, -20, font_size=8, color="#64748b")

    # R5 (Backbone Border Right)
    add_label(project_id, "R5 (OSPFv3 / BGP Client)", 380, -35, font_size=10, color="#1e40af")
    add_label(project_id, "Lo0: 5::5/128 | 10.10.10.5/32", 380, -18, font_size=8, color="#475569")
    add_label(project_id, "GE0/0/3: 2001:0DB8:45::5/64 (e0/1 .5)", 270, -20, font_size=8, color="#64748b")
    add_label(project_id, "GE0/0/4: 2001:0DB8:25::5/64 (e0/0 .5)", 380, 30, font_size=8, color="#64748b")

    # Subnet Badges on Links
    # S1 - R1 Link
    add_label(project_id, "2001:0DB8:11::/64 (EBGP)", -470, 75, font_size=8, color="#047857")
    add_label(project_id, "10.0.11.0/24", -470, 90, font_size=8, color="#64748b")

    # R1 - R2 Link
    add_label(project_id, "2001:0DB8:12::/64 | 10.0.12.0/24", -315, -2, font_size=8, color="#0891b2")

    # R2 - R3 Link
    add_label(project_id, "2001:0DB8:23::/64 | 10.0.23.0/24", -150, -95, font_size=8, color="#0891b2")

    # R3 - R4 Link
    add_label(project_id, "2001:0DB8:34::/64 | 10.0.34.0/24", 45, -95, font_size=8, color="#0891b2")

    # R4 - R5 Link
    add_label(project_id, "2001:0DB8:45::/64 | 10.0.45.0/24", 245, -2, font_size=8, color="#0891b2")

    # R5 - S2 Link
    add_label(project_id, "2001:0DB8:25::/64 (EBGP)", 380, 75, font_size=8, color="#047857")
    add_label(project_id, "10.0.25.0/24", 380, 90, font_size=8, color="#64748b")

    # Start all nodes
    print("Starting all 7 virtual nodes...")
    requests.post(f"{GNS3_URL}/projects/{project_id}/nodes/start")

    print("\n[SUCCESS] Lab 3 topology successfully created, cabled, and labeled!")
    print(f"Topology is ready in project: {PROJECT_NAME}")
    print(f"File location: {CUSTOM_PROJECT_PATH}")

if __name__ == "__main__":
    main()

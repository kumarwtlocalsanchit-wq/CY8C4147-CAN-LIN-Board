"""
Prove the generated schematic is what design.py says.

1. kicad-cli exports the netlist (XML); every part pin must land on the net
   design.py gives it, and NC pins must be on their own unconnected net.
2. kicad-cli runs ERC; the report is written to kicad/erc.rpt and summarised.
3. kicad-cli exports a PDF and a BOM CSV for review.

Run:  "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" gen\\check.py
"""
import os, subprocess, sys, xml.etree.ElementTree as ET, json
import design as D

HERE = os.path.dirname(os.path.abspath(__file__))
K = os.path.abspath(os.path.join(HERE, '..', 'kicad'))
SCH = os.path.join(K, 'CY8C4147_CAN_LIN_Board.kicad_sch')
CLI = r'C:\Program Files\KiCad\10.0\bin\kicad-cli.exe'


def run(*a):
    r = subprocess.run([CLI, *a], capture_output=True, text=True)
    if r.returncode not in (0, 5):          # 5 = ERC found violations
        print(r.stdout, r.stderr)
        sys.exit(f'kicad-cli failed: {a[:3]}')
    return r


net_xml = os.path.join(K, 'netlist.xml')
run('sch', 'export', 'netlist', '--format', 'kicadxml', '-o', net_xml, SCH)
root = ET.parse(net_xml).getroot()
got = {}
for net in root.iter('net'):
    name = net.get('name').lstrip('/')
    for n in net.iter('node'):
        got[(n.get('ref'), n.get('pin'))] = name
os.remove(net_xml)

# Hierarchical net names carry a sheet path (e.g. /Power_Supply/LDO_D), so compare
# connectivity, not spelling: every design net must be exactly one KiCad net, and
# no KiCad net may hold two design nets. The KiCad name must also END in the design name.
bad = 0
d2k, k2d = {}, {}
for p in D.PARTS:
    if p.get('virtual'):
        continue
    for pin, want in p['pins'].items():
        have = got.get((p['ref'], pin))
        if want is None:
            if not (have is None or have.startswith('unconnected-')):
                bad += 1
                print(f'MISMATCH {p["ref"]}.{pin}: should be unconnected, schematic={have}')
            continue
        if have is None:
            bad += 1
            print(f'MISSING {p["ref"]}.{pin}: design={want}, not in netlist')
            continue
        if have.split('/')[-1] != want:
            bad += 1
            print(f'NAME {p["ref"]}.{pin}: design={want} schematic={have}')
        d2k.setdefault(want, set()).add(have)
        k2d.setdefault(have, set()).add(want)
for dn, ks in d2k.items():
    if len(ks) > 1:
        bad += 1
        print(f'SPLIT: design net {dn} is broken into {sorted(ks)}')
for kn, ds in k2d.items():
    if len(ds) > 1:
        bad += 1
        print(f'MERGED: KiCad net {kn} joins design nets {sorted(ds)}')
nets = {}
for (ref, pin), n in got.items():
    nets.setdefault(n, []).append(f'{ref}.{pin}')
single = sorted(n for n, m in nets.items() if len(m) == 1 and not n.startswith('unconnected-'))
print(f'netlist: {len(got)} pins, {len(nets)} nets, mismatches = {bad}')
print(f'single-pin nets (expected: spare MCU pins that only go to a header): {single}')

erc_json = os.path.join(K, 'erc.json')
run('sch', 'erc', '--format', 'json', '--severity-all', '-o', erc_json, SCH)
erc = json.load(open(erc_json, encoding='utf-8'))
os.remove(erc_json)
vio = [v for s in erc.get('sheets', []) for v in s.get('violations', [])]
by = {}
for v in vio:
    by.setdefault((v['severity'], v['type']), []).append(
        '; '.join(i.get('description', '') for i in v.get('items', [])))
lines = [f'ERC: {len(vio)} items']
for (sev, typ), lst in sorted(by.items()):
    lines.append(f'  {sev:8} {typ:32} x{len(lst)}')
    for d in lst[:6]:
        lines.append(f'           - {d}')
print('\n'.join(lines))
open(os.path.join(K, 'erc_summary.txt'), 'w').write('\n'.join(lines) + '\n')

run('sch', 'export', 'pdf', '-o', os.path.join(K, 'CY8C4147_CAN_LIN_Board_schematic.pdf'), SCH)
run('sch', 'export', 'bom', '-o', os.path.join(K, 'BOM.csv'),
    '--fields', 'Reference,Value,Footprint,MPN,${QUANTITY},${DNP},Description',
    '--group-by', 'Value,Footprint,MPN,${DNP}', '--ref-range-delimiter', '', SCH)
print('PDF + BOM written' if bad == 0 else 'FIX MISMATCHES FIRST')
sys.exit(1 if bad else 0)

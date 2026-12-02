"""
Generate the KiCad 10 project for the CY8C4147 CAN/LIN field board from design.py.

Style: every pin gets a short wire stub and a net label; parts never touch each
other, so connectivity comes only from net names. Two build-time assertions guard
against the classic generated-schematic failure (two nets on one point):
  1. no coordinate carries two different nets
  2. no symbol body overlaps another symbol body

Run:  "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" gen\\build.py
Out:  kicad\\
"""
import math, os, json, datetime
import design as D

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(HERE, '..', 'kicad'))
PROJECT = 'CY8C4147_CAN_LIN_Board'
LIB = 'fieldcomm'
REV = 'C1'
G = 2.54
STUB = 2.54

_seed = 0xF1E1DC0
def uid():
    global _seed
    _seed = (_seed * 6364136223846793005 + 1442695040888963407) & ((1 << 64) - 1)
    h = f'{_seed:016x}{(_seed >> 13) & 0xFFFFFFFFFFFFFFFF:016x}'
    return f'{h[0:8]}-{h[8:12]}-4{h[13:16]}-a{h[17:20]}-{h[20:32]}'

def q(s):
    return '"' + str(s).replace('\\', '\\\\').replace('"', '\\"') + '"'

def f(x):
    s = f'{x:.4f}'.rstrip('0').rstrip('.')
    return '0' if s in ('', '-0') else s

def snap(v):
    return round(v / G) * G

FONT = '(effects (font (size 1.27 1.27)))'
FONT_H = '(effects (font (size 1.27 1.27)) (hide yes))'

# ------------------------------------------------------------ symbol definitions
DEFAULT_NAMES = {
    'TLS850': {'1': 'I', '2': 'D', '3': 'GND', '4': 'RO', '5': 'Q'},
    'TLE9351': {'1': 'TxD', '2': 'GND', '3': 'VCC', '4': 'RxD', '5': 'VIO', '6': 'CANL', '7': 'CANH', '8': 'STB'},
    'TLE7259': {'1': 'RxD', '2': 'EN', '3': 'WK', '4': 'TxD', '5': 'GND', '6': 'BUS', '7': 'VS', '8': 'INH'},
    'XTAL4': {'1': 'X1', '2': 'GND', '3': 'X2', '4': 'GND'},
    'ESD3': {'1': 'L1', '2': 'L2', '3': 'GND'},
    'ESD2': {'1': '1', '2': '2'},
    'D': {'1': 'A', '2': 'K'},
}
TYPES = {
    'TLS850': {'1': 'power_in', '2': 'passive', '3': 'power_in', '4': 'open_collector', '5': 'power_out'},
    'TLE9351': {'1': 'input', '2': 'power_in', '3': 'power_in', '4': 'output', '5': 'power_in',
                '6': 'bidirectional', '7': 'bidirectional', '8': 'input'},
    'TLE7259': {'1': 'open_collector', '2': 'input', '3': 'input', '4': 'input', '5': 'power_in',
                '6': 'bidirectional', '7': 'power_in', '8': 'output'},
    'FLAG': {'1': 'power_out'},
}
LAYOUT_PINS = {
    'R': (['1'], ['2']), 'C': (['1'], ['2']), 'D': (['1'], ['2']), 'JMP': (['1'], ['2']),
    'FLAG': (['1'], []), 'MH': ([], []),
    'TB3': ([], ['1', '2', '3']), 'TB4': ([], ['1', '2', '3', '4']),
    'SWD10': (['1', '3', '5', '7', '9'], ['2', '4', '6', '8', '10']),
    'TLS850': (['1', '2', '3'], ['5', '4']),
    'TLE9351': (['1', '4', '8', None, '3', '5'], ['7', '6', None, '2']),
    'TLE7259': (['4', '1', '2', '3', None, '7'], ['6', '8', None, '5']),
    'XTAL4': (['1', '2'], ['3', '4']),
    'ESD3': (['1', '2'], ['3']), 'ESD2': (['1'], ['2']),
    'MCU': (D.U2_LEFT, D.U2_RIGHT),
}
SMALL = {'R', 'C', 'JMP', 'FLAG'}


def sym_layout(part):
    k = part['sym']
    if k.startswith('HDR2x'):
        n = len(part['pins'])
        return [str(i) for i in range(1, n + 1, 2)], [str(i) for i in range(2, n + 1, 2)]
    return LAYOUT_PINS[k]


class Symbol:
    def __init__(self, part):
        self.kind = part['sym']
        self.name = self.kind + ('_' + part['ref'] if 'pinnames' in part else '')
        self.left, self.right = sym_layout(part)
        names = dict(DEFAULT_NAMES.get(self.kind, {}))
        names.update(part.get('pinnames', {}))
        self.names = names
        self.types = TYPES.get(self.kind, {})
        if self.kind == 'MCU':
            self.types = {p: D.mcu_type(nm) for p, nm, _ in D.MCU_PINS}
        self.show_names = self.kind not in SMALL and self.kind != 'ESD2'
        rows = max(len(self.left), len(self.right), 1)
        if self.kind in SMALL or self.kind in ('D', 'ESD2'):
            self.w, self.top, self.bot = (5.08 if self.kind != 'FLAG' else 2.54), 1.27, -1.27
        else:
            ml = max([len(names.get(p, '')) for p in self.left if p] + [0])
            mr = max([len(names.get(p, '')) for p in self.right if p] + [0])
            w = (ml + mr) * 1.05 + 4.0
            self.w = max(10.16, math.ceil(w / 5.08) * 5.08)
            self.top, self.bot = G, -(rows - 1) * G - G
        if self.kind == 'MH':
            self.w, self.top, self.bot = 5.08, 2.54, -2.54
        # pin positions in symbol coords (y up)
        self.pins = {}
        hw = self.w / 2
        for i, p in enumerate(self.left):
            if p:
                self.pins[p] = (-hw - G, -i * G, 0)
        for i, p in enumerate(self.right):
            if p:
                self.pins[p] = (hw + G, -i * G, 180)

    def sexpr(self, full):
        nm = f'{LIB}:{self.name}' if full else self.name
        o = [f'(symbol {q(nm)}']
        if not self.show_names:
            o.append('(pin_numbers (hide yes)) (pin_names (offset 0.254) (hide yes))')
        else:
            o.append('(pin_names (offset 0.508))')
        virtual = self.kind == 'FLAG'
        o.append(f'(exclude_from_sim no) (in_bom {"no" if virtual or self.kind == "MH" else "yes"}) '
                 f'(on_board {"no" if virtual else "yes"})')
        ref = {'FLAG': '#FLG', 'MH': 'H', 'JMP': 'JP'}.get(self.kind, {'R': 'R', 'C': 'C', 'D': 'D'}.get(self.kind, 'U'))
        o.append(f'(property "Reference" {q(ref)} (at 0 {f(self.top + 1.27)} 0) {FONT})')
        o.append(f'(property "Value" {q(self.name)} (at 0 {f(self.bot - 1.27)} 0) {FONT})')
        for p in ('Footprint', 'Datasheet', 'Description'):
            o.append(f'(property "{p}" "" (at 0 0 0) {FONT_H})')
        hw = self.w / 2
        shape = (f'(rectangle (start {f(-hw)} {f(self.top)}) (end {f(hw)} {f(self.bot)}) '
                 f'(stroke (width 0.254) (type default)) (fill (type {"none" if self.kind in SMALL else "background"})))')
        if self.kind == 'MH':
            shape = '(circle (center 0 0) (radius 2.54) (stroke (width 0.254) (type default)) (fill (type none)))'
        o.append(f'(symbol "{self.name}_0_1" {shape})')
        pins = []
        for p, (x, y, r) in self.pins.items():
            t = self.types.get(p, 'passive')
            pn = self.names.get(p, '~') if self.show_names else '~'
            pins.append(f'(pin {t} line (at {f(x)} {f(y)} {r}) (length 2.54) '
                        f'(name {q(pn)} {FONT}) (number {q(p)} {FONT}))')
        if pins:
            o.append(f'(symbol "{self.name}_1_1" ' + ' '.join(pins) + ')')
        o.append('(embedded_fonts no))')
        return '\n  '.join(o)


# ------------------------------------------------------------ build
def build():
    parts = {p['ref']: p for p in D.PARTS}
    syms, sch_syms, items = {}, [], []
    point_net = {}
    boxes = []
    root = uid()

    def claim(x, y, net, who):
        k = (round(x, 3), round(y, 3))
        if k in point_net and point_net[k] != net:
            raise SystemExit(f'SHORT: {who} puts {net} on {k} already used by {point_net[k]}')
        point_net[k] = net

    for colx, groups in D.LAYOUT:
        X = snap(colx)
        y = snap(25)
        for title, refs in groups:
            items.append(f'(text {q(title)} (exclude_from_sim no) (at {f(X - 30)} {f(y)} 0) '
                         f'(effects (font (size 2.032 2.032) (bold yes)) (justify left bottom)) (uuid {q(uid())}))')
            y += 2 * G
            for ref in refs:
                p = parts[ref]
                s = Symbol(p)
                syms.setdefault(s.name, s)
                Y = y + (-s.top) + 2 * G      # top of body sits 2 grid below cursor
                Y = snap(Y)
                hw = s.w / 2
                box = (X - hw, Y - s.top, X + hw, Y - s.bot)
                for b in boxes:
                    if not (box[2] < b[0] or box[0] > b[2] or box[3] < b[1] or box[1] > b[3]):
                        raise SystemExit(f'OVERLAP: {ref} body overlaps another symbol')
                boxes.append(box)
                virtual = p.get('virtual', False)
                o = [f'(symbol (lib_id {q(LIB + ":" + s.name)}) (at {f(X)} {f(Y)} 0) (unit 1) '
                     f'(exclude_from_sim no) (in_bom {"no" if virtual or p.get("no_bom") else "yes"}) '
                     f'(on_board {"no" if virtual else "yes"}) (dnp {"yes" if p.get("dnp") else "no"}) '
                     f'(uuid {q(uid())})']
                o.append(f'(property "Reference" {q(ref)} (at {f(X)} {f(Y - s.top - 1.27)} 0) '
                         f'{FONT if not virtual else FONT_H})')
                o.append(f'(property "Value" {q(p["value"])} (at {f(X)} {f(Y - s.bot + 1.905)} 0) {FONT})')
                o.append(f'(property "Footprint" {q(p["fp"])} (at {f(X)} {f(Y)} 0) {FONT_H})')
                o.append(f'(property "Datasheet" {q(D.DATASHEETS.get(ref, ""))} (at {f(X)} {f(Y)} 0) {FONT_H})')
                o.append(f'(property "Description" {q(p.get("note", ""))} (at {f(X)} {f(Y)} 0) {FONT_H})')
                if p.get('mpn'):
                    o.append(f'(property "MPN" {q(p["mpn"])} (at {f(X)} {f(Y)} 0) {FONT_H})')
                for pn in s.pins:
                    o.append(f'(pin {q(pn)} (uuid {q(uid())}))')
                o.append(f'(instances (project {q(PROJECT)} (path {q("/" + root)} (reference {q(ref)}) (unit 1))))')
                o.append(')')
                sch_syms.append('\n  '.join(o))
                # stubs + labels
                for pn, (px, py, rot) in s.pins.items():
                    ex, ey = X + px, Y - py
                    net = p['pins'].get(pn)
                    if net is None:
                        claim(ex, ey, f'NC:{ref}.{pn}', ref)
                        items.append(f'(no_connect (at {f(ex)} {f(ey)}) (uuid {q(uid())}))')
                        continue
                    d = -1 if rot == 0 else 1
                    lx = ex + d * STUB
                    claim(ex, ey, net, ref)
                    claim(lx, ey, net, ref)
                    items.append(f'(wire (pts (xy {f(ex)} {f(ey)}) (xy {f(lx)} {f(ey)})) '
                                 f'(stroke (width 0) (type default)) (uuid {q(uid())}))')
                    ang, just = (180, 'right bottom') if d < 0 else (0, 'left bottom')
                    items.append(f'(label {q(net)} (at {f(lx)} {f(ey)} {ang}) '
                                 f'(effects (font (size 1.27 1.27)) (justify {just})) (uuid {q(uid())}))')
                y = Y - s.bot + 3 * G
            y += 2 * G
        if y > 400:
            raise SystemExit(f'column at x={X} runs off the A2 sheet (y={y:.0f})')

    today = datetime.date.today().isoformat()
    lib_block = '\n '.join(s.sexpr(True) for s in syms.values())
    sch = f'''(kicad_sch (version 20250610) (generator "fieldcomm_gen") (generator_version "10.0")
 (uuid {q(root)})
 (paper "A2")
 (title_block (title "CY8C4147 CAN / LIN Field Board") (date {q(today)}) (rev {q(REV)})
  (company "Generated from gen/design.py - do not hand-edit, rebuild")
  (comment 1 "PSoC 4100S Plus CY8C4147LQS-S473 | TLE9351BVSJ CAN | TLE7259-3GE LIN | TLS850C2TE V50 LDO")
  (comment 2 "[DS] = datasheet value, [J] = engineering judgement (see part Description field)"))
 (lib_symbols
 {lib_block}
 )
 {chr(10).join(sch_syms)}
 {chr(10).join(items)}
 (sheet_instances (path "/" (page "1")))
 (embedded_fonts no)
)
'''
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, PROJECT + '.kicad_sch'), 'w', encoding='utf-8', newline='\n').write(sch)
    libtxt = ('(kicad_symbol_lib (version 20251024) (generator "fieldcomm_gen") (generator_version "10.0")\n '
              + '\n '.join(s.sexpr(False) for s in syms.values()) + '\n)\n')
    open(os.path.join(OUT, LIB + '.kicad_sym'), 'w', encoding='utf-8', newline='\n').write(libtxt)
    open(os.path.join(OUT, 'sym-lib-table'), 'w', newline='\n').write(
        f'(sym_lib_table (version 7)\n  (lib (name "{LIB}")(type "KiCad")(uri "${{KIPRJMOD}}/{LIB}.kicad_sym")(options "")(descr "Generated"))\n)\n')
    pro = os.path.join(OUT, PROJECT + '.kicad_pro')
    if not os.path.exists(pro):
        json.dump({'meta': {'filename': PROJECT + '.kicad_pro', 'version': 3}}, open(pro, 'w'), indent=2)
    real = [p for p in D.PARTS if not p.get('virtual')]
    print(f'OK: {len(real)} parts, {len(syms)} symbols, '
          f'{len({n for p in D.PARTS for n in p["pins"].values() if n})} nets, {len(point_net)} points checked')


if __name__ == '__main__':
    build()

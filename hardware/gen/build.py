"""
Generate the KiCad 10 project for the CY8C4147 CAN/LIN field board from design.py.

Block-wise hierarchy, same conventions as the PSOC C1 e-bike project:
  * root sheet = one yellow sheet block per function, sheet pins wired to labels
  * one sub-sheet per block, parts grouped in dashed boxes with a title
  * +5V / GND / VBAT drawn as global power symbols on every sheet
  * nets shared between sheets = hierarchical labels with a direction shape
  * nets local to a sheet = local labels

Every pin gets a short wire stub; parts never touch each other, so connectivity
comes only from net names. Build-time assertions per sheet:
  1. no coordinate carries two different nets
  2. no symbol body overlaps another, no group box overlaps another
  3. nothing runs off the A3 sheet

Run:  "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" gen\\build.py
Out:  kicad\\
"""
import math, os, json, datetime
import design as D

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(HERE, '..', 'kicad'))
PROJECT = 'CY8C4147_CAN_LIN_Board'
LIB = 'fieldcomm'
REV = 'C2'
G = 2.54
STUB = 2.54
A3 = (420.0, 297.0)
TODAY = datetime.date.today().isoformat()
COMPANY = 'CY8C4147 CAN/LIN field board - generated from hardware/gen/design.py, rebuild do not hand-edit'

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


def power_sym(net, full):
    """Global power symbol (e-bike style): value = net name, power_in pin at origin."""
    gnd = net == 'GND'
    nm = f'{LIB}:{net}' if full else net
    pts = ('(xy 0 0) (xy 0 1.27) (xy 1.27 1.27) (xy 0 2.54) (xy -1.27 1.27) (xy 0 1.27)' if gnd else
           '(xy -0.762 -1.27) (xy 0 -2.54) (xy 0.762 -1.27) (xy 0 0) (xy -0.762 -1.27)')
    # symbol coords are y-up: GND body below the pin, supply arrow above it
    pts = pts if not gnd else '(xy 0 0) (xy 0 -1.27) (xy 1.27 -1.27) (xy 0 -2.54) (xy -1.27 -1.27) (xy 0 -1.27)'
    if not gnd:
        pts = '(xy -0.762 1.27) (xy 0 2.54) (xy 0.762 1.27) (xy 0 0) (xy -0.762 1.27)'
    return (f'(symbol {q(nm)} (power global) (pin_numbers (hide yes)) (pin_names (offset 0) (hide yes)) '
            f'(exclude_from_sim no) (in_bom yes) (on_board yes) '
            f'(property "Reference" "#PWR" (at 0 {"-6.35" if gnd else "-3.81"} 0) {FONT_H}) '
            f'(property "Value" {q(net)} (at 0 {"-3.81" if gnd else "3.556"} 0) {FONT}) '
            f'(property "Footprint" "" (at 0 0 0) {FONT_H}) (property "Datasheet" "" (at 0 0 0) {FONT_H}) '
            f'(property "Description" {q("Power symbol, global net " + net)} (at 0 0 0) {FONT_H}) '
            f'(symbol "{net}_0_1" (polyline (pts {pts}) (stroke (width 0) (type default)) (fill (type none)))) '
            f'(symbol "{net}_1_1" (pin power_in line (at 0 0 {270 if gnd else 90}) (length 0) '
            f'(name {q(net)} {FONT_H}) (number "1" {FONT_H}))) (embedded_fonts no))')


# ------------------------------------------------------------ hierarchy analysis
PARTS = {p['ref']: p for p in D.PARTS}
SHEET_OF = {}
for sh in D.SHEETS:
    for col in sh['columns']:
        for _, refs in col:
            for r in refs:
                assert r not in SHEET_OF, f'{r} placed twice'
                SHEET_OF[r] = sh['name']
missing = set(PARTS) - set(SHEET_OF)
assert not missing, f'parts not placed on any sheet: {sorted(missing)}'

NET_SHEETS = {}
NET_TYPES = {}          # (sheet, net) -> set of pin types
for ref, p in PARTS.items():
    s = Symbol(p)
    for pin, net in p['pins'].items():
        if net is None or net in D.POWER_NETS:
            continue
        NET_SHEETS.setdefault(net, set()).add(SHEET_OF[ref])
        NET_TYPES.setdefault((SHEET_OF[ref], net), set()).add(s.types.get(pin, 'passive'))
PORT_NETS = {n for n, s in NET_SHEETS.items() if len(s) > 1}


def raw_shape(sheet, net):
    t = NET_TYPES.get((sheet, net), set())
    if (sheet, net) in D.PORT_SHAPE:
        return D.PORT_SHAPE[(sheet, net)]
    if 'bidirectional' in t:
        return 'bidirectional'
    if t & {'output', 'open_collector', 'power_out'}:
        return 'output'
    if 'input' in t:
        return 'input'
    return 'passive'


def port_shape(sheet, net):
    if sheet != D.MCU_SHEET:
        return raw_shape(sheet, net)
    others = {raw_shape(s, net) for s in NET_SHEETS[net] if s not in (D.MCU_SHEET, 'Connectors_Headers')}
    if others == {'output'}:
        return 'input'
    if others == {'input'}:
        return 'output'
    return 'bidirectional'


def natural(n):
    import re
    return [int(t) if t.isdigit() else t for t in re.split(r'(\d+)', n)]


# ------------------------------------------------------------ sheet writer
class Sheet:
    def __init__(self, name, path):
        self.name, self.path = name, path
        self.items, self.syms, self.points, self.boxes = [], [], {}, []
        self.libs = {}
        self.pwr = 0

    def claim(self, x, y, net, who):
        k = (round(x, 3), round(y, 3))
        if k in self.points and self.points[k] != net:
            raise SystemExit(f'SHORT on {self.name}: {who} puts {net} on {k}, already {self.points[k]}')
        self.points[k] = net

    def wire(self, a, b):
        self.items.append(f'(wire (pts (xy {f(a[0])} {f(a[1])}) (xy {f(b[0])} {f(b[1])})) '
                          f'(stroke (width 0) (type default)) (uuid {q(uid())}))')

    def text(self, s, x, y, size=1.27, bold=False):
        b = ' (bold yes)' if bold else ''
        self.items.append(f'(text {q(s)} (exclude_from_sim no) (at {f(x)} {f(y)} 0) '
                          f'(effects (font (size {size} {size}){b}) (justify left top)) (uuid {q(uid())}))')

    def box(self, x0, y0, x1, y1, title):
        for b in self.boxes:
            if not (x1 < b[0] or x0 > b[2] or y1 < b[1] or y0 > b[3]):
                raise SystemExit(f'GROUP OVERLAP on {self.name}: "{title}"')
        if x1 > A3[0] - 10 or y1 > A3[1] - 40:
            raise SystemExit(f'OFF SHEET on {self.name}: "{title}" reaches ({x1:.0f},{y1:.0f})')
        self.boxes.append((x0, y0, x1, y1))
        self.items.append(f'(rectangle (start {f(x0)} {f(y0)}) (end {f(x1)} {f(y1)}) '
                          f'(stroke (width 0.1524) (type dash) (color 132 0 0 1)) (fill (type none)) '
                          f'(uuid {q(uid())}))')
        self.text(title, x0 + 1.27, y0 + 1.27, 1.524, True)

    def endpoint(self, net, x, y, side, ref):
        """Terminate a pin stub: power symbol, hierarchical label or local label."""
        self.claim(x, y, net, ref)
        if net in D.POWER_NETS:
            self.libs[net] = power_sym(net, True)
            self.pwr += 1
            self.syms.append(
                f'(symbol (lib_id {q(LIB + ":" + net)}) (at {f(x)} {f(y)} 0) (unit 1) (exclude_from_sim no) '
                f'(in_bom yes) (on_board yes) (dnp no) (uuid {q(uid())}) '
                f'(property "Reference" {q("#PWR%03d" % (self.pwr + 100 * PAGE[self.name]))} (at {f(x)} {f(y)} 0) {FONT_H}) '
                f'(property "Value" {q(net)} (at {f(x)} {f(y + (3.81 if net == "GND" else -3.556))} 0) {FONT}) '
                f'(property "Footprint" "" (at {f(x)} {f(y)} 0) {FONT_H}) '
                f'(property "Datasheet" "" (at {f(x)} {f(y)} 0) {FONT_H}) '
                f'(property "Description" "" (at {f(x)} {f(y)} 0) {FONT_H}) (pin "1" (uuid {q(uid())})) '
                f'(instances (project {q(PROJECT)} (path {q(self.path)} '
                f'(reference {q("#PWR%03d" % (self.pwr + 100 * PAGE[self.name]))}) (unit 1)))))')
            return
        ang, just = (180, 'right') if side == 'left' else (0, 'left')
        if net in PORT_NETS:
            self.items.append(f'(hierarchical_label {q(net)} (shape {port_shape(self.name, net)}) '
                              f'(at {f(x)} {f(y)} {ang}) (fields_autoplaced yes) '
                              f'(effects (font (size 1.27 1.27)) (justify {just})) (uuid {q(uid())}))')
        else:
            self.items.append(f'(label {q(net)} (at {f(x)} {f(y)} {ang}) (fields_autoplaced yes) '
                              f'(effects (font (size 1.27 1.27)) (justify {just} bottom)) (uuid {q(uid())}))')

    def place(self, p, X, Y):
        s = Symbol(p)
        self.libs[s.name] = s.sexpr(True)
        ref = p['ref']
        virtual = p.get('virtual', False)
        hw = s.w / 2
        body = (X - hw, Y - s.top, X + hw, Y - s.bot)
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
        o.append(f'(instances (project {q(PROJECT)} (path {q(self.path)} (reference {q(ref)}) (unit 1))))')
        o.append(')')
        self.syms.append('\n  '.join(o))
        for pn, (px, py, rot) in s.pins.items():
            ex, ey = X + px, Y - py
            net = p['pins'].get(pn)
            if net is None:
                self.claim(ex, ey, f'NC:{ref}.{pn}', ref)
                self.items.append(f'(no_connect (at {f(ex)} {f(ey)}) (uuid {q(uid())}))')
                continue
            d = -1 if rot == 0 else 1
            lx = ex + d * STUB
            self.claim(ex, ey, net, ref)
            self.wire((ex, ey), (lx, ey))
            self.endpoint(net, lx, ey, 'left' if d < 0 else 'right', ref)
        return body

    def render(self, uuid, title, comments, root=False, extra=''):
        cm = ''.join(f' (comment {i + 1} {q(c)})' for i, c in enumerate(comments))
        libs = '\n '.join(self.libs.values())
        tail = ' (sheet_instances (path "/" (page "1")))' if root else ''
        return (f'(kicad_sch (version 20250610) (generator "fieldcomm_gen") (generator_version "10.0")\n'
                f' (uuid {q(uuid)})\n (paper "A3")\n'
                f' (title_block (title {q(title)}) (date {q(TODAY)}) (rev {q(REV)}) (company {q(COMPANY)}){cm})\n'
                f' (lib_symbols\n {libs}\n )\n'
                + '\n'.join(self.syms) + '\n' + '\n'.join(self.items) + '\n' + extra +
                f'{tail}\n (embedded_fonts no)\n)\n')


PAGE = {sh['name']: int(sh['page']) for sh in D.SHEETS}


def label_w(net):
    if net is None:
        return 1.0
    if net in D.POWER_NETS:
        return 4.0
    return len(net) * 1.05 + (4.0 if net in PORT_NETS else 1.0)


def extents(p):
    """Left / right reach of a part from its centre: body + pin + stub + label."""
    s = Symbol(p)
    hw = s.w / 2 + G + STUB
    L = max([label_w(p['pins'].get(x)) for x in s.left if x] + [0]) + (hw if s.left else s.w / 2)
    R = max([label_w(p['pins'].get(x)) for x in s.right if x] + [0]) + (hw if s.right else s.w / 2)
    ref_w = len(p['value']) * 0.55
    return max(L, ref_w, 6), max(R, ref_w, 6), s


def build_subsheet(sh, root_uuid, block_uuid):
    S = Sheet(sh['name'], f'/{root_uuid}/{block_uuid}')
    xcur = 20.32
    for col in sh['columns']:
        ext = [extents(PARTS[r]) for _, refs in col for r in refs]
        L = max(e[0] for e in ext) + 2.54
        R = max(e[1] for e in ext) + 2.54
        X = snap(xcur + L)
        y = 30.48
        for title, refs in col:
            y0 = y
            y += 3 * G
            for r in refs:
                p = PARTS[r]
                s = Symbol(p)
                Y = snap(y - s.top + 2 * G)
                body = S.place(p, X, Y)
                for b in S.boxes:
                    pass
                y = Y - s.bot + 3 * G
            S.box(X - L, y0, X + R, y, title)
            y += 2 * G
        xcur = X + R + 7.62
    return S


def build():
    os.makedirs(OUT, exist_ok=True)
    for old in os.listdir(OUT):
        if old.endswith('.kicad_sch'):
            os.remove(os.path.join(OUT, old))
    root_uuid = uid()
    blocks = {sh['name']: uid() for sh in D.SHEETS}
    all_libs = {}
    for sh in D.SHEETS:
        S = build_subsheet(sh, root_uuid, blocks[sh['name']])
        all_libs.update({k: v for k, v in S.libs.items()})
        open(os.path.join(OUT, sh['file']), 'w', encoding='utf-8', newline='\n').write(
            S.render(uid(), sh['title'], sh['comments']))

    # ---------------- root: one block per sheet, pins wired to labels
    R = Sheet('ROOT', f'/{root_uuid}')
    blk_txt = []
    for sh in D.SHEETS:
        name = sh['name']
        bx, by, bw = D.ROOT_BLOCKS[name]
        ports = sorted((n for n in PORT_NETS if name in NET_SHEETS[n]), key=natural)

        def side(n):
            sheets = NET_SHEETS[n]
            if name == D.MCU_SHEET:
                return 'left' if 'Power_Supply' in sheets else 'right'
            if name == 'Power_Supply':
                return 'right'
            if name == 'Connectors_Headers':
                return 'left'
            return 'left' if D.MCU_SHEET in sheets else 'right'
        left = [n for n in ports if side(n) == 'left']
        right = [n for n in ports if side(n) == 'right']
        bh = G * (max(len(left), len(right)) + 2)
        o = [f'(sheet (at {f(bx)} {f(by)}) (size {f(bw)} {f(bh)}) (exclude_from_sim no) (in_bom yes) '
             f'(on_board yes) (dnp no) (fields_autoplaced yes) (stroke (width 0.1524) (type solid)) '
             f'(fill (color 255 255 194 1)) (uuid {q(blocks[name])})',
             f'(property "Sheetname" {q(name)} (at {f(bx)} {f(by - 0.7)} 0) '
             f'(effects (font (size 1.524 1.524) (bold yes)) (justify left bottom)))',
             f'(property "Sheetfile" {q(sh["file"])} (at {f(bx)} {f(by + bh + 0.7)} 0) '
             f'(effects (font (size 1.27 1.27)) (justify left top)))']
        for lst, sd in ((left, 'left'), (right, 'right')):
            y = by + 2 * G
            for n in lst:
                x = bx if sd == 'left' else bx + bw
                o.append(f'(pin {q(n)} {port_shape(name, n)} (at {f(x)} {f(y)} {180 if sd == "left" else 0}) '
                         f'(uuid {q(uid())}) (effects (font (size 1.27 1.27)) (justify {"left" if sd == "left" else "right"})))')
                ex = x - 7.62 if sd == 'left' else x + 7.62
                R.claim(x, y, n, name)
                R.claim(ex, y, n, name)
                R.wire((x, y), (ex, y))
                ang, just = (180, 'right') if sd == 'left' else (0, 'left')
                R.items.append(f'(label {q(n)} (at {f(ex)} {f(y)} {ang}) (fields_autoplaced yes) '
                               f'(effects (font (size 1.27 1.27)) (justify {just} bottom)) (uuid {q(uid())}))')
                y += G
        o.append(f'(instances (project {q(PROJECT)} (path {q("/" + root_uuid)} (page {q(sh["page"])}))))')
        o.append(')')
        blk_txt.append('\n  '.join(o))
        if by + bh > A3[1] - 40:
            raise SystemExit(f'root block {name} runs off the sheet')
    R.text('CY8C4147 CAN / LIN field board - block diagram (open a block to see its sheet)', 20.32, 20.32, 2.54, True)
    R.text('+5V, GND and VBAT are global power nets on every sheet.  Sheet pins show signal direction '
           'as seen from each block.', 20.32, 27.94, 1.27)
    R.text('Blocks: Power_Supply -> MCU <-> CAN / LIN -> Connectors_Headers (field bus J2 + main headers J4-J6)',
           20.32, 31.75, 1.27)
    root_txt = R.render(root_uuid, 'CY8C4147 CAN / LIN Field Board - top level',
                        ('PSoC 4100S Plus CY8C4147LQS-S473 | TLE9351BVSJ CAN | TLE7259-3GE LIN | TLS850C2TE V50',
                         '[DS] = datasheet value, [J] = engineering judgement (part Description field)'),
                        root=True, extra='\n'.join(blk_txt) + '\n')
    open(os.path.join(OUT, PROJECT + '.kicad_sch'), 'w', encoding='utf-8', newline='\n').write(root_txt)

    syms = {}
    for p in D.PARTS:
        s = Symbol(p)
        syms[s.name] = s.sexpr(False)
    libtxt = ('(kicad_symbol_lib (version 20251024) (generator "fieldcomm_gen") (generator_version "10.0")\n '
              + '\n '.join(list(syms.values()) + [power_sym(n, False) for n in D.POWER_NETS]) + '\n)\n')
    open(os.path.join(OUT, LIB + '.kicad_sym'), 'w', encoding='utf-8', newline='\n').write(libtxt)
    open(os.path.join(OUT, 'sym-lib-table'), 'w', newline='\n').write(
        f'(sym_lib_table (version 7)\n  (lib (name "{LIB}")(type "KiCad")(uri "${{KIPRJMOD}}/{LIB}.kicad_sym")(options "")(descr "Generated"))\n)\n')
    pro = os.path.join(OUT, PROJECT + '.kicad_pro')
    if not os.path.exists(pro):
        json.dump({'meta': {'filename': PROJECT + '.kicad_pro', 'version': 3}}, open(pro, 'w'), indent=2)
    real = [p for p in D.PARTS if not p.get('virtual')]
    print(f'OK: {len(D.SHEETS)} block sheets + root, {len(real)} parts, {len(PORT_NETS)} inter-sheet nets')
    for sh in D.SHEETS:
        n = sum(1 for x in PORT_NETS if sh['name'] in NET_SHEETS[x])
        print(f'   {sh["name"]:20} {sh["file"]:30} ports {n}')


if __name__ == '__main__':
    build()

"""
CY8C4147 CAN/LIN field board - schematic source of truth.

Every pin of every part is listed here with the net it connects to.
build.py turns this into a KiCad 10 project; check.py proves the exported
netlist matches this file.  Edit HERE, then rebuild.

Provenance tags in the 'note' column:
  [DS]  value/pin taken from the part's datasheet (listed in DATASHEETS)
  [J]   engineering judgement - review before release
"""

DATASHEETS = {
    'U2': 'Infineon 002-20072 Rev *Q (2023-11-13) Automotive PSoC 4100S Plus, Table 2 40-pin QFN; '
          'pin functions from mtb-pdl-cat2 gpio_psoc4100sp_40_qfn_2.h',
    'U1': 'Infineon TLS850C2TE V50 datasheet Rev 1.01 (2024-11-07), section 2.2',
    'U3': 'Infineon TLE9351BVSJ datasheet Rev 1.02 (2025-12-18), Table 1',
    'U4': 'Infineon TLE7259-3 datasheet Rev 1.0 (2013-08-13), section 3.2',
}

NC = None   # pin left unconnected (gets a no-connect flag)

FP = {
    'R0603': 'Resistor_SMD:R_0603_1608Metric',
    'R0805': 'Resistor_SMD:R_0805_2012Metric',
    'R1206': 'Resistor_SMD:R_1206_3216Metric',
    'C0603': 'Capacitor_SMD:C_0603_1608Metric',
    'C0805': 'Capacitor_SMD:C_0805_2012Metric',
    'C1206': 'Capacitor_SMD:C_1206_3216Metric',
    'SOD123': 'Diode_SMD:D_SOD-123',
    'SOD323': 'Diode_SMD:D_SOD-323',
    'SOT23': 'Package_TO_SOT_SMD:SOT-23',
    'SO8': 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm',
    'QFN40': 'Package_DFN_QFN:QFN-40-1EP_6x6mm_P0.5mm_EP4.6x4.6mm',
    'TO252_5': 'Package_TO_SOT_SMD:TO-252-5_TabPin3',
    'XTAL3225': 'Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm',
    'TB3': 'Connector_Phoenix_MSTB:PhoenixContact_MSTBA_2,5_3-G-5,08_1x03_P5.08mm_Horizontal',
    'TB4': 'Connector_Phoenix_MSTB:PhoenixContact_MSTBA_2,5_4-G-5,08_1x04_P5.08mm_Horizontal',
    'H2x10': 'Connector_PinHeader_2.54mm:PinHeader_2x10_P2.54mm_Vertical',
    'H2x8': 'Connector_PinHeader_2.54mm:PinHeader_2x08_P2.54mm_Vertical',
    'H2x6': 'Connector_PinHeader_2.54mm:PinHeader_2x06_P2.54mm_Vertical',
    'SWD10': 'Connector_PinHeader_1.27mm:PinHeader_2x05_P1.27mm_Vertical_SMD',
    'JMP2': 'Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical',
    'MH': 'MountingHole:MountingHole_3.2mm_M3',
}


def two(ref, kind, value, fp, n1, n2, note='', dnp=False, mpn=''):
    """2-pin part. kind: R, C, D (pin1=A, pin2=K), JMP."""
    return dict(ref=ref, sym=kind, value=value, fp=FP[fp], note=note, dnp=dnp, mpn=mpn,
                pins={'1': n1, '2': n2})


# ---------------------------------------------------------------- MCU pins
# (pin number, pin name, net). Board functions per rev C pin map.
MCU_PINS = [
    ('1', 'P2.3', 'VBAT_SNS'), ('2', 'P2.4', 'P2_4'), ('3', 'P2.5', 'P2_5'),
    ('4', 'P2.6', 'P2_6'), ('5', 'P2.7', 'P2_7'), ('6', 'P6.0', 'CAN_STB'),
    ('7', 'P6.1', 'CAN_RXD'), ('8', 'P6.2', 'CAN_TXD'), ('9', 'VSSD', 'GND'),
    ('10', 'P3.0', 'LIN_RXD'), ('11', 'P3.1', 'LIN_TXD'), ('12', 'P3.2/SWDIO', 'SWDIO'),
    ('13', 'P3.3/SWCLK', 'SWCLK'), ('14', 'P3.4', 'LIN_EN'), ('15', 'P3.5', 'IGN_WAKE'),
    ('16', 'P3.6', 'P3_6'), ('17', 'P3.7', 'P3_7'), ('18', 'P4.0', 'P4_0'),
    ('19', 'P4.1', 'P4_1'), ('20', 'P4.2', 'P4_2'), ('21', 'P4.3', 'P4_3'),
    ('22', 'P0.0', 'P0_0'), ('23', 'P0.1', 'P0_1'), ('24', 'P0.2', 'P0_2'),
    ('25', 'P0.3', 'P0_3'), ('26', 'P0.4', 'P0_4'), ('27', 'P0.5', 'P0_5'),
    ('28', 'P0.6/ECO_IN', 'ECO_IN'), ('29', 'P0.7/ECO_OUT', 'ECO_OUT'), ('30', 'XRES', 'XRES'),
    ('31', 'VCCD', 'VCCD'), ('32', 'VSSD', 'GND'), ('33', 'VDD', '+5V'),
    ('34', 'VSSA', 'GND'), ('35', 'P1.0', 'P1_0'), ('36', 'P1.1', 'P1_1'),
    ('37', 'P1.2', 'P1_2'), ('38', 'P1.3', 'P1_3'), ('39', 'P1.4', 'P1_4'),
    ('40', 'P1.7/VREF', 'P1_7'), ('41', 'EPAD', 'GND'),
]


def mcu_type(name):
    if name in ('VDD',):
        return 'power_in'
    if name.startswith('VSS') or name == 'EPAD':
        return 'power_in'
    if name == 'VCCD':
        return 'power_out'
    if name == 'XRES':
        return 'input'
    return 'bidirectional'


# Symbol pin layout for U2: left = supplies + ports 0/1/2, right = ports 3/4/6
U2_LEFT = ['33', '31', '30', '28', '29', None, '22', '23', '24', '25', '26', '27', None,
           '35', '36', '37', '38', '39', '40', None, '1', '2', '3', '4', '5', None,
           '9', '32', '34', '41']
U2_RIGHT = ['10', '11', '12', '13', '14', '15', '16', '17', None,
            '18', '19', '20', '21', None, '6', '7', '8']

PARTS = []

# ================================================================ POWER
PARTS += [
    dict(ref='J1', sym='TB3', value='VBAT / IGN / GND', fp=FP['TB3'], note='[J] 5.08 mm pluggable, Phoenix MSTBA 2,5/3-G',
         pins={'1': 'VBAT', '2': 'IGN', '3': 'GND'},
         pinnames={'1': 'VBAT', '2': 'IGN', '3': 'GND'}),
    two('C1', 'C', '4.7uF 50V X7R', 'C1206', 'VBAT', 'GND', '[DS] CI1 input cap (value [J])'),
    two('C2', 'C', '100nF 50V X7R', 'C0603', 'VBAT', 'GND', '[DS] CI2 close to pin I'),
    dict(ref='U1', sym='TLS850', value='TLS850C2TE V50', fp=FP['TO252_5'], mpn='TLS850C2TEV50ATMA1',
         note='[DS] 5 V 500 mA LDO, no enable; tab = GND', pins={'1': 'VBAT', '2': 'LDO_D', '3': 'GND', '4': 'XRES', '5': '+5V'}),
    two('C3', 'C', '100nF', 'C0603', 'LDO_D', 'GND', '[DS] CD = 100 nF -> datasheet default reset delay'),
    two('C4', 'C', '10uF 10V X7R', 'C0805', '+5V', 'GND', '[DS] CQ >= 1 uF, ESR <= 50 ohm (value [J])'),
    two('C5', 'C', '100nF', 'C0603', '+5V', 'GND', '[J] HF decoupling at LDO output'),
    dict(ref='#FLG1', sym='FLAG', value='PWR_FLAG', fp='', pins={'1': 'VBAT'}, virtual=True),
    dict(ref='#FLG2', sym='FLAG', value='PWR_FLAG', fp='', pins={'1': 'GND'}, virtual=True),
]

# ================================================================ SENSE
PARTS += [
    two('R7', 'R', '100k', 'R0603', 'IGN', 'IGN_WAKE', '[J] 100k limits GPIO injection < 0.5 mA up to ~55 V'),
    two('R8', 'R', '33k', 'R0603', 'IGN_WAKE', 'GND', '[J] 14 V -> 3.47 V'),
    two('C15', 'C', '100nF', 'C0603', 'IGN_WAKE', 'GND', '[J] filter, tau 2.5 ms'),
    two('R9', 'R', '100k', 'R0603', 'VBAT', 'VBAT_SNS', '[J] same divider as IGN'),
    two('R10', 'R', '33k', 'R0603', 'VBAT_SNS', 'GND', '[J] 16 V -> 3.97 V at SAR'),
    two('C16', 'C', '100nF', 'C0603', 'VBAT_SNS', 'GND', '[J] SAR sample-and-hold reservoir'),
]

# ================================================================ MCU
PARTS += [
    dict(ref='U2', sym='MCU', value='CY8C4147LQS-S473', fp=FP['QFN40'], mpn='CY8C4147LQS-S473',
         note='[DS] PSoC 4100S Plus, VDD = 5 V (Mode 1)',
         pins={p: n for p, _, n in MCU_PINS}, pinnames={p: nm for p, nm, _ in MCU_PINS}),
    two('C6', 'C', '1uF', 'C0603', '+5V', 'GND', '[DS] VDD bypass 1 uF'),
    two('C7', 'C', '100nF', 'C0603', '+5V', 'GND', '[DS] VDD bypass 0.1 uF'),
    two('C8', 'C', '100nF', 'C0603', 'VCCD', 'GND', '[DS] VCCD 0.1 uF X5R, nothing else on VCCD'),
    dict(ref='Y1', sym='XTAL4', value='16MHz', fp=FP['XTAL3225'], note='[J] 3225, CL 8 pF class; ECO 4-33 MHz [DS]',
         pins={'1': 'ECO_IN', '2': 'GND', '3': 'ECO_OUT', '4': 'GND'}),
    two('C9', 'C', '12pF C0G', 'C0603', 'ECO_IN', 'GND', '[J] set from crystal CL'),
    two('C10', 'C', '12pF C0G', 'C0603', 'ECO_OUT', 'GND', '[J] set from crystal CL'),
    two('R1', 'R', '0R', 'R0603', 'ECO_IN', 'P0_6_HDR', '[J] DNP: keeps header stub off the oscillator', dnp=True),
    two('R2', 'R', '0R', 'R0603', 'ECO_OUT', 'P0_7_HDR', '[J] DNP: keeps header stub off the oscillator', dnp=True),
]

# ================================================================ DEBUG
PARTS += [
    dict(ref='J3', sym='SWD10', value='SWD 10-pin 1.27', fp=FP['SWD10'], note='[J] ARM Cortex 10-pin',
         pins={'1': '+5V', '2': 'SWDIO', '3': 'GND', '4': 'SWCLK', '5': 'GND', '6': NC, '7': NC,
               '8': NC, '9': 'GND', '10': 'XRES'},
         pinnames={'1': 'VTref', '2': 'SWDIO', '3': 'GND', '4': 'SWCLK', '5': 'GND', '6': 'SWO',
                   '7': 'KEY', '8': 'NC', '9': 'GNDDet', '10': 'nRESET'}),
]

# ================================================================ CAN
PARTS += [
    dict(ref='U3', sym='TLE9351', value='TLE9351BVSJ', fp=FP['SO8'], mpn='TLE9351BVSJXUMA1',
         note='[DS] CAN transceiver; STB internal pull-up = standby until MCU drives low',
         pins={'1': 'CAN_TXD', '2': 'GND', '3': '+5V', '4': 'CAN_RXD', '5': '+5V', '6': 'CAN_L',
               '7': 'CAN_H', '8': 'CAN_STB'}),
    two('C11', 'C', '1uF', 'C0603', '+5V', 'GND', '[DS] VCC 1 uF'),
    two('C12', 'C', '100nF', 'C0603', '+5V', 'GND', '[DS] VIO 100 nF'),
    two('R3', 'R', '120R', 'R0805', 'CAN_H', 'CAN_TERM', '[J] bus termination'),
    two('JP1', 'JMP', 'CAN_TERM', 'JMP2', 'CAN_TERM', 'CAN_L', '[J] fit = end-of-line node'),
    dict(ref='D1', sym='ESD3', value='PESD2CAN', fp=FP['SOT23'], mpn='PESD2CAN,215', note='[J] CAN ESD (Nexperia)',
         pins={'1': 'CAN_H', '2': 'CAN_L', '3': 'GND'}),
]

# ================================================================ LIN
PARTS += [
    dict(ref='U4', sym='TLE7259', value='TLE7259-3GE', fp=FP['SO8'], mpn='TLE72593GEXUMA3',
         note='[DS] LIN transceiver; EN has internal pull-down; INH unused',
         pins={'1': 'LIN_RXD', '2': 'LIN_EN', '3': 'LIN_WK', '4': 'LIN_TXD', '5': 'GND', '6': 'LIN',
               '7': 'LIN_VS', '8': NC}),
    two('D2', 'D', '1N4148W', 'SOD123', 'VBAT', 'LIN_VS', '[DS] reverse diode in VS supply'),
    two('C13', 'C', '100nF 50V', 'C0603', 'LIN_VS', 'GND', '[J] VS decoupling'),
    two('R4', 'R', '4.7k', 'R0603', '+5V', 'LIN_RXD', '[DS] RxD needs external pull-up'),
    two('R5', 'R', '33k', 'R0603', 'LIN_VS', 'LIN_WK', '[J] local wake unused - hold WK high'),
    two('JP2', 'JMP', 'LIN_MASTER', 'JMP2', 'LIN_VS', 'LIN_M1', '[DS] fit = master (1k + diode to VS)'),
    two('D3', 'D', '1N4148W', 'SOD123', 'LIN_M1', 'LIN_M2', '[DS] master termination diode'),
    two('R6', 'R', '1k 0.25W', 'R1206', 'LIN_M2', 'LIN', '[DS] master pull-up ~1k'),
    two('C14', 'C', '220pF 50V', 'C0603', 'LIN', 'GND', '[J] slave value; master nodes often 1 nF'),
    dict(ref='D4', sym='ESD2', value='PESD1LIN', fp=FP['SOD323'], mpn='PESD1LIN,115', note='[J] LIN ESD (Nexperia)',
         pins={'1': 'LIN', '2': 'GND'}),
    dict(ref='#FLG3', sym='FLAG', value='PWR_FLAG', fp='', pins={'1': 'LIN_VS'}, virtual=True),
]

# ================================================================ CONNECTORS / HEADERS
PARTS += [
    dict(ref='J2', sym='TB4', value='CAN / LIN bus', fp=FP['TB4'], note='[J] 5.08 mm pluggable, Phoenix MSTBA 2,5/4-G',
         pins={'1': 'CAN_H', '2': 'CAN_L', '3': 'LIN', '4': 'GND'},
         pinnames={'1': 'CAN_H', '2': 'CAN_L', '3': 'LIN', '4': 'GND'}),
]

J4 = [('P0.0', 'P0_0'), ('P0.1', 'P0_1'), ('P0.2', 'P0_2'), ('P0.3', 'P0_3'), ('P0.4', 'P0_4'),
      ('P0.5', 'P0_5'), ('P0.6*', 'P0_6_HDR'), ('P0.7*', 'P0_7_HDR'), ('P1.0', 'P1_0'), ('P1.1', 'P1_1'),
      ('P1.2', 'P1_2'), ('P1.3', 'P1_3'), ('P1.4', 'P1_4'), ('P1.7', 'P1_7'), ('5V', '+5V'),
      ('5V', '+5V'), ('GND', 'GND'), ('GND', 'GND'), ('VBAT', 'VBAT'), ('GND', 'GND')]
J5 = [('P2.3 VBAT_SNS', 'VBAT_SNS'), ('P2.4', 'P2_4'), ('P2.5', 'P2_5'), ('P2.6', 'P2_6'), ('P2.7', 'P2_7'),
      ('P3.0 LIN_RX', 'LIN_RXD'), ('P3.1 LIN_TX', 'LIN_TXD'), ('P3.2 SWDIO', 'SWDIO'),
      ('P3.3 SWCLK', 'SWCLK'), ('P3.4 LIN_EN', 'LIN_EN'), ('P3.5 IGN', 'IGN_WAKE'), ('P3.6', 'P3_6'),
      ('P3.7', 'P3_7'), ('XRES', 'XRES'), ('5V', '+5V'), ('GND', 'GND')]
J6 = [('P4.0', 'P4_0'), ('P4.1', 'P4_1'), ('P4.2', 'P4_2'), ('P4.3', 'P4_3'), ('P6.0 CAN_STB', 'CAN_STB'),
      ('P6.1 CAN_RX', 'CAN_RXD'), ('P6.2 CAN_TX', 'CAN_TXD'), ('5V', '+5V'), ('GND', 'GND'),
      ('VBAT', 'VBAT'), ('GND', 'GND'), ('GND', 'GND')]
for ref, rows, fp, val in (('J4', J4, 'H2x10', 'Ports 0+1'), ('J5', J5, 'H2x8', 'Ports 2+3'),
                           ('J6', J6, 'H2x6', 'Ports 4+6')):
    PARTS.append(dict(ref=ref, sym='HDR2x%d' % (len(rows) // 2), value=val, fp=FP[fp],
                      note='[J] 2.54 mm main header', pins={str(i + 1): n for i, (_, n) in enumerate(rows)},
                      pinnames={str(i + 1): nm for i, (nm, _) in enumerate(rows)}))

PARTS += [dict(ref='H%d' % i, sym='MH', value='M3', fp=FP['MH'], pins={}, note='[J] mounting hole',
               no_bom=True) for i in range(1, 5)]

# ================================================================ hierarchy (block-wise, e-bike style)
# Nets drawn with global power symbols on every sheet (never become sheet ports)
POWER_NETS = ('+5V', 'GND', 'VBAT')

# One sheet per functional block. columns -> groups (dashed box + title) -> parts.
# Any non-power net used on more than one sheet becomes a hierarchical port.
MCU_SHEET = 'MCU'
SHEETS = [
    dict(name='Power_Supply', file='power_supply.kicad_sch', page='2',
         title='Power supply - 12 V input, 5 V LDO, IGN / VBAT sense',
         comments=('U1 TLS850C2TE V50: 5 V / 500 mA, always-on, RO drives MCU XRES',
                   'No input protection (senior review decision, rev B)'),
         columns=[[('J1  12 V input', ['J1', 'C1', 'C2', '#FLG1', '#FLG2'])],
                  [('5 V LDO  TLS850C2TE V50', ['U1', 'C3', 'C4', 'C5'])],
                  [('IGN wake divider', ['R7', 'R8', 'C15']),
                   ('VBAT sense divider (SAR P2.3)', ['R9', 'R10', 'C16'])]]),
    dict(name='MCU', file='mcu_cy8c4147.kicad_sch', page='3',
         title='MCU - CY8C4147LQS-S473 (PSoC 4100S Plus), 16 MHz ECO, SWD',
         comments=('Pinout: Infineon 002-20072 Rev *Q Table 2 (40-pin QFN)',
                   'Pin functions: mtb-pdl-cat2 gpio_psoc4100sp_40_qfn_2.h'),
         columns=[[('U2  CY8C4147LQS-S473', ['U2'])],
                  [('VDD / VCCD decoupling', ['C6', 'C7', 'C8']),
                   ('16 MHz ECO (P0.6 / P0.7)', ['Y1', 'C9', 'C10']),
                   ('ECO pins to header (DNP 0R)', ['R1', 'R2'])],
                  [('SWD debug', ['J3'])]]),
    dict(name='CAN', file='can_tle9351.kicad_sch', page='4',
         title='CAN 2.0B - TLE9351BVSJ transceiver',
         comments=('PSoC 4100S Plus CAN block is classic CAN 2.0B (no FD)',
                   'JP1 fitted = 120 R end-of-line termination'),
         columns=[[('U3  TLE9351BVSJ', ['U3', 'C11', 'C12'])],
                  [('Termination + ESD', ['R3', 'JP1', 'D1'])]]),
    dict(name='LIN', file='lin_tle7259.kicad_sch', page='5',
         title='LIN - TLE7259-3GE transceiver (master / slave by JP2)',
         comments=('JP2 fitted + master firmware = LIN master; removed + slave firmware = slave',
                   'Break: Cy_SCB_UART_SendBreakBlocking on SCB1 (P3.0 / P3.1)'),
         columns=[[('U4  TLE7259-3GE', ['U4', 'R4', 'R5'])],
                  [('VS supply (reverse diode)', ['D2', 'C13', '#FLG3'])],
                  [('Master termination (JP2)', ['JP2', 'D3', 'R6']),
                   ('Bus filter + ESD', ['C14', 'D4'])]]),
    dict(name='Connectors_Headers', file='connectors_headers.kicad_sch', page='6',
         title='Connectors - field bus J2, main headers J4-J6, mounting',
         comments=('J4 Ports 0+1, J5 Ports 2+3 + XRES, J6 Ports 4+6; 5 V / GND / VBAT on each',
                   'Board-used pins stay on the headers for probing'),
         columns=[[('J2  field bus (5.08 mm)', ['J2']), ('Mounting holes', ['H1', 'H2', 'H3', 'H4'])],
                  [('J4  Ports 0 + 1', ['J4'])],
                  [('J5  Ports 2 + 3', ['J5']), ('J6  Ports 4 + 6', ['J6'])]]),
]

# Port shape forced where pin types alone can't say it (passive dividers driving the MCU)
PORT_SHAPE = {('Power_Supply', 'IGN_WAKE'): 'output', ('Power_Supply', 'VBAT_SNS'): 'output'}

# Root sheet: where each block sits (x, y, width) in mm
ROOT_BLOCKS = {'Power_Supply': (40.64, 50.8, 40.64), 'MCU': (149.86, 50.8, 45.72),
               'CAN': (269.24, 50.8, 40.64), 'LIN': (269.24, 120.65, 40.64),
               'Connectors_Headers': (350.52, 50.8, 40.64)}

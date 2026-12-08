# CY8C4147 CAN LIN Board

A CAN 2.0B / LIN communication node used for debugging in the field and for sending commands to pump and light edge nodes. The board drives no loads itself. Every MCU pin goes out to the main headers.

**View the block diagram:** https://kumarwtlocalsanchit-wq.github.io/CY8C4147-CAN-LIN-Board/

## Folder layout

| Folder | Contents |
|---|---|
| `document/` | `block_diagram.html` (the page above); `reference/` holds Infineon PDL headers used for the pin map. Vendor datasheets sit in `document/datasheets/` locally and are not pushed. |
| `hardware/gen/` | `design.py` is the source of truth (every pin and net). `build.py` generates the KiCad project; `check.py` proves the netlist matches and runs ERC. |
| `hardware/kicad/` | Generated KiCad 10 project: root sheet + 5 block sheets, symbol library, schematic PDF, BOM.csv, ERC summary. |
| `software/` | Firmware (not started). |

Rebuild after editing `design.py`:

```
"C:\Program Files\KiCad\10.0\bin\python.exe" hardware\gen\build.py
"C:\Program Files\KiCad\10.0\bin\python.exe" hardware\gen\check.py
```

## Parts

| Block | Part |
|---|---|
| MCU | CY8C4147LQS-S473 (PSoC 4100S Plus, Cortex-M0+ 48 MHz, CAN 2.0B, 40-QFN, 34 GPIO, 4 SCB) |
| Clock | 16 MHz ECO crystal (CAN + LIN master accuracy) |
| LDO | TLS850C2TE V50 (5 V / 500 mA, always-on) |
| CAN transceiver | TLE9351BVSJ |
| LIN transceiver | TLE7259-3GE, master by jumper JP2 (1 kΩ + diode) and master firmware |
| Debug | 10-pin Cortex SWD header |
| Headers | J4 Ports 0+1 (2×10), J5 Ports 2+3 + XRES (2×8), J6 Ports 4+6 (2×6) |
| Field connectors | J1 VBAT/IGN/GND, J2 CAN_H/CAN_L/LIN/GND, 5.08 mm pluggable |

## Revision history

- **Schematic C2:** schematic made block-wise (hierarchical), using the same conventions as the e-bike project. Root block diagram plus Power_Supply, MCU, CAN, LIN and Connectors_Headers sheets; each block is grouped in a titled box; inter-sheet signals use hierarchical pins with direction. Circuit unchanged from C1; netlist matches design.py; ERC 0 errors, 0 warnings.
- **Schematic C1:** KiCad 10 schematic generated; 47 parts; netlist matches design.py; ERC 0 errors, 0 warnings.
- **Rev C:** pin mux and header plan; 16 MHz ECO crystal; CAN found to be 2.0B only (decided: keep, use listen-only on FD networks); LIN master/slave by jumper + separate firmware; no input protection (senior decision).
- **Rev B:** after senior review. Removed input protection, the USB-UART bridge, RS-485, the OLED, LEDs and buttons. All pins now go to the main headers.
- **Rev A:** first draft with USB, RS-485, OLED, LEDs and buttons.

## Open items

1. Visual review of the schematic in KiCad; values tagged `[J]` (engineering judgement) need sign-off.
2. Confirm the 16 MHz crystal's load capacitance, then set C9/C10.
3. Confirm the PLL input range accepts 16 MHz (datasheet lookup).
4. LDO thermal check at 14 V in.
5. PCB layout.

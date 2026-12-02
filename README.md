# CY8C4147 CAN LIN Board

A CAN-FD / LIN communication node used for debugging in the field and for sending commands to pump and light edge nodes. The board drives no loads itself. Every MCU pin goes out to the main headers.

**View the block diagram:** open `index.html` through GitHub Pages (the link is in the repo's About section).

## Current revision: C (draft)

| Block | Part |
|---|---|
| MCU | CY8C4147LQS-S473 (PSoC 4100S Plus, Cortex-M0+, CAN 2.0B, 40-QFN, 34 GPIO, 4 SCB) |
| LDO | TLS850C2TE V50 (5 V / 500 mA, always-on) |
| CAN FD transceiver | TLE9351BVSJ |
| LIN transceiver | TLE7259-3GE |
| Debug | 10-pin Cortex SWD header |
| Headers | All 34 GPIO + XRES, VBAT, 5 V, GND on 2.54 mm headers |

## Revision history

- **Rev C (draft):** pin mux and header plan; ECO crystal added; found CAN is 2.0B only.
- **Rev B:** after senior review. Removed input protection, the USB-UART bridge, RS-485, the OLED, LEDs and buttons. All pins now go to the main headers.
- **Rev A:** first draft with USB, RS-485, OLED, LEDs and buttons.

## Open items

1. Pin mux in Device Configurator, then the header pin plan.
2. Minimum input protection (a DNP reverse-polarity diode footprint?).
3. Whether to use the TLE7259 WK / INH pins.
4. Field connector types for J1 and J2.
5. LDO thermal check.
6. Fail-safe behaviour when CAN goes silent.

# Bill of Materials

| Quantity | Part | Purpose / notes |
| ---: | --- | --- |
| 1 | Raspberry Pi | Main controller and audio host |
| 1 | SparkFun Qwiic Joystick | Controls star/servo motion; Qwiic/I2C |
| 1 | Qwiic rotary encoder | Volume control; expected address `0x36` |
| 4 | SparkFun Qwiic Button | Four notes and four illuminated ornaments |
| 1 | APDS-9960 | Detects Santa using proximity; Qwiic/I2C |
| 1 | SparkFun Qwiic OLED 0.91 in, 128 × 32 | Instructions and sequence display |
| 1 | 9 g micro servo | Moves laser-cut star |
| 1 | USB speaker | Notes and final song |
| 1 | Regulated 5 V servo supply | Prevents servo current from destabilizing Pi |
| 1 set | Qwiic cables | Daisy-chain I2C components where supported |
| 1 set | Jumper wires / breadboard | Power and GPIO distribution |
| 1 | Raspberry Pi power supply | Pi power |
| 1 sheet | 3 mm sheet material | Tree and enclosure |
| 1 small sheet | Acrylic | Single-layer engraved project nameplate |
| 1 | 3D-printed Santa | Removable start token, 50 mm tall, 25 mm base |
| 1 set | M2/M2.5/M3 hardware and spacers | Match actual boards before assembly |
| As needed | Hot glue, paint, paper, cotton | Assembly and decoration |

## Electrical notes

- All grounds must be connected together.
- Connect Qwiic devices only to compatible 3.3 V I2C/Qwiic ports.
- Power the servo from a regulated external 5 V supply and connect its signal to the configured Raspberry Pi GPIO.
- The standalone test uses GPIO18 (physical pin 12) for the servo signal.
- Run `i2cdetect -y 1` to confirm devices before starting the final program.
- Confirm every device address because multiple identical Qwiic buttons may require address configuration or an I2C multiplexer.


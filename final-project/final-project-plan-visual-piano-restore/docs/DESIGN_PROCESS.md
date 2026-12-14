# Design Process

## Initial concept: visual piano

The initial proposal was a seven-key physical piano. Each key would play one note and create a corresponding color and shape in Pygame. A distance sensor would change visual size, a rotary encoder would change pitch and shape, and a light sensor would change brightness and volume.

This concept established the project’s central idea—connecting sound, color, and physical input—but depended heavily on a computer screen.

## Prototype 1: keyboard and sensor testing

Because the physical buttons had not yet arrived, computer keys temporarily represented the piano keys. We connected and tested:

- SparkFun Qwiic Joystick at I2C address `0x20`
- Qwiic rotary encoder at I2C address `0x36`
- VCNL4040 ambient-light sensor at I2C address `0x60`
- USB audio output

The Raspberry Pi served a browser interface to a laptop. This allowed fast testing of audio, sensor readings, volume, shape changes, and object placement.

## Prototype 2: Christmas scenes

To make the interaction easier to understand during a demonstration, the interface became Christmas themed. Three keys selected a tree-decorating scene, a dinner scene, or a snowman-building scene. Other keys selected objects. Sensors controlled size, position, and volume.

This version was functional, but instructor feedback identified an important weakness: most of the experience still happened on a screen. The physical controls were only manipulating digital graphics.

## Change of design: physical Christmas music tree

We redesigned the project around a physical laser-cut tree and enclosure. The screen became a small OLED used only for instructions. The primary feedback moved into the physical object:

- Four ornament buttons became musical inputs.
- Button LEDs showed progress.
- A joystick physically moved a star through a servo.
- A 3D-printed Santa became a tangible start token.
- A proximity sensor detected Santa.
- A speaker played notes and the final song.
- A rotary encoder controlled volume.

This change preserved music and color while making the interaction more embodied and less screen-dependent.

## Fabrication iterations

### Tree

The tree was changed to a double-layer construction so Qwiic button boards and wiring could sit between the front and back panels. Button openings and screw holes were repeatedly adjusted after physical fit tests. The OLED opening was placed below the buttons.

### Enclosure

The enclosure changed from simple glued panels to finger-jointed panels. Openings were added for the speaker, encoder, joystick, sensor, tree mounting slots, wiring, and Raspberry Pi mounting. Internal reinforcement pieces were added for 3 mm cardboard.

### Star and servo

A small laser-cut star attaches to a 9 g servo horn. A standalone joystick/servo program was used to establish a safe motion range before integration.

### Santa token

Santa was modeled in OpenSCAD and exported as an STL. The final version is approximately 50 mm tall with a 25 mm flat circular base so it can reliably cover the sensor target.

## Testing observations

- Browser audio initially played from the wrong output device; the USB audio device had to be selected and tested separately.
- Sensor data was verified with `i2cdetect -y 1` before software integration.
- Servo power should not be drawn directly from the Raspberry Pi under load; a regulated 5 V supply with common ground is safer and more stable.
- Button and OLED openings must be tested with the real boards before cutting the final tree.
- Cardboard requires reinforcement and material-specific laser settings; a test coupon should be cut before the full enclosure.
- Physical instructions need to be visible at each step, which motivated the OLED state messages.

## Final design goals

The final version prioritizes:

1. Clear cause and effect.
2. Multiple physical actions rather than a screen-centered experience.
3. A short interaction that can be understood without lengthy instructions.
4. Visible progress through lights, motion, text, and sound.
5. Files and documentation detailed enough for another person to rebuild the project.


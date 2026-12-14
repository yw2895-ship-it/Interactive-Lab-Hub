# Build and Recreation Guide

This guide is written so the project can be rebuilt from the repository files.

## 1. Fabricate the enclosure

1. Measure the actual sheet thickness with calipers.
2. Open the selected SVG from `laser_cut/` in the laser workflow.
3. Treat red hairlines as cuts and blue lines as engraving.
4. Cut a small fit test before cutting the full tree or enclosure.
5. Cut the front tree, rear tree, base panels, reinforcement panels, star, and single-layer nameplate.
6. Paint and decorate before installing electronics, keeping openings and screw holes clear.
7. Assemble the finger-jointed enclosure and reinforce internal cardboard corners where required.

Recommended final pattern files:

- Tree front: `laser_cut/FINAL_FRONT_TREE_OLED31x14_NO_OLED_SCREWS.svg`
- Reinforced base: `laser_cut/FINAL_BASE_3MM_CARDBOARD_REINFORCED.svg`
- Servo star: `laser_cut/chromakeys_servo_star_cut.svg`
- Acrylic nameplate: `laser_cut/ChromaKeys_Nameplate_SINGLE_LAYER_3mm.svg`

## 2. Print Santa

Use:

- `3d_print/FINAL_ChromaKeys_Santa_50mm_Base25mm.stl`

The final model is approximately 50 mm tall with a 25 mm flat base. Print it upright with sufficient bottom adhesion. Verify that the base covers the sensor target reliably.

## 3. Mount components

1. Mount four Qwiic Button boards behind the four ornament openings.
2. Mount the OLED behind its window.
3. Mount the tree’s front and back layers with enough space for button boards, cables, and the servo mechanism.
4. Mount the servo behind or beside the top of the tree.
5. Center the servo at 90 degrees before attaching its horn and star.
6. Mount the APDS-9960 under the marked Santa placement area.
7. Mount the joystick in the top-right base opening.
8. Mount the rotary encoder in the front panel.
9. Mount the speaker behind the front ventilation openings.
10. Secure the Raspberry Pi inside the base while leaving access to power, USB, and ventilation.

## 4. Wire and test subsystems

1. Enable I2C on the Raspberry Pi.
2. Connect the Qwiic chain and run:

   ```bash
   i2cdetect -y 1
   ```

3. Test the speaker independently.
4. Test the servo and joystick with:

   ```bash
   python outputs/servo_star_test.py
   ```

5. Attach the star only after confirming that the programmed angles cannot strike the tree or enclosure.
6. Test each button, its LED, the OLED, APDS proximity, encoder, and audio before final assembly.

## 5. Prepare software

Create and activate a virtual environment on the Pi. Install only the libraries used by the final integrated program. The prototypes in this repository use Flask, Pygame, GPIO Zero, SparkFun Qwiic libraries, and Adafruit CircuitPython libraries.

Copy the final integrated program to:

```text
src/chromakeys_final.py
```

Copy final audio into:

```text
audio/
```

The final program should implement explicit states:

```text
WAIT_FOR_SANTA
INTRO_FLASH
SHOW_SEQUENCE
USER_SEQUENCE
MOVE_STAR
COMPLETE
```

## 6. Calibrate

- Record APDS proximity values with and without Santa, then select a threshold between them.
- Add a short debounce/dwell time so a hand passing over the sensor does not start the project accidentally.
- Calibrate joystick center and dead zone.
- Set safe minimum and maximum servo angles.
- Set a target star angle with tolerance rather than requiring one exact reading.
- Set comfortable default and maximum volume.
- Debounce button input and ignore held-button repeats.

## 7. Final test

Test at least five complete runs. Record:

- whether Santa is detected correctly;
- whether the displayed sequence matches accepted button input;
- whether incorrect input recovers clearly;
- whether LEDs reflect progress;
- whether the servo reaches its target safely;
- whether volume control works during playback;
- whether the final song starts every time.


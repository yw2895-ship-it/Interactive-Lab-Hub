# ChromaKeys — Interactive Christmas Music Tree

**Team:** Visual Piano Team  
**Members:** Yilin Wu (`yw2895`), Bowei Huang (`bh654`), Shenye Wang (`sw2486`)

ChromaKeys is a tabletop interactive Christmas tree that turns a short musical-memory activity into a physical holiday installation. A user places a small 3D-printed Santa on the base to activate the system, follows a four-note sequence using illuminated ornament buttons, and then moves a star with a joystick. Completing the sequence and positioning the star correctly unlocks a full Christmas song.

<img width="825" height="1006" alt="5653295538e3d4bc43274e1d0c570eae" src="https://github.com/user-attachments/assets/bb8b591b-ffbb-499d-9b18-4adf8660c607" />

This repository contains the project plan, code prototypes, laser-cut patterns, 3D-print files, fabrication notes, and the final video checklist needed to reproduce the project.


## Interaction Storyboard

<img width="1536" height="1024" alt="storyboard" src="https://github.com/user-attachments/assets/fbd74d7e-46ed-4a1e-b928-bec818f71cf2" />


## Final interaction

1. The OLED asks the user to place Santa on the marked area.
2. The APDS-9960 proximity sensor detects Santa and starts the experience.
3. The four ornament-button lights flash for three seconds.
4. The OLED displays a four-button sequence, such as `4 → 2 → 3 → 1`.
5. The user repeats the sequence using four physical buttons. Each button represents one musical note: Do, Re, Mi, or Fa.
6. A correct button remains illuminated and advances the sequence. Incorrect input asks the user to try again.
7. After all four notes are correct, the OLED asks the user to move the star.
8. The SparkFun Qwiic Joystick controls a micro servo that moves the star.
9. When the star reaches the target position, the OLED displays `Complete!` and the speaker plays the full version of “Jingle Bells.”
10. The rotary encoder controls playback volume.

## 1. Updated project plan

### Big idea

The original concept connected piano notes with colors and screen graphics. After playtesting and instructor feedback, we shifted the focus away from a screen-based interface and toward a tangible, collaborative physical object. The final design combines music, memory, light, motion, and object placement in a Christmas-tree installation.

The project asks the user to interact with several physical affordances rather than watching a screen: place Santa, press illuminated ornaments, turn a volume knob, and move a mechanical star. The small OLED provides instructions but is not the main experience.

### Team responsibilities

- **Yilin Wu:** Raspberry Pi integration, button input, audio playback, hardware testing, and documentation.
- **Bowei Huang:** interaction design, OLED feedback, joystick/servo integration, visual design, and documentation.
- **Shenye Wang:** sensor integration, enclosure fabrication, laser cutting/3D printing, assembly, testing, and documentation.

All members participate in wiring, programming, debugging, fabrication, playtesting, and final presentation preparation.

### Updated timeline

| Stage | Work completed/planned |
| --- | --- |
| Week 1 | Built the first seven-note piano and Pygame color prototype. |
| Week 2 | Connected the Qwiic joystick, rotary encoder, and light/proximity sensors; tested browser-based visuals and audio. |
| Week 3 | Responded to feedback that the project was too screen-based; redesigned it as a physical Christmas music tree. |
| Week 4 | Designed and fabricated the two-layer tree, finger-jointed base, servo-driven star, OLED mount, Santa figure, and button mounts. |
| Final integration | Connect four Qwiic buttons, APDS-9960, OLED, joystick, rotary encoder, servo, LEDs, and speaker; calibrate the sequence and star target; record the final test video. |

### Parts needed

- Raspberry Pi
- SparkFun Qwiic Joystick
- Qwiic rotary encoder
- Four SparkFun Qwiic Buttons with built-in LEDs
- APDS-9960 proximity/gesture/color sensor
- SparkFun Qwiic OLED display, 0.91 inch, 128 × 32
- 9 g micro servo
- USB speaker
- Qwiic cables, jumper wires, breadboard or distribution board
- External regulated 5 V supply for the servo
- 3 mm sheet material for the tree and enclosure
- Acrylic for the `ChromaKeys` nameplate
- Screws, spacers, hot glue, paint, and decorative paper
- 3D-printed Santa figure

### Fall-back plan

If the complete experience cannot be integrated in time, the minimum functioning version will retain the core physical interaction:

- Santa activates the system.
- Four ornament buttons play four notes and illuminate.
- The OLED displays the required order.
- Correctly completing the four-note sequence plays “Jingle Bells.”

If servo calibration is unreliable, the star may move through a fixed safe range without target-position detection. If Santa detection is unreliable under changing room light, the start threshold can be recalibrated or replaced temporarily with a manual start button. The project remains usable without the earlier browser interface.

## 2. Functioning project

The completed project is a physical device rather than only a visual interface. Its inputs and outputs are:

| Component | Interaction/output |
| --- | --- |
| APDS-9960 | Detects placement of the Santa figure and starts the activity. |
| Four Qwiic Buttons | Accept the musical sequence; LEDs provide progress feedback. |
| OLED | Displays prompts, the note order, errors, and completion. |
| Joystick | Controls the servo-driven star. |
| Micro servo | Physically moves the star. |
| Rotary encoder | Adjusts audio volume. |
| USB speaker | Plays notes and the final Christmas song. |

The demonstration video will be linked in [`docs/VIDEO.md`](docs/VIDEO.md).

## 3. Documentation of the design process

See [`docs/DESIGN_PROCESS.md`](docs/DESIGN_PROCESS.md) for the design history, major changes, testing observations, and decisions.

## 4. Archive and recreation guide

- [`docs/BUILD_AND_RECREATE.md`](docs/BUILD_AND_RECREATE.md): complete assembly and software checklist.
- [`docs/BOM.md`](docs/BOM.md): bill of materials and connection notes.
- [`outputs/`](outputs/): Python prototypes and hardware tests.
- [`laser_cut/`](laser_cut/): SVG patterns for the tree, enclosure, star, and nameplate.
- [`3d_print/`](3d_print/): OpenSCAD and STL files for Santa.

### Important code note

The files currently archived in `outputs/` include the early visual-piano program, the browser-interface prototype, and the standalone servo/joystick test. Before final submission, copy the **final integrated Raspberry Pi program** from the Pi into `src/chromakeys_final.py` and copy the final audio file into `audio/`. Do not submit only the early browser prototype as the final code.

## 5. Video demonstrating testing

The video must show a complete, uninterrupted test:

1. Power on or reset the project.
2. Show the OLED asking for Santa.
3. Place Santa and show that it is detected.
4. Show the four-button sequence.
5. Demonstrate at least one correct button response and, if useful, one incorrect response.
6. Complete the four-note sequence.
7. Move the star with the joystick.
8. Show the completion message and final song playback.
9. Turn the encoder to demonstrate volume adjustment.

Add the final video link to [`docs/VIDEO.md`](docs/VIDEO.md).

## Repository submission checklist

- [ ] Final integrated source code copied from the Raspberry Pi
- [ ] Required audio file added to `audio/`
- [ ] Final wiring photograph added to `docs/images/`
- [ ] Finished exterior photograph added to `docs/images/`
- [ ] Testing video uploaded and linked
- [ ] GitHub repository is accessible to the instructor
- [ ] Each team member has a copy in their individual lab GitHub repository
- [ ] Each team member submits their own GitHub link

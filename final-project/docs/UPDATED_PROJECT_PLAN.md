# Final Revised Project Plan — Change of Design

## 1. Name of Team / Project

**Project Name:** ChromaKeys — An Interactive Christmas Music Tree  
**Team Name:** Visual Piano Team

## 2. Team Members and Responsibilities

Our team consists of three members. Each member has a primary area of responsibility, but all three members will contribute to programming, hardware integration, fabrication, testing, documentation, and the final presentation.

### Yilin Wu — `yw2895`

- Connect and test the four physical Qwiic ornament buttons.
- Program the four musical notes and button-sequence logic.
- Integrate audio playback through the Raspberry Pi and speaker.
- Help combine the buttons, sensors, OLED, servo, and audio into the final state-based program.
- Participate in wiring, playtesting, debugging, documentation, and the final presentation.

### Bowei Huang — `bh654`

- Design the physical interaction flow and OLED instructions.
- Integrate the SparkFun Qwiic Joystick with the servo-driven star.
- Calibrate the joystick center, servo range, and target star position.
- Help design and decorate the tree, controls, and visual feedback.
- Participate in wiring, playtesting, debugging, documentation, and the final presentation.

### Shenye Wang — `sw2486`

- Integrate the APDS-9960 sensor used to detect the Santa figure.
- Integrate the rotary encoder used to control audio volume.
- Lead laser cutting, 3D printing, enclosure assembly, and component mounting.
- Help test power, wiring, sensor thresholds, and the complete interaction.
- Participate in programming, playtesting, debugging, documentation, and the final presentation.

Although each person has a primary focus, the project will be completed as one integrated group system. No member will be responsible only for documentation or only for one isolated component.

## 3. What Is the Big Idea?

ChromaKeys is a tabletop interactive Christmas music tree that combines music, memory, light, physical motion, and object placement.

Our original design was a seven-key visual piano. Pressing a key played a note and generated a color and shape on a screen. We later developed a browser-based holiday version with three digital scenes. However, instructor feedback showed that the project depended too heavily on the screen and did not provide enough tangible interaction.

We therefore redesigned ChromaKeys as a primarily physical experience. The small OLED now gives instructions, but the main interaction happens through the tree, illuminated ornament buttons, a removable Santa figure, a joystick, a moving star, a rotary encoder, and a speaker.

The final interaction works as follows:

1. The OLED asks the user to place a small 3D-printed Santa on the marked area of the base.
2. An APDS-9960 proximity sensor detects Santa and starts the activity.
3. The four ornament-button lights flash for three seconds.
4. The OLED displays a four-button musical sequence, such as `4, 2, 3, 1`.
5. The user repeats the sequence using four physical buttons. The buttons represent the notes Do, Re, Mi, and Fa.
6. When the user presses the correct button, it plays its note, remains illuminated, and advances to the next step. If the user presses an incorrect button, the OLED asks them to try again.
7. After the musical sequence is complete, the OLED asks the user to move the star.
8. The user moves the SparkFun Qwiic Joystick, which controls a micro servo attached to the star.
9. When the star reaches the correct position, the OLED displays a completion message and the speaker plays a full version of “Jingle Bells.”
10. The rotary encoder allows the user to change the music volume.

The purpose is to make music something users construct through a sequence of physical actions rather than something they only hear or see on a screen. The project retains the original relationship between music and color, but the illuminated buttons and moving star make the feedback physical and immediate.

## 4. Revised Project Timeline

### Week 1 — Initial Music and Visual Prototype

- Build a seven-note Pygame piano prototype.
- Map keyboard keys to notes, colors, and shapes.
- Test audio playback and Raspberry Pi communication.
- Identify limitations of very short notes and screen-based interaction.

### Week 2 — Browser and Sensor Prototype

- Create the browser-based holiday interface.
- Connect and test the SparkFun Qwiic Joystick.
- Connect and test the rotary encoder.
- Connect and test the VCNL4040 light sensor.
- Test Christmas music playback and USB speaker output.
- Build three digital scenes for early interaction testing.

### Week 3 — Physical Redesign and Fabrication

- Respond to feedback that the prototype is too screen-based.
- Redesign the project as a physical interactive Christmas tree.
- Create laser-cut files for the two-layer tree, enclosure, star, button openings, OLED opening, and component mounts.
- Create and 3D print the Santa figure.
- Install the four Qwiic Buttons and OLED in the tree.
- Test the joystick-controlled servo and star mechanism.

### Week 4 — Final Integration and Testing

- Connect the APDS-9960 Santa sensor.
- Integrate the four-button musical sequence and LED feedback.
- Integrate OLED instructions and state transitions.
- Integrate the joystick, servo, star target, rotary encoder, speaker, and final music.
- Assemble and decorate the tree and base.
- Calibrate proximity thresholds, button behavior, joystick dead zone, servo angles, and volume.
- Conduct repeated playtesting and correct unclear feedback or unreliable interactions.
- Complete the GitHub archive, documentation, final presentation, and testing video.

## 5. Parts We Need to Acquire

The final project uses the following parts:

- Raspberry Pi
- Four SparkFun Qwiic Buttons with built-in LEDs
- SparkFun Qwiic Joystick
- Qwiic rotary encoder
- APDS-9960 proximity/gesture/color sensor
- SparkFun Qwiic OLED display, 0.91 inch, 128 × 32 pixels
- 9 g micro servo
- USB speaker
- Regulated external 5 V supply for the servo
- Raspberry Pi power supply
- Qwiic cables
- Breadboard or power-distribution board
- Jumper wires and other necessary electronic components
- Screws, spacers, and mounting hardware
- 3 mm sheet material for the laser-cut tree and base
- Acrylic for the engraved project nameplate
- Filament for the 3D-printed Santa
- Paint, colored paper, cotton, and hot glue for decoration and assembly

We will first use parts available from the course and MakerLAB and purchase only the remaining materials.

## 6. Fall-back Plan

Our minimum working version will preserve the central physical music interaction:

- Placing Santa starts the experience.
- Four physical ornament buttons play four different notes.
- The OLED displays a required button order.
- Correct button presses illuminate the ornaments and advance the sequence.
- Completing the sequence plays “Jingle Bells.”

If the servo or star-position logic is unreliable, the star can move through a fixed safe range without requiring exact target detection. Completing the four-button sequence will then trigger the final song.

If Santa detection is unreliable because of changing environmental conditions, we will recalibrate the APDS-9960 threshold. If necessary for the demonstration, a manual start button can temporarily replace the proximity trigger while keeping the Santa placement area as part of the physical design.

If the OLED cannot display the entire sequence at once, it will show one number at a time or use a shorter sequence. The button LEDs and notes will still provide the main feedback.

If full-song playback through the USB speaker is unreliable, the system will play a shorter locally stored audio clip. The four note buttons, physical sequence, lights, and servo interaction will remain functional.

This fallback still demonstrates the main idea: the user physically activates, performs, and completes a musical Christmas experience through multiple connected inputs and outputs.

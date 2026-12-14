"""ChromaKeys visual piano for Raspberry Pi.

Controls
--------
Keyboard 1-7: play C, D, E, F, G, A, B
Qwiic Joystick up/down: change visual size
Adafruit STEMMA QT rotary encoder: change volume
Rotary encoder button: switch circle/square/triangle
VCNL4040 ambient-light sensor: change screen brightness

Install in the Raspberry Pi virtual environment:
    pip install sparkfun-qwiic-joystick adafruit-blinka
    pip install adafruit-circuitpython-seesaw adafruit-circuitpython-vcnl4040

Run:
    python3 chromakeys.py

If the joystick direction is reversed:
    python3 chromakeys.py --invert-joystick

Future GPIO piano buttons can still be enabled with:
    python3 chromakeys.py --pins 5 6 13 19 26 16 20
"""

import argparse
from array import array
from contextlib import ExitStack
import math
import time

import pygame


NOTES = (
    ("C", 261.63, "#FF786F"),
    ("D", 293.66, "#FFAD64"),
    ("E", 329.63, "#FFD36C"),
    ("F", 349.23, "#90D891"),
    ("G", 392.00, "#6ED9DC"),
    ("A", 440.00, "#91ABFF"),
    ("B", 493.88, "#D5A0F8"),
)
SHAPES = ("Circle", "Square", "Triangle")
SAMPLE_RATE = 44100
NOTE_PRESSED = pygame.USEREVENT + 1


def clamp(value, low, high):
    return max(low, min(high, value))


def scaled_color(color, brightness):
    """Scale a Pygame color without allowing important UI text to disappear."""
    base = pygame.Color(color)
    return (
        round(base.r * brightness),
        round(base.g * brightness),
        round(base.b * brightness),
    )


def make_tone(frequency):
    samples = array("h")
    duration = 0.65
    for frame in range(int(SAMPLE_RATE * duration)):
        sample_time = frame / SAMPLE_RATE
        phase = 2 * math.pi * frequency * sample_time
        envelope = min(sample_time / 0.008, 1) * math.exp(-5 * sample_time)
        envelope *= min((duration - sample_time) / 0.04, 1)
        wave = (
            math.sin(phase)
            + 0.22 * math.sin(2 * phase)
            + 0.08 * math.sin(3 * phase)
        )
        samples.append(int(11000 * envelope * wave))
    return pygame.mixer.Sound(buffer=samples.tobytes())


class Sensors:
    """Read the three I2C controls while keeping the Pygame loop responsive."""

    def __init__(self, enabled=True, invert_joystick=False):
        self.enabled = enabled
        self.invert_joystick = invert_joystick
        self.joystick = None
        self.joystick_center_y = 512
        self.encoder = None
        self.encoder_button = None
        self.encoder_position = 0
        self.encoder_button_was_down = False
        self.light_sensor = None
        self.last_light_read = 0.0
        self.lux = 100.0
        self.errors = []

        if not enabled:
            return

        try:
            import qwiic_joystick

            joystick = qwiic_joystick.QwiicJoystick()
            if not joystick.connected or not joystick.begin():
                raise RuntimeError("device not found at I2C address 0x20")
            self.joystick = joystick
            # Average a few readings so a slightly off-center stick does not drift.
            readings = []
            for _ in range(8):
                readings.append(joystick.vertical)
                time.sleep(0.01)
            self.joystick_center_y = sum(readings) / len(readings)
            print(f"Joystick ready (center Y={self.joystick_center_y:.0f})")
        except Exception as exc:
            self.errors.append(f"Joystick unavailable: {exc}")

        # The encoder and light sensor share one Blinka I2C object.
        try:
            import board

            i2c = board.I2C()
        except Exception as exc:
            i2c = None
            self.errors.append(f"Blinka I2C unavailable: {exc}")

        if i2c is not None:
            try:
                from adafruit_seesaw import digitalio, rotaryio, seesaw

                encoder_board = seesaw.Seesaw(i2c, addr=0x36)
                encoder_board.pin_mode(24, encoder_board.INPUT_PULLUP)
                self.encoder_button = digitalio.DigitalIO(encoder_board, 24)
                self.encoder = rotaryio.IncrementalEncoder(encoder_board)
                # This preassembled board reports clockwise movement as negative.
                self.encoder_position = -self.encoder.position
                print("Rotary encoder ready")
            except Exception as exc:
                self.errors.append(f"Rotary encoder unavailable: {exc}")

            try:
                import adafruit_vcnl4040

                self.light_sensor = adafruit_vcnl4040.VCNL4040(i2c)
                self.lux = max(0.0, float(self.light_sensor.lux))
                print(f"VCNL4040 ready ({self.lux:.1f} lux)")
            except Exception as exc:
                self.errors.append(f"VCNL4040 unavailable: {exc}")

        for error in self.errors:
            print("WARNING:", error)

    def update(self, dt, visual_radius, volume, shape_index, brightness):
        """Return updated radius, volume, shape, brightness, and current lux."""
        if self.joystick is not None:
            try:
                y_value = self.joystick.vertical
                offset = self.joystick_center_y - y_value
                if self.invert_joystick:
                    offset = -offset
                dead_zone = 125
                if abs(offset) > dead_zone:
                    strength = (abs(offset) - dead_zone) / max(
                        1, 512 - dead_zone
                    )
                    direction = 1 if offset > 0 else -1
                    visual_radius += direction * strength * 115 * dt
                    visual_radius = clamp(visual_radius, 45, 150)
            except Exception as exc:
                print("WARNING: joystick read failed:", exc)
                self.joystick = None

        if self.encoder is not None:
            try:
                position = -self.encoder.position
                step_change = position - self.encoder_position
                if step_change:
                    volume = clamp(volume + step_change * 0.05, 0.0, 1.0)
                    self.encoder_position = position

                button_down = not self.encoder_button.value
                if button_down and not self.encoder_button_was_down:
                    shape_index = (shape_index + 1) % len(SHAPES)
                self.encoder_button_was_down = button_down
            except Exception as exc:
                print("WARNING: encoder read failed:", exc)
                self.encoder = None

        now = time.monotonic()
        if self.light_sensor is not None and now - self.last_light_read >= 0.08:
            try:
                measured_lux = max(0.0, float(self.light_sensor.lux))
                self.lux = self.lux * 0.82 + measured_lux * 0.18
                # Log response prevents a bright room from immediately maxing out.
                target = 0.30 + 0.70 * clamp(
                    math.log1p(self.lux) / math.log1p(500.0), 0.0, 1.0
                )
                brightness = brightness * 0.85 + target * 0.15
                self.last_light_read = now
            except Exception as exc:
                print("WARNING: light-sensor read failed:", exc)
                self.light_sensor = None

        return visual_radius, volume, shape_index, brightness, self.lux


def draw_shape(screen, shape_index, color, center, radius):
    if shape_index == 0:
        pygame.draw.circle(screen, color, center, radius)
    elif shape_index == 1:
        rect = pygame.Rect(0, 0, radius * 2, radius * 2)
        rect.center = center
        pygame.draw.rect(screen, color, rect, border_radius=max(8, radius // 8))
    else:
        x, y = center
        points = (
            (x, y - radius),
            (x - round(radius * 0.90), y + round(radius * 0.72)),
            (x + round(radius * 0.90), y + round(radius * 0.72)),
        )
        pygame.draw.polygon(screen, color, points)


def draw(
    screen,
    title_font,
    note_font,
    ui_font,
    small_font,
    active_note,
    elapsed,
    use_gpio,
    visual_radius,
    volume,
    shape_index,
    brightness,
    lux,
):
    background = scaled_color("#15151D", max(0.55, brightness))
    primary_text = scaled_color("#F8F6FC", max(0.55, brightness))
    secondary_text = scaled_color("#BDB9CB", max(0.55, brightness))
    screen.fill(background)
    screen.blit(title_font.render("ChromaKeys", True, primary_text), (34, 20))
    prompt = "Play the piano buttons or press 1-7" if use_gpio else "Press 1-7 to play"
    screen.blit(ui_font.render(prompt, True, secondary_text), (36, 69))

    status = (
        f"{SHAPES[shape_index]}   Size {round(visual_radius)}   "
        f"Volume {round(volume * 100)}%   Light {lux:.1f} lux"
    )
    screen.blit(small_font.render(status, True, secondary_text), (36, 102))

    center = (400, 255)
    if active_note is None:
        outline = scaled_color("#5C586D", max(0.45, brightness))
        if shape_index == 0:
            pygame.draw.circle(screen, outline, center, round(visual_radius), width=2)
        else:
            # Draw the idle shape as a dim fill so all three shapes remain obvious.
            draw_shape(screen, shape_index, outline, center, round(visual_radius))
    else:
        note, _, base_color = NOTES[active_note]
        pulse = round(14 * math.exp(-elapsed * 5))
        radius = round(visual_radius + pulse)
        color = scaled_color(base_color, brightness)
        draw_shape(screen, shape_index, color, center, radius)
        label = note_font.render(note, True, background)
        screen.blit(label, label.get_rect(center=center))

    for index, (note, _, base_color) in enumerate(NOTES):
        x = 36 + index * 105
        selected = index == active_note
        key_color = scaled_color(base_color, brightness)
        idle_color = scaled_color("#292734", max(0.55, brightness))
        pygame.draw.rect(
            screen,
            key_color if selected else idle_color,
            (x, 392, 98, 82),
            border_radius=12,
        )
        text_color = background if selected else primary_text
        for label_text, y in ((note, 417), (str(index + 1), 452)):
            surface = ui_font.render(label_text, True, text_color)
            screen.blit(surface, surface.get_rect(center=(x + 49, y)))
    pygame.display.flip()


def run(pins, sensors_enabled=True, invert_joystick=False):
    pygame.mixer.pre_init(SAMPLE_RATE, -16, 1, 512)
    pygame.init()
    try:
        if pygame.mixer.get_init() is None:
            raise SystemExit(
                "Audio unavailable. Select the USB speaker as the audio output and restart."
            )
        screen = pygame.display.set_mode((800, 500))
        pygame.display.set_caption("ChromaKeys")
        title_font = pygame.font.Font(None, 54)
        note_font = pygame.font.Font(None, 108)
        ui_font = pygame.font.Font(None, 28)
        small_font = pygame.font.Font(None, 23)
        tones = [make_tone(frequency) for _, frequency, _ in NOTES]
        key_notes = {pygame.K_1 + index: index for index in range(len(NOTES))}
        clock = pygame.time.Clock()
        active_note = None
        triggered_at = 0
        visual_radius = 83.0
        volume = 0.65
        shape_index = 0
        brightness = 0.75
        last_volume = None
        sensors = Sensors(sensors_enabled, invert_joystick)

        with ExitStack() as hardware:
            if pins:
                from gpiozero import Button

                def post_note(index):
                    pygame.event.post(pygame.event.Event(NOTE_PRESSED, index=index))

                for index, pin in enumerate(pins):
                    button = hardware.enter_context(
                        Button(pin, pull_up=True, bounce_time=0.03)
                    )
                    button.when_pressed = lambda index=index: post_note(index)

            while True:
                dt = min(clock.tick(60) / 1000.0, 0.05)
                for event in pygame.event.get():
                    index = None
                    if event.type == pygame.QUIT:
                        return
                    if event.type == pygame.KEYDOWN:
                        if event.key == pygame.K_ESCAPE:
                            return
                        index = key_notes.get(event.key)
                    if event.type == NOTE_PRESSED:
                        index = event.index
                    if index is not None:
                        active_note = index
                        triggered_at = pygame.time.get_ticks()
                        tones[index].play()

                visual_radius, volume, shape_index, brightness, lux = sensors.update(
                    dt, visual_radius, volume, shape_index, brightness
                )
                if volume != last_volume:
                    for tone in tones:
                        tone.set_volume(volume)
                    last_volume = volume

                elapsed = (pygame.time.get_ticks() - triggered_at) / 1000.0
                draw(
                    screen,
                    title_font,
                    note_font,
                    ui_font,
                    small_font,
                    active_note,
                    elapsed,
                    bool(pins),
                    visual_radius,
                    volume,
                    shape_index,
                    brightness,
                    lux,
                )
    finally:
        pygame.quit()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Play ChromaKeys with keyboard, GPIO buttons, and I2C controls."
    )
    parser.add_argument(
        "--pins", nargs=7, type=int, metavar="BCM", help="GPIO pins in C-to-B order"
    )
    parser.add_argument(
        "--no-sensors", action="store_true", help="Run without the three I2C controls"
    )
    parser.add_argument(
        "--invert-joystick",
        action="store_true",
        help="Reverse the joystick up/down size direction",
    )
    args = parser.parse_args()
    if args.pins and len(set(args.pins)) != len(NOTES):
        parser.error("--pins requires seven distinct BCM pin numbers")
    run(args.pins, not args.no_sensors, args.invert_joystick)

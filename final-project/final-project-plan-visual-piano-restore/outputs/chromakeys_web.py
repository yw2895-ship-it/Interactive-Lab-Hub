"""ChromaKeys browser interface served by a Raspberry Pi.

Mac/PC browser: http://<raspberry-pi-ip>:5000
Keyboard 1-3: play three full Christmas songs in the browser
Qwiic Joystick left/right: item X; up/down: item size
Rotary encoder: volume; press: confirm placement
VCNL4040 ambient light: item Y (dark=up, bright=down)
"""

from array import array
import math
import os
import threading
import time

from flask import Flask, jsonify, request, Response, send_from_directory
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


def clamp(value, low, high):
    return max(low, min(high, value))


def make_tone(frequency):
    duration = 0.65
    samples = array("h")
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


class ChromaKeysHardware:
    def __init__(self):
        self.lock = threading.Lock()
        self.running = True
        self.size = 83.0
        self.item_x = 0.5
        self.item_y = 0.5
        self.volume = 0.65
        self.confirm_count = 0
        self.lux = 0.0
        self.active_note = None
        self.triggered_at = 0.0
        self.status = {
            "joystick": False,
            "encoder": False,
            "light": False,
            "audio": False,
        }
        self.messages = []
        self.joystick = None
        self.joystick_center_x = 512
        self.joystick_center_y = 512
        self.encoder = None
        self.encoder_button = None
        self.encoder_position = 0
        self.encoder_button_was_down = False
        self.light_sensor = None
        self.tones = []

        if os.environ.get("CHROMAKEYS_PI_AUDIO") == "1":
            self._init_audio()
        else:
            self.status["audio"] = True
            self.messages.append("Browser audio ready")
        self._init_sensors()
        threading.Thread(target=self._sensor_loop, daemon=True).start()

    def _init_audio(self):
        try:
            pygame.mixer.pre_init(SAMPLE_RATE, -16, 1, 512)
            pygame.mixer.init()
            self.tones = [make_tone(frequency) for _, frequency, _ in NOTES]
            for tone in self.tones:
                tone.set_volume(self.volume)
            self.status["audio"] = True
            self.messages.append("USB audio ready")
        except Exception as exc:
            self.messages.append(f"Audio unavailable: {exc}")

    def _init_sensors(self):
        try:
            import qwiic_joystick

            joystick = qwiic_joystick.QwiicJoystick()
            if not joystick.connected or not joystick.begin():
                raise RuntimeError("not found at I2C address 0x20")
            readings_x = []
            readings_y = []
            for _ in range(8):
                readings_x.append(joystick.horizontal)
                readings_y.append(joystick.vertical)
                time.sleep(0.01)
            self.joystick = joystick
            self.joystick_center_x = sum(readings_x) / len(readings_x)
            self.joystick_center_y = sum(readings_y) / len(readings_y)
            self.status["joystick"] = True
            self.messages.append(
                f"Joystick ready (center X={self.joystick_center_x:.0f}, "
                f"Y={self.joystick_center_y:.0f})"
            )
        except Exception as exc:
            self.messages.append(f"Joystick unavailable: {exc}")

        try:
            import board

            i2c = board.I2C()
        except Exception as exc:
            self.messages.append(f"I2C unavailable: {exc}")
            return

        try:
            from adafruit_seesaw import digitalio, rotaryio, seesaw

            encoder_board = seesaw.Seesaw(i2c, addr=0x36)
            encoder_board.pin_mode(24, encoder_board.INPUT_PULLUP)
            self.encoder_button = digitalio.DigitalIO(encoder_board, 24)
            self.encoder = rotaryio.IncrementalEncoder(encoder_board)
            self.encoder_position = -self.encoder.position
            self.status["encoder"] = True
            self.messages.append("Rotary encoder ready")
        except Exception as exc:
            self.messages.append(f"Rotary encoder unavailable: {exc}")

        try:
            import adafruit_vcnl4040

            self.light_sensor = adafruit_vcnl4040.VCNL4040(i2c)
            self.lux = max(0.0, float(self.light_sensor.lux))
            self.status["light"] = True
            self.messages.append(f"VCNL4040 ready ({self.lux:.1f} lux)")
        except Exception as exc:
            self.messages.append(f"VCNL4040 unavailable: {exc}")

    def _sensor_loop(self):
        last_time = time.monotonic()
        last_light_read = 0.0
        while self.running:
            now = time.monotonic()
            dt = min(now - last_time, 0.05)
            last_time = now

            if self.joystick is not None:
                try:
                    offset_x = self.joystick.horizontal - self.joystick_center_x
                    offset_y = self.joystick_center_y - self.joystick.vertical
                    dead_zone = 125
                    if abs(offset_x) > dead_zone:
                        strength = (abs(offset_x) - dead_zone) / max(
                            1, 512 - dead_zone
                        )
                        direction = 1 if offset_x > 0 else -1
                        with self.lock:
                            self.item_x = clamp(
                                self.item_x + direction * strength * 0.55 * dt,
                                0.10,
                                0.90,
                            )
                    if abs(offset_y) > dead_zone:
                        strength = (abs(offset_y) - dead_zone) / max(
                            1, 512 - dead_zone
                        )
                        direction = 1 if offset_y > 0 else -1
                        with self.lock:
                            self.size = clamp(
                                self.size + direction * strength * 115 * dt,
                                45,
                                150,
                            )
                except Exception as exc:
                    self.messages.append(f"Joystick read failed: {exc}")
                    self.joystick = None
                    self.status["joystick"] = False

            if self.encoder is not None:
                try:
                    position = -self.encoder.position
                    step_change = position - self.encoder_position
                    if step_change:
                        with self.lock:
                            self.volume = clamp(
                                self.volume + step_change * 0.05, 0.0, 1.0
                            )
                            for tone in self.tones:
                                tone.set_volume(self.volume)
                        self.encoder_position = position

                    button_down = not self.encoder_button.value
                    if button_down and not self.encoder_button_was_down:
                        with self.lock:
                            self.confirm_count += 1
                    self.encoder_button_was_down = button_down
                except Exception as exc:
                    self.messages.append(f"Encoder read failed: {exc}")
                    self.encoder = None
                    self.status["encoder"] = False

            if self.light_sensor is not None and now - last_light_read >= 0.08:
                try:
                    measured_lux = max(0.0, float(self.light_sensor.lux))
                    with self.lock:
                        self.lux = self.lux * 0.82 + measured_lux * 0.18
                        light_position = clamp(
                            math.log1p(self.lux) / math.log1p(500.0), 0.0, 1.0
                        )
                        self.item_y = 0.16 + light_position * 0.68
                    last_light_read = now
                except Exception as exc:
                    self.messages.append(f"Light read failed: {exc}")
                    self.light_sensor = None
                    self.status["light"] = False

            time.sleep(0.012)

    def play_note(self, index, play_on_pi=True):
        if not 0 <= index < len(NOTES):
            return False
        with self.lock:
            self.active_note = index
            self.triggered_at = time.monotonic()
            if play_on_pi and self.tones:
                self.tones[index].play()
        return True

    def snapshot(self):
        with self.lock:
            note_age = (
                time.monotonic() - self.triggered_at
                if self.active_note is not None
                else None
            )
            return {
                "size": round(self.size, 2),
                "item_x": round(self.item_x, 3),
                "item_y": round(self.item_y, 3),
                "volume": round(self.volume, 3),
                "confirm_count": self.confirm_count,
                "lux": round(self.lux, 1),
                "active_note": self.active_note,
                "note_age": round(note_age, 3) if note_age is not None else None,
                "status": dict(self.status),
            }


PAGE = r'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>ChromaKeys Christmas</title>
  <style>
    :root { color-scheme: dark; font-family: Inter, ui-sans-serif, system-ui, sans-serif; --sensor-brightness: 1; }
    * { box-sizing: border-box; }
    body { margin: 0; height: 100vh; color: #18382f; overflow: hidden; background: #f5f0e6; }
    body::before { content: ''; position: fixed; width: 42vw; height: 42vw; right: -14vw; top: -25vw; border-radius: 50%; background: #b82735; opacity: .08; pointer-events: none; }
    main { width: min(1440px, 100%); height: 100vh; margin: 0 auto; display: grid; grid-template-rows: auto minmax(0,1fr) auto; padding: clamp(18px, 2.2vw, 32px); gap: clamp(12px, 1.6vh, 20px); filter: brightness(var(--sensor-brightness)); transition: filter .25s ease; }
    header { display: flex; align-items: center; justify-content: space-between; gap: 24px; }
    .eyebrow { color: #b82735; font-size: .7rem; font-weight: 800; letter-spacing: .2em; text-transform: uppercase; margin-bottom: 4px; }
    h1 { margin: 0; color: #123d31; font-family: Georgia, serif; font-size: clamp(2rem, 4vw, 3.8rem); font-weight: 600; letter-spacing: -.05em; line-height: .95; }
    h1 span { color: #b82735; font-style: italic; }
    .hint { margin-top: 8px; color: #66756e; font-size: clamp(.86rem, 1.2vw, 1rem); font-weight: 550; }
    .status { padding: 10px 15px; border: 1px solid #d8cdb9; border-radius: 14px; background: rgba(255,255,255,.7); color: #496158; font-size: clamp(.76rem, 1vw, .9rem); font-weight: 650; box-shadow: 0 8px 24px rgba(27,62,50,.07); }
    .stage { min-height: 0; display: grid; place-items: center; position: relative; border-radius: 28px; background: linear-gradient(145deg, #174c3d, #0b3329); box-shadow: 0 22px 60px rgba(20,58,46,.18); overflow: hidden; }
    .stage::before { content: ''; position: absolute; inset: 0; opacity: .4; background-image: radial-gradient(circle, #fff 0 1.5px, transparent 2px); background-size: 78px 78px; }
    .stage::after { content: 'MERRY & BRIGHT'; position: absolute; left: 22px; top: 18px; color: rgba(255,255,255,.45); font-size: .68rem; font-weight: 800; letter-spacing: .2em; }
    canvas { position: relative; z-index: 1; width: 100%; height: 100%; min-height: 0; display: block; }
    .controls { display: grid; gap: 8px; }
    .keys { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: clamp(8px, 1.2vw, 18px); }
    .key { min-height: clamp(76px, 11vh, 104px); border: 1px solid #ded4c3; border-radius: 18px; background: rgba(255,255,255,.78); color: #173d32; display: grid; grid-template-columns: 42px 1fr; align-items: center; padding: 14px 18px; gap: 14px; font: inherit; cursor: pointer; text-align: left; box-shadow: 0 10px 25px rgba(27,62,50,.07); transition: transform 150ms ease, border-color 150ms ease, box-shadow 150ms ease; }
    .key strong { font-family: Georgia, serif; font-size: clamp(1rem, 1.65vw, 1.4rem); font-weight: 600; }
    .key span { grid-row: 1; width: 38px; height: 38px; display: grid; place-items: center; border-radius: 12px; color: #fff; background: #b82735; font-size: .85rem; font-weight: 800; }
    .key:hover { transform: translateY(-2px); border-color: #b9a889; }
    .key.active { transform: translateY(-3px); color: #fff; border-color: transparent; background: #b82735; box-shadow: 0 14px 30px rgba(184,39,53,.2); }
    .key.active span { color: #173d32; background: #f0cf78; }
    .items { display: grid; grid-template-columns: repeat(4, minmax(0,1fr)); gap: 8px; }
    .item-key { height: 44px; border: 1px solid #d8cdb9; border-radius: 12px; background: rgba(255,255,255,.74); color: #496158; font: 700 clamp(.72rem,1vw,.86rem) system-ui; cursor: pointer; transition: 140ms ease; }
    .item-key b { display: inline-grid; place-items: center; width: 24px; height: 24px; margin-right: 7px; border-radius: 7px; background: #e8ded0; color: #8f1d2a; }
    .item-key.active { border-color: #b82735; background: #fff; color: #8f1d2a; box-shadow: 0 5px 14px rgba(184,39,53,.12); }
    .connection { position: fixed; z-index: 2; left: 18px; bottom: 8px; padding: 5px 10px; border-radius: 999px; background: rgba(18,61,49,.9); color: #fff; font-size: .68rem; font-weight: 650; }
    @media (max-width: 650px) {
      main { padding: 14px 10px; }
      header { display: block; }
      .status { display: none; }
      .keys { gap: 5px; }
      .key { border-radius: 12px; padding: 10px; grid-template-columns: 30px 1fr; }
      .key span { width: 28px; height: 28px; border-radius: 8px; }
      .items { gap: 4px; }
      .item-key { height: 38px; }
    }
  </style>
</head>
<body>
  <main>
    <header>
      <div><div class="eyebrow">An Interactive Holiday Piano</div><h1>Chroma<span>Keys</span></h1><div class="hint">1–3 choose a scene · A–D choose an item · press the encoder to place</div></div>
      <div class="status" id="status">Connecting to Raspberry Pi…</div>
    </header>
    <section class="stage"><canvas id="stage"></canvas></section>
    <section class="controls"><div class="keys" id="keys"></div><div class="items" id="items"></div></section>
  </main>
  <div class="connection" id="connection"></div>
  <script>
    const songs = [
      ['Jingle Bells','#FF786F','/audio/jingle-bells.mp3'],
      ['Uplifting Christmas','#90D891','/audio/uplifting-christmas.mp3'],
      ['Silent Night','#91ABFF','/audio/silent-night.mp3']
    ];
    const scenes = [
      {name:'Decorate the Tree', items:[['Bauble','ball'],['Star','star'],['Candy Cane','cane'],['Fairy Lights','lights']]},
      {name:'Christmas Dinner', items:[['Roast Turkey','turkey'],['Gingerbread','gingerbread'],['Pudding','pudding'],['Hot Chocolate','cocoa']]},
      {name:'Build a Snowman', items:[['Top Hat','hat'],['Scarf','scarf'],['Carrot Nose','carrot'],['Twig Arms','arms']]}
    ];
    let state = {size:83,item_x:.5,item_y:.5,volume:.65,lux:0,confirm_count:0,active_note:null,note_age:null};
    let currentScene = 0, selectedItem = 0, lastConfirmCount = null;
    const placed = [[],[],[]];
    const keys = document.getElementById('keys');
    const itemsEl = document.getElementById('items');
    const statusEl = document.getElementById('status');
    const connectionEl = document.getElementById('connection');
    const canvas = document.getElementById('stage');
    const ctx = canvas.getContext('2d');

    songs.forEach(([name,color], index) => {
      const button = document.createElement('button');
      button.className = 'key';
      button.style.setProperty('--song-color', color);
      button.innerHTML = `<strong>${name}</strong><span>${index + 1}</span>`;
      button.addEventListener('pointerdown', () => play(index));
      keys.appendChild(button);
    });
    function updateItemButtons() {
      itemsEl.innerHTML = '';
      scenes[currentScene].items.forEach(([name],index) => {
        const button=document.createElement('button');
        button.className='item-key'+(index===selectedItem?' active':'');
        button.innerHTML=`<b>${String.fromCharCode(65+index)}</b>${name}`;
        button.addEventListener('pointerdown',()=>{selectedItem=index;updateItemButtons();});
        itemsEl.appendChild(button);
      });
    }
    updateItemButtons();

    const audioTracks = songs.map(([, , source]) => {
      const audio = new Audio(source);
      audio.preload = 'auto';
      return audio;
    });
    const SONG_DURATION = 70;
    let currentSongIndex = null;
    audioTracks.forEach((audio,index) => audio.addEventListener('ended', () => {
      if (currentSongIndex === index) currentSongIndex = null;
    }));
    audioTracks.forEach((audio,index) => audio.addEventListener('timeupdate', () => {
      if (audio.currentTime >= SONG_DURATION) {
        audio.pause();
        audio.currentTime = 0;
        if (currentSongIndex === index) currentSongIndex = null;
      }
    }));
    async function play(index) {
      currentScene=index;
      selectedItem=0;
      updateItemButtons();
      const selected = audioTracks[index];
      if (currentSongIndex === index) {
        if (selected.paused) await selected.play();
        else selected.pause();
      } else {
        audioTracks.forEach(audio => { audio.pause(); audio.currentTime = 0; });
        currentSongIndex = index;
        selected.volume = Math.max(0, Math.min(1, state.volume));
        await selected.play();
        fetch(`/api/note/${index}?browser_audio=1`, {method:'POST'}).catch(() => {});
        state.active_note = index;
      }
      state.note_age = 0;
    }
    window.addEventListener('keydown', event => {
      if (event.repeat) return;
      const index = Number(event.key) - 1;
      if (index >= 0 && index < 3) { event.preventDefault(); play(index); }
      const itemIndex='abcd'.indexOf(event.key.toLowerCase());
      if (itemIndex >= 0) { event.preventDefault(); selectedItem=itemIndex; updateItemButtons(); }
    });

    function rgb(hex, factor=1) {
      const n = parseInt(hex.slice(1), 16);
      const r = Math.round(((n >> 16) & 255) * factor);
      const g = Math.round(((n >> 8) & 255) * factor);
      const b = Math.round((n & 255) * factor);
      return `rgb(${r},${g},${b})`;
    }
    function resize() {
      const dpr = window.devicePixelRatio || 1;
      const rect = canvas.getBoundingClientRect();
      canvas.width = Math.round(rect.width * dpr);
      canvas.height = Math.round(rect.height * dpr);
      ctx.setTransform(dpr,0,0,dpr,0,0);
    }
    window.addEventListener('resize', resize); resize();

    function starPath(x,y,outer,inner,points=5) {
      ctx.beginPath();
      for (let i=0;i<points*2;i++) {
        const angle = -Math.PI/2 + i*Math.PI/points;
        const radius = i%2 ? inner : outer;
        const px=x+Math.cos(angle)*radius, py=y+Math.sin(angle)*radius;
        i ? ctx.lineTo(px,py) : ctx.moveTo(px,py);
      }
      ctx.closePath();
    }
    function drawHolidayShape(x,y,r,shape,color) {
      ctx.save();
      ctx.shadowColor = 'rgba(0,0,0,.28)';
      ctx.shadowBlur = 28;
      ctx.shadowOffsetY = 14;
      if (shape === 'Circle') {
        // Christmas ornament
        ctx.strokeStyle='#e8c66c'; ctx.lineWidth=Math.max(2,r*.025);
        ctx.beginPath(); ctx.moveTo(x,y-r-36); ctx.lineTo(x,y-r-5); ctx.stroke();
        ctx.fillStyle='#e8c66c'; ctx.beginPath(); ctx.roundRect(x-r*.22,y-r*1.12,r*.44,r*.22,r*.05); ctx.fill();
        const g=ctx.createRadialGradient(x-r*.35,y-r*.4,r*.05,x,y,r*1.1);
        g.addColorStop(0,'#fff5e0'); g.addColorStop(.18,color); g.addColorStop(1,'#8f1726');
        ctx.fillStyle=g; ctx.beginPath(); ctx.arc(x,y,r,0,Math.PI*2); ctx.fill();
        ctx.shadowColor='transparent';
        ctx.strokeStyle='rgba(255,255,255,.5)'; ctx.lineWidth=Math.max(2,r*.035);
        ctx.beginPath(); ctx.arc(x,y,r*.72,.2,Math.PI-.2); ctx.stroke();
        ctx.fillStyle='#f3d77f';
        [[-.38,-.1],[.34,-.28],[.12,.38]].forEach(([dx,dy])=>{starPath(x+dx*r,y+dy*r,r*.09,r*.04);ctx.fill();});
      } else if (shape === 'Square') {
        // Wrapped present
        const g=ctx.createLinearGradient(x-r,y-r,x+r,y+r);
        g.addColorStop(0,color); g.addColorStop(1,'#8f1726');
        ctx.fillStyle=g; ctx.beginPath(); ctx.roundRect(x-r,y-r*.78,r*2,r*1.65,r*.13); ctx.fill();
        ctx.shadowColor='transparent'; ctx.fillStyle='#f0cf78';
        ctx.fillRect(x-r*.15,y-r*.78,r*.3,r*1.65); ctx.fillRect(x-r,y-r*.12,r*2,r*.25);
        ctx.strokeStyle='#f0cf78'; ctx.lineWidth=Math.max(6,r*.1); ctx.lineCap='round';
        ctx.beginPath(); ctx.moveTo(x,y-r*.78); ctx.bezierCurveTo(x-r*.75,y-r*1.45,x-r*.8,y-r*.65,x,y-r*.58); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(x,y-r*.78); ctx.bezierCurveTo(x+r*.75,y-r*1.45,x+r*.8,y-r*.65,x,y-r*.58); ctx.stroke();
      } else {
        // Layered Christmas tree
        ctx.shadowColor='rgba(0,0,0,.3)';
        const layers=[[0,-.82,.72],[0,-.28,.9],[0,.3,1.08]];
        layers.forEach(([dx,dy,w],i)=>{
          const g=ctx.createLinearGradient(x-r*w,y,x+r*w,y);
          g.addColorStop(0,'#0b5a3e'); g.addColorStop(.5,i===1?'#23805b':'#176c4c'); g.addColorStop(1,'#084832');
          ctx.fillStyle=g; ctx.beginPath(); ctx.moveTo(x,y-r*(1.15-i*.18)); ctx.lineTo(x-r*w,y+r*(.35+i*.28)); ctx.lineTo(x+r*w,y+r*(.35+i*.28)); ctx.closePath(); ctx.fill();
        });
        ctx.shadowColor='transparent'; ctx.fillStyle='#75412a'; ctx.fillRect(x-r*.13,y+r*.75,r*.26,r*.38);
        ctx.fillStyle='#f0cf78'; starPath(x,y-r*1.22,r*.18,r*.08); ctx.fill();
        const balls=[[-.42,.12],[.36,.08],[-.22,.5],[.46,.56],[0,-.38]];
        balls.forEach(([dx,dy],i)=>{ctx.fillStyle=i%2?color:'#f0cf78';ctx.beginPath();ctx.arc(x+dx*r,y+dy*r,r*.065,0,Math.PI*2);ctx.fill();});
      }
      ctx.restore();
    }
    function drawSceneBackground(scene,w,h) {
      ctx.save();
      if (scene===0) {
        const x=w*.5, top=h*.13, bottom=h*.88, treeW=Math.min(w*.31,h*.43);
        ctx.fillStyle='#704633';ctx.beginPath();ctx.roundRect(x-treeW*.09,bottom-h*.05,treeW*.18,h*.13,8);ctx.fill();
        const tiers=[
          {y:top,w:.42,h:h*.22,c:'#267f5d'},
          {y:top+h*.14,w:.66,h:h*.25,c:'#1e7554'},
          {y:top+h*.31,w:.86,h:h*.28,c:'#176a4b'},
          {y:top+h*.50,w:1.03,h:h*.31,c:'#105c41'}
        ];
        tiers.forEach(t=>{
          const half=treeW*t.w;
          ctx.fillStyle=t.c;ctx.beginPath();ctx.moveTo(x,t.y);ctx.bezierCurveTo(x-half*.18,t.y+t.h*.26,x-half*.62,t.y+t.h*.68,x-half,t.y+t.h);ctx.quadraticCurveTo(x-half*.52,t.y+t.h*1.10,x,t.y+t.h*.94);ctx.quadraticCurveTo(x+half*.52,t.y+t.h*1.10,x+half,t.y+t.h);ctx.bezierCurveTo(x+half*.62,t.y+t.h*.68,x+half*.18,t.y+t.h*.26,x,t.y);ctx.fill();
        });
        ctx.strokeStyle='rgba(240,207,120,.55)';ctx.lineWidth=3;
        [top+h*.28,top+h*.48,top+h*.67].forEach((gy,i)=>{ctx.beginPath();ctx.arc(x,gy,treeW*(.44+i*.17),.22,Math.PI-.22);ctx.stroke();});
        ctx.fillStyle='#f0cf78';starPath(x,top-8,treeW*.14,treeW*.06);ctx.fill();
      } else if (scene===1) {
        // Window and warm dining room
        ctx.fillStyle='rgba(255,250,240,.08)';ctx.beginPath();ctx.roundRect(w*.13,h*.08,w*.74,h*.23,20);ctx.fill();
        ctx.strokeStyle='rgba(240,207,120,.55)';ctx.lineWidth=4;ctx.beginPath();ctx.moveTo(w*.5,h*.08);ctx.lineTo(w*.5,h*.31);ctx.moveTo(w*.13,h*.195);ctx.lineTo(w*.87,h*.195);ctx.stroke();
        // Chair backs make the scene read immediately as a dining table
        ctx.strokeStyle='#75483b';ctx.lineWidth=Math.max(10,w*.007);ctx.fillStyle='#9a5149';
        [w*.19,w*.81].forEach(cx=>{ctx.beginPath();ctx.roundRect(cx-w*.045,h*.42,w*.09,h*.30,16);ctx.fill();ctx.stroke();});
        // Perspective table with cloth
        ctx.fillStyle='#7d4c36';ctx.beginPath();ctx.moveTo(w*.19,h*.48);ctx.lineTo(w*.81,h*.48);ctx.lineTo(w*.92,h*.88);ctx.lineTo(w*.08,h*.88);ctx.closePath();ctx.fill();
        ctx.fillStyle='#a33f3f';ctx.beginPath();ctx.moveTo(w*.22,h*.50);ctx.lineTo(w*.78,h*.50);ctx.lineTo(w*.86,h*.84);ctx.lineTo(w*.14,h*.84);ctx.closePath();ctx.fill();
        ctx.fillStyle='#f0cf78';ctx.beginPath();ctx.moveTo(w*.475,h*.50);ctx.lineTo(w*.525,h*.50);ctx.lineTo(w*.56,h*.84);ctx.lineTo(w*.44,h*.84);ctx.closePath();ctx.fill();
        // Place settings and cutlery
        [w*.29,w*.71].forEach(px=>{ctx.fillStyle='#f8f1e6';ctx.beginPath();ctx.ellipse(px,h*.68,w*.055,h*.038,0,0,Math.PI*2);ctx.fill();ctx.strokeStyle='#d8bf82';ctx.lineWidth=3;ctx.stroke();ctx.strokeStyle='#e8dfd0';ctx.lineWidth=4;ctx.beginPath();ctx.moveTo(px-w*.075,h*.62);ctx.lineTo(px-w*.075,h*.74);ctx.moveTo(px+w*.075,h*.62);ctx.lineTo(px+w*.075,h*.74);ctx.stroke();});
        // Candles
        [w*.45,w*.55].forEach(cx=>{ctx.fillStyle='#f4e5c9';ctx.fillRect(cx-6,h*.37,12,h*.14);ctx.fillStyle='#efb74f';ctx.beginPath();ctx.ellipse(cx,h*.36,7,13,0,0,Math.PI*2);ctx.fill();});
        ctx.strokeStyle='#633c2f';ctx.lineWidth=10;ctx.beginPath();ctx.moveTo(w*.2,h*.87);ctx.lineTo(w*.18,h);ctx.moveTo(w*.8,h*.87);ctx.lineTo(w*.82,h);ctx.stroke();
      } else {
        ctx.fillStyle='rgba(255,255,255,.16)'; ctx.beginPath();ctx.ellipse(w*.5,h*.96,w*.5,h*.22,0,0,Math.PI*2);ctx.fill();
        const x=w*.5, base=h*.85, unit=Math.min(w,h)*.13;
        ctx.fillStyle='#f7f5ed'; ctx.shadowColor='rgba(0,0,0,.18)';ctx.shadowBlur=18;
        [[base,unit],[base-unit*1.42,unit*.78],[base-unit*2.48,unit*.58]].forEach(([y,r])=>{ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);ctx.fill();});
        ctx.shadowColor='transparent'; ctx.fillStyle='#263d38';
        ctx.beginPath();ctx.arc(x-unit*.2,base-unit*2.58,4,0,Math.PI*2);ctx.arc(x+unit*.2,base-unit*2.58,4,0,Math.PI*2);ctx.fill();
      }
      ctx.restore();
    }
    function drawItem(type,x,y,size,alpha=1) {
      const s=Math.max(20,size*.42);
      ctx.save(); ctx.translate(x,y); ctx.globalAlpha=alpha; ctx.lineCap='round';ctx.lineJoin='round';
      if (type==='ball') {
        ctx.fillStyle='#e9c66b';ctx.fillRect(-s*.18,-s*.63,s*.36,s*.2);
        const g=ctx.createRadialGradient(-s*.25,-s*.2,2,0,0,s*.7);g.addColorStop(0,'#ff8b84');g.addColorStop(1,'#a91e2c');ctx.fillStyle=g;ctx.beginPath();ctx.arc(0,0,s*.55,0,Math.PI*2);ctx.fill();
      } else if(type==='star') {ctx.fillStyle='#f0cf78';starPath(0,0,s*.62,s*.27);ctx.fill();}
      else if(type==='cane') {
        ctx.strokeStyle='#fff5e8';ctx.lineWidth=s*.28;ctx.beginPath();ctx.moveTo(-s*.12,s*.55);ctx.lineTo(-s*.12,-s*.18);ctx.arc(s*.12,-s*.18,s*.24,Math.PI,0);ctx.stroke();
        ctx.strokeStyle='#c52d3b';ctx.lineWidth=s*.09;[-.42,-.14,.14,.42].forEach(v=>{ctx.beginPath();ctx.moveTo(-s*.25,v*s);ctx.lineTo(s*.02,(v+.12)*s);ctx.stroke();});
      } else if(type==='lights') {
        ctx.strokeStyle='#e7c66d';ctx.lineWidth=3;ctx.beginPath();ctx.arc(0,-s*.3,s*.75,.15,Math.PI-.15);ctx.stroke();
        ['#ef5b62','#f0cf78','#78c9a5','#7cb8e8'].forEach((c,i)=>{const a=.35+i*.78;ctx.fillStyle=c;ctx.beginPath();ctx.arc(Math.cos(a)*s*.68,-s*.3+Math.sin(a)*s*.68,s*.09,0,Math.PI*2);ctx.fill();});
      } else if(type==='turkey') {
        // Platter, roasted body, wings and drumsticks
        ctx.fillStyle='#f4e6ce';ctx.beginPath();ctx.ellipse(0,s*.38,s*.94,s*.25,0,0,Math.PI*2);ctx.fill();ctx.strokeStyle='#d6bd8f';ctx.lineWidth=3;ctx.stroke();
        const roast=ctx.createRadialGradient(-s*.2,-s*.18,3,0,0,s*.8);roast.addColorStop(0,'#d79052');roast.addColorStop(1,'#8c482e');ctx.fillStyle=roast;ctx.beginPath();ctx.ellipse(0,0,s*.68,s*.48,0,0,Math.PI*2);ctx.fill();
        ctx.strokeStyle='#7b3e29';ctx.lineWidth=s*.08;ctx.beginPath();ctx.arc(-s*.18,.02,s*.34,-1.1,1.1);ctx.stroke();
        [-1,1].forEach(d=>{ctx.strokeStyle='#b7663b';ctx.lineWidth=s*.23;ctx.beginPath();ctx.moveTo(d*s*.48,s*.10);ctx.lineTo(d*s*.78,s*.34);ctx.stroke();ctx.strokeStyle='#f0d5b0';ctx.lineWidth=s*.13;ctx.beginPath();ctx.moveTo(d*s*.76,s*.32);ctx.lineTo(d*s*.91,s*.46);ctx.stroke();});
        ctx.strokeStyle='rgba(255,255,255,.65)';ctx.lineWidth=3;[-.22,.08,.35].forEach(dx=>{ctx.beginPath();ctx.moveTo(dx*s,-s*.55);ctx.bezierCurveTo((dx-.12)*s,-s*.78,(dx+.14)*s,-s*.88,dx*s,-s*1.08);ctx.stroke();});
      } else if(type==='gingerbread') {
        ctx.strokeStyle='#b66b3f';ctx.lineWidth=s*.28;ctx.beginPath();ctx.moveTo(0,-s*.25);ctx.lineTo(0,s*.38);ctx.moveTo(-s*.42,0);ctx.lineTo(s*.42,0);ctx.moveTo(0,s*.3);ctx.lineTo(-s*.3,s*.65);ctx.moveTo(0,s*.3);ctx.lineTo(s*.3,s*.65);ctx.stroke();ctx.fillStyle='#b66b3f';ctx.beginPath();ctx.arc(0,-s*.48,s*.26,0,Math.PI*2);ctx.fill();ctx.fillStyle='#fff';ctx.beginPath();ctx.arc(-s*.08,-s*.53,2.5,0,Math.PI*2);ctx.arc(s*.08,-s*.53,2.5,0,Math.PI*2);ctx.fill();
      } else if(type==='pudding') {
        ctx.fillStyle='#f3e5cf';ctx.beginPath();ctx.ellipse(0,s*.48,s*.75,s*.18,0,0,Math.PI*2);ctx.fill();
        const pg=ctx.createLinearGradient(0,-s*.6,0,s*.5);pg.addColorStop(0,'#7b3529');pg.addColorStop(1,'#4d211d');ctx.fillStyle=pg;ctx.beginPath();ctx.arc(0,s*.08,s*.62,Math.PI,0);ctx.lineTo(s*.62,s*.44);ctx.quadraticCurveTo(0,s*.58,-s*.62,s*.44);ctx.closePath();ctx.fill();
        ctx.fillStyle='#fff4df';ctx.beginPath();ctx.arc(0,-s*.02,s*.62,Math.PI,0);ctx.quadraticCurveTo(s*.47,s*.14,s*.30,s*.30);ctx.quadraticCurveTo(s*.12,s*.18,0,s*.34);ctx.quadraticCurveTo(-s*.14,s*.14,-s*.30,s*.29);ctx.quadraticCurveTo(-s*.46,s*.12,-s*.62,-s*.02);ctx.fill();
        ctx.fillStyle='#b82735';[-.10,.07].forEach(dx=>{ctx.beginPath();ctx.arc(dx*s,-s*.55,s*.10,0,Math.PI*2);ctx.fill();});
        ctx.fillStyle='#2d744f';ctx.beginPath();ctx.ellipse(-s*.28,-s*.56,s*.26,s*.09,-.35,0,Math.PI*2);ctx.ellipse(s*.27,-s*.56,s*.26,s*.09,.35,0,Math.PI*2);ctx.fill();
      } else if(type==='cocoa') {
        ctx.fillStyle='#f3e8d5';ctx.beginPath();ctx.roundRect(-s*.52,-s*.35,s*.82,s*.78,s*.12);ctx.fill();ctx.strokeStyle='#f3e8d5';ctx.lineWidth=s*.13;ctx.beginPath();ctx.arc(s*.36,0,s*.25,-Math.PI/2,Math.PI/2);ctx.stroke();ctx.fillStyle='#74402e';ctx.beginPath();ctx.ellipse(-s*.11,-s*.31,s*.35,s*.11,0,0,Math.PI*2);ctx.fill();
      } else if(type==='hat') {
        ctx.fillStyle='#1d2927';ctx.fillRect(-s*.48,-s*.55,s*.96,s*.68);ctx.beginPath();ctx.roundRect(-s*.72,s*.06,s*1.44,s*.2,s*.08);ctx.fill();ctx.fillStyle='#b82735';ctx.fillRect(-s*.48,-s*.02,s*.96,s*.13);
      } else if(type==='scarf') {
        ctx.fillStyle='#b82735';ctx.beginPath();ctx.roundRect(-s*.68,-s*.18,s*1.36,s*.34,s*.13);ctx.fill();ctx.fillRect(s*.3,s*.05,s*.25,s*.7);ctx.strokeStyle='#f0cf78';ctx.lineWidth=3;[-.08,.12,.32,.52].forEach(v=>{ctx.beginPath();ctx.moveTo(s*.3,v*s);ctx.lineTo(s*.55,v*s);ctx.stroke();});
      } else if(type==='carrot') {
        ctx.fillStyle='#eb8b35';ctx.beginPath();ctx.moveTo(-s*.08,-s*.18);ctx.lineTo(s*.78,0);ctx.lineTo(-s*.08,s*.18);ctx.closePath();ctx.fill();
      } else if(type==='arms') {
        const a=s*2.25;
        ctx.strokeStyle='#694936';ctx.lineWidth=Math.max(5,s*.10);ctx.beginPath();ctx.moveTo(-a*.10,0);ctx.lineTo(-a*.72,-a*.25);ctx.moveTo(-a*.54,-a*.18);ctx.lineTo(-a*.68,-a*.43);ctx.moveTo(-a*.49,-a*.17);ctx.lineTo(-a*.64,-a*.04);ctx.moveTo(a*.10,0);ctx.lineTo(a*.72,-a*.25);ctx.moveTo(a*.54,-a*.18);ctx.lineTo(a*.68,-a*.43);ctx.moveTo(a*.49,-a*.17);ctx.lineTo(a*.64,-a*.04);ctx.stroke();
      }
      ctx.restore();
    }
    function render() {
      const rect = canvas.getBoundingClientRect();
      ctx.clearRect(0,0,rect.width,rect.height);
      drawSceneBackground(currentScene,rect.width,rect.height);
      placed[currentScene].forEach(item=>drawItem(item.type,item.x*rect.width,item.y*rect.height,item.size,1));
      const x=state.item_x*rect.width, y=state.item_y*rect.height;
      const selectedType=scenes[currentScene].items[selectedItem][1];
      ctx.save();ctx.strokeStyle='rgba(240,207,120,.85)';ctx.lineWidth=2;ctx.setLineDash([7,7]);ctx.beginPath();ctx.arc(x,y,Math.max(26,state.size*.32),0,Math.PI*2);ctx.stroke();ctx.restore();
      drawItem(selectedType,x,y,state.size,.72);
      const active = currentSongIndex != null && !audioTracks[currentSongIndex].paused && !audioTracks[currentSongIndex].ended;
      [...keys.children].forEach((button,index) => {
        const selected = index === currentScene;
        button.classList.toggle('active', selected);
      });
      requestAnimationFrame(render);
    }
    requestAnimationFrame(render);

    async function update() {
      try {
        const response = await fetch('/api/state', {cache:'no-store'});
        if (!response.ok) throw new Error('server error');
        state = await response.json();
        audioTracks.forEach(audio => audio.volume = Math.max(0, Math.min(1, state.volume)));
        if (lastConfirmCount === null) lastConfirmCount=state.confirm_count;
        else if (state.confirm_count > lastConfirmCount) {
          const type=scenes[currentScene].items[selectedItem][1];
          for (let i=lastConfirmCount;i<state.confirm_count;i++) placed[currentScene].push({type,x:state.item_x,y:state.item_y,size:state.size});
          lastConfirmCount=state.confirm_count;
        }
        statusEl.textContent = `${scenes[currentScene].name}  ·  Size ${Math.round(state.size)}  ·  Volume ${Math.round(state.volume*100)}%  ·  Y ${Math.round(state.item_y*100)}%`;
        const online = Object.values(state.status).filter(Boolean).length;
        connectionEl.textContent = `Raspberry Pi connected · ${online}/4 systems ready`;
      } catch (error) {
        connectionEl.textContent = 'Reconnecting to Raspberry Pi…';
      }
    }
    setInterval(update, 50); update();
  </script>
</body>
</html>'''


app = Flask(__name__)
hardware = ChromaKeysHardware()
AUDIO_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "audio")


@app.after_request
def disable_browser_cache(response):
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response


@app.get("/")
def index():
    return Response(PAGE, mimetype="text/html")


@app.get("/audio/<path:filename>")
def audio_file(filename):
    return send_from_directory(AUDIO_DIR, filename)


@app.get("/api/state")
def api_state():
    return jsonify(hardware.snapshot())


@app.post("/api/note/<int:index>")
def api_note(index):
    browser_audio = request.args.get("browser_audio") == "1"
    if not hardware.play_note(index, play_on_pi=not browser_audio):
        return jsonify({"ok": False, "error": "invalid note"}), 400
    return jsonify({"ok": True})


if __name__ == "__main__":
    print("\n".join(hardware.messages))
    print("Open http://192.168.1.20:5000 in a browser")
    app.run(host="0.0.0.0", port=5000, threaded=True, use_reloader=False)

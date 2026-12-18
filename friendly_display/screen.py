import time
import framebuf
from machine import Pin, SPI

WIDTH = 800
HEIGHT = 480

RESET_PIN = 12
DC_PIN = 8
CS_PIN = 9
BUSY_PIN = 13
SCK_PIN = 10
MOSI_PIN = 11
MISO_PIN = 28

BUSY_TIMEOUT_MS = 30000
CHUNK_SIZE = 4096


class Screen:
    white = 0x00
    black = 0xff

    def __init__(self):
        self.reset_pin = Pin(RESET_PIN, Pin.OUT)
        self.busy_pin = Pin(BUSY_PIN, Pin.IN)
        self.cs_pin = Pin(CS_PIN, Pin.OUT)
        self.dc_pin = Pin(DC_PIN, Pin.OUT)
        self.spi = SPI(1, baudrate=4_000_000, polarity=0, phase=0,
                       sck=Pin(SCK_PIN), mosi=Pin(MOSI_PIN), miso=Pin(MISO_PIN))
        self.width = WIDTH
        self.height = HEIGHT
        self.buffer = bytearray(WIDTH * HEIGHT // 8)
        self.frame = framebuf.FrameBuffer(self.buffer, WIDTH, HEIGHT, framebuf.MONO_HLSB)
        self.frame.fill(self.white)
        self.init()

    def command(self, cmd, *data):
        self.dc_pin(0)
        self.cs_pin(0)
        self.spi.write(bytes([cmd]))
        self.cs_pin(1)
        self.dc_pin(1)
        for byte in data:
            self.cs_pin(0)
            self.spi.write(bytes([byte]))
            self.cs_pin(1)

    def wait_until_idle(self):
        deadline = time.ticks_add(time.ticks_ms(), BUSY_TIMEOUT_MS)
        while self.busy_pin.value() == 0:
            if time.ticks_diff(deadline, time.ticks_ms()) <= 0:
                raise RuntimeError("e-paper busy timeout")
            self.command(0x71)
            time.sleep_ms(20)

    def reset(self):
        self.reset_pin(1)
        time.sleep_ms(50)
        self.reset_pin(0)
        time.sleep_ms(2)
        self.reset_pin(1)
        time.sleep_ms(50)

    def init(self):
        self.reset()
        self.command(0x06, 0x17, 0x17, 0x28, 0x17)
        self.command(0x01, 0x07, 0x07, 0x28, 0x17)
        self.command(0x04)
        time.sleep_ms(100)
        self.wait_until_idle()
        self.command(0x00, 0x1F)
        self.command(0x61, 0x03, 0x20, 0x01, 0xE0)
        self.command(0x15, 0x00)
        self.command(0x50, 0x10, 0x07)
        self.command(0x60, 0x22)

    def display(self):
        self.command(0x13)
        self.dc_pin(1)
        view = memoryview(self.buffer)
        for i in range(0, len(self.buffer), CHUNK_SIZE):
            self.cs_pin(0)
            self.spi.write(view[i:i + CHUNK_SIZE])
            self.cs_pin(1)
        self.command(0x12)
        time.sleep_ms(100)
        self.wait_until_idle()

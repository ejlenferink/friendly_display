import framebuf
from . import arial20 as font


class Writer:
    def __init__(self, screen):
        self.screen = screen
        self.frame = screen.frame
        self.ink = screen.black
        self.paper = screen.white
        self.line_height = font.height()

    def display(self):
        self.screen.display()

    def panel(self, panel):
        self.frame.fill_rect(panel.x, panel.y, panel.width, panel.height, self.paper)
        panel.draw(self)

    def text_width(self, text):
        return sum(font.get_ch(ch)[2] for ch in text)

    def text(self, text, x, y, max_width=None):
        cx = x
        for ch in text:
            glyph, height, width = font.get_ch(ch)
            if max_width is not None and cx + width - x > max_width:
                break
            self.frame.blit(framebuf.FrameBuffer(bytearray(glyph), width, height, framebuf.MONO_HLSB), cx, y, 0)
            cx += width

    def label(self, text, right, y):
        width = self.text_width(text)
        self.frame.fill_rect(right - width, y, width, self.line_height, self.paper)
        self.text(text, right - width, y)

    def block(self, x, y, size):
        self.frame.fill_rect(x, y, size, size, self.ink)

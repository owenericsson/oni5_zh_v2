import unittest

from scripts.title_trace import Write, check_call, history, locate, provenance, unpack, verify_pixels


class TitleTraceTests(unittest.TestCase):
    def test_signed_bg_and_map_switch(self):
        io, vram = bytearray(128), bytearray(8192)
        io[64], io[67], vram[0x1801] = 0x81, 8, 0x7f
        self.assertEqual(locate(io, vram, 0, 0), (0x9801, 127, 0x97f0))
        io[64], vram[0x1c01] = 0x89, 0x80
        self.assertEqual(locate(io, vram, 0, 0), (0x9c01, 128, 0x8800))
        io[64], vram[0x1c01] = 0x99, 1
        self.assertEqual(locate(io, vram, 0, 0), (0x9c01, 1, 0x8010))
        io[64] |= 0x20
        with self.assertRaises(ValueError):
            locate(io, vram, 0, 0)

    def test_history_not_final_buffer(self):
        first = Write(1, 0, 0xc500, 1, 0, 2, 0x101, 0x12, 256, 0, 0xc500,
                      0x4011, 0xdffe, 0x100, 0x4010, 2, 1, b'\x03\x40')
        store = first._replace(dest=0x9000, de=0x9000, src=0xc500, hl=0xc501)
        rows = [first, store, first._replace(value=9)]
        last, links = history(rows)
        rom = bytearray(0x40000)
        rom[0x100:0x102], rom[0x8010] = b'\x2a\x12', 1
        chain = provenance(rows, links, last[0x9000], rom, 1)
        self.assertEqual(chain[-1]['offset'], 0x8010)
        self.assertEqual(chain[-1]['record'], 0)
        for corrupted in (store._replace(read=9), store._replace(prev=5), store._replace(sp=0)):
            with self.assertRaises(ValueError):
                provenance([first, corrupted], links, 1, rom, 1)
        rom[0x8000:0x8003] = b'\xcd\x00\x01'
        check_call(store, rom, 0x100, 0x4003)
        with self.assertRaises(ValueError):
            check_call(store, rom, 0x200, 0x4003)

    def test_one_pixel_error(self):
        model = {'origin': [0, 0], 'rgbx': {'0': '00000000'}}
        verify_pixels(bytes(16), bytes(256), 8, (0, 0), model)
        with self.assertRaisesRegex(ValueError, 'pixel mismatch'):
            verify_pixels(bytes(16), bytes(255)+b'\x01', 8, (0, 0), model)

    def test_truncated_trace(self):
        with self.assertRaises(ValueError):
            unpack(bytes(8481))

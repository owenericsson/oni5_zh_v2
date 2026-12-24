import json
import unittest

from scripts.dialogue_study import CONFIG, draw, wrap


class Layout(unittest.TestCase):
    def test_window_and_capacity(self):
        cfg = json.loads(CONFIG.read_bytes())
        base = [bytearray([85]*160) for _ in range(144)]
        for layout,expected in zip(cfg['layouts'],[18,12,11,10,12,12],strict=True):
            size = layout[0]
            solid = {c:[(1<<size)-1]*size for c in ''.join(cfg['lines'])}
            image,cols,lines = draw(base,cfg,solid,layout)
            self.assertEqual(cols,expected)
            self.assertEqual(''.join(lines),cfg['lines'][1])
            self.assertEqual(sum(row.count(0) for row in image),23*size*size)
            for i,row in enumerate(image):
                self.assertEqual(row.count(85),16 if 8<=i<56 else 160)
        extra = dict(cfg,lines=['琥','琥'*21])
        with self.assertRaises(ValueError):
            draw(base,extra,solid,(12,14,16),inset=3)
        with self.assertRaises(ValueError):
            draw(base,cfg,solid,(12,12,19))

    def test_break(self):
        self.assertEqual(wrap('「琥金丸。」',4),['「琥金','丸。」'])

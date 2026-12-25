import unittest

from scripts.live_slots import END, FIRST, START, POOL, replay


class LiveSlots(unittest.TestCase):
    def setUp(self):
        self.cells = bytearray(2048)
        self.cells[2047] = 136
        self.rows = []
        self.writes = []
        self.groups = []
        self.start(1)
        self.column()

    def mark(self, pc, j=0, v=0):
        self.rows.append((len(self.rows), pc, j, v))

    def start(self, n):
        self.groups.append((n, str(n), 1))
        self.mark(START, bytes(self.cells), n)
        self.mark(START+1, 1, 2)

    def write(self, j, value, src=None):
        self.mark(0x19fe, j, value)
        self.writes.append((0x19fe, j, value, src))
        self.cells[j] = value

    def column(self):
        self.mark(FIRST)
        self.write(64, 130, -1)
        self.write(96, 131, -1)

    def result(self):
        self.mark(END)
        return replay(self.rows, self.writes, self.groups, bytes(self.cells))

    def test_transient_and_equal_value_non_text_writes(self):
        self.mark(START+1, 4, 0)
        self.mark(START+1)
        self.write(1000, 134)
        self.write(1000, 0)
        self.write(96, 131)
        span, = self.result()
        self.assertEqual(span.remaining, 1)
        self.assertIsNone(span.cleared)
        self.assertEqual(span.slots, POOL-{128, 130, 131, 134, 136, 161})

    def test_scroll_inherits_until_last_copy_is_overwritten(self):
        self.write(0, 130, 64)
        self.write(64, 0)
        self.start(2)
        self.write(96, 0)
        at = len(self.rows)
        self.write(0, 0)
        self.write(0, 0)
        self.column()
        old, new = self.result()
        self.assertIn(130, old.slots)
        self.assertEqual(old.remaining, 2)
        self.assertEqual(old.owned_cells, frozenset({0, 96}))
        self.assertEqual(new.owned_cells, frozenset({64, 96}))
        self.assertEqual(old.cleared, at)
        self.assertEqual(old.successor, new.first)
        self.assertEqual(new.remaining, 2)

    def test_scroll_from_unowned_cell_blocks_slot(self):
        self.write(160, 132)
        self.write(96, 132, 160)
        self.assertEqual(self.result()[0].remaining, 1)

    def test_old_cells_at_first_are_not_free(self):
        self.start(2)
        self.column()
        with self.assertRaisesRegex(ValueError, 'old cells'):
            self.result()

    def test_missing_map_provenance(self):
        self.writes.pop()
        with self.assertRaisesRegex(ValueError, 'unmatched'):
            self.result()

    def test_map_drift(self):
        self.cells[100] = 1
        self.start(2)
        with self.assertRaisesRegex(ValueError, 'map drift'):
            self.result()

    def test_clear_before_return(self):
        self.write(64, 0)
        at = len(self.rows)
        self.write(96, 0)
        self.write(1, 0)
        span, = self.result()
        self.assertEqual((span.remaining, span.cleared), (0, at))

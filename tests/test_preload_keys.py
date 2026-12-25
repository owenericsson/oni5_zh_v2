import unittest

from scripts.preload_keys import bridge, build, box_key


class PreloadKeys(unittest.TestCase):
    def test_repeated_speaker_and_delay(self):
        self.assertEqual(bridge(bytes.fromhex('61 00 61 0c 57')),b'aaW')
        self.assertEqual(bridge(bytes.fromhex('61 0f 48 09 c4 03 57')),bytes.fromhex('61 48 c4 57'))
        for bad in ('61 0f 48 09 c5 03 57','61 08 48 57','61 09 57','61 0b 7f'):
            with self.assertRaises(ValueError):
                bridge(bytes.fromhex(bad))

    def test_stack_and_alias(self):
        def row(sp,caller):
            return (0,0x21,0x1a7b,0,0,0,0,sp,caller,1,4,0x1234)
        k = box_key(row(0xdffb,0x1a59))
        self.assertEqual(k,('early',4,0x1234))
        self.assertIsNone(box_key(row(0xdffb,0x17fe)))
        self.assertNotEqual(k,box_key(row(0xdff9,0x1a59)))
        for other in (None,'different'):
            with self.assertRaises(ValueError):
                build([(k,'target'),(k,other)])

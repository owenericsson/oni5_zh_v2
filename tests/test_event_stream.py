from pathlib import Path
import unittest

from scripts.dialogue_lines import Dialogue
from scripts.dialogue_tiles import Group
from scripts.event_stream import encode, offline, verify, key, offsets
from scripts.prototype_build import TOOLS


def lookup(bank, cursor, pc=0):
    # Narrow CPU oracle for LookupEvent only. Unsupported opcodes fail closed.
    hl = a = 0
    regs = {}
    for _ in range(4096):
        op = bank[pc]
        pc += 1
        if op == 0xf0:
            a = dict(zip((0xaa,0xad,0xae),cursor))[bank[pc]]
            pc += 1
        elif op in (0x47,0x4f,0x57):
            regs[(op-0x47)//8] = a
        elif op == 0x21:
            hl = int.from_bytes(bank[pc:pc+2],'little')
            pc += 2
        elif op == 0x11:
            de = int.from_bytes(bank[pc:pc+2],'little')
            pc += 2
        elif op == 0x19:
            hl = (hl+de)&65535
        elif op == 0x26:
            hl = bank[pc]*256+(hl&255)
            pc += 1
        elif op == 0x6e:
            hl = (hl&0xff00)+bank[hl-0x4000]
        elif op == 0x92:
            a = (a-regs[2])&255
        elif op == 0xbe:
            z = a == bank[hl-0x4000]
        elif op == 0x2a:
            a = bank[hl-0x4000]
            hl += 1
        elif op == 0x23:
            hl += 1
        elif op == 0xa7:
            z,carry = not a,False
        elif op == 0xc8:
            if z:
                return None if not carry else hl
        elif op in (0xb8,0xb9,0xba):
            z = a == regs[op-0xb8]
        elif op in (0x20,0x18):
            step = int.from_bytes(bank[pc:pc+1],'little',signed=True)
            pc += 1+(step if op==0x18 or not z else 0)
        elif op == 0x66:
            hl = bank[hl-0x4000]*256+(hl&255)
        elif op == 0x6f:
            hl = (hl&0xff00)+a
        elif op == 0x37:
            carry = True
        elif op == 0xc9:
            return hl if carry else None
        else:
            raise AssertionError(hex(op))
    raise AssertionError('unbounded lookup')


class EventStreamTests(unittest.TestCase):
    def setUp(self):
        g = Group('sample',(bytes(16),),())
        self.events = [(Dialogue(str(i),i,i+3,()),[(g,1,[b'\0\0',b''])])
                       for i in (0x4000,0x4100,0x4105,0x8105)]

    @unittest.skipUnless((TOOLS/'rgbasm').exists(),'needs local RGBDS')
    def test_machine(self):
        bank = offline(self.events)
        for i,(r,_) in enumerate(self.events):
            k = key(r)
            self.assertEqual(lookup(bank,k),0x4000+len(bank)-8-(4-i)*6)
            for j in range(3):
                miss = bytearray(k)
                miss[j] ^= 128
                self.assertIsNone(lookup(bank,miss))
        with self.assertRaisesRegex(ValueError,'overflow'):
            verify(bytes(16385),0,0,[])

    def test_offsets(self):
        self.assertEqual(offsets(self.events[:3])[0],5)
        self.assertEqual(offsets([(Dialogue('wrap',0x4200,0x4203,()),[])])[255],0)
        self.assertEqual(offsets(self.events[:3])[1],0)
        self.assertEqual(offsets(self.events[:3])[2],15)
        with self.assertRaisesRegex(ValueError,'collision'):
            offsets(self.events)
        for invalid in ([],self.events*13):
            with self.assertRaisesRegex(ValueError,'size'):
                offsets(invalid)

    def test_guards(self):
        with self.assertRaisesRegex(ValueError,'duplicate'):
            encode(self.events*2)
        with self.assertRaisesRegex(ValueError,'bank'):
            key(Dialogue('bad',0x7ffe,0x8001,()))
        with self.assertRaisesRegex(ValueError,'unequal'):
            encode([(self.events[0][0],[(Group('bad',(bytes(range(16)),),()),1,[bytes(2)])])])

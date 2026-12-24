import os
from pathlib import Path
import unittest

from scripts.choice_witness import diagnose, palette_index


class InnWitness(unittest.TestCase):
    def test_palette_transition(self):
        for branch,frame in [('yes',31670),('no',31371)]:
            self.assertEqual(palette_index('sgb',branch,frame-1,0xe4),3)
            self.assertEqual(palette_index('sgb',branch,frame,0xe4),4)
            self.assertEqual(palette_index('dmg',branch,frame,0xe4),3)
            for shade in range(3):
                self.assertEqual(palette_index('sgb',branch,frame,shade<<6),shade)

    @unittest.skipUnless(os.environ.get('ONI_PICK_A'), 'private pick-a negative control')
    def test_rejected_sample(self):
        root = Path(os.environ['ONI_PICK_A'])
        for model,branch,exit_frame in [('dmg','yes',31820),('dmg','no',31520),
                                         ('sgb','yes',31822),('sgb','no',31523)]:
            with self.subTest(model=model,branch=branch):
                suffix = f'{branch}-{model}'
                errors = diagnose(root/'witness-7o63zrfd'/('base-'+suffix),
                                  root/'witness-94xj7kqd'/('pick-'+suffix),model,branch)
                expected = {'VRAM':[exit_frame,exit_frame+1,2]}
                if model=='dmg':
                    expected.update(pixels_xy=[2,48],pixels=[30965,30965,1],OAM=[30965,30965,1])
                else:
                    expected['events'] = [[30967,30968]]*2
                    if branch=='yes':
                        expected.update(exit_xy=[120,65],exit=[31821,31821,1])
                expected['preload'] = ([30961,30963,3] if model=='dmg' else
                                       [30964,31821,5] if branch=='yes' else [30964,30967,4])
                self.assertEqual(errors,expected)

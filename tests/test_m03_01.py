import json
import unittest
from copy import deepcopy

from scripts.catalog import ROOT, unique_keys, validate


class Catalog(unittest.TestCase):
    def setUp(self):
        self.doc = json.loads((ROOT/'tests/catalog.json').read_text(), object_pairs_hook=unique_keys)
        self.sha = json.loads((ROOT/'data/original.json').read_text())['sha256']

    def check(self, doc):
        return validate(doc, 'synthetic', self.sha)

    def test_shared_record_independent_triggers(self):
        self.doc['triggers'].reverse()
        self.assertEqual(self.check(self.doc), (1, 2))
        self.assertEqual({e['id']: e['verification'] for e in self.doc['triggers']},
                         {'E000001': 'natural', 'E000002': 'pending'})

    def test_untranslated_static_record(self):
        self.doc['triggers'] = []
        self.doc['records'][0].update(zh=None, review='pending')
        self.assertEqual(self.check(self.doc), (1, 0))

    def test_scope_and_fingerprint(self):
        for scope, sha in [('original', self.sha), ('synthetic', '0'*64)]:
            with self.assertRaisesRegex(ValueError, 'scope or ROM'):
                validate(self.doc, scope, sha)

    def test_duplicate_key(self):
        with self.assertRaisesRegex(ValueError, 'duplicate JSON key'):
            json.loads('{"id":1,"id":2}', object_pairs_hook=unique_keys)

    def test_duplicate_ids_and_required_fields(self):
        for name in ('records', 'triggers', 'terms', 'macros'):
            doc = deepcopy(self.doc)
            doc[name].append(doc[name][0])
            with self.assertRaisesRegex(ValueError, 'duplicate ID'):
                self.check(doc)
            for field in self.doc[name][0]:
                with self.subTest(name=name, field=field), self.assertRaisesRegex(ValueError, 'missing'):
                    doc = deepcopy(self.doc)
                    del doc[name][0][field]
                    self.check(doc)

    def test_bad_references_and_states(self):
        for name, patch, message in [
            ('records', {'terms': ['T999999']}, 'unknown term'),
            ('records', {'macros': [{'id': 'M999999', 'args': []}]}, 'unknown macro'),
            ('records', {'macros': [{'id': 'M000001', 'args': []}]}, 'argument count'),
            ('records', {'zh': '  '}, 'translation/review'),
            ('records', {'review': 'draft'}, 'unapproved'),
            ('triggers', {'record': 'R999999'}, 'unknown record'),
            ('triggers', {'id': 'R000001'}, 'invalid ID'),
            ('triggers', {'condition': ''}, 'empty condition'),
            ('triggers', {'compiled': 1}, 'boolean'),
            ('triggers', {'evidence': None}, 'invalid evidence'),
            ('triggers', {'compiled': False}, 'uncompiled'),
            ('triggers', {'extra': True}, 'unknown')]:
            with self.subTest(patch=patch), self.assertRaisesRegex(ValueError, message):
                doc = deepcopy(self.doc)
                doc[name][0].update(patch)
                self.check(doc)

    def test_physical_and_logical_addresses(self):
        for name, field in [('records', 'location'), ('triggers', 'entry')]:
            for patch in [dict(offset=0), dict(bank=True), dict(cpu=0), dict(length=0), dict(length=16385)]:
                with self.subTest(name=name, patch=patch), self.assertRaisesRegex(ValueError, field):
                    doc = deepcopy(self.doc)
                    doc[name][0][field].update(patch)
                    self.check(doc)

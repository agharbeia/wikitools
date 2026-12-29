"""Exercise the transmerge CLI without changing any source catalogue."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / 'transmerge.py'


class CatalogueOperations(unittest.TestCase):
	def setUp(self):
		temp = tempfile.TemporaryDirectory()
		self.addCleanup(temp.cleanup)
		self.directory = Path(temp.name)
		self.base = {
			'@metadata': {'authors': ['A']},
			'z': 'قديم',
			'shared': 'محلي',
			'a': 'same',
			'empty': '',
		}
		self.other = {
			'@metadata': {'authors': ['B']},
			'empty': 'fallback',
			'new': 'same',
			'shared': 'upstream',
			'last': 'آخر',
		}
		self.catalogue = self.directory / 'other.json'
		self.catalogue.write_text(json.dumps(self.other, ensure_ascii=False), encoding='utf-8')

	def run_cli(self, operation, *paths, base=None):
		return subprocess.run(
			[sys.executable, '-X', 'utf8', str(SCRIPT), operation,
			 '--quiet', '--catalogue', str(self.catalogue), *paths],
			input=json.dumps(base) if base is not None else None,
			capture_output=True, encoding='utf-8', check=True,
		)

	def test_union_appends_only_new_ids_in_catalogue_order(self):
		expected = dict(self.base, new='same', last='آخر')
		result = self.run_cli('union', base=self.base)
		self.assertEqual(result.stderr, '')
		self.assertEqual(list(json.loads(result.stdout).items()), list(expected.items()))

	def test_intersection_uses_ids_and_keeps_base_values_and_order(self):
		result = self.run_cli('intersection', base=self.base)
		self.assertEqual(list(json.loads(result.stdout).items()), [
			('@metadata', self.base['@metadata']), ('shared', 'محلي'), ('empty', ''),
		])

	def test_difference_writes_only_base_ids_missing_from_other(self):
		base = self.directory / 'base.json'
		output = self.directory / 'difference.json'
		base.write_text(json.dumps(self.base), encoding='utf-8')
		result = self.run_cli('difference', str(base), str(output))
		self.assertEqual(result.stdout, '')
		self.assertEqual(json.loads(output.read_text(encoding='utf-8')),
		                 {'@metadata': self.base['@metadata'], 'z': 'قديم', 'a': 'same'})
		self.assertEqual(json.loads(base.read_text(encoding='utf-8')), self.base)
		self.assertEqual(json.loads(self.catalogue.read_text(encoding='utf-8')), self.other)

	def test_empty_base_does_not_inherit_other_metadata(self):
		for operation in ('union', 'intersection', 'difference'):
			with self.subTest(operation=operation):
				expected = dict(self.other) if operation == 'union' else {}
				expected.pop('@metadata', None)
				result = self.run_cli(operation, base={})
				self.assertEqual(json.loads(result.stdout), expected)


if __name__ == '__main__':
	unittest.main()

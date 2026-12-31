import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from tdsr import tdsr


class SpeechDispatcherTest(unittest.TestCase):
	def run_backend(self, language):
		with tempfile.TemporaryDirectory() as directory:
			module = Path(directory, 'speechd')
			module.mkdir()
			(module / '__init__.py').touch()
			(module / 'client.py').write_text("""
class SSIPCommandError(Exception):
	pass

class SSIPClient:
	def __init__(self, name):
		pass
	def set_language(self, language):
		if language == 'xx':
			raise SSIPCommandError()
		print('language', language)
	def speak(self, text):
		print('speech', text)
	def close(self):
		pass
""")
			env = dict(os.environ, PYTHONPATH=directory, TDSR_SPEECHD_LANGUAGE=language)
			result = subprocess.run(tdsr.speechdispatcher_command(), input='sHello\n',
				text=True, capture_output=True, check=True, timeout=5, env=env)
			return result.stdout.splitlines()

	def test_default(self):
		self.assertEqual(self.run_backend(''), ['speech Hello'])

	def test_swedish(self):
		self.assertEqual(self.run_backend('sv'), ['language sv', 'speech Hello'])

	def test_rejected_language_keeps_speech(self):
		self.assertEqual(self.run_backend('xx'), ['speech Hello'])

	def test_invalid_language_keeps_speech(self):
		self.assertEqual(self.run_backend('sv\nfoo'), ['speech Hello'])

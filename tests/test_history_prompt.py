import unittest
from unittest.mock import patch

import pyte

from tdsr import tdsr


class HistoryPromptTest(unittest.TestCase):
	def setUp(self):
		self.spoken = []
		context = patch.multiple(tdsr, state=tdsr.State(), screen=pyte.Screen(40, 2),
			say=self.spoken.append, create=True)
		context.start()
		self.addCleanup(context.stop)
		self.config = tdsr.state.config['speech']
		pyte.Stream(tdsr.screen).feed('user:~$ echo $HOME')

	def arrow(self, handler):
		with patch.object(tdsr, 'CURSOR_TIMEOUT', 0):
			self.assertEqual(handler(), tdsr.KeyHandler.PASSTHROUGH)
			tdsr.run_scheduled()

	def test_plugin_setting_does_not_hide_text(self):
		self.config['prompt'] = '.*'
		self.arrow(tdsr.arrow_up)
		self.assertEqual(self.spoken, ['user:~$ echo $HOME'])

	def test_only_arrow_feedback_skips_prompt(self):
		self.config['history_prompt'] = r'user:.*?\$ '
		self.arrow(tdsr.arrow_up)
		self.arrow(tdsr.arrow_down)
		tdsr.sayline(0)
		self.assertEqual(self.spoken, ['echo $HOME', 'echo $HOME', 'user:~$ echo $HOME'])

	def test_invalid_pattern_keeps_line(self):
		self.config['history_prompt'] = '['
		self.arrow(tdsr.arrow_down)
		self.assertEqual(self.spoken, ['user:~$ echo $HOME'])

	def test_prompt_alone(self):
		self.config['history_prompt'] = r'user:~\$\s*'
		pyte.Stream(tdsr.screen).feed('\r\nuser:~$ ')
		self.arrow(tdsr.arrow_up)
		self.assertEqual(self.spoken, ['blank'])

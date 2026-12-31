import unittest
from unittest.mock import Mock, patch

import pyte

from tdsr import tdsr


class CombiningTest(unittest.TestCase):
	def setUp(self):
		state = tdsr.State()
		state.symbols_re = None
		self.synth = Mock()
		context = patch.multiple(tdsr, state=state, screen=pyte.Screen(20, 2),
			synth=self.synth, create=True)
		context.start()
		self.addCleanup(context.stop)
		pyte.Stream(tdsr.screen).feed('x\u0301a')

	def test_read_cell(self):
		tdsr.saychar(0, 0)
		self.synth.send.assert_called_once_with('sx\u0301\n')

	def test_report_each_code_point(self):
		tdsr.say_char_code(0, 0)
		self.synth.send.assert_called_once_with('s120, 0 x 7 8, 769, 0 x 3 0 1\n')

	def test_single_character(self):
		tdsr.saychar(0, 1)
		self.synth.send.assert_called_once_with('la\n')

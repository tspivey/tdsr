import unittest
from io import StringIO
from unittest.mock import Mock, patch

from tdsr import tdsr


class BackspaceTest(unittest.TestCase):
	def setUp(self):
		state = tdsr.State()
		state.config['symbols']['32'] = 'space'
		state.symbols_re = state.build_symbols_re()
		self.synth = Mock()
		context = patch.multiple(tdsr, state=state, screen=None,
			synth=self.synth, speech_buffer=StringIO(), lastkey='', create=True)
		context.start()
		self.addCleanup(context.stop)
		self.screen = tdsr.screen = tdsr.MyScreen(20, 2)

	def test_space_echo_and_backspace_are_distinct(self):
		tdsr.lastkey = ' '
		self.screen.draw(' ')
		self.synth.send.assert_called_once_with('sspace\n')
		for key in (b'\x08', b'\x7f'):
			with self.subTest(key=key), patch.object(tdsr.os, 'write') as write:
				self.synth.reset_mock()
				tdsr.KeyHandler(tdsr.keymap, fd=42).process(key)
				self.synth.send.assert_called_once_with('sbackspace space\n')
				write.assert_called_once_with(42, key)

	def test_custom_space_name(self):
		tdsr.state.config['symbols']['32'] = 'blank'
		self.screen.draw(' ')
		tdsr.handle_backspace()
		self.synth.send.assert_called_once_with('sbackspace blank\n')

	def test_letter_keeps_character_speech(self):
		self.screen.draw('a')
		tdsr.handle_backspace()
		self.synth.send.assert_called_once_with('la\n')

	def test_start_of_line(self):
		self.assertEqual(tdsr.handle_backspace(), tdsr.KeyHandler.PASSTHROUGH)
		self.synth.send.assert_not_called()

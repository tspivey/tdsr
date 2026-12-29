import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from tdsr import tdsr


class CursorInputTests(unittest.TestCase):

	def setUp(self):
		self.state = tdsr.State()
		self.state.symbols_re = None
		self.screen = SimpleNamespace(
			cursor=SimpleNamespace(x=0, y=0), columns=9,
			buffer=[[SimpleNamespace(data=c) for c in row]
				for row in ('first row', 'last row ')],
			child_wants_focus_events=lambda: False,
		)
		self.synth = SimpleNamespace(send=Mock())
		self.write = Mock()
		self.clock = Mock(return_value=0)
		for patcher in (
			patch.multiple(tdsr, state=self.state, screen=self.screen,
				synth=self.synth, lastkey='', create=True),
			patch.object(tdsr.os, 'write', self.write),
			patch.object(tdsr.time, 'monotonic', self.clock),
		):
			patcher.start()
			self.addCleanup(patcher.stop)
		self.handler = tdsr.KeyHandler(tdsr.keymap, 7)
		self.state.key_handlers = [self.handler]

	def assert_final_read(self, data, expected):
		self.write.reset_mock()
		self.synth.send.reset_mock()
		self.clock.return_value = 0
		tdsr.process_input(data, 7)
		self.write.assert_called_once_with(7, data)
		self.assertEqual(len(self.state.delayed_functions), 1)
		self.assertTrue(self.state.tempsilence)
		self.synth.send.assert_called_once_with('x\n')
		# A synthetic redraw completes before the existing cursor-read deadline.
		self.screen.cursor.x, self.screen.cursor.y = 2, 1
		self.clock.return_value = 1
		tdsr.run_scheduled()
		self.assertEqual(self.synth.send.call_args_list[-1].args, (expected,))
		self.assertEqual(self.state.delayed_functions, [])

	def test_csi_ss3_and_mixed_bursts_read_only_the_final_position(self):
		for prefix in (b'\x1b[', b'\x1bO'):
			for direction in b'ABCD':
				data = b'\x1b[C' + prefix + bytes([direction])
				with self.subTest(data=data):
					expected = 'slast row\n' if direction in b'AB' else 'ls\n'
					self.assert_final_read(data, expected)

	def test_large_burst_uses_one_write_and_one_cursor_callback(self):
		self.assert_final_read(b'\x1b[C' * 1365, 'ls\n')

	def test_single_arrow_keeps_existing_behavior(self):
		self.assert_final_read(b'\x1b[C', 'ls\n')

	def test_exact_and_repeated_shortcuts_take_precedence(self):
		data = b'\x1b[C\x1b[D'
		single, repeated, plugin = Mock(), Mock(), Mock()
		with patch.dict(tdsr.keymap, {data: single, data * 2: repeated, b'\x1bz': plugin}):
			tdsr.process_input(data, 7)
			tdsr.process_input(data, 7)
			tdsr.process_input(b'\x1bz', 7)
		single.assert_called_once_with()
		repeated.assert_called_once_with()
		plugin.assert_called_once_with()
		self.write.assert_not_called()
		self.assertEqual(self.state.delayed_functions, [])

	def test_custom_arrow_binding_is_not_called_for_an_unknown_burst(self):
		data = b'\x1b[C\x1b[C'
		custom = Mock()
		with patch.dict(tdsr.keymap, {b'\x1b[C': custom}):
			tdsr.process_input(data, 7)
		custom.assert_not_called()
		self.write.assert_called_once_with(7, data)
		self.assertEqual(self.state.delayed_functions, [])

	def test_custom_maps_and_modal_handlers_keep_the_original_chunk(self):
		data = b'\x1b[C\x1b[C'
		class ModalKeyHandler(tdsr.KeyHandler):
			pass
		for handler in (tdsr.KeyHandler({b'\x1b[C': Mock()}, 7),
				ModalKeyHandler(tdsr.keymap, 7), tdsr.ConfigHandler(),
				tdsr.CopyHandler(), tdsr.BufferHandler()):
			with self.subTest(handler=type(handler).__name__):
				self.state.key_handlers = [handler]
				with patch.object(handler, 'process', wraps=handler.process) as process:
					tdsr.process_input(data, 7)
				process.assert_called_once_with(data)
				self.assertEqual(self.state.delayed_functions, [])

	def test_unknown_bursts_keep_original_repeat_accounting(self):
		burst = b'\x1b[C\x1b[C'
		for data, count in ((burst, 1), (burst, 2), (b'\x1b[C', 1)):
			tdsr.process_input(data, 7)
			self.assertEqual(self.handler.last_key, data)
			self.assertEqual(self.handler.repeat_count, count)
			self.assertEqual(len(self.state.delayed_functions), 1)

	def test_text_paste_utf8_and_incomplete_or_other_controls_stay_unchanged(self):
		for data in (
			b'ordinary text', 'café'.encode(), b'\xc3', b'\xa9', b'\x1b',
			b'\x1b[', b'C', b'\x1bOA\x1bO', b'B',
			b'text\x1b[C\x1b[C', b'\x1b[C\x1b[Ctext',
			b'\x1bc\x1b[C\x1b[C',
			b'\x1b[200~\x1b[C\x1b[C\x1b[201~',
			b'\x1b[1;2C\x1b[1;2C', b'\x1b[1;2R\x1b[C\x1b[C',
			b'\x1b[?1;2c\x1b[C\x1b[C', b'\x1b]0;title\x07\x1b[C\x1b[C',
		):
			with self.subTest(data=data):
				self.write.reset_mock()
				tdsr.process_input(data, 7)
				self.write.assert_called_once_with(7, data)
				self.assertEqual(self.state.delayed_functions, [])
				self.assertEqual(self.state.key_handlers, [self.handler])

	def test_arrows_after_entering_config_stay_with_the_config_handler(self):
		tdsr.process_input(b'\x1bc', 7)
		handler = self.state.key_handlers[-1]
		self.assertIsInstance(handler, tdsr.ConfigHandler)
		tdsr.process_input(b'\x1b[C\x1b[C', 7)
		self.assertEqual(self.state.key_handlers, [self.handler, handler])
		self.write.assert_not_called()
		self.assertEqual(self.state.delayed_functions, [])

	def test_focus_report_handling_is_unchanged(self):
		tdsr.process_input(b'\x1b[O\x1b[C\x1b[C', 7)
		self.assertFalse(self.state.focused)
		self.write.assert_called_once_with(7, b'\x1b[C\x1b[C')
		self.assertEqual(len(self.state.delayed_functions), 1)


if __name__ == '__main__':
	unittest.main()

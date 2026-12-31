import io
import shutil
import subprocess
import unittest
from unittest.mock import Mock, call

from examples import braille, emacspeak


class OutputExamplesTest(unittest.TestCase):
	def test_commands(self):
		output = io.StringIO()
		emacspeak.forward(['sone\n', 'lA\n', 'x\n', 'r20\n'], output)
		self.assertEqual(output.getvalue(), 'q "one"\nd\nl "A"\ns\n')

	@unittest.skipUnless(shutil.which('tclsh'), 'needs Tcl')
	def test_terminal_text_is_one_literal_argument(self):
		output = io.StringIO()
		text = 'å 中文 { } [clock seconds] $value " ; ' + chr(92)
		emacspeak.forward(['s' + text + '\n'], output)
		script = 'proc q {text} {puts $text}\nproc d {} {}\n' + output.getvalue()
		result = subprocess.run(['tclsh'], input=script, text=True, timeout=5,
			capture_output=True, check=True)
		self.assertEqual(result.stderr, '')
		self.assertEqual(result.stdout, text + '\n')

	def test_braille_messages(self):
		device = Mock()
		braille.display(['sHej\n', 'x\n', 'v20\n', 'lÅ\n'], device)
		self.assertEqual(device.mock_calls, [call.enterTtyMode(), call.ignoreAllKeys(),
			call.writeText('Hej'), call.writeText('Å'), call.leaveTtyMode(), call.closeConnection()])

	def test_release_display_on_failure(self):
		device = Mock()
		device.writeText.side_effect = OSError()
		with self.assertRaises(OSError):
			braille.display(['sHello\n'], device)
		device.leaveTtyMode.assert_called_once_with()
		device.closeConnection.assert_called_once_with()

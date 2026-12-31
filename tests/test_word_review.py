import unittest
from unittest.mock import patch

import pyte

from tdsr import tdsr


class WordReviewTest(unittest.TestCase):
	def setUp(self):
		self.screen = pyte.Screen(8, 3)
		pyte.Stream(self.screen).feed("one last\r\n\r\n  two  x")
		self.state = tdsr.State()
		self.speech = []
		context = patch.multiple(tdsr, screen=self.screen, state=self.state,
			say=self.speech.append, create=True)
		context.start()
		self.addCleanup(context.stop)

	def test_default_stays_on_line(self):
		pyte.Stream(self.screen).feed("\x1b[Hone end ")
		self.state.revx = 4
		tdsr.nextword()
		self.assertEqual(self.speech, ["right", "end"])
		self.assertEqual((self.state.revx, self.state.revy), (4, 0))

	def test_crosses_blank_line_in_both_directions(self):
		self.state.config["speech"]["words_across_lines"] = "true"
		self.state.revx = 5
		tdsr.nextword()
		self.assertEqual((self.state.revx, self.state.revy), (2, 2))
		tdsr.prevword()
		self.assertEqual((self.state.revx, self.state.revy), (4, 0))
		self.assertEqual(self.speech, ["two", "last"])

	def test_edges_do_not_cycle(self):
		self.state.config["speech"]["words_across_lines"] = "true"
		tdsr.prevword()
		self.assertEqual(self.speech, ["left", "one"])
		self.state.revy, self.state.revx = 2, 2
		tdsr.nextword()
		tdsr.nextword()
		self.assertEqual(self.speech[-3:], ["x", "right", "x"])
		self.assertEqual((self.state.revx, self.state.revy), (7, 2))

	def test_wide_characters_at_row_boundary(self):
		self.state.config["speech"]["words_across_lines"] = "true"
		self.screen.reset()
		pyte.Stream(self.screen).feed("一二三四\r\n五六")
		tdsr.nextword()
		self.assertEqual((self.state.revx, self.state.revy), (0, 1))
		tdsr.prevword()
		self.assertEqual((self.state.revx, self.state.revy), (0, 0))
		self.assertEqual(self.speech, ["五六", "一二三四"])

	def test_toggle(self):
		with patch.object(self.state, "save_config") as save:
			toggle = tdsr.ConfigHandler().keymap[b'w']
			for enabled in (True, False):
				toggle()
				self.assertEqual(self.state.config.getboolean("speech", "words_across_lines"), enabled)
			self.assertEqual(save.call_count, 2)

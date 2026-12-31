"""Forward TDSR output to an Emacspeak server with a Tcl command loop."""
import subprocess
import sys


def quote(text):
	# Quote a single Tcl word. Terminal text is data, never a command.
	text = text.replace('\\', '\\\\').replace('"', '\\"')
	text = text.replace('$', '\\$').replace('[', '\\[')
	return '"' + text.replace('\r', ' ').replace('\x00', ' ') + '"'


def forward(source, target):
	for line in source:
		command, text = line[:1], line[1:].rstrip('\n')
		if command == 'x':
			target.write('s\n')
		elif command == 's' and text:
			target.write('q ' + quote(text) + '\nd\n')
		elif command == 'l' and text:
			target.write('l ' + quote(text) + '\n')
		else:
			continue
		target.flush()


if __name__ == '__main__':
	if len(sys.argv) < 2:
		sys.exit('Expected the path to an Emacspeak Tcl speech server')
	sys.stdin.reconfigure(encoding='utf-8')
	with subprocess.Popen(sys.argv[1:], stdin=subprocess.PIPE, encoding='utf-8') as server:
		forward(sys.stdin, server.stdin)

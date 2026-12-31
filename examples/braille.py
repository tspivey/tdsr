"""Display the latest TDSR utterance using a running BRLTTY server."""
import sys


def display(source, connection):
	try:
		connection.enterTtyMode()
		try:
			# Leave routing keys and other device controls with BRLTTY.
			connection.ignoreAllKeys()
			for line in source:
				if line[:1] in ('s', 'l'):
					text = line[1:].rstrip('\n')
					if text:
						connection.writeText(text)
		finally:
			connection.leaveTtyMode()
	finally:
		connection.closeConnection()


if __name__ == '__main__':
	import brlapi

	sys.stdin.reconfigure(encoding='utf-8')
	display(sys.stdin, brlapi.Connection())

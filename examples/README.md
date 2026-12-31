# Optional output adapters

These experimental examples use the existing `-s` interface. Run them from
the repository root. They replace normal speech for one session. Start
TDSR without `-s` to return to your usual backend. Keep another way to
read your terminal available when testing.

## Emacspeak Tcl servers

```sh
bin/tdsr -s 'python3 examples/emacspeak.py /absolute/path/to/server'
```

Replace the final argument with an installed, trusted Emacspeak server
that reads Tcl commands on standard input. This example implements text
queueing and dispatch, letter echo and cancellation from the
[Emacspeak server protocol](https://tvraman.github.io/emacspeak/manual/TTS-Servers.html).
It leaves voice, volume and rate at the server's defaults. It does not
target servers with a non-Tcl command parser. Test with ordinary text
first, as engines can have their own pronunciation and markup rules.

## Latest utterance on a braille display

```sh
bin/tdsr -s 'python3 examples/braille.py'
```

Use a terminal that a running [BRLTTY](https://brltty.app/) can associate
with your display. The Python interpreter must have the BrlAPI bindings
(`python3 -c "import brlapi"`). This example displays the latest spoken
text or character, including symbol names. Review by word for long lines.
BrlAPI clips text to the display size. Rapid output replaces earlier text.
This is not a screen mirror, and does not implement panning, cursor routing
or contracted braille translation. Key handling stays with BRLTTY.

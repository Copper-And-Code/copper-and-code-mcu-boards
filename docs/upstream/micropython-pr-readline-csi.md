<!--
Draft pull request for micropython/micropython. Written on 2026-12-08 in the audit of the public repositories. Not filed.
Review, then file it yourself: no agent opens issues or pull requests upstream.
The sections "Before sending" and "The upstream's rules" are notes for the author: leave them
out of what is filed.
-->

# shared/readline: drop CSI sequences it does not know, whole

The patch is on the branch `companion` of copper-and-code-mcu-boards, not on `main` yet.

## Smallest case

Read from the code, not run again in this audit: at the REPL of any port, from a terminal that
sends xterm function keys, press F5 (`ESC [ 1 5 ~`): a `~` is typed into the line. On a port
without the emacs word moves (stm32), Ctrl+Left (`ESC [ 1 ; 5 D`) types `5D`. With the unix port, from a shell:
`printf 'x\033[15~\r' | micropython -i` (not run in this audit; check the REPL echoes `x~`).

The state machine of `readline_process_char()` keeps one parameter digit after `ESC [` and
reads one more byte: if that byte is not one it knows (`~`, or `;` and the word moves), it is
dropped and the sequence ends there, so every byte after it is taken as text. For F5 the `5`
is dropped and the `~` typed; for Ctrl+Left the `;` is dropped and `5D` typed.

## The change

`patches/micropython/0003-readline-drop-unknown-csi-sequences.patch` (branch `companion`): in
the state after a parameter digit, more parameter bytes (ECMA-48 0x30-0x3F) are read up to the
final byte and the sequence is dropped. The patch names its test:
`tests/test_readline_xterm.py` of
[copper-and-code-link](https://github.com/Copper-And-Code/copper-and-code-link), on unix builds; the
pull request needs the test with it (MicroPython's `tests/` has REPL tests to follow).

## Versions

MicroPython v1.29.0. Still the same on `master` at `e7aa3ab1ab` (2026-12-08): after the
`ctrl+left` case, any other byte goes to `DEBUG_printf` and the escape state is left with the
rest of the sequence to come.

## Before sending

- Write the test for MicroPython's own test suite.
- Measure the code size on a small port (the change adds one branch).

## The upstream's rules (read on 2026-12-08)

- [CONTRIBUTING.md](https://github.com/micropython/micropython/blob/master/CONTRIBUTING.md) sends
  to the [Contributor Guidelines](https://github.com/micropython/micropython/wiki/ContributorGuidelines)
  and the [Code Conventions](https://github.com/micropython/micropython/blob/master/CODECONVENTIONS.md).
- Every commit is signed off (`git commit -s`), with the contributor's full real name and a working
  e-mail address: the owner does that, not an agent. The title starts with the path of what it
  changes (`rp2:`, `shared/readline:`, `extmod/nimble:`).
- **Generative AI** ([policy](https://github.com/micropython/micropython/wiki/ContributorGuidelines#generative-ai-policy)):
  AI tools are welcome, but the human contributor reads and validates the code, answers the
  review personally (no copying to and from a chatbot), and does not let an agent open the pull
  request. The [pull request template](https://github.com/micropython/micropython/blob/master/.github/pull_request_template.md)
  asks every pull request to answer "I used generative AI tools when creating this PR, but a human
  has checked the code and is responsible for the code and the description above": this change
  was written with an AI assistant, so that is the answer, and the owner must have read it first.
- The template also asks for a summary, what was tested and on which boards, and the trade-offs
  (code size).

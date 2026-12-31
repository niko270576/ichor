# Ichor

<img src="../images/social-preview-en.png" alt="Ichor">

Ichor (the golden blood of the Greek gods) is the next step after Nous and Nous 2. A program is Ichor when its first line says `ichor`. Programs that start with `nous 3` still run, unchanged.

Everything in one language: all of Nous (programs, apps, games, agents, small neural networks), all of Nous 2 (big AI
models from zero), all of Python and Claude Code, and Rust and Blood code inside the program. The speed comes from
fast functions (5 to 40 times faster) and from Rust and Blood blocks (about 35 times here); the rest of the code runs as
fast as in Nous 2. What it has:

- **Rust and Blood code**: write `rust:` or `blood:` and the code below it, indented; every `pub fn` becomes a function.
  It needs their compiler: `install("rust")` or `install("blood")`. See example 23
- **fast functions**: write `fast` in front of a function and it becomes machine code, usually 5 to 40 times faster,
  with checks for list bounds, division by zero and integers that get too big
- **tests inside the program**, also with random values that shrink a failing example by themselves
- **concurrently**: many things at once, e.g. several questions to the AI in the time of one
- **match** (Python 3.10 or newer)

A program is Ichor when its first line says `ichor`.

## Getting started

**Windows:** double-click `ichor.bat`, then:

    ichor examples\19-ichor-fast.nous

**Mac and Linux:** `./ichor.sh examples/19-ichor-fast.nous` (Python 3.9 or newer, and `pip install numpy`).

Fast functions need a C compiler. Linux and Mac usually have one; otherwise run once a program with `install("fast")`.
For the big models of Nous 2: `ichor examples\18-nous2-install.nous` once.

## Examples

- `1` to `13` Nous, `14` to `18` Nous 2
- `19` fast functions, `20` tests, `21` concurrently, `22` everything together, `23` Rust and Blood

The full guide is in `NOUS.md`, with Ichor in the section "Ichor".

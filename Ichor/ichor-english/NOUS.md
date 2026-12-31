# The Nous language

Nous is all of Python plus its own commands for AI and graphics. Every Python program runs as it is. The commands can be written in English or in Greek. Blocks need an indent of 4 spaces.

## Basics

```
print "Hello", 5                      # print without brackets
if x > 3:
    print "big"
else if x == 3 or x == 2:             # same as elif
    print "medium"
else:
    print "small"
for i in range(5):
    print i
while x > 0: x -= 1
def double(x):
    return x * 2
5 |> double |> print                  # pipe, same as print(double(5))
```

Ready without import: random, math, json, time, input(), load_text(file), fetch(link), sleep(seconds).

## Your own neural network

```
model Brain:
    input 2                           # how many numbers it takes
    dense 24, relu                    # layer: relu, gelu, tanh, sigmoid, softmax, linear
    dropout 0.1
    dense 3, softmax                  # softmax for categories, sigmoid for yes/no, linear for numbers
train Brain, X, Y, epochs=100, lr=0.01, batch=32
print Brain([1, 2])                   # prediction
print Brain.chances([1, 2])           # how sure it is
print Brain.score(X, Y)               # share of correct answers
Brain.save("brain.npz")               # and Brain.load("brain.npz")
```

X is a list of lists of numbers and Y a list of numbers or words. Models go outside the app.

## AI that sees images

```
model Eye:
    input 28, 28                      # height, width. For colour: input 28, 28, 3
    conv 8                            # 8 filters 3x3. Optionally: conv 8, 5, relu
    pool 2                            # halves the image
    dense 10, softmax
```

Each image in X is a list of rows of numbers. Data from a file: load_csv("file.csv") gives a list of dictionaries.

## Your own language model

```
model Poet:
    tokens my_text, context=48        # learns from the characters of the text
    embed 64
    transformer 4, layers=2           # 4 heads, 2 blocks
train Poet, my_text, steps=500
print Poet.write("start", 200, heat=0.7)
```

## Big models

```
a = ask "What is photosynthesis?"
a = ask "A question" using "claude"                   # claude, gemini, chatgpt, grok, local
l = ask "Name 3 animals" as list[str]                 # typed answer
t = together "A hard question"                        # asks the group and merges the answers
use "gemini"                                          # default for the whole program

ai def translate(text: str) -> str using "claude":
    "Translate into French: {text}"
```

Checked types: str, int, float, bool, list[...], dict, Literal[...] and dataclass.

Without Kombos, the commands that ask an AI need an OpenRouter key in the `OPENROUTER_API_KEY` environment variable.

## Agents

```
def weather(city: str):
    "Tells the weather in a city"     # the description the agent reads
    return "sunny, 20 degrees"

agent Helper using "claude":
    goal "You help with day trips"
    tools weather                     # one or more functions
    steps 8
print Helper("Where should I go tomorrow?")

facts = knowledge(load_text("book.txt"))              # facts.search as a tool
space = workspace("project")                          # space.tools: reads, writes, runs files, with permission
```

## Claude Code inside Python

```
print code "Make a game in the file game.py", folder="project"
a = code "What does this code do?", folder="project", edit=False      # only reads
```

On your computer it runs the Claude Code you have installed, with your own account. If it isn't there, the Nous programmer does the job with the model you are connected to, and asks before it writes or runs a file.

## Connecting other models and code

```
connect A, "gemini"                                   # a model you are connected to
connect B, url="http://localhost:1234/v1", model="name", key="KEY_VARIABLE_NAME"    # an OpenAI-compatible server
connect C, huggingface="Qwen/Qwen3-0.6B"              # needs: python -m pip install transformers torch
def rule(question): return "yes"
connect E, mcp="https://example.com/mcp"              # MCP tools for all agents, or mcp="command"
connect F, command='claude -p "Answer the request given on stdin."'    # another AI from the terminal
connect D, rule                                       # plain code that answers like a model
print ask "hello" using B
print together "hard question" using [A, B, D]
```

Before it starts a program on the computer or runs an MCP tool that changes something, it asks you. The key is a name, not the key itself: it reads the key from the environment variable with that name, or asks for it when it runs. Models and agents go anywhere `using` goes, and an agent can be a tool of another agent.

## Your own commands

```
command greet(name, times=1):
    print "Hello", name, times
greet "Nick", times=2

command repeat(n):                    # with yield the command takes a block below it
    for i in range(n): yield i
repeat 3:
    print "hello"
```

With `include "file.nous"` you get everything another .nous or .py file defines, and its commands.

## Skills and plugins

A skill is instructions that teach the AI to do something well. A plugin is code that gives it tools, and gives you commands. They live in the `library` folder, one file each: skills in `library/skills` (SKILL.md format, so skills of other AIs work too) and plugins in `library/plugins`. In code they go in with a comment or a command:

```
# skill: plain-english
# plugin: useful
skill "correct-code"
plugin "useful"
```

From there on, every ask, ai function, agent and code uses them. Inside an agent, a skill applies only to that agent. Your own skill inside the program:

```
skill Cinema:
    description "For customer questions"
    instructions "Always say the price."
```

A plugin is a .nous file. The program gets whatever it defines, except names that start with an underscore. A tool is used by all agents on their own:

```
"""What the plugin does, in one sentence."""
tool def weather(city: str):
    "Tells the weather in a city"
    return fetch("https://wttr.in/" + city + "?format=3")
```

## Graphical apps

```
app "Title":                          # one per program, at the end
    state points = 0                  # remembers its value
    title f"Points: {points}"
    text "plain text", size=20
    field name "Your name"            # the variable name holds what was typed
    area comment "Comments"
    slider x "Size", 0, 100, value=50
    check sound_on "Sound"
    choice colour "Colour", ["red", "blue"]
    row:                              # row, column, card "Title"
        button "Press me":            # what is inside runs when it is pressed
            points += 1
    table [["a", 1], ["b", 2]], head=["Name", "Value"]
    chart [1, 4, 9], kind="line"      # line, bar, pie. Also takes {"name": value}
    progress 0.4
    chat Helper, hello="Hi!"          # chat with an agent, a function or "claude"
```

Games and drawings:

```
    every 0.03:                       # runs again and again
        if pressed("ArrowRight"): x += 5
    canvas 400, 300, "#0b1026":
        rect x, 280, 60, 10, "white"                  # x, y, width, height, colour
        circle mouse.x, mouse.y, 8, "gold"            # x, y, radius, colour
        line 0, 0, 400, 300, "gray"
        write 10, 30, "text", "white", 20             # x, y, text, colour, size
```

The whole app runs again on every click. Whatever it must remember goes in a state or outside the app.

## Games with scenes

```
scene "Game", 640, 400, "#0b1026":                    # name, width, height, background
    state points = 0
    object Cat "emoji", 300, 330, 48, 48, text="🐱", move="arrows", speed=7
    object Fish "emoji", 0, 0, 40, 40, text="🐟", move="straight", angle=270, speed=4, start=0
    object Score "text", 14, 10, 220, 26, color="white"
    when each(1): Fish.spawn(random.randint(0, 600), -30)
    when hits(Cat, Fish):                             # only for the pair that touched
        Fish.remove()
        points += 1
        sound("point")
    Score.text = f"Points {points}"
    if points >= 10: goto("End")

scene "End", 640, 400, "#3a1030":
    object Again "button", 230, 170, 180, 56, text="Again"
    when clicked(Again): restart()
```

A scene runs 30 times a second. Kinds: square, circle, text, button, emoji, picture (frames=list of data:image). Movements: arrows, platform, mouse, bounce, straight (angle: 0 right, 90 up), chase (target="name"). Also: solid=True for walls, visible=False, start=0 to appear only with spawn.

Conditions: start(), each(seconds), tapped("ArrowUp"), held("a"), clicked(A), hits(A, B) once per contact, touching(A, B) while they touch, outside(A), chance(50), A.count == 0. Actions: A.spawn(x, y) or A.spawn(B), A.remove(), A.go(x, y), A.shift(dx, dy), A.speed, A.text, A.color, A.visible, A.x, A.y, goto("name"), restart(), sound("point", "jump", "hit", "win" or "end"). A program has either scenes or an app.

## Nous 2: big AI models from zero

If the first line says `nous 2`, the program builds models with PyTorch, with the same architecture as the big open models (RMSNorm, RoPE, SwiGLU, GQA, optionally Mixture of Experts). Everything else in Nous works as before. It runs on NVIDIA, AMD, Intel, Apple or the CPU.

From zero means from zero: no other model is used. It learns its own vocabulary from your data and its weights start random. Training a ready-made open model is a separate, optional choice (`base`).

```
nous 2
install()                              # once: finds the card and installs the right PyTorch. ("all" for ready-made models)
devices()                              # which cards it sees

model Helper:
    size "medium"                      # tiny, small, medium, large, 1B, 3B, 7B, 13B, 34B, 70B, 405B
    context 4096                        # optional: how many tokens it sees at once
    vocab 32000                         # optional: how many word pieces it learns
    experts 8, active=2                 # optional: Mixture of Experts
    # or instead of size: arch layers=12, dim=768, heads=12, kv_heads=4, hidden=2048, context=2048

model Clerk:                            # optional: a ready-made open model you train on your own data
    base "Qwen/Qwen3-0.6B"              # a name from huggingface.co or a folder
    lora 16                             # lora 0 for full training

plan Helper                             # parameters, memory, data and time with your cards

d = texts("books/")                     # a folder, a .txt/.md/.jsonl/.csv file, plain text or a list
c = chats("questions.jsonl")            # {"question","answer"}, {"messages":[...]}, {"prompt","response"} etc.
h = hf_data("roneneldan/TinyStories", limit=100000)
m = make_data("topic", 500, using="claude")        # optional: another AI writes the examples
everything = d + c

train Helper, everything, steps=5000    # or tokens=..., batch=, lr=, cards="all", save_every=, checkpointing=True
print Helper.write("Once upon", 200, heat=0.8)
print Helper.chat("Hello")              # remembers the conversation, new=True for a new one
export Helper, "helper"                 # GGUF into Ollama. quantize="q4_K_M" for a smaller one
H = load_model("Helper")                # a model you have already trained
```

Training is saved to the `models/` folder every so often and continues where it stopped when you run the program again. With several cards in one machine it uses them all (DDP, or FSDP when the model doesn't fit on one). For several machines together, use it from Kombos with Kombos Server ("Run on all" in the Studio): they need the same kind of card, and the first machine must accept connections on the port it picks (29500 to 29900) and the next one.

Ready data with a free licence, so you can start without searching:

```
ready_data()                                   # the list, with each licence
d = ready_data("wikipedia")                    # Greek Wikipedia (CC BY-SA), 20,000 articles. limit= for another amount
d = ready_data("wikipedia-en")                 # English Wikipedia (CC BY-SA)
d = ready_data("stories-en")                   # simple English stories, ideal for very small models
d = ready_data("web", limit=100000)            # Greek web pages, FineWeb 2 (ODC-By)
```

Does it understand or memorize? A small part of the data is hidden and the model never sees it while training. Every so often
the error is measured there too. If it does much better on what it has seen, it says "Warning: it remembers the texts by heart,
give it more". From Kombos you see it live in the chart: blue is the error on what it learns, orange on the hidden texts.

Every training is kept as a version (for models from zero up to 500 MB). The same question to two versions or two models, side by side:

```
print versions("Helper")                       # ["Helper@1000", "Helper@5000"]
compare("Helper@1000", "Helper", "What is the sea?", "Once upon a time")
Old = load_model("Helper@1000")
```

About size: the language doesn't limit you. A model as big as the largest ones needs thousands of graphics cards for months, a huge amount of data and a lot of money. `plan` tells you in advance what your model needs.

## From the terminal

```
ichor program.nous          run
ichor check program.nous    check without running
ichor python program.nous   the Python the compiler produces
ichor build program.nous    one .pyz file that runs on its own
ichor --safe program.nous   safe run: asks before files outside its folder, internet and commands
ichor                       type line by line
```

## Ichor: everything in one language, with fast functions

Write `ichor` on the first line. Ichor has all of Nous and all of Nous 2 (small neural networks with `input`/`dense` and
big models with `size`, in the same program), all of Python and Claude Code, and it can hold Rust and Blood code. From
Rust and Blood it also takes the ideas that make programs fast and safe. Fast functions become C code and need no Rust
or Blood; `rust:` and `blood:` blocks need their compiler. The rest of the code runs as fast as in Nous 2.

**Fast functions.** Write `fast` in front of a function and it becomes machine code, usually 5 to 40 times faster. It finds
the types from the first call; if you like, you write them as in Rust:

```
fast def primes_below(limit: int) -> int:
    ...
fast def mean(values: list[float]) -> float:
    ...
```

Types: `int`, `float`, `bool` and lists of them. Inside go numbers, lists of numbers, `if`, `for`, `while`, `math.*`,
`len`, `min`, `max`, `abs`, `int`, `float` and other fast functions. Like Rust, it checks list bounds, division by zero
and integers that get too big, and then gives a normal error. Whatever can't be made fast (text, dictionaries, `ask`)
runs as a plain function, and it tells you.
It needs a C compiler. Linux and Mac usually have one; otherwise, once: `install("fast")` (downloads zig, about 50 MB).
In the browser, fast functions run as plain ones.

**Rust and Blood code.** Write `rust:` or `blood:` and below it, indented, code in that language as it is. Every `pub fn`
becomes a function of the program. The real compiler (`rustc` or `blood`) translates the code the first time, and after
that it is ready at once:

```
rust:
    pub fn primes(limit: i64) -> i64 { (2..limit).filter(|&n| (2..n).take_while(|d| d * d <= n).all(|d| n % d != 0)).count() as i64 }
    pub fn shout(text: &str) -> String { text.to_uppercase() }

blood:
    pub fn average(xs: [f64]) -> f64 {
        let s = 0.0
        for x in xs { s += x }
        s / xs.len().to_f64()
    }

print(primes(300_000), shout("hello"), average([1.0, 2.0, 6.0]))
```

- Numbers pass (`i64`, `f64`, `bool` and the others), lists (`&[i64]`, `&mut [f64]` in Rust, `[i64]`, `mut [f64]` in
  Blood) and text (`&str`/`String` in Rust, `[u8]` in Blood). Rust can also return `String` and `Vec<i64>`. A list that
  changes (`&mut`, `mut`) changes in the program too.
- Rust runs with checks for overflow and list bounds, and Blood with its own. When something stops, you see an error with
  the line, e.g. "Division by zero. (line 14, in the Blood code)", and you catch it with `try` / `except` like any error.
- In Blood names use ASCII letters only.
- You need the language's compiler: `install("rust")` installs Rust with rustup, and `install("blood")` installs Blood
  with its official installer (Linux and Mac; on Windows Blood is still experimental). Blood also needs Clang 16 or newer
  on Linux.
- Rust and Blood code does not run in the browser; open it in the program edition or in cmd.
- Example 23 runs Rust, Blood and Python side by side: here Rust and Blood were about 35 times faster than Python.

**Tests inside the program**, as in Blood. They run by themselves at the end:

```
test "50 rows are 2 pages":
    assert pages(50) == 2

test "all rows fit" (random):
    rows = random.pick(1000)
    assert pages(rows) * 25 >= rows
```

With `(random)` it runs 100 times with random values and, if it fails, it shrinks the example by itself. The random value
has `pick(n)`, `between(a, b)`, `real()`, `coin()`, `choice(list)`, `numbers(size, top)`, `text(size)`.

**Concurrently.** Many things at once, and it waits for all of them. Three questions to the AI finish in the time of the
slowest:

```
concurrently:
    poem = ask "Write a two-line poem."
    joke = ask "Tell a joke."

concurrently for file in files:
    process(file)
```

Fast functions really run in parallel, on all the processor's cores.

**Match** (needs Python 3.10 or newer):

```
match command:
    case "yes":
        print "ok"
    case other:
        print "I don't know", other
```

## Safe run

`ichor --safe program.nous` asks before the program reads or writes files outside its folder, goes on the internet or runs
computer commands. Use it for code that an AI or someone else wrote. In Kombos, programs written by the AI or opened from a file
run like this by themselves, with the "🛡 Safe" shield in the Studio.

## What the compiler does

It reads the tokens, translates the commands into Python line by line, builds a tree, changes it for ai functions, states and pipes, finds unknown names and network mistakes before anything runs, and produces Python bytecode. That's why every Python library works too.

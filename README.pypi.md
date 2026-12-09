# DisSysLab: build a network of agents, then study the algorithms underneath

DisSysLab runs **offices**: small distributed systems in which **agents**
pass messages to each other. Some agents are language models following
instructions you write in English; others are a few lines of Python. A
**source** brings messages in, a **sink** writes results out, and a file
called `office.md` says who is connected to whom.

It was written for a Caltech course on distributed systems and the
safety of multi-agent systems, and is meant for anyone who wants to build
a team of agents they can reason about.


## Try it, with no API key

```bash
pip install dissyslab
dsl init returns_desk my_desk
cd my_desk
dsl run .
```

`returns_desk` is a refund desk built from Python agents only, so it
needs no key and costs nothing. `dsl list` shows every office that ships
with DisSysLab; `dsl init <office> <folder>` copies one into a folder you
own, to read and change.


## What an office looks like

`office.md` from `org_news_filter`, which ships with DisSysLab:

```
sources:
    al_jazeera(max_articles=2)
    bbc_world(max_articles=2)

sinks:
    console_printer
    discard

agents:
    Felix: topic_filter
    Rex: router(on="on_topic")

connections:
    al_jazeera, bbc_world -> Felix -> Rex
    Rex.yes -> console_printer
    Rex.no -> discard
```

Felix's role, `roles/topic_filter.md`, is a prompt in English, with a
**contract** on top that DisSysLab checks on every message:

```
---
emits: whether a news article is on the topic
in: title, text
out: on_topic (yes | no)
---
You read one news article, given as a JSON object. ...
```

A reply outside the contract (`"on_topic": "maybe"`) never reaches Rex:
the office stops, and the refusal is recorded. Contracts can limit a
field to a few values, a number range, or a text length.


## The commands

| Command | Does |
|---|---|
| `dsl list` | the offices that ship with DisSysLab |
| `dsl init <office> <folder>` | copy one into a folder of your own |
| `dsl check .` | check an office without running it |
| `dsl draw .` | draw who sends to whom |
| `dsl run .` | run it |
| `dsl roles`, `dsl show <role>` | the built-in roles, and one in full |
| `dsl doctor` | is everything set up, and is a key found? |


## Language models

With nothing set, English roles run on Anthropic's Claude and need
`ANTHROPIC_API_KEY`, in the environment or in a `.env` file in the
office's folder. `DSL_BACKEND` chooses another: `openai`, `gemini`,
`openrouter`, or `ollama` for a model on your own computer. Python roles
need no model. Every call to a hosted model costs money.


## Learn more

- [Getting started](https://github.com/kmchandy/DisSysLab/blob/main/docs/GETTING_STARTED.md):
  install, run, break and build an office, step by step.
- Micro-courses: [building a network of agents](https://kmchandy.github.io/DisSysLab/course/microcourse.html),
  [contracts for LLM agents](https://kmchandy.github.io/DisSysLab/course/microcourse_contracts.html),
  and [a team on a whiteboard](https://kmchandy.github.io/DisSysLab/course/microcourse_whiteboard.html).
- [The course](https://kmchandy.github.io/DisSysLab/course/index.html),
  and the [source on GitHub](https://github.com/kmchandy/DisSysLab).
- [CHANGELOG](https://github.com/kmchandy/DisSysLab/blob/main/CHANGELOG.md).

Version 2.0 is a new office language. Offices written for 1.x do not run
on it; `pip install "dissyslab<2"` keeps 1.x.


## Requirements

Python 3.10 or newer, on macOS, Linux or Windows.


## License

MIT; see [LICENSE](https://github.com/kmchandy/DisSysLab/blob/main/LICENSE).

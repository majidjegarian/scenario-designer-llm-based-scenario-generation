# Chatbot and Scenario Designer for LLM-Based Scenario Generation

[![tests](https://github.com/majidjegarian/scenario-designer-llm-based-scenario-generation/actions/workflows/tests.yml/badge.svg)](https://github.com/majidjegarian/scenario-designer-llm-based-scenario-generation/actions/workflows/tests.yml)
[![python: 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![license: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![paper: IAVVC 2025](https://img.shields.io/badge/paper-IAVVC%202025-b31b1b)](https://doi.org/10.1109/IAVVC61942.2025.11219551)

[![LangChain: prompt | model | parser](https://img.shields.io/badge/LangChain-prompt%20%7C%20model%20%7C%20parser-1C3C3C?logo=langchain&logoColor=white)](#2-scenario-designer)
[![Llama 3.1 8B: 4-bit NF4](https://img.shields.io/badge/Llama%203.1%208B-4--bit%20NF4-0467DF?logo=meta&logoColor=white)](#2-scenario-designer)
[![transformers: bitsandbytes](https://img.shields.io/badge/transformers-bitsandbytes-FFD21E?logo=huggingface)](#2-scenario-designer)
[![prompting: ReAct | structured JSON](https://img.shields.io/badge/prompting-ReAct%20%7C%20structured%20JSON-6f42c1)](#2-scenario-designer)
[![Chainlit: chat UI](https://img.shields.io/badge/Chainlit-chat%20UI-F80061)](#1-chatbot)
[![PostgreSQL: login](https://img.shields.io/badge/PostgreSQL-login-4169E1?logo=postgresql&logoColor=white)](#1-chatbot)

A chat interface and an LLM-based Scenario Designer that turn a user's request for a driving scenario into abstract scenarios: a short narrative and a structured JSON representation for each one.

**[Watch the demo video](https://drive.google.com/file/d/1hjnhE4O1YeLge5VWw5rGbchtBv3kU9-Q/view?usp=sharing)**: configuring the ODD in the settings panel and generating abstract scenarios.

## Highlights

- **LLM system design.** The chat UI collects structured ODD settings and a free-text request. It passes them to the Scenario Designer as one typed payload, so the settings the user chose stay separate from what the model infers. [How it works](#how-it-works)
- **Prompt engineering.** The prompt combines an output specification (Part I narrative, Part II JSON), an input validation checklist and a five-step Thought/Action/Observation procedure. Only the final scenarios are returned, not the reasoning. [Prompt design](#2-scenario-designer)
- **Results.** In 100 timed runs, one scenario per request took 14 s on average and kept the user's settings in 95% of the cases. The thesis also shows how reliability drops for long multi-scenario answers. [Results](#results)
- **Local LLM deployment.** Llama 3.1 8B Instruct runs with 4-bit NF4 quantization on a single 24 GB GPU, using Hugging Face transformers and LangChain. [Setup](#setup)
- **Engineering.** A Chainlit app with login (PostgreSQL, salted password hashes) and a per-user interaction log, plus a command line and a demo mode that runs without a GPU. Unit tests run without a model, and CI checks every push. [Usage](#usage), [Tests](#tests)

## About the PhD thesis

This repository is a component of my PhD thesis at the Institute of Product Engineering (IPEK), Karlsruhe Institute of Technology (KIT). The thesis develops an end-to-end framework that uses large language models to turn a natural-language request, such as *"design a critical scenario at an intersection"*, into a simulation-ready driving scenario for validating automated vehicles. A chatbot passes the request to three modules. The **Scenario Designer** creates an abstract scenario with actors, behaviors and environment. The **Scenario Developer** refines it into a parameter-complete concrete scenario. The **Scenario Compiler** writes standard-compliant ASAM OpenSCENARIO (.xosc) and OpenDRIVE (.xodr) files. The Scenario Developer is an AI agent that combines chain-of-thought reasoning with retrieval: it derives a step-by-step guideline from the standard, queries the documentation whenever its knowledge is insufficient, and applies the guideline to the abstract scenario. Because the standard is retrieved rather than hard-coded, the framework can follow different standards and versions. The framework and the Scenario Developer are published at IAVVC 2025, and the Scenario Compiler at SII 2026 (see [Publications](#publications)).

![Framework overview](docs/images/framework_overview.png)

This repository contains the **Chatbot** and the **Scenario Designer**, the front end of the framework. Their output, the abstract scenario, is the input of the Scenario Developer. The other components are published separately: the Scenario Developer's retrieval subsystem in [rag-pipeline-llm-based-scenario-generation](https://github.com/majidjegarian/rag-pipeline-llm-based-scenario-generation), its evaluation in [rag-evaluation-pipeline-llm-based-scenario-generation](https://github.com/majidjegarian/rag-evaluation-pipeline-llm-based-scenario-generation), and the Scenario Compiler in [scenario-compiler-llm-based-scenario-generation](https://github.com/majidjegarian/scenario-compiler-llm-based-scenario-generation). A related project, [AVVA](https://github.com/majidjegarian/avva-gamified-automated-vehicle-validation), collects critical scenarios from people playing a video game instead of generating them.

> **Why this repository is new:** the main thesis project is confidential and hosted on a private Git server. This repository and other components were prepared separately for public access, so their commit history starts recently.

## How it works

A request in free text alone is usually underspecified: the environment, the road layout or the road users are missing, and the model fills the gaps freely. The Chatbot therefore combines free text with structured controls. The Scenario Designer turns both into abstract scenarios: the actors, their behaviors and the environment are fixed, but numerical parameters are left for the Scenario Developer.

![Runtime sequence: Chatbot, Scenario Designer, prompt template and LLM](docs/images/runtime_sequence.png)

### 1. Chatbot

The Chatbot (`chatbot/app.py`) is a [Chainlit](https://chainlit.io/) web app.

- **Login.** Users log in with email and password. The credentials are checked against a PostgreSQL table, which stores salted PBKDF2 hashes (`chatbot/auth.py`, `chatbot/schema.sql`). Without a database configured, the app runs without login.
- **Onboarding.** The bot greets the user by name, can play a short tutorial video with a skip button, and opens the settings panel.
- **Settings panel.** Select fields for the ODD environment, road type and other road users, a text field for the scenario goal, a slider for the number of scenarios (1–20) and an optional test category.
- **Request payload.** On each message, the settings and the message text are combined into a `ScenarioRequest` (`scenario_designer/request.py`):

```json
{
  "env_type": "Urban | Suburban | Rural | Highway | Offroad",
  "road_type": "Intersection | Curves | Merges | Exits | Interchanges | Roundabout",
  "road_users": "Pedestrians | Bicyclists | Vehicles | Animals",
  "user_goal": "string",
  "no_of_scenarios": "integer [1, 20]",
  "user_query": "string (free text)",
  "test_category": "string (optional; only if the restriction switch is on)"
}
```

  Unselected fields are passed as `Not specified`, so the model may vary them. The test category is recorded with the request but not yet used by the prompt.
- **Session and log.** The dialogue is kept in a session history. Each interaction is appended to a JSON file per user (`chatbot/chat_log.py`), with the timestamp, the settings, the payload and the generated output. This keeps a record of which input produced which scenarios.

<p align="center">
  <img src="docs/images/ui_welcome_screen.png" alt="Welcome screen with tutorial video" width="49%">
  <img src="docs/images/ui_settings_panel.png" alt="Settings panel" width="49%">
</p>

![A request typed in the chat](docs/images/ui_user_request.png)

### 2. Scenario Designer

The Scenario Designer (`scenario_designer/designer.py`) is a LangChain chain: prompt template, chat model, string output. The model is `meta-llama/Llama-3.1-8B-Instruct`, run locally with transformers (`scenario_designer/llm.py`):

| Parameter | Value | Reason |
| --- | --- | --- |
| Quantization | 4-bit NF4, double quantization, fp16 compute | fits on a single 24 GB GPU |
| `max_new_tokens` | 3000 | room for up to 20 structured scenarios |
| `temperature` | 0.7 | moderate variation between scenarios |
| `top_p` | 0.9 | sample from the top 90% of the probability mass |
| `repetition_penalty` | 1.05 | mild penalty against repeated text |
| `do_sample` | True | stochastic sampling |
| `return_full_text` | False | return only the generated continuation |

Generation stops at Llama's end-of-turn token `<|eot_id|>`, checked by a custom stopping criterion. The messages are rendered with the model's own chat template.

**Prompt design** (`scenario_designer/prompt.py`). The system message gives the role ("Autonomous Vehicle Scenario Architect"), the definition of an abstract scenario, the injected inputs and a validation checklist:

1. Is the road type compatible with the environment?
2. Do the road users fit the environment (e.g. no animals in urban traffic)?
3. Does the goal match the request?
4. Do the request and the settings conflict? If so, the request takes priority.

The user message spells out a procedure borrowed from ReAct, with a Thought, Action and Observation for each step. Unlike ReAct, no external tools are called; retrieval only comes later, in the Scenario Developer.

| Step | Purpose |
| --- | --- |
| 1. Context consolidation | merge the settings and the request into one scenario context and the ego vehicle's main decision |
| 2. Factors and participants | identify environmental conditions, participants and their roles |
| 3. Narrative and structure | write Part I and map its elements to the Part II fields |
| 4. Consistency and plausibility | check entities, speed, visibility and traffic density categories, relationships and maneuvers |
| 5. Formatting | emit Part I and Part II for each of the N requested scenarios |

The model is told to do this reasoning internally and to return only the final scenarios.

**Output.** Each abstract scenario has two parts. Part I is a three-to-five-sentence narrative: the ego vehicle's challenge, the conditions that matter and the roles of the other participants. Part II is a JSON block with the environment, road type, entities, relationships, maneuvers, ego speed, weather, time of day, visibility, traffic density (only with vehicles) and the goal. One scenario from a recorded run ([full output](examples/urban_intersection_output.md), [request](examples/urban_intersection_request.json)):

> **Abstract Scenario [1]**
>
> Part I: In a busy urban intersection, a pedestrian steps off the curb, attempting to cross the road while the ego vehicle approaches at moderate speed. The driver must decide whether to slow down or yield to the pedestrian. Weather conditions are clear, with moderate visibility and normal traffic density.

```json
{
  "Environment": "Urban",
  "Road Type": "Intersection",
  "Ego Vehicle": "Ego vehicle",
  "Entities": ["pedestrian"],
  "Relationships": ["pedestrian-to-ego-vehicle"],
  "Maneuvers": ["braking", "yielding"],
  "Speed of ego": "Medium",
  "Weather condition": "Clear",
  "Time of the day": "Daytime",
  "Visibility": "Moderate",
  "Traffic density": "Medium",
  "Goal of the Scenario": "Emergency braking performance"
}
```

The narrative is for people; the JSON is the hand-off to the Scenario Developer.

In the chat UI, the answer to a request for three scenarios looks like this:

![Abstract scenario 1 in the chat UI](docs/images/ui_abstract_scenario_1.png)

<details>
<summary>Abstract scenarios 2 and 3</summary>

![Abstract scenario 2 in the chat UI](docs/images/ui_abstract_scenario_2.png)
![Abstract scenario 3 in the chat UI](docs/images/ui_abstract_scenario_3.png)

</details>

## Results

The thesis evaluates the Chatbot and Scenario Designer together, on a single 24 GB GPU with the 4-bit model. There were four test conditions with 25 runs each, which differ only in the number of scenarios requested per run. The response time is measured from submitting the request to the scenarios appearing in the UI. Configuration adherence is the share of generated scenarios that keep the configured environment, road type, road users and goal.

| Scenarios per run | Runs | Mean response time | Failures | Configuration adherence |
| --- | --- | --- | --- | --- |
| 1 | 25 | 14 s | 0 | 95% |
| < 5 | 25 | 23 s | 2 | 89% |
| < 10 (mean ≈ 8) | 25 | 40 s | 2 | 82% |
| < 20 (mean ≈ 16) | 25 | 85 s | 8 | 65% |

- **Latency** grows with the length of the answer, since every scenario adds a narrative and a JSON block.
- **Failures** stay low up to about ten scenarios. With up to 20 scenarios, later blocks are more often incomplete or not valid JSON, especially near the token limit.
- **Configuration adherence** falls as the answer gets longer: the model drifts from the settings, e.g. environment and road-type mismatches or extra entities.

In the qualitative example from the thesis (suburban, pedestrians, road type left open, *"Design three critical scenarios based on my selection across three different ODDs"*), the three scenarios used different road layouts (exit, intersection, straight road) and conditions (clear, rain, ice). All three kept the pedestrian and the critical interaction.

Small requests are therefore reliable. Large ones need checking, regeneration or review before the hand-off to the Scenario Developer. The Scenario Designer stops at the abstract level on purpose: numerical parameters and standard-specific structure are left to the Scenario Developer and the Scenario Compiler.

## Repository layout

```
scenario_designer/   request payload, prompt, LangChain chain, model loading, demo backend, command line
chatbot/             Chainlit app, login, interaction log, database schema, UI theme
examples/            a request and the recorded model output
tests/               unit tests with a scripted chat model and a fake database
```

## Setup

Requires Python 3.10 or later (tested with 3.12). The real backend needs an NVIDIA GPU with about 8 GB of free memory for the 4-bit model (developed on an RTX 4090), and access to the gated [Llama 3.1 8B Instruct](https://huggingface.co/meta-llama/Llama-3.1-8B-Instruct) model on Hugging Face.

```sh
git clone https://github.com/majidjegarian/scenario-designer-llm-based-scenario-generation.git
cd scenario-designer-llm-based-scenario-generation
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e ".[llm,chatbot]"  # only ".[chatbot]" for the demo mode without a GPU
huggingface-cli login            # once, for the gated Llama model
```

Login is optional. To enable it, create a PostgreSQL database, set the `DB_*` variables and `CHAINLIT_AUTH_SECRET` in `chatbot/.env` (see [chatbot/.env.example](chatbot/.env.example)), then create the table and add users:

```sh
psql -d <database> -f chatbot/schema.sql
python -m chatbot.auth user@example.com "First Last"    # asks for the password
```

## Usage

### Chat app

```sh
cd chatbot
cp .env.example .env              # optional; edit as needed
chainlit run app.py --port 8000
```

Open http://localhost:8000, set the scenario options in the settings panel (gear icon next to the input box) and type a request. Logs are written to `chatbot/chat_logs/`. To try the UI without a GPU, set `SCENARIO_DESIGNER_BACKEND=demo`; the app then replays the recorded answer in `examples/`. To show a tutorial video after the greeting, put it at `chatbot/public/tutorial.mp4` (or set `TUTORIAL_VIDEO`).

During the thesis the app ran in a `tmux` session on the local workstation and was shared with other users through a [zrok](https://zrok.io/) tunnel.

### Command line

```sh
python -m scenario_designer --env Urban --road-type Intersection --road-users Pedestrians \
  --goal "test emergency braking performance" -n 3 \
  "Scenarios with pedestrians crossing during turning maneuvers"

python -m scenario_designer --request examples/urban_intersection_request.json --out outputs/urban.md
python -m scenario_designer --request examples/urban_intersection_request.json --demo    # no model
```

| Option | Default | Meaning |
| --- | --- | --- |
| `--model` | `meta-llama/Llama-3.1-8B-Instruct` | Hugging Face model id |
| `--no-quantize` | off | load the model without 4-bit quantization (e.g. a small model on CPU) |
| `--max-new-tokens` | 3000 | generation limit |
| `--temperature` | 0.7 | sampling temperature |
| `--demo` | off | replay the recorded answer instead of loading a model |

After `pip install -e .` the same command is available as `scenario-designer`.

## Tests

```sh
pip install -e ".[dev]" chainlit
python -m unittest
```

The tests need no GPU, model or database. A scripted chat model stands in for the LLM and a fake connection for PostgreSQL. They cover the request payload, prompt rendering, the chain, the command line, password hashing and login, the interaction log and the settings panel of the Chainlit app. If torch is installed, the stopping criterion is tested too.

## Publications

The framework is described in the following paper. If you use this work, please cite it.

- M. Jegarian, S. Hanifehbakkheyrabadi, J. Freyer, K. Bause and T. Düser, "Integrating RAG and Reasoning for the Realization of a Concrete Driving Scenario within an LLM-Based Framework," *2025 IEEE International Automated Vehicle Validation Conference (IAVVC)*, 2025. [doi:10.1109/IAVVC61942.2025.11219551](https://doi.org/10.1109/IAVVC61942.2025.11219551)

```bibtex
@inproceedings{jegarian2025rag,
  title     = {Integrating RAG and Reasoning for the Realization of a Concrete Driving Scenario within an LLM-Based Framework},
  author    = {Jegarian, Majid and Hanifehbakkheyrabadi, Shahrzad and Freyer, Jonas and Bause, Katharina and D{\"u}ser, Tobias},
  booktitle = {2025 IEEE International Automated Vehicle Validation Conference (IAVVC)},
  pages     = {1--8},
  year      = {2025},
  doi       = {10.1109/IAVVC61942.2025.11219551}
}
```

## Acknowledgments

I would like to acknowledge my PhD supervisor, [Univ.-Prof. Dr.-Ing. Tobias Düser](https://www.ipek.kit.edu/21_10602.php), for his guidance and support.

## License

The code is released under the [MIT License](LICENSE). Llama 3.1 is not included; its use is governed by the [Llama 3.1 Community License](https://www.llama.com/llama3_1/license/).

# BatLLM project status

Last updated: 2026-12-13 11:28

BatLLM 0.3.6 is a two-player Python/Kivy game and research instrument. Players prompt bots and can compare shared or independent histories with game-state augmentation on or off. The application uses published Modelito 1.5.2. The current public BatLLM release predates this migration.

## Application and state

- Ollama is the default desktop provider. OpenAI Responses uses an editable model, masked in-memory key, optional macOS Keychain save/load and explicit consent for each move. The connection test looks up model access. Hosted play consumes each desktop move approval before its single provider attempt, including ambiguous failures, with a 256-output-token limit and storage disabled. Failed moves show the sanitised OpenAI code and distinguish temporary rate limits, exhausted quota and spending limits.
- Desktop gameplay uses completed typed answers. BatLLM owns prompts, parsing, turn execution, timeout policy, retries and rollback. Research captures exact answer text and emits verifiable v3 traces. The graphical game writes v2 sessions. The built-in and standalone Game Analyzer read saved games.
- The configurator captures its console generation endpoint, prompt and timeout before queueing work; replacing configuration retires its provisional output and closes any active stream.
- Both model-management interfaces use Modelito for installation discovery, readiness, inventory, downloads, service lifecycle and digest-confirmed mutations. Setup requires the complete pinned installation API before offering actions. Installing, downloading and deleting require separate consent. Startup can use a verified remote endpoint. Service control requires an eligible local origin and private state.
- Configuration defaults ship under `src/configs/`. Preferences, sessions and Modelito runtime state live in the platform user directory or `BATLLM_HOME`. Older checkout sessions are copied without overwriting existing files. Older service receipts remain user data and confer no authority on the new manager.
- `src/game/` contains gameplay, replay, persistence and research. `src/llm/` maps application settings to the provider and runtime. `src/view/` and `src/configs/configurator.py` provide the two management interfaces. BatLLM retains its parameter-size timeout catalogue and the existing per-model and global override precedence. [Migration contract and measurements](docs/MODELITO_INTEGRATION.md)

The workshop includes the URUCON trace schema and reference data used by the game tests. The main BatLLM repository publishes the [URUCON research package](https://github.com/krahd/BatLLM/tree/main/research/urucon2026/artifact).

The canonical research archive includes the LXAI 2026 comparison of English, standard Spanish and Rioplatense Spanish commands. Its frozen results and offline audits are under [research/lxai2026](research/lxai2026/MAIN-RUN-RESULTS.md).

## Development and validation

Use Python 3.10–3.12 (3.12 recommended) on macOS, Linux or Windows. The Homebrew formula targets Apple Silicon. Source and platform archives are produced by `create_release_bundles.py`. Frozen builds are experimental.

```sh
python -m pip install -r requirements.txt
python run_batllm.py
python run_game_analyzer.py
python run_tests.py non-live
python tools/check_docs.py
```

The non-live suite uses isolated application state and loopback fixtures. On the workshop branch, the four core checks and 1,233 suite tests passed, with seven skips. The full runner can start a local Ollama service and requires maintainer intent.

The analyser displays the inference route recorded for each round. Older sessions can lack that information. Experimental desktop archives contain the game, standalone analyser and model-management helper, and check the embedded Modelito wheel lock during assembly.

Upstream native checks cover local model selection and switching, gameplay, saving and reopening sessions on Linux and Windows. The Linux frozen archive also replayed a synthetic saved game on an isolated Ubuntu 24.04 display with no system Python or Ollama. [Upstream frozen archive validation](https://github.com/krahd/BatLLM/actions/runs/49049886027)

## Open verification and release work

- Human first-run, installer and accessibility checks remain open across platforms. Native macOS graphical gameplay was exercised on physical Apple Silicon. The hosted macOS runner could not create the required accelerated OpenGL pixel format.
- macOS package integrity checks passed, but Gatekeeper rejected the experimental apps. The Windows archive contains unsigned executables. Signing and distribution trust remain release work.
- Hosted OpenAI gameplay was exercised from source on macOS. Live OpenAI gameplay in a packaged application remains unverified.
- Experimental v2 sessions can lack per-request model identity and some per-round game modes. The shipped non-augmented instruction files are empty.
- Stable 1.0 awaits platform acceptance. Networked play remains on the longer-term roadmap. [Release criteria](docs/RELEASE_CRITERIA_1_0.md) · [Roadmap](docs/ROADMAP.md)

Last updated: 2026-12-13 11:28

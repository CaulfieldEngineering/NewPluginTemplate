# NewPluginTemplate — LLM Orientation

## What this repo is

NewPluginTemplate is the **GitHub template repository** for all new Wonderland Audio plugin projects. It is not a shipping product — it is the standardized starting point that every new plugin repo is cloned from.

**Standards.** Before you start, read the page "Software Standards" in Blocks, the owner's notes app: `Company/Org chart/Engineering/Software Standards.md`. It says how we write, test, review and release software. If you cannot reach Blocks, say so, follow this repository's own files, and do not guess what the page says.

## Role in the ecosystem

```
NewPluginTemplate  ──(gh repo create --template)──→  New plugin repo
                                                            ↓
                                                    WizardCore (already wired as dependency)
                                                    CI/CD (pre-configured)
                                                    build scripts in scripts/ (ready to use)
```

New repos are created from this template using `NewRepositoryScript/NewRepositoryMac.sh` (or `NewRepositoryWin.bat` on Windows), which also sets up GitHub secrets automatically and runs `scripts/new_plugin.py`: the plugin's name, its own four-character code, and the plugin in the slot of the projects in `tests/daw-projects`. For a copy made any other way, run it yourself.

## How to customize for a new plugin

All project-specific values live in **`config.cmake`** at the repo root. This is the only file that needs to change to rename a plugin:

```cmake
set(wPLUGIN_NAME        "MyPlugin")
set(wCOMPANY_NAME       "Wonderland Audio")
set(wCOMPANY_ID         "WonderlandAudio")
set(wPROJECT_VERSION    "0.1.0")
set(wPLUGIN_CODE        "Mplg")   # Its own four characters; hosts know the plugin by it, so it never changes after a release
```

First steps in a new plugin: build it, put it where your DAW looks, open that DAW's project in `tests/daw-projects/` (the plugin is already on the Audio track), set it up, save, commit. How: `tests/daw-projects/README.md`.

The build scripts (`scripts/`), CI/CD pipeline, and installer configs all read from `config.cmake` dynamically — no other files need hardcoded names.

## Working from VS Code and from other agent sessions

Open `NewPluginTemplate.code-workspace`: it holds this repository and Wonderlab (the shared code for the web demos, cloned beside it; changes there are committed in its own repository). Double-click `Build.bat` for a local Windows build. More than one agent session works on this project, on more than one computer. This repository keeps them together.

**What goes where.** Each fact is written in one place, and the other links to it.

- **This folder: how it works and why.** Requirements, architecture, journal, decisions, datasheets, known bugs, small technical to-dos, release notes. Someone given only this folder can pick up the work. It is or may become public: nothing private in it.
- **Blocks (the owner's notes app), on the project's page: what he is doing and when.** Goal, dates, big steps, what is blocked, and one line on where it stands. If you cannot reach Blocks, leave it: put a "For the project page" line in your journal entry, and the next session that can reach it copies it over.

**In every session:**

1. **Start:** `git pull` on `development` (if it is not there yet, make it from `staging`). Read the last entries of `docs/design-journal.md`. Work not committed and pushed on another computer cannot be seen from here: if the journal or the owner mentions work you cannot find, say so before changing the same files.
2. **While working:** larger work goes on its own branch, merged into `development` when it is done.
3. **End:** add a dated entry to `docs/design-journal.md` (oldest first, never rewritten): what was done, what was decided and why, what went wrong, what is open. Commit. Then `git fetch`: if `development` moved, bring the other side's work in, settle it and run the checks again. Push. Never force-push. Last, update the line on where it stands on the project's page in Blocks.

## Directory structure

```
/plugin/source/       ← All plugin C++ source goes here
/plugin/images/       ← Binary assets (images embedded via JUCE BinaryData)
/plugin/sample_audio/ ← Demo audio tracks for the Wonderlab web build
/scripts/             ← Build scripts: win/, mac/, web/, lib/, sequence.json (see scripts/README.md)
/tests/               ← Test scripts: win/, mac/, web/, lib/, sequence.json (see tests/README.md)
/tests/daw-projects/  ← Ready-made DAW projects for trying the plugin by hand (see its README.md)
/docs/                ← Project documents (to-do, change notes, release checklist). Only README, CLAUDE and CHANGELOG stay at the top; new documents go here
/cmake/               ← CPM cmake package manager bootstrap
/libs/                ← Dependencies land here (juce, wizardcore — git-ignored)
/package_config/      ← Installer templates (Inno Setup, macOS productbuild)
/.github/workflows/   ← CI/CD pipeline
```

## WizardCore is already wired

WizardCore (shared DSP library) is pulled in automatically via CPM in `CMakeLists.txt` and linked in `plugin/CMakeLists.txt`. To use a module:

```cpp
#include "Chorus/Chorus.h"   // NOT "WizardCore/Chorus/Chorus.h"
#include "LFO/LFO.h"
#include "DelayLine/DelayLine.h"
// WizardCore:: C++ namespace — see WizardCore/CLAUDE.md for full reference
```

The include root is the WizardCore `plugin/source/` directory. Include paths are `Module/Module.h`, not `WizardCore/Module/Module.h`. No CMake changes needed to access existing WizardCore modules.

### Local development vs CI/production

CPM supports a **source override** via the `CPM_WizardCore_SOURCE` environment variable:

| Scenario | `CPM_WizardCore_SOURCE` | WizardCore source | Commit required? |
|----------|------------------------|-------------------|-----------------|
| **Local dev** | Set to your local WizardCore path | Files on disk — uncommitted edits compile immediately | No |
| **CI / production** | Not set | Cloned from GitHub at `GIT_TAG` | Yes |
| **Ship time** | Not set | Cloned from GitHub at a pinned version tag | Yes |

**Set this once on your dev machine** (System Properties → Environment Variables):

```
CPM_WizardCore_SOURCE = C:\Users\jpcfo\Documents\_GitHub\_CaulfieldEngineering\WizardCore
```

Then re-run CMake configure. All plugins will build against your single local WizardCore — one source of truth, no duplicate clones. Edit WizardCore, Ctrl+B in the plugin's VS solution, changes compile instantly.

When ready to push: commit & push WizardCore first, then the plugin. CI runners don't have the env var, so they clone from GitHub automatically.

## Local builds

[Claude 2026-10-31] `run_local/` was replaced by `scripts/` (the same pattern as `tests/`; GitHub calls the same scripts):

- **Windows**: `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\win\Build-All.ps1` (plug-in, signing where credentials allow, Inno Setup installer, verify, web demo); each step also alone (`Build-Plugin.ps1 -Demo`, `build-web.ps1`, ...), `-DryRun` prints the commands
- **macOS**: `bash scripts/mac/build-all.sh` (`--adhoc` to exercise signing without a certificate, `--dry-run`)
- **No live deploys from a desk**: the old QuickScripts pushed web builds straight to the live sites and were removed. Live demos and installers go out only from `workflow.yml` on a `v*` tag; `scripts/web/deploy-staging` updates only the private web-staging preview
- Tools (pluginval, Inno Setup, ninja, emsdk, Wonderlab) are fetched pinned into `.tools/`; see `scripts/README.md`

## CI/CD

The GitHub Actions workflow builds on both Mac and Windows automatically on push to `staging`. Code signing credentials are injected via GitHub secrets (set up by NewRepositoryScript).

[Claude 2026-10-29] The pipeline and test harness came over from Tertiary: `test.yml` on every work-branch push, `workflow.yml` (preflight, signed builds, tests on the release build, verify, publish on tags), `installer-test.yml`, and `plugin/tests` (unit tests, HostTest, golden renders, render regression, ReviewRender, CI scripts). All of it reads `config.cmake`. See README.md, "Tests and the release pipeline", and `plugin/tests/README.md`. Rule (Joe, 2026-10-29): when Tertiary's pipeline or tests improve, the generic part comes here too.

## Source file registration

Plugin source files are auto-discovered by `plugin/createSourceList.py`, which generates `plugin/sourceListResult.cmake`. You do not need to manually register new `.cpp` files in CMake — just add them to `plugin/source/` and they will be picked up on the next CMake configure.

## Demo / activation system

Every plugin has a built-in demo nag cycle: active for 50 seconds, then bypassed for 10 seconds, repeating. Controlled by:

- `setDemoState(bool)` — called by Wonderlab (`false` = full version) and by serial key activation
- `isEffectEnabled()` — check this before applying DSP; returns `false` during demo bypass windows
- `mIsDemoVersion` defaults to `true` — new plugins start in demo mode

The Wonderlab web build calls `processor->setDemoState(false)` so the web demo always runs as full version. This method **must** exist on the processor or the web build will fail.

## Repo name vs plugin name

The GitHub repository name and `wPLUGIN_NAME` in `config.cmake` can differ (e.g., repo=`concept-fattener`, plugin=`Fattener`). JUCE generates all build artifacts under `wPLUGIN_NAME`. The CI/CD workflow uses `wPLUGIN_NAME` for artifact paths, package names, installer filenames, and web build outputs. It uses the repository name only for server deploy directory paths and URL slugs.

**Never hardcode product names in the workflow, build scripts, or package configs.** Everything is driven by `config.cmake`.

## Branch convention

- `development` — where the work happens; pushes run the tests.
- `staging` — the default branch, and what a new plugin repository is copied from. It takes `development` once its tests pass. Pushes here deploy the web app to CaulfieldEngineering.com.
- `production` — production release target. Tags on `production` deploy installers to WordPress and the web app to WonderlandAudio.com; the pipeline refuses a tag that isn't on `production`. [Claude 2026-10-29: was `main`, which Tertiary's repo doesn't have; the tag check now uses `production` in both.]
- Work branches (any other name) run `test.yml` on every push.

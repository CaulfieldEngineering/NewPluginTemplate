# REAPER test

Runs the built plugin in REAPER and compares what REAPER renders with HostTest's golden render. The code came from Tertiary, where it ran for the 1.1 release, and was made general on December 31, 2026.

**Run it:** `tests/win/Test-Reaper.ps1` or `bash tests/mac/test-reaper.sh`. On a Mac it runs twice, with the VST3 and with the AU. REAPER must be installed and closed; nothing else has to be set up.

**What it does:**

1. `HostTest --write-input` writes the test signal (2 s, 48 kHz).
2. REAPER starts with its own throwaway settings, so yours are not touched. `reaper_test.lua` builds a project around that signal, with the plugin at its defaults at 120 BPM.
3. `run_reaper_test.py` checks that REAPER loaded the very build under test (same file for a VST3, same contents for an AU).
4. Three renders: the defaults twice, then with one parameter moving from its lowest to its highest value. `wTEST_REAPER_AUTOMATE` in `config.cmake` names it; empty means the first.

**What has to be true:** the first render matches `../golden/default.wav` within 1e-5, the second matches the first, the third is different and sane, the projects are saved, and REAPER quits by itself.

After a wanted change of sound, write the golden again first (`../golden/README.md`).

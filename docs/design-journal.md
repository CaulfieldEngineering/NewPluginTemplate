# Design journal

What was worked on, decided and learned, oldest first. Every session reads the last entries before starting and adds its own before it ends (`CLAUDE.md`, "Working from VS Code and from other agent sessions"). Append only.

## 2026-12-31 · The host test waits for the whole tail, and the REAPER test runs

- **Why:** Rhythm Delay, made from this template, failed the host test on a tail longer than 11 seconds. The fault was in the test.
- **Done:** the host test now waits as long as the plugin says its tail is (at most 60 seconds) and measures the last second of it. The REAPER test was a draft; it is now the one that works in Tertiary and Rhythm Delay, for VST3 and AU. `wTEST_REAPER_AUTOMATE` names the control it automates.
- **Checked on the Mac:** unit tests, host test and REAPER test on this template. On Windows the same test files passed in Rhythm Delay; the template itself was not built there.
- **For a new plugin:** make its own `golden/default.wav` as soon as it changes the sound, or the host and REAPER tests compare it with the template's pass-through.

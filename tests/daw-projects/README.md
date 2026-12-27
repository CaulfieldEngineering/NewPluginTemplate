# DAW projects

Ready-made projects for trying the plugin by hand, one folder each for Cubase, Reaper and Logic. Each has an Audio track with a short test sound and the plugin in its slot, and a MIDI track; 48 kHz, 120 BPM. Set one up as you like, save and commit.

- **Build the plugin and put it where the DAW looks before you open a project**; `Build.bat` does not install it. Windows: copy the `.vst3` to `%LOCALAPPDATA%\Programs\Common\VST3`. Mac: copy the `.component` to `~/Library/Audio/Plug-Ins/Components`; Logic needs `AU` in `wFORMATS` (`config.cmake`). Without it the DAW says the plugin is missing.
- If the DAW asks where to send the sound, pick your own output once; saving keeps it.
- Keep the whole folder together: Cubase and Reaper share `audio/test-sound.wav`. Logic keeps its own copy inside its project.
- `scripts/new_plugin.py` puts a new plugin in the slots and names the projects after it ("MyDelay Test Project"). A DAW writes the folder you saved from into the project file: check that before a public commit.

# config.cmake

# Define global variables
set(wPLUGIN_NAME                "NewPluginTemplate")
set(wCOMPANY_NAME               "Wonderland Audio")
set(wCOMPANY_ID                 "WonderlandAudio")
set(wPROJECT_VERSION            "0.1.0")
set(wPLUGIN_MANUFACTURER_CODE   "WLAD")
set(wFORMATS                    VST3 Standalone)

set(wIS_SYNTH                   FALSE)
set(wNEEDS_MIDI_INPUT           FALSE)
set(wNEEDS_MIDI_OUTPUT          FALSE)
# Hosts tell plugins apart by the manufacturer code plus this code, so every plugin needs its own, and it never changes
# once the plugin is on sale. "Tmpl" is the template's; scripts/new_plugin.py gives a new plugin its own.
set(wPLUGIN_CODE                "Tmpl")
set(wPLUGIN_CATEGORY            Fx)

# [Claude 2026-10-29] Pipeline and test settings (see README.md, "Tests and the release pipeline")
# Oldest macOS the Mac build runs on; the Mac CI checks it. (No comments after a set() line: the workflows read
# this file line by line.)
set(wMACOS_MIN_VERSION          "11.0")
# The WooCommerce product on the store (Serial Numbers plugin). Required for a v* tag: the pipeline checks the
# product has a working key source before publishing, and sets its "Software version" (what the plugin's
# version check reports) once the new installers are live. Tertiary's is 45.
set(wWOO_PRODUCT_ID             "")
# [Claude 2026-10-30] The public changelog (README.md, "The changelog"). The store page that shows CHANGELOG.md: its
# WordPress page id. Empty = no changelog page; a release then skips that step. Tertiary's is 4716.
set(wCHANGELOG_PAGE_ID          "")
# The product's short name, lower case (Tertiary's is "tertiary"). Empty = wPLUGIN_NAME in lower case. The release
# updates the home page's version line only in a widget with the CSS class wla-version-<slug>, and
# scripts/draft-changelog.mjs reads HQ/plans/<slug>-test-plan.md.
set(wPRODUCT_SLUG               "")

# [Claude 2026-10-30] The web demo folders on CaulfieldEngineering.com/plug-ins/{repo}/. A staging push deploys only
# to the private preview (noindex); a v* tag promotes that preview to the live folder and to WonderlandAudio.com.
set(wWEB_STAGING_DIR            "web-staging")
set(wWEB_LIVE_DIR               "web")

# [Codex 2026-10-30] Local release scripts. Paths are relative to THIS repo, never another worktree.
set(wTEST_BUILD_DIR "build-tests")
set(wTEST_CONFIGURATION "Release")
set(wTEST_ASAN_BUILD_DIR "build-asan")
set(wTEST_GOLDEN_DIR "~/.wla-test/goldens/${wPRODUCT_SLUG}")
# [Claude 2026-10-31] Live test dashboard (tests/dashboard) and release check: the Mac read over SSH (user@host) and its
# checkout of this repo. Empty = this machine only.
set(wTEST_DASHBOARD_MAC "")
set(wTEST_DASHBOARD_MAC_REPO "")
set(wTEST_AU_TYPE "aufx")
set(wTEST_CUBASE_RUNNER "")
set(wTEST_CUBASE_BUILDER "")
set(wTEST_REAPER_RUNNER "plugin/tests/reaper/run_reaper_test.py")
# The parameter the REAPER test moves from 0 to 1. Empty = the plugin's first. It must be one that is heard within 2 s.
set(wTEST_REAPER_AUTOMATE "")
set(wTEST_LOGIC_PROJECT "tests/mac/logic/${wPLUGIN_NAME} harness.logicx")
set(wTEST_LFO_SCRIPTS "")
set(wTEST_SETTINGS_WIN "%APPDATA%/${wPLUGIN_NAME}/${wPLUGIN_NAME}.settings")
set(wTEST_SETTINGS_MAC "~/Library/Application Support/${wPLUGIN_NAME}.settings")
set(wTEST_SMOKE_TOGGLE "")
set(wTEST_SMOKE_APPEARS "")
set(wTEST_SMOKE_SLIDER "")
set(wTEST_SMOKE_MENU_AT "")
set(wTEST_SMOKE_LAYOUT "")
set(wTEST_SMOKE_MENU_ITEM "")
set(wTEST_SMOKE_DIALOG_BUTTON "")
set(wTEST_SMOKE_CLOSE_BUTTON "")

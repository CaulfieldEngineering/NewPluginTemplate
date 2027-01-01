-- reaper_test.lua
-- The half of the REAPER test that runs inside REAPER; run_reaper_test.py starts it. See README.md.
--
-- It builds the project from scratch, so no saved plug-in state is involved:
--   1. a 48 kHz / 120 BPM project with HostTest's 2 s test signal on one track
--   2. the plugin at its defaults, rendered twice (compared with golden/default.wav, and with each other)
--   3. an automation envelope, 0 to 1 over the 2 s, on the parameter WLA_AUTOMATE (empty: the first), and a third render
--   4. the project saved, and REAPER quits
-- From the environment: WLA_TEST_DIR (where to read and write), WLA_PREFIX, WLA_FX, WLA_AUTOMATE.

local dir = os.getenv("WLA_TEST_DIR") or reaper.GetResourcePath()
local sep = package.config:sub(1, 1)
local function path(name) return dir .. sep .. name end
local log = io.open(path("out" .. sep .. (os.getenv("WLA_PREFIX") or "reaper") .. "_log.txt"), "w")
local function say(text) if log then log:write(text .. "\n") log:flush() end end

-- 1. Project and track ------------------------------------------------------------------------------------
reaper.Main_OnCommand(40023, 0)                                  -- File: New project
reaper.GetSetProjectInfo(0, "PROJECT_SRATE", 48000, true)
reaper.GetSetProjectInfo(0, "PROJECT_SRATE_USE", 1, true)
reaper.SetCurrentBPM(0, 120, false)
reaper.InsertTrackAtIndex(0, true)
local track = reaper.GetTrack(0, 0)
reaper.SetOnlyTrackSelected(track)
reaper.SetEditCurPos(0, false, false)
reaper.InsertMedia(path("input.wav"), 0)                         -- 0 = add to the selected track at the cursor
local item = reaper.GetTrackMediaItem(track, 0)
for _, key in ipairs({"D_FADEINLEN", "D_FADEOUTLEN", "D_FADEINLEN_AUTO", "D_FADEOUTLEN_AUTO"}) do
    reaper.SetMediaItemInfo_Value(item, key, 0)
end
reaper.SetMediaTrackInfo_Value(track, "D_VOL", 1)
reaper.SetMediaTrackInfo_Value(reaper.GetMasterTrack(0), "D_VOL", 1)
say("REAPER " .. reaper.GetAppVersion() .. "; 48000 Hz stereo; 120 BPM; 96000 frames")

-- 2. The plugin ------------------------------------------------------------------------------------------
local want = os.getenv("WLA_FX")                                  -- "VST3:MyPlugin" or "AU:MyPlugin"
local plugin = want:match(":(.*)$")
local prefix = os.getenv("WLA_PREFIX") or "reaper"
local fx = reaper.TrackFX_AddByName(track, want, false, -1)
if fx < 0 then say("FAIL " .. want .. " not found in REAPER's plug-in list") reaper.Main_OnCommand(40004, 0) return end
local _, fxname = reaper.TrackFX_GetFXName(track, fx, "")
say("loaded " .. plugin .. " as FX " .. fx .. ": " .. fxname)
-- Keep REAPER's own identity/offline flag beside the mapped-module proof.
local _, ident = reaper.TrackFX_GetNamedConfigParm(track, fx, 'fx_ident')
say('fx_ident: ' .. ident .. '; offline=' .. tostring(reaper.TrackFX_GetOffline(track, fx)))

-- Render settings: the whole project, master mix, 48 kHz stereo, 32-bit float WAV, no tail
-- Let the Python driver verify the mapped binary before rendering.
local function run_tests()
local function renderTo(name)
    reaper.GetSetProjectInfo_String(0, "RENDER_FILE", path("out"), true)
    reaper.GetSetProjectInfo_String(0, "RENDER_PATTERN", name, true)
    reaper.GetSetProjectInfo_String(0, "RENDER_FORMAT", "ZXZhdyAAAQ==", true)   -- WAV, 32-bit float
    reaper.GetSetProjectInfo(0, "RENDER_SRATE", 48000, true)
    reaper.GetSetProjectInfo(0, "RENDER_CHANNELS", 2, true)
    reaper.GetSetProjectInfo(0, "RENDER_BOUNDSFLAG", 0, true)    -- exact bounds
    reaper.GetSetProjectInfo(0, "RENDER_STARTPOS", 0, true)
    reaper.GetSetProjectInfo(0, "RENDER_ENDPOS", 2.0, true)
    reaper.GetSetProjectInfo(0, "RENDER_SETTINGS", 0, true)      -- master mix
    reaper.GetSetProjectInfo(0, "RENDER_TAILFLAG", 0, true)
    reaper.GetSetProjectInfo(0, "RENDER_DITHER", 0, true)
    reaper.GetSetProjectInfo(0, "RENDER_NORMALIZE", 0, true)
    reaper.Main_OnCommand(42230, 0)                              -- Render project, using the most recent settings
    say("rendered " .. name)
end
renderTo(prefix .. "_default")
renderTo(prefix .. "_repeat")                              -- the same project and instance, a second transport start
reaper.Main_SaveProjectEx(0, path("out" .. sep .. prefix .. "_default.rpp"), 8)

-- 3. Automation ------------------------------------------------------------------------------------------
local automate = os.getenv("WLA_AUTOMATE") or ""
local bypass = reaper.TrackFX_GetParamFromIdent(track, fx, ":bypass")   -- REAPER adds its own controls from here on
local numParams = bypass >= 0 and bypass or reaper.TrackFX_GetNumParams(track, fx)
local index = -1
for i = 0, numParams - 1 do
    local _, name = reaper.TrackFX_GetParamName(track, fx, i, "")
    if index < 0 and name ~= "Bypass" and (automate == "" or name == automate) then index = i end
end
if index >= 0 then
    local env = reaper.GetFXEnvelope(track, fx, index, true)
    reaper.InsertEnvelopePoint(env, 0.0, 0.0, 0, 0, false, true)
    reaper.InsertEnvelopePoint(env, 2.0, 1.0, 0, 0, false, true)
    reaper.Envelope_SortPoints(env)
    renderTo(prefix .. "_automation")
elseif automate == "" then
    say("SKIP no parameters")
else
    say("FAIL no parameter " .. automate)
end

-- 4. Save the project and quit ---------------------------------------------------------------------------
reaper.Main_SaveProjectEx(0, path("out" .. sep .. prefix .. "_test.rpp"), 8) -- save supplied path without a dialog
say("saved " .. prefix .. "_test.rpp")
if log then log:close() end
-- Windows driver waits for startup informational dialogs before native Quit.
if os.getenv('WLA_DRIVER_QUIT') ~= '1' then reaper.Main_OnCommand(40004, 0) end
end
local until_time = reaper.time_precise() + 20
local function wait_for_module_check()
    local f = io.open(path('module-inspected'), 'r')
    if f then f:close() run_tests()
    elseif reaper.time_precise() > until_time then say('FAIL module inspection timed out') reaper.Main_OnCommand(40004, 0)
    else reaper.defer(wait_for_module_check) end
end
if os.getenv('WLA_VERIFY_MODULE') == '1' then wait_for_module_check() else run_tests() end

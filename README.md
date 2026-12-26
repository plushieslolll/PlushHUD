# Plush HUD • Windows preview

A standalone desktop companion for windowed and borderless games. Features the moonlit teddy artwork from @plushieslolll's GitHub profile. Independent project inspired by Crest, without any Crest code or assets.

## Start
Install 64-bit Python 3.12 for Windows with Tk and the Python launcher. Extract the whole archive and double-click start.cmd. First run uses the internet to install dependencies into a local .venv. Keep the console open. Drag the illustration to move the panel. Quit saves your notes.

- Shift+F2 toggles visibility. Shift+F3 toggles the default Windows input device system-wide. Check your microphone state before joining a call. Quitting does not undo audio changes.
- Start playing audio and press Refresh. Sessions with the same executable name share a slider. Scroll over the mixer to reach additional rows. Refresh after external volume changes.
- Notes are plain text in %LOCALAPPDATA%/PlushHUD/notes.txt. Avoid secrets.
- OBS is optional. Open OBS Studio, configure a scene and recording output, then enable Replay Buffer in Settings > Output. Under Tools > WebSocket Server Settings enable authentication on port 4455. Enter the server password in the HUD on first use. The HUD keeps it in memory for this session. Record and Buffer buttons toggle the active OBS outputs, including ones started outside the HUD. Save clip uses the OBS replay duration and save location. Hide the HUD before display capture if you do not want it recorded.

## Preview limits
Windows runtime testing is pending. No game injection, exclusive fullscreen support, message interception, automatic ducking, per-game layouts, or built-in capture encoder. OBS continues running independently when you quit. This is Python source with a launcher, not a signed executable.

<p align="center">
  <img src="ui/icons/logo.png" alt="MuMacros" width="160">
</p>

---

<p align="center">Record, edit, and replay keyboard and mouse actions on Windows.</p>

MuMacros lets you automate repetitive desktop tasks. Record an action sequence, adjust it in the action list, save it as a macro, and replay it whenever you need it. You can also add actions such as opening files, finding an image on screen, playing a sound, or running another macro.

> [!CAUTION]
> Many games prohibit usage of automation tools.
> Use on your own responsibility.

> [!WARNING]
> MuMacro is capable of chain-running multiple macros, scripts and even launching executables.
> Don't run any from untrusted sources and always inspect the action list if unsure.

## Download

MuMacros is designed for **64-bit Windows 10 and Windows 11**.

Download the latest installer or portable build from the [MuMacros Releases page](https://github.com/Zeroxeron/MuMacros/releases/latest). The installer is the easiest option. For a portable build, extract the archive to a folder and run `MuMacros.exe`.

## Record your first macro

1. Start MuMacros and enter a name for your macro.
2. Press **F1** or click the Record button to start recording.
3. Perform the keyboard and mouse actions you want to automate.
4. Press **F1** or click Record button again to stop.
5. Click **Save** to keep the macro.
6. Press **F2** or click Play button to run it.

**Important:** Starting a recording creates a new action sequence and replaces the current list. Save an existing macro before recording over it if you want to keep it.

F1 and F2 are the default hotkeys. You can change them in **Settings**. Pressing F2 again while a macro is playing stops playback.

## Edit a macro

The action list shows the steps in your macro and their timing. Select an action to view its properties. To add a step, choose an action type, fill in its properties, and click **Add**. Changes to a selected action are applied immediately. You can select multiple rows to change a shared property on several actions at once. Time changes are applied after you deselect the action; the list then moves it to the matching position automatically.

You can drag actions to reorder them. The **Default time difference** setting controls the spacing used when an action is moved. Use **Ctrl+Z** to undo and **Ctrl+Y** to redo editing steps. **Ctrl+C** copies selected actions, **Ctrl+V** pastes them, and **Delete** removes them. Use the macro name field and **Save** to store your changes. The folder button opens the folder where your macros are kept.

## Actions you can use

| Action | What it does |
|---|---|
| Wait | Pause the macro for a specified duration. |
| Key press / Key release | Press or release a keyboard key. |
| Mouse move / Mouse press / Mouse release | Move the pointer or press and release a mouse button. |
| Scroll | Scroll the mouse wheel. |
| Open directory | Open a folder. |
| Launch file | Open a file with its associated application. |
| Play sound | Play an audio file at the chosen volume. |
| Windows notification | Show a Windows notification. |
| Find image template | Look for an image on the screen or selected window. When found, the action can click the match and/or press a key. If it is not found before the timeout, the action simply moves on. |
| Run another macro | Run a saved macro from the current macro. |
| Run script | Start a Python (`.py`) script. Only use scripts you trust. |
| Activate window | Bring a window to the foreground using its title or HWND. |
| Close window | Ask a window to close using its title or HWND. |
| Screenshot | Save a screenshot as PNG or JPG. By default, screenshots go into the `screenshots` folder as `s_1`, `s_2`, and so on. |

For **Find image template**, choose a clear image of something visible in the target application. The default options search in grayscale, click a random point inside the matched image, and wait up to three seconds. You can change the click behavior, optional key press, press time, timeout, similarity threshold, and scan interval in the action properties.

## Screen or a specific window

MuMacros can work with the whole screen or a selected application window. Use **Screen** for desktop-wide automation. To work with one application, open the target-window selector and choose its window. In window mode, MuMacros brings the selected window to the foreground before sending input. Screenshot and image-template actions capture the selected target rather than the whole desktop.

## Settings

Open **Settings** to adjust the following options:

- **Macro saving mode:** `MMZ` is the recommended compact format. JSON and CSV are available when you prefer formats that are easier to inspect in other tools.
- **Input sampling:** `All` records every mouse-movement event. `Balanced` and `Reduced` filter some movement events to create smaller recordings. `Clicks only` records mouse-button clicks and keyboard events without movement or wheel events.
- **Update live:** Turn the action-list updates on or off while recording. Recording itself continues either way.
- **Input sender:** `Direct` is the default sender. `Simple` is an alternative to try when an application does not respond as expected.
- **Default time difference:** Sets the time gap used when placing or moving actions in the list.
- **Recording and playback hotkeys:** Change the default F1 and F2 shortcuts. Select a hotkey setting and press the desired key.

Your settings are saved automatically and restored when MuMacros starts again.

## Updates

Use **Settings → Check for updates** to check the configured GitHub Releases feed. The app can offer a release page or a verified installer download. Updates are not installed silently: close MuMacros and run the installer when you are ready.

## Troubleshooting

If the portable app or installer does not open, check `mumacros.log` beside `MuMacros.exe`. The Windows build now runs a startup smoke test before publishing release files.

**The target application does not respond to playback.** Make sure the intended window is selected and in the foreground. Try the other Input sender in Settings. Windows may block input sent from an application running with lower privileges than the target, so MuMacros and the target application may need to run at the same privilege level. Many protected applications and games may reject simulated input.

**An image-template action does not click.** Confirm that the correct screen or window is selected and that the template image matches what is currently displayed. Try a more distinctive crop, a longer timeout, or a **lower similarity threshold**. A search that finds no match before its timeout is not an error; it does nothing and continues the macro.

**A notification does not appear.** Check Windows notification settings and Do Not Disturb/Focus settings. Windows may suppress notification banners even when the action runs.

**A macro starts recording when I press F1.** That is the default recording shortcut. Change it in Settings if another application uses the same key.

## Safety

Macros can send keyboard and mouse input, launch files, close windows, and run Python scripts. Review a macro before playing it, and only use scripts and macro files from sources you trust. Be careful when recording or playing macros in applications containing unsaved work. 

**Since it's considered as automation tool - most games won't be happy with it and may ban you!**
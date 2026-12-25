# Quick OS

**Quick OS** is a fullscreen desktop for Windows that looks and works like its own operating system. It has a boot screen, a wallpaper, a taskbar with a **Quick** menu and clock, windows you can move around, and built-in apps (Notepad, Calculator and File Manager).

It comes as **one portable file, `QuickOS.exe`**. Copy it to a USB pendrive and double-click it on any Windows PC. Nothing needs to be installed.

> Quick OS runs *on top of* Windows. It covers the whole screen, but Windows is still running underneath. That's why you can return to Windows instantly.

---

## Returning to Windows

You can leave Quick OS in any of these ways:

| How | Where |
|---|---|
| Press **`Ctrl + Shift + Q`** | Works anywhere on any laptop (never hits brightness keys). Backups: `Ctrl + Alt + X` or `F12` |
| **Return to Windows** icon | On the Quick OS desktop (double-click) |
| Red power button | Bottom-right corner of the taskbar |
| **Quick** menu → **Return to Windows** | Bottom-left button |

Your notes and open windows are saved automatically. Double-click `QuickOS.exe` again and everything comes back the way you left it.

---

## Using Quick OS

- **Open an app:** double-click its desktop icon, or click **Quick** (bottom-left) and choose it.
- **Move a window:** drag its title bar.
- **Resize a window:** drag any edge or corner.
- **Maximize:** click the maximize button (☐), double-click the title bar, or drag the window to the top of the screen.
- **Minimize:** click minimize (–). Click the app's button on the taskbar to bring it back.
- **Close:** click ✕.

### Built-in apps

- **Notepad:** write notes. Use `Ctrl+S` to save and `Ctrl+N` for a new note. Named notes **auto-save** while you type. If you close an unnamed note, it's saved automatically as `Note <date>.txt`, so nothing gets lost.
- **Calculator:** click the buttons or type on your keyboard (`0-9`, `+ - * /`, `Enter`, `Backspace`, `Esc` to clear).
- **File Manager:** browse your Quick OS files. Double-click to open. Create folders and notes, and rename or delete them (right-click works too; `F2` renames, `Delete` deletes).
- **Brave Browser:** real Brave Browser embedded directly inside a Quick OS window (with a private Quick OS profile + URL bar).
- **Agent Talk:** embeds your biometric-locked encrypted Agent Talk app directly inside a Quick OS window (auto-finds it on your PC or in `QuickOS_Apps/`).
- **Portable Agent:** embeds your portable Agent app (`AgentTalk_v2.1_Portable.exe` / `my assitant.exe` or any `.exe`/`.py` you choose) inside a Quick OS window.
- **Quick Games Arcade:** 10 built-in playable games (**Snake, Tetris, Brick Breaker, 2048, Space Dodger, Flappy Neon, Pong vs AI, Tic-Tac-Toe, Memory Match, Reaction Speed**) plus a **Free PC Games** directory (Luanti/Minetest, SuperTuxKart, 0 A.D., OpenTTD, itch.io).
- **Terminal:** built-in green-on-dark command line (`help`, `pwd`, `ls`, `cat`, `uname`, `whoami`, `sysinfo`, `ip`, `dns`, `ping`, `hash`, `b64enc`, `b64dec`, plus standard Windows commands).
- **NetSec Toolkit:** safe, educational cybersecurity & network diagnostic tools (Ping, DNS Lookup, HTTPS Security Header Auditor, SHA-256/SHA-512/MD5 Hasher, Base64, Password Generator & Strength Checker, System Monitor, and a built-in **How to Use Manual**).
- **Quick Paint:** draw with colors and brush sizes, and save PNG artwork directly to Documents.
- **Settings & Wallpapers:** **25 static wallpapers + 6 animated Live Wallpapers** (*Matrix Rain, Starfield Warp, Aurora Waves, Cyber Grid, Floating Orbs, Neon Rain*) with live previews.

### Where are my files?

Quick OS saves everything in a folder called **`QuickOS_Data`** right next to `QuickOS.exe`:

```
QuickOS.exe
QuickOS_Apps/       <- optional: put AgentTalk.exe / PortableAgent.exe here for USB portability
QuickOS_Data/
├── Documents/      <- your notes and folders
└── settings.json   <- which windows were open, etc.
```

So if `QuickOS.exe` is on your pendrive, **your notes travel with the pendrive**. If the drive is read-only, Quick OS uses `%APPDATA%\QuickOS` on that PC instead.

---

## Working Together (Group Project Guide)

Repository: **`https://github.com/yograjkoule-cyber/quick-os`**

### First-Time Setup (For Your Teammate)

1. Accept the GitHub collaborator invite.
2. Install **Python 3.10+** (tick *"Add Python to PATH"*) and **Git**.
3. Clone and run Quick OS:

```powershell
git clone https://github.com/yograjkoule-cyber/quick-os.git
cd quick-os
pip install -r requirements.txt
python main.py
```

### Daily Team Workflow (Both Teammates)

1. **Before starting work** — get the latest changes from GitHub:
   ```powershell
   git pull origin main
   ```
2. **Test your changes** — make sure all automatic checks pass:
   ```powershell
   python tests/smoke_test.py
   ```
3. **Share your changes** — commit and push back to GitHub:
   ```powershell
   git add .
   git commit -m "Describe what you added or fixed"
   git push origin main
   ```

> **Keep secrets safe:** Never put passwords or API keys in code. Put local settings in `.env` (copied from `.env.example`), which `.gitignore` keeps out of Git.

---

## Running from the source code

**You need:** Windows 10 or 11, and Python 3.10 or newer (from https://www.python.org — tick *"Add Python to PATH"* during setup).

Open PowerShell in this folder and run:

```powershell
pip install -r requirements.txt
python main.py
```

## Building `QuickOS.exe`

```powershell
pip install -r requirements.txt
python build_exe.py
```

After a minute or two, you'll find the finished app at **`dist\QuickOS.exe`** (about 40 MB).

### Putting it on a USB pendrive

1. Plug in your pendrive.
2. Copy `dist\QuickOS.exe` to the pendrive (you can put it in any folder).
3. On any Windows PC, open the pendrive and double-click `QuickOS.exe`.

The first time, Windows SmartScreen may say *"Windows protected your PC"*. This happens with any new app that isn't digitally signed. Click **More info → Run anyway**.

> Tip: to start Quick OS from your Windows desktop, right-click `QuickOS.exe` → **Show more options** → **Send to → Desktop (create shortcut)**.

---

## Running the automatic tests

```powershell
python tests/smoke_test.py
```

This runs Quick OS invisibly, clicks through every app and checks that everything works (saving notes, calculator maths, moving and minimizing windows, remembering windows after a restart, and more). It also saves screenshots to `tests/screenshots/`.

---

## Project layout

```
main.py                 Starts Quick OS
build_exe.py            Builds dist/QuickOS.exe
requirements.txt        Python packages needed (PyQt6, PyInstaller)
quickos/
├── shell.py            The fullscreen main window, F12, saving/restoring
├── boot.py             Boot / welcome screen
├── desktop.py          Wallpaper and desktop icons
├── taskbar.py          Taskbar, clock and the Quick menu
├── window.py           Movable / resizable / minimizable windows
├── icons.py            All icons (drawn in code, no image files)
├── storage.py          Where files are saved (QuickOS_Data)
├── theme.py            Colors and fonts
└── apps/
    ├── notepad.py
    ├── calculator.py
    └── files.py        File Manager
tests/smoke_test.py     Automatic tests
```

## Good to know

- `Ctrl+Alt+Del`, `Alt+Tab` and the Windows key still work while Quick OS is open. Windows doesn't let normal apps block them, and they're a handy safety net.
- To add your own app, create a class based on `AppBase` in `quickos/apps/` and add it to `APPS` in `quickos/apps/__init__.py`. It then shows up on the desktop and in the Quick menu automatically.

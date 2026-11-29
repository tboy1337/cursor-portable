# Portable layout

The wizard downloads the official Cursor build, a relocatable Python, a relocatable Git, and PowerShell 7 on the computer where it runs, then copies that build onto the stick. The stick is for the person who created it.



```text
CursorPortable/
  app/                  Cursor files, with product.json target removed
  data/user-data/       settings and chats
  data/extensions/      extensions
  data/dot-cursor/      skills, rules, MCP config, and agents
  python/               relocatable CPython 3.14 with pip
  git/                  relocatable Git
  pwsh/                 PowerShell 7, when selected
  bash/                 static bash on macOS and Linux, when published and selected
  tool/                 this package, imported by the launchers
  cli/                  Cursor CLI, when selected
  CursorPortable.cmd    Windows launcher, only on a Windows stick
  CursorPortable-Shell.cmd
                        Windows cmd, pwsh, or bash, PATH for that process only
  cursor-portable       macOS or Linux launcher, only on that system's stick
  cursor-portable-shell macOS or Linux bash or pwsh, PATH for that process only
  meta/version.json
```

The launcher copies the application and the portable profile to an internal cache for that stick and starts Cursor from there. A `data` directory sits beside the cached executable, which is what keeps Cursor in portable mode. `--user-data-dir` and `--extensions-dir` point at that cache. While Cursor is open, `~/.cursor` points at the portable profile and the previous directory is restored on exit. On macOS the portable Python is prepended in `.zprofile`, `.zshrc`, and `.profile`. On Linux it is prepended in `.profile` and `.bashrc`. Windows uses the user PATH. The profile is copied back to the drive every few minutes, skipping chat databases during that copy, and the full profile is copied again when Cursor exits. A crash is recovered on the next launch of the same stick. `--disk-cache-dir` and the process temporary directory stay on the internal disk. The Cursor process is started with `NODE_NO_WARNINGS=1` so its Node runtime does not print the `url.parse()` deprecation (`DEP0169`) into the launcher console. Packaged Electron ignores `NODE_OPTIONS`, so that is the setting that reaches Cursor. The `~/.cursor` link stays on the internal disk.

Double-clicking `CursorPortable.cmd`, or starting the Cursor Portable shortcut, does not leave a command window open. The launcher keeps running with no window until Cursor exits, then copies the profile back and restores PATH and `~/.cursor`. Closing a command window cannot end that session. `CursorPortable.cmd --console`, or `CURSOR_PORTABLE_CONSOLE=1`, keeps the console attached and shows its exit code.

## Python, pip, and uv

The stick's `python/` directory is a relocatable CPython 3.14 build from python-build-standalone. That build includes pip: `python.exe` and `Scripts\pip.exe` on Windows, and `bin/python3`, `bin/pip`, and `bin/pip3` on macOS and Linux. The launcher imports this package from `tool/` through `PYTHONPATH`. uv and the Windows `py` launcher stay the copies already installed on the computer.

While Cursor is open, the stick interpreter is prepended on PATH when that exact directory is not already present. Windows prepends the interpreter directory and `Scripts` on the user PATH. macOS prepends `bin` in `.zprofile`, `.zshrc`, and `.profile`. Linux prepends `bin` in `.profile` and `.bashrc`. The Cursor process receives the same PATH immediately. A new shell then finds the stick's `python` and `pip` first, so `pip install` writes into the stick's site-packages and those packages remain on the drive. Directories that were already on PATH, including an existing pip and uv, stay behind that entry. `uv` remains that existing binary. `py` continues to start the registered CPython. A terminal that is already open keeps the PATH it started with.

When Cursor exits, the directories added for that session are removed. A directory that was already on PATH stays where it was. Uninstall removes the host cache, that PATH entry, and the shortcuts this tool created. The stick is left as it is.

## Git

The stick's `git/` directory is a relocatable Git. Windows uses the official `Git-*-64-bit.tar.bz2` or `Git-*-arm64.tar.bz2` archive from Git for Windows. That archive includes `usr/bin/bash.exe`. macOS and Linux use the relocatable Git builds published by GitHub Desktop as dugite-native, because Git does not publish a relocatable archive for those systems. The Windows PATH entry is `git/cmd` only. `git/bin` and `git/usr/bin` stay off PATH: both directories contain `bash.exe` and `sh.exe`. The macOS and Linux PATH entry is `git/bin`. That directory is prepended after the portable Python directories, so `python` and `pip` stay ahead of `git`, and `git` stays ahead of a Git that was already installed.

Windows bash is started by its absolute path, `git/bin/bash.exe` when that file exists and `git/usr/bin/bash.exe` otherwise. The current archive has no `etc/post-install` scripts, and that bash starts after the tree is copied to another drive letter. A Windows tree that has `cmd/git.exe` but no `usr/bin/bash.exe` is the older MinGit layout and is replaced on the next install.

Cursor's `git.path` setting points at `git/cmd/git.exe` or `git/bin/git` when that file is on the stick. A settings file that is not plain JSON is left unchanged. A stick created before Git was added does not get `git.path`, so Cursor can still use Git already installed on the computer. The same settings file gains portable terminal profiles when it is plain JSON. The default terminal profile is left unchanged.

A tree that already contains the Git executable for that system is kept when the wizard runs again. A `git/` directory without that file is replaced.

An opt-in Linux container checks this PATH behavior for Python and Git. See [docker-session.md](docker-session.md).

## PowerShell and bash

The wizard can download the current PowerShell 7 portable archive into `pwsh/`. The checkbox shows the approximate download size. While Cursor is open, `pwsh` is prepended after `git`. The Cursor process also gets `POWERSHELL_TELEMETRY_OPTOUT=1` and `POWERSHELL_UPDATECHECK=Off`. `CursorPortable.cmd` still starts headless work with the PowerShell already installed on Windows. The new `CursorPortable-Shell.cmd` and `cursor-portable-shell` launchers put the stick directories on PATH for that process only and do not change the user PATH.

On macOS and Linux, `bash/bin` is prepended after `pwsh` when that directory is part of the session. The binary is GNU bash 5.3.20 built in this repository: musl static on Linux, and linked only to libSystem on macOS. The wizard offers bash only after a SHA-256 for that target is committed beside the package. Windows does not download a separate bash.

When `settings.json` is plain JSON, the install and each launch merge `terminal.integrated.profiles.windows`, `terminal.integrated.profiles.osx`, or `terminal.integrated.profiles.linux`. The profiles are Portable PowerShell, Portable Command Prompt on Windows, and Portable Bash when the bash file exists. An existing default profile is not replaced. A file that is not plain JSON, and a profile value that is not an object, are left unchanged.

## Settings copy

A fresh install removes the portable user data, extensions, and `.cursor` profile on the drive, then creates empty data directories. A copy reads the allowlisted folders from this computer and skips chat databases while Cursor is open. `state.vscdb.backup` is skipped unless a caller asks for it. Inno Setup uninstallers are not copied.

This tool does not protect sign-in tokens. Windows may bind them to the account that created them, and another computer may have to sign in again.

## Drive format and repair

Each stick uses the filesystem of its target system: NTFS on Windows, APFS on macOS, and ext4 on Linux. The wizard asks for that system and CPU. A profile copied from this computer is offered only when the target system is the same as this computer. A cross-system stick starts empty.

Install continues only when this computer can write that filesystem and the volume is already formatted for it. A removable drive with another filesystem can be formatted when this computer has the tool: `format.com` for NTFS, `diskutil` for APFS, and `mkfs.ext4` or `mkfs.ntfs` when that program is on `PATH`. Windows does not create APFS or ext4. macOS does not create NTFS or ext4. Linux does not create APFS, and it does not repair NTFS. A read-only mount is refused. Formatting asks you to type the current label. A drive with no label is confirmed by typing its drive letter, such as `E:`. `E:\` is accepted as the same confirmation. The system disk and internal disks are refused. A USB, FireWire, SD, or MMC disk counts as portable, including a drive in a USB dock that Windows reports as a fixed SCSI disk with external hard-disk media. On Windows, format and repair ask for approval with a UAC prompt for that command and leave the wizard running as the user who started it. On macOS and Linux the process still has to be root. `--apply` uses the probed volume rather than the caller's removable and system flags. On Windows, repair runs read-only `chkdsk` first and runs `chkdsk /f` only when that output does not say the repair would wait for a reboot. macOS `diskutil repairVolume` and Linux `e2fsck -p` apply directly after the same label is typed.

## In-app update

`update.mode` is left alone. The portable `product.json` has no `target`, and the cached executable has a `data` directory beside it, so Cursor updates that cached application instead of the desktop installer. When Cursor exits, a changed version is copied back to the drive and `target` is removed again. A Cursor setup process started by that update is stopped.

## Shortcuts

Before launch, existing shortcuts are copied, including the per-user Start Menu and the common Start Menu. If one of those shortcuts is rewritten to the portable executable, the original file is put back. The watcher keeps doing this until Cursor exits. This tool's own shortcut is named Cursor Portable.

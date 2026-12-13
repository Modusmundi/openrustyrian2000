OpenRustyrian2000
=================

A Rust port of OpenTyrian2000. It needs the Tyrian 2000 data files, which are
not included: they are freeware, downloaded from camanis.net.

Installing the data
-------------------

Run the get-data script from this archive. It downloads
https://www.camanis.net/tyrian/tyrian2000.zip, checks its SHA-256 and puts the
game files into your user data directory:

  Linux, macOS:  sh get-data.sh
                 (into $XDG_CONFIG_HOME/openrustyrian2000/data, or
                 ~/.config/openrustyrian2000/data; needs curl and unzip)
  Windows:       powershell -ExecutionPolicy Bypass -File get-data.ps1
                 (into %APPDATA%\openrustyrian2000\data)

Or do it by hand: download the zip, and extract every file of its
tyrian2000 folder directly into that directory (no subfolder, lowercase
names).

The game also finds the data in a directory named with --data=DIR, in a
"data" folder next to the program, or in the current directory.

Running
-------

  Linux:    ./openrustyrian2000
  Windows:  openrustyrian2000.exe
  macOS:    open OpenRustyrian2000.app. The builds are not notarized: the
            first time, right-click the app and choose Open (or allow it in
            System Settings > Privacy & Security).

Configuration and saves go into the same user directory
(.../openrustyrian2000). openrustyrian2000 --help lists the options.

OpenRustyrian2000 is free software under the GNU GPL, version 2 or later
(COPYING); SDL2 is under the zlib license (licenses/SDL2.txt).

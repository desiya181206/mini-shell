# mini-shell

A small Unix-like shell written in Python. Cross-platform: runs on Windows, Linux, and macOS.

## Features

- **Pipelines** — `cmd1 | cmd2 | cmd3`
- **Redirection** — `cmd > file`, `cmd >> file`, `cmd < file`
- **Built-ins** — `cd`, `pwd`, `ls`, `echo`, `clear`, `help`, `exit`
- External commands run as normal programs (`python`, `ping`, `cat`, `grep`, ...)

## Setup

1. Install Python **3.7+** — https://www.python.org/downloads/
   (On Windows, make sure "Add Python to PATH" is checked during install.)

2. Clone this repo:

   ```bash
   git clone https://github.com/<your-username>/mini-shell.git
   cd mini-shell
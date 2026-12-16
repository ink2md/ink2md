#!/bin/sh
set -eu
cd "$(dirname "$0")"
"${PYTHON:-python3}" -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
if [ "$(uname -s)" = Darwin ] && command -v swiftc >/dev/null 2>&1; then
    swiftc native/vision.swift -o .venv/quaderno-vision ||
        printf '%s\n' 'Apple Vision helper unavailable. Image transcription will be used.' >&2
fi

#!/bin/bash
# macOS double-click launcher.
# Finder runs a .command file in Terminal. This cd's into the folder so the tool
# finds config.json / oauth_client.json / token.json / gwtools.db beside it, then
# runs the built binary.
cd "$(dirname "$0")" || exit 1
./gwtools-signatures

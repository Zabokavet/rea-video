#!/bin/bash
# bundle src/ -> out/bundle.js (needs NODE_PATH with three + esbuild)
cd "$(dirname "$0")" && "$NODE_PATH/.bin/esbuild" src/main.js --bundle --format=esm --outfile=out/bundle.js --log-level=warning

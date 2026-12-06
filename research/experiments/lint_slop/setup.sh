#!/usr/bin/env bash
# Installs the pinned lint packs for the lint_slop study into $LINTSLOP (default ~/lintslop).
# Needs Node.js 24 (oxlint.config.ts loading) and Python 3.10+. Nothing here calls a paid API.
set -euo pipefail
L=${LINTSLOP:-$HOME/lintslop}; HERE=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$L"/{tools,as,cf,fac}
npm_i() { (cd "$L/$1" && [ -f package.json ] || npm init -y >/dev/null; cd "$L/$1" && npm i -s -E --no-audit --no-fund --legacy-peer-deps "${@:2}"); }
npm_i tools eslint@10.16.0 @eslint/js@10.0.1 typescript-eslint@8.74.0 typescript@5.9.3 \
  eslint-plugin-ai-guard@1.4.10 @voidh4x0r/slopgate@1.0.4 @factory/eslint-plugin@0.1.0
npm_i as oxlint@1.78.0 @oxlint/plugins@1.78.0
npm_i cf oxlint@1.96.0 @cloudflare/oxlint-config@0.2.0
npm_i fac eslint@9.39.5 @typescript-eslint/parser@8.74.0 typescript@5.9.3
mkdir -p "$L/fac/node_modules/@factory"; ln -sfn "$L/tools/node_modules/@factory/eslint-plugin" "$L/fac/node_modules/@factory/eslint-plugin"
(cd "$L/as" && npm pkg set type=module); (cd "$L/cf" && npm pkg set type=module)
if [ ! -d "$L/anti-slop-src" ]; then git clone -q https://github.com/dmmulroy/anti-slop "$L/anti-slop-src"; fi
git -C "$L/anti-slop-src" checkout -q 63dbb09f73438e550a6991dc6d778f979ffbf183
rm -rf "$L/as/anti-slop"; cp -r "$L/anti-slop-src/src" "$L/as/anti-slop"
cp "$HERE"/packs/tools/*.mjs "$L/tools/"; cp "$HERE"/packs/as/oxlint.config.ts "$L/as/"
cp "$HERE"/packs/cf/oxlint.config.ts "$L/cf/"; cp "$HERE"/packs/fac/eslint.factory.mjs "$L/fac/"
pip install -q ruff==0.17.6

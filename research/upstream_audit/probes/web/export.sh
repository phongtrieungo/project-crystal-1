#!/bin/sh
set -eu

# Usage: sh export.sh GODOT CUSTOM_RELEASE_TEMPLATE SITE
editor="$1"
template="$2"
site="$3"
probe="$(cd "$(dirname "$0")" && pwd)"
project="$(mktemp -d)"
cp "$probe"/godot/* "$project/"
printf 'custom_template/release="%s"\n' "$template" >> "$project/export_presets.cfg"
"$editor" --headless --path "$project" --editor --import
"$editor" --headless --path "$project" --export-release Web "$site/index.html"

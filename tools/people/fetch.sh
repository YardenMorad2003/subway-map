#!/bin/sh
# Downloads MakeHuman's bodies, clothes, shoes and hair and makes the people of the streets from them.  usage: tools/people/fetch.sh WORK
# All of it is free for any use (CC0): https://static.makehumancommunity.org/assets/assetpacks.html. A few things in the packs carry other licences in their own files; dress.py uses none of those, so look at a file's licence line before adding it.
# Needs: pip install numpy scipy pillow trimesh embreex pymeshlab xatlas scikit-image fast-simplification; on a bare Linux also libopengl0. Takes about three minutes.
set -e; W=$1; HERE=$(dirname "$0"); mkdir -p "$W/packs"
get() { [ -s "$W/$1" ] || curl -sSL --retry 3 -o "$W/$1" "$2"; }
get mpfb.zip https://download.tuxfamily.org/makehuman/releases/mpfb-2.0.0-a2.zip; unzip -qo "$W/mpfb.zip" -d "$W/mpfb"
for p in makehuman_system_assets shirts01 pants01 shoes01 suits01 suits02 dress01 skirts01 hats01 hair01; do get "$p.zip" "https://files.makehumancommunity.org/asset_packs/$p/${p}_cc0.zip"; unzip -qo "$W/$p.zip" -d "$W/packs/$p"; done
PEOPLE="$W" KEEP="$W/made/" python3 "$HERE/build.py"

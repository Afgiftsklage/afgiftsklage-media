#!/bin/bash
# Cloud setup for make_humans.py: MPFB 2.0.18 into the bpy module's user extensions + the CC0 MakeHuman packs.
# Run after pipeline3d/setup-cloud.sh. All packs below are the *_cc0 variants (CC0 1.0).
set -e
DL=${DL:-/tmp/dl}; mkdir -p $DL/mpfb $DL/mhpacks
MPFB_URL='https://extensions.blender.org/download/sha256:c075b3e9b94b8e5556a5f03f4653602d02ea306de08126e8f55ed6dee28a2dad/add-on-mpfb-v2.0.18.zip?repository=%2Fapi%2Fv1%2Fextensions%2F&blender_version_min=4.2.0'
[ -s $DL/mpfb/mpfb.zip ] || curl -sL -o $DL/mpfb/mpfb.zip "$MPFB_URL"
echo "c075b3e9b94b8e5556a5f03f4653602d02ea306de08126e8f55ed6dee28a2dad  $DL/mpfb/mpfb.zip" | sha256sum -c
~/bpyenv/bin/python -I -c "import bpy; bpy.ops.extensions.package_install_files(filepath='$DL/mpfb/mpfb.zip', repo='user_default', enable_on_install=True)"
DATA=$HOME/.config/blender/5.3/extensions/.user/user_default/mpfb/data; mkdir -p $DATA
BASE=https://files2.makehumancommunity.org/asset_packs      # files.makehumancommunity.org refuses scripted downloads
for p in makehuman_system_assets skins01 hair01 shirts01 pants01 suits01 shoes01 eyebrows01 eyelashes01; do
  [ -s $DL/mhpacks/${p}_cc0.zip ] || curl -sL -o $DL/mhpacks/${p}_cc0.zip $BASE/$p/${p}_cc0.zip
  (cd $DATA && unzip -q -n $DL/mhpacks/${p}_cc0.zip)
done
echo "MPFB + CC0 packs ready in $DATA"

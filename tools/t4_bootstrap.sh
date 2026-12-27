#!/usr/bin/env bash
# THE FORGOTTEN - T4 runtime bootstrap. Usage: bash t4_bootstrap.sh [all|tools|android]
set -e
MODE="${1:-tools}"
export DEBIAN_FRONTEND=noninteractive
mkdir -p /content/tf /tmp/g43
if [ ! -x /tmp/g43/Godot_v4.3-stable_linux.x86_64 ]; then
  cd /tmp/g43
  curl -fsSL -o godot.zip https://github.com/godotengine/godot/releases/download/4.3-stable/Godot_v4.3-stable_linux.x86_64.zip
  unzip -oq godot.zip
  chmod +x Godot_v4.3-stable_linux.x86_64
fi
ln -sf /tmp/g43/Godot_v4.3-stable_linux.x86_64 /usr/local/bin/godot
if [ ! -f /usr/share/vulkan/icd.d/lvp_icd.json ] || ! command -v xvfb-run >/dev/null; then
  apt-get update -qq >/tmp/apt_update.log 2>&1 || true
  apt-get install -y -qq xvfb mesa-vulkan-drivers libxinerama1 libxcursor1 libxrandr2 libgl1 libxi6 libxrender1 libxxf86vm1 libxfixes3 libxkbcommon0 libsm6 libegl1 libgles2 libfontconfig1 >>/tmp/apt.log 2>&1
fi
echo "GODOT_OK $(godot --version 2>/dev/null | head -1)"
if [ "$MODE" = "all" ]; then
  if [ ! -x /tmp/blender/blender ]; then
    mkdir -p /tmp/blender && cd /tmp/blender
    curl -fsSL -o blender.tar.xz https://download.blender.org/release/Blender4.2/blender-4.2.3-linux-x64.tar.xz
    tar -xf blender.tar.xz --strip-components=1
  fi
  ln -sf /tmp/blender/blender /usr/local/bin/blender
  echo "BLENDER_OK $(blender --version 2>/dev/null | head -1)"
fi
if [ "$MODE" = "android" ] || [ "$MODE" = "all" ]; then
  if [ ! -d /opt/android-sdk/cmdline-tools/latest/bin ]; then
    mkdir -p /opt/android-sdk/cmdline-tools /tmp/andtools && cd /tmp/andtools
    curl -fsSL -o cmdtools.zip https://dl.google.com/android/repository/commandlinetools-linux-11076708_latest.zip
    unzip -oq cmdtools.zip
    mv cmdline-tools /opt/android-sdk/cmdline-tools/latest
  fi
  export ANDROID_HOME=/opt/android-sdk
  yes | /opt/android-sdk/cmdline-tools/latest/bin/sdkmanager --sdk_root=/opt/android-sdk --licenses >/tmp/sdk_lic.log 2>&1 || true
  /opt/android-sdk/cmdline-tools/latest/bin/sdkmanager --sdk_root=/opt/android-sdk "platform-tools" "platforms;android-34" "build-tools;34.0.0" >/tmp/sdk_install.log 2>&1 || tail -5 /tmp/sdk_install.log
  if [ ! -f /root/.local/share/godot/export_templates/4.3.stable/android_debug.apk ]; then
    mkdir -p /tmp/templates /root/.local/share/godot/export_templates/4.3.stable && cd /tmp/templates
    curl -fsSL -o templates.tpz https://github.com/godotengine/godot/releases/download/4.3-stable/Godot_v4.3-stable_export_templates.tpz
    unzip -oq templates.tpz
    cp -r templates/* /root/.local/share/godot/export_templates/4.3.stable/ 2>/dev/null || true
    [ -d /root/.local/share/godot/export_templates/4.3.stable/templates ] && cp -r /root/.local/share/godot/export_templates/4.3.stable/templates/* /root/.local/share/godot/export_templates/4.3.stable/ && rm -rf /root/.local/share/godot/export_templates/4.3.stable/templates
  fi
  if [ ! -f /root/.local/share/godot/keystores/debug.keystore ]; then
    mkdir -p /root/.local/share/godot/keystores
    keytool -keyalg RSA -genkeypair -alias androiddebugkey -keypass android -keystore /root/.local/share/godot/keystores/debug.keystore -storepass android -dname "CN=Android Debug,O=Android,C=US" -validity 9999 -deststoretype pkcs12 >/tmp/keytool.log 2>&1
  fi
  mkdir -p /root/.config/godot
  cat > /root/.config/godot/editor_settings-4.3.tres <<'EOF'
[gd_resource type="EditorSettings" format=3]

[resource]
export/android/java_sdk_path = "/usr/lib/jvm/java-21-openjdk-amd64"
export/android/android_sdk_path = "/opt/android-sdk"
export/android/debug_keystore = "/root/.local/share/godot/keystores/debug.keystore"
export/android/debug_keystore_user = "androiddebugkey"
export/android/debug_keystore_pass = "android"
EOF
  echo "ANDROID_OK"
fi

{
  "nbformat": 4,
  "nbformat_minor": 5,
  "metadata": {
    "jupytext": {
      "executable": "/bin/bash",
      "main_language": "bash",
      "notebook_metadata_filter": "-all",
      "cell_metadata_filter": "-all",
      "text_representation": {
        "extension": ".sh",
        "format_name": "light"
      }
    }
  },
  "cells": [
    {
      "id": "ffe30317",
      "cell_type": "code",
      "metadata": {},
      "execution_count": null,
      "source": "cd /content/work/THE_FORGOTTEN\ntar xzf /content/scripts.tgz\nAPK=builds/android/THE_FORGOTTEN_v1.3_GAMEFLOW_FIX.apk\nrm -f \"$APK\" \"$APK.sha256\" \"$APK.idsig\"\nexport ANDROID_HOME=/content/android-sdk\nexport JAVA_HOME=$(dirname $(dirname $(readlink -f $(which java))))\nBT=/content/android-sdk/build-tools/34.0.0\n{\necho \"== export start $(date -u +%H:%M:%S) version=$(grep -m1 'config/version' project.godot) java=$JAVA_HOME\"\ntimeout 280 /content/godot43/godot --headless --path . --export-debug \"Android ARM64\" \"$APK\" > /content/qa_out/export_final.log 2>&1\necho \"export rc=$?\"\ngrep -a \"ERROR\\|WARNING\\|Signed\\|export: end\" /content/qa_out/export_final.log | tail -n 6 | cut -c1-240\nls -la \"$APK\" \"$APK.idsig\" 2>&1\nsha256sum \"$APK\" | tee \"$APK.sha256\"\necho \"== apksigner\"\n$BT/apksigner verify --verbose --print-certs \"$APK\" 2>&1 | head -n 14\necho \"== natives\"\nunzip -l \"$APK\" | grep -E \"lib/|\\.so\" | head -n 10\necho \"== pck/assets\"\nunzip -l \"$APK\" | grep -E \"assets/\" | head -n 12\necho \"== badging\"\n$BT/aapt2 dump badging \"$APK\" 2>&1 | grep -E \"package:|sdkVersion|native-code|application-label\" | head -n 6\necho \"== renderer in APK\"\nunzip -p \"$APK\" assets/project.binary 2>/dev/null | strings | grep -iE \"rendering_method|gl_compatibility|mobile\" | head -n 8\nunzip -p \"$APK\" assets/game.pck 2>/dev/null | strings | grep -aiE \"gl_compatibility\" | head -n 3\necho \"== version in pck\"\n(unzip -p \"$APK\" assets/game.pck 2>/dev/null; unzip -p \"$APK\" assets/project.binary 2>/dev/null) | strings | grep -aE \"^1\\.3\\.0$|THE_FORGOTTEN_v1.3|_finish_and_go_to_world|TEST_B_CINEMATIC_COMPLETE\" | sort | uniq -c | head -n 8\n} > /content/qa_out/summary4.txt 2>&1\necho DONE4 >> /content/qa_out/summary4.txt",
      "outputs": []
    }
  ]
}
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
      "id": "3c876b39",
      "cell_type": "code",
      "metadata": {},
      "execution_count": null,
      "source": "cd /content/work/THE_FORGOTTEN\nUD=\"/root/.local/share/godot/app_userdata/THE FORGOTTEN\"\nmkdir -p /content/qa_out\n{\nfor m in menu world opening_auto; do\n  rm -f \"$UD/save_game.json\" \"$UD/flow_log.txt\"\n  timeout 150 /content/godot43/godot --headless --fixed-fps 60 --path . -s res://Scripts/Editor/qa_flow.gd -- --qa-mode=$m > /content/qa_out/qa_old_$m.log 2>&1\n  echo \"== old $m rc=$?\"\n  grep -a \"QA_SUMMARY\\|QA\\] FAIL\\|SCRIPT ERROR\\|Parse Error\" /content/qa_out/qa_old_$m.log | cut -c1-330 | head -n 20\n  cp \"$UD/flow_log.txt\" /content/qa_out/flow_old_$m.txt 2>/dev/null\ndone\nmkdir -p builds/android\nexport ANDROID_HOME=/content/android-sdk\nexport JAVA_HOME=$(dirname $(dirname $(readlink -f $(which java))))\necho \"== export start $(date -u +%H:%M:%S) JAVA_HOME=$JAVA_HOME\"\ntimeout 280 /content/godot43/godot --headless --path . --export-debug \"Android ARM64\" builds/android/THE_FORGOTTEN_v1.3_GAMEFLOW_FIX.apk > /content/qa_out/export.log 2>&1\necho \"export rc=$?\"\ntail -n 4 /content/qa_out/export.log | cut -c1-300\nls -la builds/android/\nsha256sum builds/android/THE_FORGOTTEN_v1.3_GAMEFLOW_FIX.apk\n} > /content/qa_out/summary2.txt 2>&1\necho DONE2 >> /content/qa_out/summary2.txt",
      "outputs": []
    }
  ]
}
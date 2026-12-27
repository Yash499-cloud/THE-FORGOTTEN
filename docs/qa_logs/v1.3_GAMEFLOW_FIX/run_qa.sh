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
      "id": "2dc885f0",
      "cell_type": "code",
      "metadata": {},
      "execution_count": null,
      "source": "cd /content/work/THE_FORGOTTEN\ntar xzf /content/scripts.tgz; tar xzf /content/docs_manifests.tgz -C /content/work/THE_FORGOTTEN\nmkdir -p /content/qa_out\nUD=\"/root/.local/share/godot/app_userdata/THE FORGOTTEN\"\necho \"== validate\" > /content/qa_out/summary.txt\ntimeout 120 /content/godot43/godot --headless --path . -s res://Scripts/Editor/validate_project.gd > /content/qa_out/validate.log 2>&1\necho \"validate rc=$?\" >> /content/qa_out/summary.txt\ngrep -a \"GODOT_VALIDATE\" /content/qa_out/validate.log | cut -c1-400 >> /content/qa_out/summary.txt\nfor m in direct_a01 cinematic_only full_flow; do\n  rm -f \"$UD/save_game.json\" \"$UD/flow_log.txt\"\n  timeout 200 /content/godot43/godot --headless --fixed-fps 60 --path . -s res://Scripts/Editor/qa_flow.gd -- --qa-mode=$m > /content/qa_out/qa_$m.log 2>&1\n  echo \"== $m rc=$?\" >> /content/qa_out/summary.txt\n  grep -a \"QA_SUMMARY\\|QA\\] FAIL\\|SCRIPT ERROR\\|Parse Error\" /content/qa_out/qa_$m.log | cut -c1-330 | head -n 20 >> /content/qa_out/summary.txt\n  cp \"$UD/flow_log.txt\" /content/qa_out/flow_$m.txt 2>/dev/null\ndone\necho \"DONE\" >> /content/qa_out/summary.txt",
      "outputs": []
    }
  ]
}
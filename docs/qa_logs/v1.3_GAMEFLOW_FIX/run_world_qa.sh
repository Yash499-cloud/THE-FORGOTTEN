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
      "id": "f5765b4d",
      "cell_type": "code",
      "metadata": {},
      "execution_count": null,
      "source": "cd /content/work/THE_FORGOTTEN\ntar xzf /content/scripts.tgz\nUD=\"/root/.local/share/godot/app_userdata/THE FORGOTTEN\"\nrm -f \"$UD/save_game.json\" \"$UD/flow_log.txt\"\ntimeout 150 /content/godot43/godot --headless --fixed-fps 60 --path . -s res://Scripts/Editor/qa_flow.gd -- --qa-mode=world > /content/qa_out/qa_old_world.log 2>&1\n{\necho \"== old world rc=$?\"\ngrep -a \"QA_SUMMARY\\|QA\\] FAIL\\|SCRIPT ERROR\\|Parse Error\" /content/qa_out/qa_old_world.log | cut -c1-330 | head -n 20\n} > /content/qa_out/summary3.txt 2>&1\ncp \"$UD/flow_log.txt\" /content/qa_out/flow_old_world.txt 2>/dev/null\necho DONE3 >> /content/qa_out/summary3.txt",
      "outputs": []
    }
  ]
}
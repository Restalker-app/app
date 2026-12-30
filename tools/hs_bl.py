import subprocess; print(subprocess.run(['java','-cp','tools/bl.jar','BlMainKt'],capture_output=True,text=True,timeout=300).stdout,flush=True)

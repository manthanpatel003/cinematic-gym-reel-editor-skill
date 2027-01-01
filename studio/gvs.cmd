@echo off
setlocal
set PYTHONHASHSEED=0
set PYTHONUTF8=1
set GLOG_minloglevel=3
set TF_CPP_MIN_LOG_LEVEL=3
"%~dp0.venv\Scripts\python.exe" "%~dp0scripts\studio.py" %*

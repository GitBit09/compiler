from django.shortcuts import render
from .forms import CodeForm
import subprocess
import tempfile
import os

def home(request):
    output = ""
    if request.method == "POST":
        form = CodeForm(request.POST)
        if form.is_valid():
            lang = form.cleaned_data['language']
            code = form.cleaned_data['code']

            with tempfile.TemporaryDirectory() as temp_dir:
                if lang == 'python':
                    file_path = os.path.join(temp_dir, "main.py")
                    with open(file_path, "w") as f:
                        f.write(code)
                    result = subprocess.run(["python", file_path], capture_output=True, text=True)

                elif lang == 'cpp':
                    file_path = os.path.join(temp_dir, "main.cpp")
                    with open(file_path, "w") as f:
                        f.write(code)
                    exe_path = os.path.join(temp_dir, "a.exe")
                    compile_proc = subprocess.run(["g++", file_path, "-o", exe_path], capture_output=True, text=True)
                    if compile_proc.returncode == 0:
                        result = subprocess.run([exe_path], capture_output=True, text=True)
                    else:
                        result = compile_proc

                elif lang == 'c':
                    file_path = os.path.join(temp_dir, "main.c")
                    with open(file_path, "w") as f:
                        f.write(code)
                    exe_path = os.path.join(temp_dir, "a.exe")
                    compile_proc = subprocess.run(["gcc", file_path, "-o", exe_path], capture_output=True, text=True)
                    if compile_proc.returncode == 0:
                        result = subprocess.run([exe_path], capture_output=True, text=True)
                    else:
                        result = compile_proc

                elif lang == 'java':
                    file_path = os.path.join(temp_dir, "Main.java")
                    with open(file_path, "w") as f:
                        f.write(code)
                    compile_proc = subprocess.run(["javac", file_path], capture_output=True, text=True)
                    if compile_proc.returncode == 0:
                        result = subprocess.run(["java", "-cp", temp_dir, "Main"], capture_output=True, text=True)
                    else:
                        result = compile_proc

                output = result.stdout if result.stdout else result.stderr
    else:
        form = CodeForm()

    return render(request, 'home.html', {"form": form, "output": output})

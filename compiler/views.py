from django.shortcuts import render
from .forms import CodeForm
import docker
import tempfile
import os
import shutil

DOCKER_IMAGES = {
    'python': {
        'image': 'python:3.10-alpine',
        'filename': 'main.py',
        'command': 'python /code/main.py'
    },
    'cpp': {
        'image': 'gcc:latest',
        'filename': 'main.cpp',
        'compile_command': 'g++ /code/main.cpp -o /code/a.out',
        'command': '/code/a.out'
    },
    'c': {
        'image': 'gcc:latest',
        'filename': 'main.c',
        'compile_command': 'gcc /code/main.c -o /code/a.out',
        'command': '/code/a.out'
    },
    'java': {
        'image': 'openjdk:latest',
        'filename': 'Main.java',
        'compile_command': 'javac /code/Main.java',
        'command': 'java -cp /code Main'
    },
}

def run_in_docker(code, lang):
    if lang not in DOCKER_IMAGES:
        return "Unsupported language"

    client = docker.from_env()
    config = DOCKER_IMAGES[lang]
    temp_dir = tempfile.mkdtemp()
    file_path = os.path.join(temp_dir, config['filename'])

    try:
        # Write code to the temp directory
        with open(file_path, "w") as f:
            f.write(code)

        # Handle compiled languages by compiling first inside container
        if lang in ['cpp', 'c', 'java']:
            compile_cmd = config['compile_command']
            compile_container = client.containers.run(
                image=config['image'],
                command=compile_cmd,
                volumes={temp_dir: {'bind': '/code', 'mode': 'rw'}},
                working_dir='/code',
                detach=True,
                mem_limit='256m',
                network_disabled=True,
                remove=True
            )
            compile_result = compile_container.wait(timeout=10)
            compile_logs = compile_container.logs().decode()
            if compile_result.get("StatusCode") != 0:
                # Compilation error
                return compile_logs
            
            # Run the executable/class inside container
            run_cmd = config['command']
            run_container = client.containers.run(
                image=config['image'],
                command=run_cmd,
                volumes={temp_dir: {'bind': '/code', 'mode': 'rw'}},
                working_dir='/code',
                detach=True,
                mem_limit='256m',
                network_disabled=True,
                remove=True
            )
            run_result = run_container.wait(timeout=10)
            output = run_container.logs().decode()
            return output

        else:  # For interpreted languages like Python
            run_cmd = config['command']
            run_container = client.containers.run(
                image=config['image'],
                command=run_cmd,
                volumes={temp_dir: {'bind': '/code', 'mode': 'rw'}},
                working_dir='/code',
                detach=True,
                mem_limit='128m',
                network_disabled=True,
                remove=True
            )
            run_result = run_container.wait(timeout=10)
            output = run_container.logs().decode()
            return output

    except Exception as e:
        return f"Error while running code: {str(e)}"
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def home(request):
    output = ""
    if request.method == "POST":
        form = CodeForm(request.POST)
        if form.is_valid():
            lang = form.cleaned_data['language']
            code = form.cleaned_data['code']
            output = run_in_docker(code, lang)
    else:
        form = CodeForm()

    return render(request, 'home.html', {"form": form, "output": output})

from django.shortcuts import render
from .forms import CodeForm
import docker
import tempfile
import os
import shutil

from django.shortcuts import render, redirect
from .forms import SignUpForm, CodeForm
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login

def signup(request):
    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)  # auto login after signup
            return redirect('home')
    else:
        form = SignUpForm()
    return render(request, 'signup.html', {'form': form})

from .models import CodeSnippet

@login_required
def snippet_list(request):
    snippets = CodeSnippet.objects.filter(user=request.user).order_by('-updated_at')
    return render(request, 'snippet_list.html', {'snippets': snippets})

@login_required
def snippet_create(request):
    if request.method == 'POST':
        form = CodeForm(request.POST)
        title = request.POST.get('title', '')
        if form.is_valid():
            snippet = CodeSnippet(user=request.user, language=form.cleaned_data['language'],
                                  code=form.cleaned_data['code'], title=title)
            snippet.save()
            return redirect('snippet_list')
    else:
        form = CodeForm()
    return render(request, 'snippet_form.html', {'form': form})

@login_required
def snippet_update(request, pk):
    snippet = CodeSnippet.objects.get(pk=pk, user=request.user)
    if request.method == 'POST':
        form = CodeForm(request.POST)
        title = request.POST.get('title', '')
        if form.is_valid():
            snippet.language = form.cleaned_data['language']
            snippet.code = form.cleaned_data['code']
            snippet.title = title
            snippet.save()
            return redirect('snippet_list')
    else:
        form = CodeForm(initial={'language': snippet.language, 'code': snippet.code})
    return render(request, 'snippet_form.html', {'form': form})

@login_required
def snippet_delete(request, pk):
    snippet = CodeSnippet.objects.get(pk=pk, user=request.user)
    if request.method == 'POST':
        snippet.delete()
        return redirect('snippet_list')
    return render(request, 'snippet_confirm_delete.html', {'snippet': snippet})

# Docker config for each language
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
    """Run code inside Docker with proper error/output handling and container cleanup."""
    if lang not in DOCKER_IMAGES:
        return "Unsupported language"

    client = docker.from_env()
    config = DOCKER_IMAGES[lang]
    temp_dir = tempfile.mkdtemp()
    file_path = os.path.join(temp_dir, config['filename'])

    try:
        # Write code to file
        with open(file_path, "w") as f:
            f.write(code)

        # Compile step if applicable
        if 'compile_command' in config:
            compile_container = client.containers.run(
                image=config['image'],
                command=config['compile_command'],
                volumes={temp_dir: {'bind': '/code', 'mode': 'rw'}},
                working_dir='/code',
                detach=True,
                mem_limit='256m',
                network_disabled=True
                # removed remove=True per fix
            )
            compile_result = compile_container.wait(timeout=10)
            compile_stdout = compile_container.logs(stdout=True, stderr=False).decode()
            compile_stderr = compile_container.logs(stdout=False, stderr=True).decode()

            # Remove compile container now that logs fetched
            compile_container.remove()

            if compile_result.get("StatusCode") != 0:
                return f"Compilation failed:\nSTDOUT:\n{compile_stdout}\nSTDERR:\n{compile_stderr}"

            # Run compiled program
            run_container = client.containers.run(
                image=config['image'],
                command=config['command'],
                volumes={temp_dir: {'bind': '/code', 'mode': 'rw'}},
                working_dir='/code',
                detach=True,
                mem_limit='256m',
                network_disabled=True
            )
            run_result = run_container.wait(timeout=10)
            run_stdout = run_container.logs(stdout=True, stderr=False).decode()
            run_stderr = run_container.logs(stdout=False, stderr=True).decode()

            run_container.remove()

            output = f"Program Output:\n{run_stdout}"
            if run_stderr.strip():
                output += f"\nProgram Errors:\n{run_stderr}"
            return output

        else:
            # Interpreted language like Python
            run_container = client.containers.run(
                image=config['image'],
                command=config['command'],
                volumes={temp_dir: {'bind': '/code', 'mode': 'rw'}},
                working_dir='/code',
                detach=True,
                mem_limit='128m',
                network_disabled=True
            )
            run_result = run_container.wait(timeout=10)
            run_stdout = run_container.logs(stdout=True, stderr=False).decode()
            run_stderr = run_container.logs(stdout=False, stderr=True).decode()

            run_container.remove()

            output = f"Program Output:\n{run_stdout}"
            if run_stderr.strip():
                output += f"\nProgram Errors:\n{run_stderr}"
            return output

    except Exception as e:
        return f"Error while running code: {str(e)}"
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)

@login_required
def home(request):
    """Django view to handle code input, run in Docker, and display output."""
    output = ""
    if request.method == "POST":
        form = CodeForm(request.POST)
        if form.is_valid():
            lang = form.cleaned_data['language']
            code = form.cleaned_data['code']
            output = run_in_docker(code, lang)
        else:
            output = form.errors.as_text()
    else:
        form = CodeForm()
    return render(request, 'home.html', {"form": form, "output": output})




from django.contrib.auth.decorators import login_required

@login_required
def profile(request):
    return render(request, 'profile.html')
